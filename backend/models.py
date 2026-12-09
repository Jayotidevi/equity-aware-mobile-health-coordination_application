"""Typed REST response models for managed simulation data."""
from typing import Literal
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field

ServiceType = Literal['general_health', 'preventive_screening', 'vaccination', 'mental_health_support', 'crisis_support']
Priority = Literal['routine', 'urgent', 'crisis']
RequestStatus = Literal['pending', 'assigned', 'review', 'completed', 'cancelled']
UnitStatus = Literal['available', 'deployed', 'maintenance', 'unavailable']

class Record(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Community(Record):
    community_id: str
    geoid: str | None
    community_name: str
    state: str
    county: str
    population: int = Field(gt=0)
    vulnerability_index: float = Field(ge=0, le=1)
    access_gap: float = Field(ge=0, le=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    data_source: str
    population_source: str
    vulnerability_source: str
    access_gap_source: str
    location_source: str
    population_source_year: int | None
    vulnerability_source_year: int | None
    access_gap_source_year: int | None
    is_synthetic: bool

class ServiceRequest(Record):
    request_id: str
    community_id: str
    service_type: ServiceType
    requested_capacity: int = Field(gt=0)
    priority: Priority
    created_at: datetime
    status: RequestStatus

class CapacityPeriod(Record):
    period_date: date
    total_capacity: int = Field(gt=0)
    reserved_capacity: int = Field(ge=0)
    consumed_capacity: int = Field(ge=0)
    remaining_capacity: int = Field(ge=0)

class MobileUnit(Record):
    unit_id: str
    unit_name: str
    community_id: str
    capacity: int = Field(gt=0)
    remaining_capacity: int = Field(ge=0)
    status: UnitStatus
    capabilities: list[ServiceType]
    planning_date: date
    capacity_period: CapacityPeriod | None
    capacity_state: Literal['consistent', 'missing', 'inconsistent']
    available_capacity: int | None = Field(ge=0)
