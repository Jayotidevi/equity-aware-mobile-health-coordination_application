"""Read-only API routes using the established database connection policy."""
from contextlib import contextmanager
from datetime import date
import json
import logging
import sqlite3
from fastapi import APIRouter, HTTPException, Response
from pydantic import ValidationError
from .database import DATABASE, ROOT, connection
from .models import Community, ServiceRequest, MobileUnit, CapacityPeriod, ServiceType

router = APIRouter(prefix='/api', tags=['Managed records'])
logger = logging.getLogger(__name__)

@contextmanager
def snapshot(response: Response):
    response.headers['Cache-Control'] = 'no-store'
    try:
        with connection(DATABASE, readonly=True) as c:
            c.execute('BEGIN')
            yield c
    except (OSError, sqlite3.Error, RuntimeError, ValidationError, ValueError, KeyError):
        logger.exception('Managed records unavailable')
        raise HTTPException(503, 'Simulation records unavailable') from None

def planning_date():
    with (ROOT / 'data/config/operational_constraints.json').open(encoding='utf-8-sig') as f:
        return date.fromisoformat(json.load(f)['planning']['simulation_start']).isoformat()

def required(rows):
    if not rows:
        raise HTTPException(404, 'Record not found')
    return rows[0]

def community_rows(c, community_id=None):
    sql = 'SELECT * FROM communities'
    params = ()
    if community_id is not None:
        sql += ' WHERE community_id=?'
        params = (community_id,)
    return [Community.model_validate(dict(r)) for r in c.execute(sql+' ORDER BY community_id', params)]

def request_rows(c, request_id=None):
    sql = 'SELECT * FROM service_requests'
    params = ()
    if request_id is not None:
        sql += ' WHERE request_id=?'
        params = (request_id,)
    return [ServiceRequest.model_validate(dict(r)) for r in c.execute(sql+' ORDER BY request_id', params)]

def unit_rows(c, day, unit_id=None):
    sql = '''SELECT u.*, p.period_date, p.total_capacity, p.reserved_capacity, p.consumed_capacity
             FROM mobile_units u LEFT JOIN unit_capacity_periods p
             ON p.unit_id=u.unit_id AND p.period_date=?'''
    params = (day,)
    if unit_id is not None:
        sql += ' WHERE u.unit_id=?'
        params += (unit_id,)
    capabilities = {}
    for r in c.execute('SELECT unit_id, service_type FROM unit_capabilities ORDER BY unit_id, service_type'):
        capabilities.setdefault(r['unit_id'], []).append(r['service_type'])
    result = []
    for r in c.execute(sql+' ORDER BY u.unit_id', params):
        data = dict(r)
        period = {k: data.pop(k) for k in ('period_date','total_capacity','reserved_capacity','consumed_capacity')}
        p = None
        state = 'missing'
        available = None
        if period['period_date'] is not None:
            period['remaining_capacity'] = period['total_capacity'] - period['reserved_capacity'] - period['consumed_capacity']
            p = CapacityPeriod.model_validate(period)
            # Inactive units can have unused period capacity but must not be eligible.
            expected = p.remaining_capacity if data['status'] == 'available' else 0
            state = 'consistent' if data['remaining_capacity'] == expected and data['capacity'] == p.total_capacity else 'inconsistent'
        if data['status'] != 'available':
            available = 0
        elif state == 'consistent':
            available = p.remaining_capacity
        result.append(MobileUnit(**data, capabilities=capabilities.get(data['unit_id'], []), planning_date=day,
                                 capacity_period=p, capacity_state=state, available_capacity=available))
    return result

@router.get('/communities', response_model=list[Community])
def communities(response: Response):
    with snapshot(response) as c:
        return community_rows(c)

@router.get('/communities/{community_id}', response_model=Community)
def community(community_id: str, response: Response):
    with snapshot(response) as c:
        return required(community_rows(c, community_id))

@router.get('/service-categories', response_model=list[ServiceType])
def service_categories(response: Response):
    with snapshot(response) as c:
        return [r[0] for r in c.execute('SELECT service_type FROM service_categories ORDER BY service_type')]

@router.get('/requests', response_model=list[ServiceRequest])
def requests(response: Response):
    with snapshot(response) as c:
        return request_rows(c)

@router.get('/requests/{request_id}', response_model=ServiceRequest)
def request(request_id: str, response: Response):
    with snapshot(response) as c:
        return required(request_rows(c, request_id))

@router.get('/units', response_model=list[MobileUnit])
def units(response: Response):
    with snapshot(response) as c:
        return unit_rows(c, planning_date())

@router.get('/units/{unit_id}', response_model=MobileUnit)
def unit(unit_id: str, response: Response):
    with snapshot(response) as c:
        return required(unit_rows(c, planning_date(), unit_id))
