"""Simulation-only unit management with atomic capacity ledger and audit updates."""
import json
import logging
import sqlite3
from typing import Literal
from uuid import uuid4
from fastapi import APIRouter, HTTPException, Response
from pydantic import Field, model_validator
from .database import DATABASE, transaction
from .models import Record, ServiceType, MobileUnit
from .records import planning_date, unit_rows, required
from .persistence import now

router = APIRouter(prefix='/api', tags=['Mobile unit management'])
logger = logging.getLogger(__name__)
EditableStatus = Literal['available', 'maintenance', 'unavailable']

class UnitCreate(Record):
    unit_name: str = Field(min_length=1, max_length=128)
    community_id: str = Field(min_length=1, max_length=128)
    capabilities: list[ServiceType] = Field(min_length=1, max_length=5)
    capacity: int = Field(strict=True, gt=0, le=2147483647)
    status: EditableStatus

class UnitPatch(Record):
    unit_name: str | None = Field(default=None, min_length=1, max_length=128)
    community_id: str | None = Field(default=None, min_length=1, max_length=128)
    capabilities: list[ServiceType] | None = Field(default=None, min_length=1, max_length=5)
    capacity: int | None = Field(default=None, strict=True, gt=0, le=2147483647)
    status: EditableStatus | None = None

    @model_validator(mode='after')
    def check_fields(self):
        if not self.model_fields_set or any(getattr(self, k) is None for k in self.model_fields_set):
            raise ValueError('Supply at least one non-null editable field')
        return self

def validate(c, data):
    data['unit_name'] = data['unit_name'].strip()
    if not data['unit_name']:
        raise HTTPException(422, 'Unit name cannot be blank')
    if not c.execute('SELECT 1 FROM communities WHERE community_id=?', (data['community_id'],)).fetchone():
        raise HTTPException(422, 'Select an existing community')
    caps = data['capabilities']
    if not caps or len(set(caps)) != len(caps):
        raise HTTPException(422, 'Select distinct supported capabilities')
    supported = {r[0] for r in c.execute('SELECT service_type FROM service_categories')}
    if not set(caps) <= supported:
        raise HTTPException(422, 'Select supported capabilities')
    data['capabilities'] = sorted(caps)

def mutate(payload, unit_id=None):
    inputs = payload.model_dump(exclude_unset=True)
    try:
        day = planning_date()
        with transaction(DATABASE) as c:
            t = now()
            if unit_id is None:
                identifier = 'UNIT-' + uuid4().hex[:16].upper()
                before = None
                data = dict(inputs)
                validate(c, data)
                remaining = data['capacity'] if data['status'] == 'available' else 0
                c.execute('INSERT INTO mobile_units (unit_id,unit_name,community_id,capacity,remaining_capacity,status) VALUES (?,?,?,?,?,?)', (identifier,data['unit_name'],data['community_id'],data['capacity'],remaining,data['status']))
                c.execute('''INSERT INTO unit_capacity_periods (unit_id,period_date,total_capacity,created_at,updated_at) VALUES (?,?,?,?,?)''', (identifier,day,data['capacity'],t,t))
            else:
                identifier = unit_id
                existing = required(unit_rows(c, day, identifier))
                before = existing.model_dump(mode='json')
                period = existing.capacity_period
                if existing.status == 'deployed' or existing.capacity_state != 'consistent' or period is None:
                    raise HTTPException(409, 'Unit is deployed or its capacity ledger needs reconciliation')
                if period.reserved_capacity or period.consumed_capacity or c.execute('SELECT count(*) FROM unit_capacity_periods WHERE unit_id=?', (identifier,)).fetchone()[0] != 1:
                    raise HTTPException(409, 'Unit has reservation, consumption or additional capacity periods; use future coordination workflow')
                # Conservative Stage 9 boundary: never rewrite operational attributes used in historical decisions.
                for table, key in [('assignments','unit_id'),('deployment_schedules','unit_id'),('allocation_results','unit_id'),('operational_events','unit_id'),('oversight_decisions','override_unit_id')]:
                    if c.execute(f'SELECT 1 FROM {table} WHERE {key}=? LIMIT 1', (identifier,)).fetchone():
                        raise HTTPException(409, 'Unit has coordination history; use future coordination workflow')
                data = {k:before[k] for k in ('unit_name','community_id','capabilities','capacity','status')}
                data.update(inputs)
                validate(c, data)
                remaining = data['capacity'] if data['status'] == 'available' else 0
                c.execute('UPDATE mobile_units SET unit_name=?,community_id=?,capacity=?,remaining_capacity=?,status=? WHERE unit_id=?', (data['unit_name'],data['community_id'],data['capacity'],remaining,data['status'],identifier))
                c.execute('UPDATE unit_capacity_periods SET total_capacity=?,updated_at=? WHERE unit_id=? AND period_date=?', (data['capacity'],t,identifier,day))
                c.execute('DELETE FROM unit_capabilities WHERE unit_id=?', (identifier,))
            c.executemany('INSERT INTO unit_capabilities (unit_id,service_type) VALUES (?,?)', [(identifier,s) for s in data['capabilities']])
            result = required(unit_rows(c, day, identifier))
            c.execute('''INSERT INTO audit_logs (audit_id,correlation_id,action_type,actor_type,actor_id,entity_type,entity_id,outcome,input_snapshot_json,previous_state_json,resulting_state_json,message,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                      (uuid4().hex,uuid4().hex,'unit_update','simulation','local-operator','mobile_units',identifier,'success',json.dumps(inputs),json.dumps(before) if before is not None else None,result.model_dump_json(), 'Simulated unit created' if before is None else 'Simulated unit updated', t))
        return result
    except sqlite3.IntegrityError:
        logger.exception('Unit mutation violates integrity')
        raise HTTPException(409, 'Unit conflicts with existing records; no changes saved') from None
    except (OSError, sqlite3.Error, RuntimeError, ValueError, KeyError):
        logger.exception('Unit persistence unavailable')
        raise HTTPException(503, 'Unit operation unavailable; no changes saved') from None

@router.post('/units', response_model=MobileUnit, status_code=201)
def create_unit(payload: UnitCreate, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return mutate(payload)

@router.patch('/units/{unit_id}', response_model=MobileUnit)
def update_unit(unit_id: str, payload: UnitPatch, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return mutate(payload, unit_id)
