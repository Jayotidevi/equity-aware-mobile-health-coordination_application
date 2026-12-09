"""Stage 8: simulation request mutations; no assignment or clinical authorization."""
import json
import logging
import sqlite3
from uuid import uuid4
from typing import Literal
from fastapi import APIRouter, HTTPException, Response
from pydantic import Field, model_validator
from .database import DATABASE, transaction
from .models import Record, ServiceType, Priority, ServiceRequest
from .persistence import now

router = APIRouter(prefix='/api', tags=['Service request management'])
logger = logging.getLogger(__name__)

class RequestCreate(Record):
    community_id: str = Field(min_length=1, max_length=128)
    service_type: ServiceType
    requested_capacity: int = Field(strict=True, gt=0, le=2147483647)
    priority: Priority

class RequestPatch(Record):
    community_id: str | None = Field(default=None, min_length=1, max_length=128)
    service_type: ServiceType | None = None
    requested_capacity: int | None = Field(default=None, strict=True, gt=0, le=2147483647)
    priority: Priority | None = None
    status: Literal['pending', 'cancelled'] | None = None

    @model_validator(mode='after')
    def check_fields(self):
        if not self.model_fields_set or any(getattr(self, k) is None for k in self.model_fields_set):
            raise ValueError('Supply at least one non-null editable field')
        return self

def read_request(c, request_id):
    row = c.execute('SELECT * FROM service_requests WHERE request_id=?', (request_id,)).fetchone()
    if row is None:
        raise HTTPException(404, 'Service request not found')
    return dict(row)

def validate(c, data):
    if not c.execute('SELECT 1 FROM communities WHERE community_id=?', (data['community_id'],)).fetchone():
        raise HTTPException(422, 'Select an existing community')
    if not c.execute('SELECT 1 FROM service_categories WHERE service_type=?', (data['service_type'],)).fetchone():
        raise HTTPException(422, 'Select a supported service category')
    if data['service_type'] == 'crisis_support' and data['priority'] != 'crisis':
        raise HTTPException(422, 'Crisis support requires crisis priority in this simulation')

def audit(c, action, request_id, inputs, before, after):
    c.execute('''INSERT INTO audit_logs (audit_id,correlation_id,action_type,actor_type,actor_id,entity_type,entity_id,outcome,input_snapshot_json,previous_state_json,resulting_state_json,message,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
              (uuid4().hex, uuid4().hex, action, 'simulation', 'local-operator', 'service_requests', request_id, 'success', json.dumps(inputs), json.dumps(before) if before is not None else None, json.dumps(after), 'Simulated request mutation committed', now()))

def mutate(payload, request_id=None):
    inputs = payload.model_dump(exclude_unset=True)
    try:
        with transaction(DATABASE) as c:
            if request_id is None:
                identifier = 'REQ-' + uuid4().hex[:16].upper()
                data = dict(inputs, request_id=identifier, created_at=now(), status='pending')
                validate(c, data)
                c.execute('''INSERT INTO service_requests (request_id,community_id,service_type,requested_capacity,priority,created_at,status) VALUES (:request_id,:community_id,:service_type,:requested_capacity,:priority,:created_at,:status)''', data)
                before = None
                action = 'request_create'
            else:
                identifier = request_id
                before = read_request(c, identifier)
                if before['status'] != 'pending':
                    raise HTTPException(409, 'Only pending requests can be edited or cancelled')
                if c.execute('SELECT 1 FROM assignments WHERE request_id=? LIMIT 1', (identifier,)).fetchone() or c.execute('SELECT 1 FROM operational_events WHERE request_id=? LIMIT 1', (identifier,)).fetchone():
                    raise HTTPException(409, 'Request has coordination history; use the future coordination workflow')
                data = dict(before, **inputs)
                validate(c, data)
                c.execute('''UPDATE service_requests SET community_id=:community_id,service_type=:service_type,requested_capacity=:requested_capacity,priority=:priority,status=:status WHERE request_id=:request_id''', data)
                action = 'request_cancel' if data['status'] == 'cancelled' else 'request_update'
            after = read_request(c, identifier)
            result = ServiceRequest.model_validate(after)
            audit(c, action, identifier, inputs, before, after)
        return result
    except sqlite3.IntegrityError:
        logger.exception('Request mutation violates integrity')
        raise HTTPException(409, 'Request conflicts with existing records; no changes saved') from None
    except (OSError, sqlite3.Error, RuntimeError):
        logger.exception('Request persistence unavailable')
        raise HTTPException(503, 'Request operation unavailable; no changes saved') from None

@router.post('/requests', response_model=ServiceRequest, status_code=201)
def create_request(payload: RequestCreate, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return mutate(payload)

@router.patch('/requests/{request_id}', response_model=ServiceRequest)
def update_request(request_id: str, payload: RequestPatch, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return mutate(payload, request_id)
