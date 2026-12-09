"""Explainable, read-only simulation matching (FR-06)."""
from datetime import date, datetime, timezone
from typing import Literal
from fastapi import APIRouter, HTTPException, Response
from pydantic import Field
from .models import Record, ServiceRequest, MobileUnit
from .records import snapshot, planning_date, request_rows, unit_rows, required

router = APIRouter(prefix='/api', tags=['Intelligent matching'])

class MatchInput(Record):
    request_id: str = Field(min_length=1, max_length=128)
    planning_date: date

class Candidate(Record):
    unit: MobileUnit
    capability_ok: bool
    availability_ok: bool
    capacity_ok: bool
    eligible: bool
    reasons: list[str]

class MatchResult(Record):
    request: ServiceRequest
    planning_date: date
    evaluated_at: datetime
    outcome: Literal['matched', 'no_feasible_match']
    human_review_required: bool
    eligible_units: list[Candidate]
    rejected_units: list[Candidate]


def evaluate_candidate(request: ServiceRequest, unit: MobileUnit) -> Candidate:
    capability_ok = request.service_type in unit.capabilities
    availability_ok = unit.status == 'available'
    capacity_ok = (unit.capacity_state == 'consistent'
                   and unit.available_capacity is not None
                   and unit.available_capacity >= request.requested_capacity)
    reasons = []
    if not capability_ok:
        reasons.append('Required service capability is missing.')
    if not availability_ok:
        reasons.append(f'Unit is {unit.status}, not available.')
    if unit.capacity_state != 'consistent' or unit.available_capacity is None:
        reasons.append(f'Capacity cannot be verified: ledger {unit.capacity_state}.')
    elif not capacity_ok:
        reasons.append(f'Available capacity {unit.available_capacity} is below required {request.requested_capacity}.')
    eligible = capability_ok and availability_ok and capacity_ok
    if eligible:
        reasons.append('All three matching conditions satisfied.')
    return Candidate(unit=unit, capability_ok=capability_ok, availability_ok=availability_ok,
                     capacity_ok=capacity_ok, eligible=eligible, reasons=reasons)


@router.post('/matching', response_model=MatchResult)
def match(payload: MatchInput, response: Response):
    # One consistent database snapshot; no capacity reservation or assignment.
    with snapshot(response) as c:
        day = planning_date()
        if payload.planning_date.isoformat() != day:
            raise HTTPException(422, 'Select the initialized simulation planning date')
        request = required(request_rows(c, payload.request_id))
        if request.status != 'pending':
            raise HTTPException(409, 'Only pending requests can be matched')
        if c.execute("SELECT 1 FROM assignments WHERE request_id=? AND status IN ('confirmed','in_progress')", (request.request_id,)).fetchone():
            raise HTTPException(409, 'Request already has an active assignment')
        candidates = [evaluate_candidate(request, u) for u in unit_rows(c, day)]
        eligible = [item for item in candidates if item.eligible]
        return MatchResult(request=request, planning_date=day, evaluated_at=datetime.now(timezone.utc),
                           outcome='matched' if eligible else 'no_feasible_match',
                           human_review_required=request.priority != 'routine' or request.service_type == 'crisis_support',
                           eligible_units=eligible, rejected_units=[item for item in candidates if not item.eligible])
