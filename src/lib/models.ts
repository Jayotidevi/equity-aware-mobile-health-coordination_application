/** REST response contracts. All dates/timestamps are ISO strings in JSON. */
export type ServiceType = "general_health" | "preventive_screening" | "vaccination" | "mental_health_support" | "crisis_support";
export type Priority = "routine" | "urgent" | "crisis";
export type RequestStatus = "pending" | "assigned" | "review" | "completed" | "cancelled";
export type UnitStatus = "available" | "deployed" | "maintenance" | "unavailable";
export interface Community {
  community_id: string; geoid: string | null; community_name: string; state: string; county: string;
  population: number; vulnerability_index: number; access_gap: number; latitude: number; longitude: number;
  data_source: string; population_source: string; vulnerability_source: string; access_gap_source: string; location_source: string;
  population_source_year: number | null; vulnerability_source_year: number | null; access_gap_source_year: number | null;
  is_synthetic: boolean;
}
export interface ServiceRequest {
  request_id: string; community_id: string; service_type: ServiceType; requested_capacity: number;
  priority: Priority; created_at: string; status: RequestStatus;
}
export interface CapacityPeriod {
  period_date: string; total_capacity: number; reserved_capacity: number; consumed_capacity: number; remaining_capacity: number;
}
export interface MobileUnit {
  unit_id: string; unit_name: string; community_id: string; capacity: number; remaining_capacity: number;
  status: UnitStatus; capabilities: ServiceType[]; planning_date: string; capacity_period: CapacityPeriod | null;
  capacity_state: "consistent" | "missing" | "inconsistent"; available_capacity: number | null;
}
export interface Summary {
  simulation_date: string; retrieved_at: string;
  community_count: number; request_count: number; pending_requests: number;
  unit_count: number; available_units: number; available_capacity: number | null;
  missing_capacity_periods: number; inconsistent_capacity_periods: number;
  requests_by_service: { service_type: string; count: number }[];
  units_by_status: { status: string; count: number }[];
  active_assignments: number; allocation_runs: number; requests_in_review: number;
}

export type RequestInput = Pick<ServiceRequest, "community_id" | "service_type" | "requested_capacity" | "priority">;
export type RequestUpdate = Partial<RequestInput> & { status?: "pending" | "cancelled" };

export type EditableUnitStatus = Exclude<UnitStatus, "deployed">;
export type UnitInput = Pick<MobileUnit, "unit_name" | "community_id" | "capabilities" | "capacity"> & { status: EditableUnitStatus };
export type UnitUpdate = Partial<UnitInput>;

export interface MatchInput { request_id: string; planning_date: string; }
export interface MatchCandidate { unit: MobileUnit; capability_ok: boolean; availability_ok: boolean; capacity_ok: boolean; eligible: boolean; reasons: string[]; }
export interface MatchResult { request: ServiceRequest; planning_date: string; evaluated_at: string; outcome: "matched" | "no_feasible_match"; human_review_required: boolean; eligible_units: MatchCandidate[]; rejected_units: MatchCandidate[]; }
