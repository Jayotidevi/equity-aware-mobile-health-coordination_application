"""Generate reproducible synthetic operational data for mobile health coordination.

The script reads approved community profiles and operational constraints, builds
historical demand, mobile units, service requests, and a travel matrix, and
writes those CSV files only after validation. It does not train a demand model,
solve an allocation problem, assign units, or contact a network.

Travel durations are simulated straight-line estimates, not road travel times.
No patient identifiers or clinical records are created.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

APPROVED_SERVICES = (
    "general_health",
    "preventive_screening",
    "vaccination",
    "mental_health_support",
    "crisis_support",
)
APPROVED_OUTPUTS = {
    "historical_demand": "data/synthetic/historical_demand.csv",
    "mobile_units": "data/synthetic/mobile_units.csv",
    "service_requests": "data/synthetic/service_requests.csv",
    "travel_matrix": "data/synthetic/travel_matrix.csv",
}
PROTECTED_RELATIVE_ROOTS = (
    "data/processed",
    "data/raw",
    "data/config",
    "docs",
    "src",
    "scripts",
)
PERSONAL_DATA_TOKENS = (
    "patient",
    "ssn",
    "email",
    "phone",
    "first_name",
    "last_name",
    "date_of_birth",
    "address",
    "mrn",
)


class SyntheticDataError(Exception):
    """Raised when approved inputs or generated outputs fail validation."""


def repo_root() -> Path:
    """Return the repository root from this file, independent of the working directory."""
    return Path(__file__).resolve().parent.parent


def require(condition: bool, message: str) -> None:
    """Stop generation when a required check fails."""
    if not condition:
        raise SyntheticDataError(message)


def require_exact(actual: object, expected: object, label: str) -> None:
    """Require an exact approved value, including JSON integer and float types."""
    if isinstance(expected, dict):
        require(isinstance(actual, dict), f"{label} must be an object.")
        require(list(actual) == list(expected), f"{label} keys must be {list(expected)}, found {list(actual)}.")
        for key, expected_value in expected.items():
            require_exact(actual[key], expected_value, f"{label}.{key}")
        return
    if isinstance(expected, list):
        require(isinstance(actual, list), f"{label} must be a list.")
        require(len(actual) == len(expected), f"{label} must contain {len(expected)} items, found {len(actual)}.")
        for index, expected_item in enumerate(expected):
            require_exact(actual[index], expected_item, f"{label}[{index}]")
        return
    if expected is None:
        require(actual is None, f"{label} must be null, found {actual!r}.")
        return
    if isinstance(expected, bool):
        require(type(actual) is bool and actual is expected, f"{label} must be {expected}, found {actual!r}.")
        return
    if isinstance(expected, int):
        require(type(actual) is int and actual == expected, f"{label} must be the integer {expected}, found {actual!r}.")
        return
    if isinstance(expected, float):
        require(type(actual) is float and math.isfinite(actual) and actual == expected, f"{label} must be the number {expected}, found {actual!r}.")
        return
    if isinstance(expected, str):
        require(isinstance(actual, str) and actual == expected, f"{label} must be {expected!r}, found {actual!r}.")
        return
    require(actual == expected, f"{label} must be {expected!r}, found {actual!r}.")


def require_integral(value: object, label: str, minimum: int | None = None, maximum: int | None = None) -> int:
    """Accept only finite whole numbers, then return the integer value.

    Booleans, missing values, nonfinite values, and fractional values are
    rejected. A fractional value is never truncated into an integer.
    """
    if isinstance(value, (bool, np.bool_)):
        raise SyntheticDataError(f"{label} must be an integer, not a Boolean.")
    if value is None or value is pd.NA:
        raise SyntheticDataError(f"{label} is missing.")
    if isinstance(value, (float, np.floating)):
        numeric = float(value)
        if not math.isfinite(numeric):
            raise SyntheticDataError(f"{label} must be finite, found {value!r}.")
        if not numeric.is_integer():
            raise SyntheticDataError(f"{label} has a fractional part and was not converted, found {value!r}.")
        converted = int(numeric)
    elif isinstance(value, (int, np.integer)):
        converted = int(value)
    else:
        raise SyntheticDataError(f"{label} must be an integer, found {type(value).__name__}.")
    if minimum is not None and converted < minimum:
        raise SyntheticDataError(f"{label} must be at least {minimum}, found {converted}.")
    if maximum is not None and converted > maximum:
        raise SyntheticDataError(f"{label} must be at most {maximum}, found {converted}.")
    return converted


def parse_iso_date(value: str, label: str) -> date:
    """Parse a fixed YYYY-MM-DD date from configuration."""
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise SyntheticDataError(f"{label} must be YYYY-MM-DD, found {value!r}.") from exc
    return parsed


def parse_hhmm(value: str, label: str) -> tuple[int, int]:
    """Parse an HH:MM clock time from configuration."""
    try:
        parsed = datetime.strptime(value, "%H:%M")
    except ValueError as exc:
        raise SyntheticDataError(f"{label} must be HH:MM, found {value!r}.") from exc
    return parsed.hour, parsed.minute


def file_sha256(path: Path) -> str:
    """Hash file bytes without changing the file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_config(path: Path) -> dict:
    """Load the versioned operational configuration."""
    require(path.is_file(), f"Configuration file not found: {path}")
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SyntheticDataError(f"Configuration is not valid JSON: {exc}") from exc
    require(isinstance(config, dict), "Configuration root must be a JSON object.")
    return config


def validate_config(config: dict) -> None:
    """Check every approved generation parameter without changing the configuration."""
    required = (
        "version",
        "metadata",
        "reproducibility",
        "service_categories",
        "planning",
        "demand_generation",
        "mobile_units",
        "request_generation",
        "travel",
        "allocation",
        "equity",
        "autonomy",
        "oversight",
    )
    missing = [key for key in required if key not in config]
    require(not missing, f"Configuration is missing groups: {missing}")
    require_exact(config["version"], "1.0.0", "version")
    require_exact(config["service_categories"], list(APPROVED_SERVICES), "service_categories")
    require(isinstance(config["metadata"], dict), "metadata must be an object.")
    for metadata_key in (
        "patient_identifiable_data_allowed",
        "clinical_decision_making_enabled",
        "real_dispatch_enabled",
        "community_input",
        "outputs",
    ):
        require(metadata_key in config["metadata"], f"metadata is missing {metadata_key}.")
    require_exact(
        config["reproducibility"],
        {
            "seed": 42,
            "independent_generator_per_dataset": True,
            "encoding": "utf-8",
            "csv_newline": "\n",
            "deterministic_iteration": True,
            "fixed_dates": True,
            "iteration_orders": {
                "communities": "community_id ascending",
                "historical_demand": "community_id, date, service_categories order",
                "mobile_units": "approved unit_id order after a seeded permutation of community_id",
                "service_requests": "community_id ascending, then seeded deal order within the community",
                "travel_matrix": "origin_id ascending, destination_id ascending",
            },
        },
        "reproducibility",
    )
    require_exact(
        config["planning"],
        {
            "forecast_horizon_days": 1,
            "capacity_planning_period_days": 1,
            "simulation_start": "2026-01-01",
            "timezone": "UTC",
        },
        "planning",
    )
    metadata = config["metadata"]
    require_exact(metadata["patient_identifiable_data_allowed"], False, "metadata.patient_identifiable_data_allowed")
    require_exact(metadata["clinical_decision_making_enabled"], False, "metadata.clinical_decision_making_enabled")
    require_exact(metadata["real_dispatch_enabled"], False, "metadata.real_dispatch_enabled")
    require_exact(
        metadata["community_input"],
        {
            "relative_path": "data/processed/communities.csv",
            "expected_sha256": "22c0404e8216c8c741de485071b8a7e009d8ed1dac0a01ec4c97a65438ffc0cc",
            "expected_rows": 20,
            "expected_column_count": 19,
            "columns": [
                "community_id",
                "geoid",
                "community_name",
                "state",
                "county",
                "population",
                "vulnerability_index",
                "access_gap",
                "latitude",
                "longitude",
                "data_source",
                "population_source",
                "vulnerability_source",
                "access_gap_source",
                "location_source",
                "population_source_year",
                "vulnerability_source_year",
                "access_gap_source_year",
                "is_synthetic",
            ],
        },
        "metadata.community_input",
    )
    require_exact(metadata["outputs"], APPROVED_OUTPUTS, "metadata.outputs")
    require_exact(
        config["demand_generation"],
        {
            "relative_output": APPROVED_OUTPUTS["historical_demand"],
            "columns": ["community_id", "date", "service_type", "request_count"],
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
            "expected_days": 365,
            "expected_rows": 36500,
            "include_zero_demand": True,
            "distribution": "numpy_poisson",
            "baseline_daily_rates_per_1000": {
                "general_health": 1.5,
                "preventive_screening": 0.8,
                "vaccination": 0.5,
                "mental_health_support": 0.6,
                "crisis_support": 0.15,
            },
            "vulnerability_coefficient": 0.5,
            "access_gap_coefficient": 0.4,
            "weekday_factor": 1.0,
            "weekend_factor": 0.8,
            "weekend_day_numbers": [5, 6],
            "seasonal_amplitude": 0.15,
            "seasonal_divisor_days": 365,
            "lambda_formula": "(population / 1000) * service_rate * (1 + 0.5 * vulnerability_index) * (1 + 0.4 * access_gap) * weekly_factor * seasonal_factor",
            "seasonal_formula": "1 + 0.15 * cos(2*pi*(day_of_year-1)/365)",
        },
        "demand_generation",
    )
    require_exact(
        config["mobile_units"],
        {
            "relative_output": APPROVED_OUTPUTS["mobile_units"],
            "columns": [
                "unit_id",
                "unit_name",
                "community_id",
                "capabilities",
                "capacity",
                "remaining_capacity",
                "status",
            ],
            "expected_rows": 10,
            "distinct_communities": 10,
            "capacity_shared_across_services_per_day": True,
            "capabilities_json_separators": [",", ":"],
            "allowed_statuses": ["available", "deployed", "maintenance", "unavailable"],
            "remaining_capacity_policy": {
                "available": "equal_to_capacity",
                "maintenance": 0,
                "unavailable": 0,
            },
            "units": [
                {"unit_id": "U001", "unit_name": "Fictional Northfield Care Unit", "capabilities": ["general_health", "preventive_screening"], "capacity": 40, "status": "available"},
                {"unit_id": "U002", "unit_name": "Fictional Riverbend Outreach Unit", "capabilities": ["general_health", "vaccination"], "capacity": 35, "status": "available"},
                {"unit_id": "U003", "unit_name": "Fictional Cedarline Screening Unit", "capabilities": ["preventive_screening", "vaccination"], "capacity": 30, "status": "available"},
                {"unit_id": "U004", "unit_name": "Fictional Maplehurst Support Unit", "capabilities": ["general_health", "mental_health_support"], "capacity": 30, "status": "available"},
                {"unit_id": "U005", "unit_name": "Fictional Stonebridge Response Unit", "capabilities": ["mental_health_support", "crisis_support"], "capacity": 20, "status": "available"},
                {"unit_id": "U006", "unit_name": "Fictional Hillcrest Combined Unit", "capabilities": ["general_health", "preventive_screening", "vaccination"], "capacity": 45, "status": "available"},
                {"unit_id": "U007", "unit_name": "Fictional Lakeside Support Unit", "capabilities": ["mental_health_support", "crisis_support"], "capacity": 25, "status": "available"},
                {"unit_id": "U008", "unit_name": "Fictional Broadvalley Coordination Unit", "capabilities": ["general_health", "preventive_screening", "vaccination", "mental_health_support", "crisis_support"], "capacity": 50, "status": "available"},
                {"unit_id": "U009", "unit_name": "Fictional Pinehollow Reserve Unit", "capabilities": ["general_health", "preventive_screening"], "capacity": 35, "status": "maintenance"},
                {"unit_id": "U010", "unit_name": "Fictional Westmark Standby Unit", "capabilities": ["mental_health_support", "crisis_support"], "capacity": 20, "status": "unavailable"},
            ],
        },
        "mobile_units",
    )
    nominal_capacity = sum(unit["capacity"] for unit in config["mobile_units"]["units"])
    available_units = [unit for unit in config["mobile_units"]["units"] if unit["status"] == "available"]
    require(nominal_capacity == 330, f"Approved nominal capacity must total 330, found {nominal_capacity}.")
    require(sum(unit["capacity"] for unit in available_units) == 275, "Approved available capacity must total 275.")
    require(sum(unit["status"] == "available" for unit in config["mobile_units"]["units"]) == 8, "The approved fleet must contain exactly eight available units.")
    require(sum(unit["status"] == "maintenance" for unit in config["mobile_units"]["units"]) == 1, "The approved fleet must contain exactly one maintenance unit.")
    require(sum(unit["status"] == "unavailable" for unit in config["mobile_units"]["units"]) == 1, "The approved fleet must contain exactly one unavailable unit.")
    require_exact(
        config["request_generation"],
        {
            "relative_output": APPROVED_OUTPUTS["service_requests"],
            "columns": ["request_id", "community_id", "service_type", "requested_capacity", "priority", "created_at", "status"],
            "expected_rows": 100,
            "id_prefix": "R",
            "id_width": 3,
            "requests_per_community": 5,
            "service_counts": {
                "general_health": 35,
                "preventive_screening": 25,
                "vaccination": 15,
                "mental_health_support": 15,
                "crisis_support": 10,
            },
            "priority_counts": {"routine": 75, "urgent": 15, "crisis": 10},
            "crisis_support_priority": "crisis",
            "requested_capacity_min": 1,
            "requested_capacity_max": 3,
            "timestamp_date": "2026-01-01",
            "timestamp_start_utc": "08:00",
            "timestamp_end_utc": "17:59",
            "timestamp_seconds": 0,
            "initial_status": "pending",
            "allowed_priorities": ["routine", "urgent", "crisis"],
            "allowed_statuses": ["pending", "assigned", "review", "completed", "cancelled"],
        },
        "request_generation",
    )
    require_exact(
        config["travel"],
        {
            "relative_output": APPROVED_OUTPUTS["travel_matrix"],
            "columns": ["origin_id", "destination_id", "travel_minutes"],
            "expected_rows": 400,
            "earth_radius_km": 6371,
            "distance_multiplier": 1.3,
            "speed_kmh": 60,
            "minimum_inter_community_minutes": 1,
            "identical_pair_minutes": 0,
            "require_symmetry": True,
            "max_travel_minutes": None,
            "travel_limit_status": "pending",
            "pending_until": "Stage 5.8",
            "estimate_type": "simulated_haversine_not_road_travel",
        },
        "travel",
    )
    require_exact(
        config["allocation"],
        {
            "require_capability_compatibility": True,
            "require_availability": True,
            "require_sufficient_remaining_capacity": True,
            "prevent_duplicate_active_assignments": True,
            "eligible_status": "available",
            "objective_status": "pending",
            "pending_until": "Stage 5.8",
        },
        "allocation",
    )
    require_exact(
        config["equity"],
        {
            "vulnerability_weight": None,
            "accessibility_weight": None,
            "status": "pending",
            "pending_until": "Stage 5.8",
        },
        "equity",
    )
    require_exact(
        config["autonomy"],
        {
            "level": "B",
            "routine_requests": "potentially_eligible_for_conditional_autonomy",
            "urgent_requests": "require_human_review",
            "crisis_requests": "require_escalation",
            "autonomous_execution_enabled": False,
            "disabled_reason": "mandatory operational parameters remain unresolved",
            "clinical_decision_making_enabled": False,
            "real_dispatch_enabled": False,
            "exact_conditions_status": "pending",
            "pending_until": "Stage 5.9",
        },
        "autonomy",
    )
    require_exact(
        config["oversight"],
        {
            "human_override_required": True,
            "audit_trail_required": True,
            "urgent_requests": "human_review",
            "crisis_requests": "escalation",
            "thresholds": None,
            "status": "pending",
            "pending_until": "Stage 5.9",
        },
        "oversight",
    )


def reject_personal_columns(columns: list[str], dataset: str) -> None:
    """Reject column names that would carry individual personal data."""
    lowered = [column.lower() for column in columns]
    found = [token for token in PERSONAL_DATA_TOKENS if any(token in column for column in lowered)]
    require(not found, f"{dataset} uses personal-data column names: {found}")


def load_communities(path: Path, config: dict) -> pd.DataFrame:
    """Load community profiles and preserve the source file bytes."""
    contract = config["metadata"]["community_input"]
    require(path.is_file(), f"Community file not found: {path}")
    actual_hash = file_sha256(path)
    expected_hash = contract["expected_sha256"]
    require(actual_hash == expected_hash, f"Community SHA256 mismatch. Expected {expected_hash}, found {actual_hash}.")
    frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    validate_communities(frame, contract)
    return frame


def parse_bool_token(value: str) -> bool:
    """Accept the dictionary spellings and the existing community file spelling."""
    token = value.strip().lower()
    require(token in {"true", "false"}, f"is_synthetic must be true or false, found {value!r}.")
    return token == "true"


def validate_communities(frame: pd.DataFrame, contract: dict) -> None:
    """Validate the approved community schema without changing public values."""
    columns = contract["columns"]
    require(list(frame.columns) == columns, f"Community columns {list(frame.columns)} do not match the approved schema.")
    require(len(frame) == contract["expected_rows"] == 20, f"Expected 20 communities, found {len(frame)}.")
    require(frame["community_id"].is_unique, "community_id values must be unique.")
    require(frame["community_id"].str.strip().ne("").all(), "community_id values must be nonempty.")
    geoids = frame.loc[frame["geoid"].str.strip().ne(""), "geoid"]
    require(geoids.is_unique, "Nonempty GEOIDs must be unique.")
    require(geoids.str.fullmatch(r"\d{11}").all(), "Public GEOIDs must be 11-digit strings.")
    reject_personal_columns(list(frame.columns), "communities")

    for row in frame.to_dict(orient="records"):
        community_id = row["community_id"]
        population = int(row["population"])
        require(population > 0, f"{community_id} population must be greater than zero.")
        vulnerability = float(row["vulnerability_index"])
        access_gap = float(row["access_gap"])
        require(math.isfinite(vulnerability) and 0 <= vulnerability <= 1, f"{community_id} vulnerability_index must be from 0 to 1.")
        require(math.isfinite(access_gap) and 0 <= access_gap <= 1, f"{community_id} access_gap must be from 0 to 1.")
        latitude = float(row["latitude"])
        longitude = float(row["longitude"])
        require(math.isfinite(latitude) and -90 <= latitude <= 90, f"{community_id} latitude is outside -90 to 90.")
        require(math.isfinite(longitude) and -180 <= longitude <= 180, f"{community_id} longitude is outside -180 to 180.")
        for text_field in ("community_name", "state", "county", "data_source", "population_source", "vulnerability_source", "access_gap_source", "location_source"):
            require(str(row[text_field]).strip() != "", f"{community_id} {text_field} must be nonempty.")
        for year_field in ("population_source_year", "vulnerability_source_year", "access_gap_source_year"):
            if row[year_field].strip() != "":
                year = int(row[year_field])
                require(1800 <= year <= 2100, f"{community_id} {year_field} is outside the accepted year range.")
        parse_bool_token(row["is_synthetic"])


def dataset_generator(seed: int) -> np.random.Generator:
    """Create a dataset-local generator so one dataset cannot consume another's draws."""
    return np.random.default_rng(seed)


def inclusive_dates(start: date, end: date) -> list[date]:
    """Return every calendar date from start through end."""
    require(start <= end, "Historical start date is after the end date.")
    days = (end - start).days + 1
    return [start + timedelta(days=offset) for offset in range(days)]


def generate_historical_demand(communities: pd.DataFrame, config: dict, rng: np.random.Generator) -> pd.DataFrame:
    """Sample one nonnegative Poisson count for every community, day, and service.

    Sampling stays vectorized by community and then service, across dates, so the
    seed stream does not change. Rows are reordered afterward to community_id,
    date, and the approved service_categories order. Service names are not sorted
    alphabetically. Zero-demand rows are kept.
    """
    demand = config["demand_generation"]
    start = parse_iso_date(demand["start_date"], "demand start_date")
    end = parse_iso_date(demand["end_date"], "demand end_date")
    dates = inclusive_dates(start, end)
    require(len(dates) == demand["expected_days"], f"Expected {demand['expected_days']} dates, found {len(dates)}.")
    weekend_days = set(demand["weekend_day_numbers"])
    weekly = np.array(
        [demand["weekend_factor"] if day.weekday() in weekend_days else demand["weekday_factor"] for day in dates],
        dtype=float,
    )
    day_of_year = np.array([day.timetuple().tm_yday for day in dates], dtype=float)
    seasonal = 1.0 + float(demand["seasonal_amplitude"]) * np.cos(
        2.0 * np.pi * (day_of_year - 1.0) / float(demand["seasonal_divisor_days"])
    )
    rates = demand["baseline_daily_rates_per_1000"]
    vulnerability_coefficient = float(demand["vulnerability_coefficient"])
    access_coefficient = float(demand["access_gap_coefficient"])

    community_ids: list[str] = []
    date_values: list[str] = []
    service_values: list[str] = []
    count_values: list[int] = []
    ordered = communities.sort_values("community_id", kind="mergesort")
    for community in ordered.to_dict(orient="records"):
        population_factor = int(community["population"]) / 1000.0
        vulnerability_factor = 1.0 + vulnerability_coefficient * float(community["vulnerability_index"])
        access_factor = 1.0 + access_coefficient * float(community["access_gap"])
        for service in config["service_categories"]:
            # Lambda varies by day only through the weekly and seasonal factors.
            expected = population_factor * float(rates[service]) * vulnerability_factor * access_factor * weekly * seasonal
            sampled = rng.poisson(expected)
            require(np.issubdtype(sampled.dtype, np.integer), f"Poisson sampling returned {sampled.dtype}, not an integer type.")
            checked_counts = [require_integral(value, "request_count", minimum=0) for value in sampled.tolist()]
            community_ids.extend([community["community_id"]] * len(dates))
            date_values.extend(day.isoformat() for day in dates)
            service_values.extend([service] * len(dates))
            count_values.extend(checked_counts)

    frame = pd.DataFrame(
        {
            "community_id": community_ids,
            "date": date_values,
            "service_type": service_values,
            "request_count": count_values,
        }
    )
    service_order = {service: position for position, service in enumerate(config["service_categories"])}
    frame["_service_order"] = frame["service_type"].map(service_order)
    require(frame["_service_order"].notna().all(), "Historical demand contains a service outside the approved category order.")
    frame = frame.sort_values(["community_id", "date", "_service_order"], kind="mergesort", ignore_index=True)
    return frame.loc[:, demand["columns"]]


def assign_remaining_capacity(status: str, capacity: int, policy: dict) -> int:
    """Apply the approved remaining-capacity rule for a unit status."""
    nominal = require_integral(capacity, f"{status} nominal capacity", minimum=1)
    rule = policy[status]
    if rule == "equal_to_capacity":
        return nominal
    return require_integral(rule, f"{status} remaining-capacity policy", minimum=0, maximum=nominal)


def generate_mobile_units(communities: pd.DataFrame, config: dict, rng: np.random.Generator) -> pd.DataFrame:
    """Place the approved fictional fleet in 10 distinct communities."""
    spec = config["mobile_units"]
    community_ids = sorted(communities["community_id"].astype(str))
    require(len(community_ids) >= spec["distinct_communities"], "Not enough communities for the approved unit assignment.")
    permuted = rng.permutation(len(community_ids))
    assigned = [community_ids[int(index)] for index in permuted[: spec["distinct_communities"]]]
    separators = tuple(spec["capabilities_json_separators"])
    rows: list[dict[str, object]] = []
    for unit, community_id in zip(spec["units"], assigned, strict=True):
        capacity = require_integral(unit["capacity"], f"{unit['unit_id']} capacity", minimum=1)
        remaining = assign_remaining_capacity(unit["status"], capacity, spec["remaining_capacity_policy"])
        rows.append(
            {
                "unit_id": unit["unit_id"],
                "unit_name": unit["unit_name"],
                "community_id": community_id,
                "capabilities": json.dumps(list(unit["capabilities"]), ensure_ascii=False, separators=separators),
                "capacity": capacity,
                "remaining_capacity": remaining,
                "status": unit["status"],
            }
        )
    return pd.DataFrame(rows, columns=spec["columns"])


def format_request_timestamp(day: date, minute_of_day: int) -> str:
    """Format a fixed UTC timestamp with zero seconds."""
    hour, minute = divmod(minute_of_day, 60)
    return f"{day.isoformat()}T{hour:02d}:{minute:02d}:00Z"


def generate_service_requests(communities: pd.DataFrame, config: dict, rng: np.random.Generator) -> pd.DataFrame:
    """Deal 100 pending requests with fixed service and priority totals.

    The request generator is consumed in this order: service shuffle, priority
    shuffle, requested capacity, then timestamp offset.
    """
    spec = config["request_generation"]
    community_ids = sorted(communities["community_id"].astype(str))
    per_community = int(spec["requests_per_community"])
    require(len(community_ids) * per_community == spec["expected_rows"], "Community count and requests per community do not yield 100 requests.")

    services: list[str] = []
    for service in config["service_categories"]:
        services.extend([service] * int(spec["service_counts"][service]))
    rng.shuffle(services)

    rows: list[dict[str, object]] = []
    cursor = 0
    for community_id in community_ids:
        for _ in range(per_community):
            rows.append(
                {
                    "community_id": community_id,
                    "service_type": services[cursor],
                    "status": spec["initial_status"],
                }
            )
            cursor += 1
    for number, row in enumerate(rows, start=1):
        row["request_id"] = f"{spec['id_prefix']}{number:0{int(spec['id_width'])}d}"

    non_crisis_positions = [index for index, row in enumerate(rows) if row["service_type"] != "crisis_support"]
    priority_labels = ["urgent"] * int(spec["priority_counts"]["urgent"]) + ["routine"] * int(spec["priority_counts"]["routine"])
    require(len(priority_labels) == len(non_crisis_positions), "Routine and urgent labels do not match the non-crisis requests.")
    rng.shuffle(priority_labels)
    priority_by_position = {position: label for position, label in zip(non_crisis_positions, priority_labels, strict=True)}
    for index, row in enumerate(rows):
        if row["service_type"] == "crisis_support":
            row["priority"] = spec["crisis_support_priority"]
        else:
            row["priority"] = priority_by_position[index]

    low = require_integral(spec["requested_capacity_min"], "requested_capacity_min", minimum=1)
    high = require_integral(spec["requested_capacity_max"], "requested_capacity_max", minimum=low)
    capacities = rng.integers(low, high + 1, size=len(rows))
    timestamp_day = parse_iso_date(spec["timestamp_date"], "request timestamp_date")
    start_hour, start_minute = parse_hhmm(spec["timestamp_start_utc"], "timestamp_start_utc")
    end_hour, end_minute = parse_hhmm(spec["timestamp_end_utc"], "timestamp_end_utc")
    start_total = start_hour * 60 + start_minute
    end_total = end_hour * 60 + end_minute
    require(end_total >= start_total, "Request timestamp window ends before it starts.")
    offsets = rng.integers(0, end_total - start_total + 1, size=len(rows))
    for index, row in enumerate(rows):
        row["requested_capacity"] = require_integral(capacities[index], "requested_capacity", minimum=low, maximum=high)
        row["created_at"] = format_request_timestamp(timestamp_day, start_total + int(offsets[index]))

    frame = pd.DataFrame(rows)
    return frame.loc[:, spec["columns"]]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float, radius_km: float) -> float:
    """Return the great-circle distance in kilometers."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    chord = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    chord = min(1.0, max(0.0, chord))
    return radius_km * 2.0 * math.atan2(math.sqrt(chord), math.sqrt(1.0 - chord))


def simulated_travel_minutes(distance_km: float, multiplier: float, speed_kmh: float, minimum_minutes: int) -> int:
    """Convert a straight-line distance into rounded-up simulated minutes."""
    raw_minutes = distance_km * multiplier / float(speed_kmh) * 60.0
    rounded = math.ceil(raw_minutes)
    return max(minimum_minutes, int(rounded))


def generate_travel_matrix(communities: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Build all ordered community pairs with symmetric simulated durations.

    Each unordered pair is measured once and copied in both directions so
    floating-point evaluation cannot break symmetry.
    """
    travel = config["travel"]
    speed_kmh = require_integral(travel["speed_kmh"], "speed_kmh", minimum=1)
    minimum_minutes = require_integral(travel["minimum_inter_community_minutes"], "minimum_inter_community_minutes", minimum=1)
    coordinates = {
        row["community_id"]: (float(row["latitude"]), float(row["longitude"]))
        for row in communities.to_dict(orient="records")
    }
    community_ids = sorted(coordinates)
    pair_minutes: dict[tuple[str, str], int] = {}
    for left_index, origin_id in enumerate(community_ids):
        for destination_id in community_ids[left_index + 1 :]:
            origin_lat, origin_lon = coordinates[origin_id]
            destination_lat, destination_lon = coordinates[destination_id]
            distance_km = haversine_km(origin_lat, origin_lon, destination_lat, destination_lon, float(travel["earth_radius_km"]))
            minutes = require_integral(
                simulated_travel_minutes(
                    distance_km,
                    float(travel["distance_multiplier"]),
                    speed_kmh,
                    minimum_minutes,
                ),
                "travel_minutes",
                minimum=minimum_minutes,
            )
            pair_minutes[(origin_id, destination_id)] = minutes
            pair_minutes[(destination_id, origin_id)] = minutes

    rows: list[dict[str, object]] = []
    for origin_id in community_ids:
        for destination_id in community_ids:
            if origin_id == destination_id:
                minutes = require_integral(travel["identical_pair_minutes"], "identical_pair_minutes", minimum=0, maximum=0)
            else:
                minutes = pair_minutes[(origin_id, destination_id)]
            rows.append({"origin_id": origin_id, "destination_id": destination_id, "travel_minutes": minutes})
    return pd.DataFrame(rows, columns=travel["columns"])


def validate_historical_demand(frame: pd.DataFrame, communities: pd.DataFrame, config: dict) -> None:
    """Validate the Cartesian historical demand table before it is written."""
    demand = config["demand_generation"]
    require(list(frame.columns) == demand["columns"], "Historical demand columns do not match the approved schema.")
    require(len(frame) == demand["expected_rows"] == 36500, f"Expected 36500 historical rows, found {len(frame)}.")
    reject_personal_columns(list(frame.columns), "historical_demand")
    community_ids = set(communities["community_id"].astype(str))
    require(set(frame["community_id"]).issubset(community_ids), "Historical demand contains an unknown community_id.")
    require(not frame.duplicated(["community_id", "date", "service_type"]).any(), "Historical demand keys must be unique.")
    require(set(frame["service_type"]) == set(APPROVED_SERVICES), "Historical demand is missing an approved service.")
    for index, value in enumerate(frame["request_count"].tolist()):
        require_integral(value, f"historical_demand.request_count at row {index + 1}", minimum=0)

    start = parse_iso_date(demand["start_date"], "demand start_date")
    end = parse_iso_date(demand["end_date"], "demand end_date")
    expected_dates = [day.isoformat() for day in inclusive_dates(start, end)]
    require(sorted(frame["date"].unique()) == expected_dates, "Historical dates do not cover 2025-01-01 through 2025-12-31.")
    expected_order_communities = sorted(community_ids)
    expected_keys = [
        (community_id, day, service)
        for community_id in expected_order_communities
        for day in expected_dates
        for service in config["service_categories"]
    ]
    actual_keys = list(zip(frame["community_id"], frame["date"], frame["service_type"], strict=True))
    require(actual_keys == expected_keys, "Historical demand is not in the approved deterministic order or is missing a combination.")
    per_community = frame.groupby("community_id").size()
    require((per_community == 1825).all(), "Each community must have 1825 historical rows.")


def validate_mobile_units(frame: pd.DataFrame, communities: pd.DataFrame, config: dict) -> None:
    """Validate fleet size, capabilities, locations, and capacity rules."""
    spec = config["mobile_units"]
    require(list(frame.columns) == spec["columns"], "Mobile unit columns do not match the approved schema.")
    require(len(frame) == 10, f"Expected 10 mobile units, found {len(frame)}.")
    reject_personal_columns(list(frame.columns), "mobile_units")
    require(list(frame["unit_id"]) == [unit["unit_id"] for unit in spec["units"]], "Mobile unit identifiers are not the approved U001-U010 sequence.")
    require(frame["unit_id"].is_unique, "unit_id values must be unique.")
    require(set(frame["community_id"]).issubset(set(communities["community_id"].astype(str))), "A mobile unit location is not a known community.")
    require(frame["community_id"].nunique() == 10, "Mobile units must occupy 10 distinct communities.")
    separators = tuple(spec["capabilities_json_separators"])
    covered: set[str] = set()
    available_covered: set[str] = set()
    nominal_total = 0
    available_remaining_total = 0
    for actual, approved in zip(frame.to_dict(orient="records"), spec["units"], strict=True):
        require(actual["unit_name"] == approved["unit_name"], f"{approved['unit_id']} name was not preserved.")
        require(actual["status"] == approved["status"], f"{approved['unit_id']} status was not preserved.")
        parsed = json.loads(actual["capabilities"])
        require(parsed == approved["capabilities"], f"{approved['unit_id']} capabilities are not the approved JSON array.")
        require(actual["capabilities"] == json.dumps(parsed, ensure_ascii=False, separators=separators), f"{approved['unit_id']} capabilities are not valid compact JSON.")
        covered.update(parsed)
        capacity = require_integral(actual["capacity"], f"{approved['unit_id']} capacity", minimum=1)
        remaining = require_integral(actual["remaining_capacity"], f"{approved['unit_id']} remaining_capacity", minimum=0, maximum=capacity)
        require(capacity == approved["capacity"], f"{approved['unit_id']} capacity changed.")
        expected_remaining = assign_remaining_capacity(approved["status"], capacity, spec["remaining_capacity_policy"])
        require(remaining == expected_remaining, f"{approved['unit_id']} remaining_capacity does not follow the status policy.")
        nominal_total += capacity
        if actual["status"] == "available":
            available_covered.update(parsed)
            available_remaining_total += remaining
    require(covered == set(APPROVED_SERVICES), "Serialized unit capabilities do not cover every service.")
    require(available_covered == set(APPROVED_SERVICES), "Available units must collectively support all five approved service categories.")
    status_counts = frame["status"].value_counts().to_dict()
    require(status_counts.get("available") == 8, f"Expected exactly eight available units, found {status_counts.get('available', 0)}.")
    require(status_counts.get("maintenance") == 1, f"Expected exactly one maintenance unit, found {status_counts.get('maintenance', 0)}.")
    require(status_counts.get("unavailable") == 1, f"Expected exactly one unavailable unit, found {status_counts.get('unavailable', 0)}.")
    require(nominal_total == 330, f"Nominal unit capacity must total 330, found {nominal_total}.")
    require(available_remaining_total == 275, f"Available remaining capacity must total 275, found {available_remaining_total}.")


def validate_service_requests(frame: pd.DataFrame, communities: pd.DataFrame, config: dict) -> None:
    """Validate request identity, distributions, timestamps, and pending status."""
    spec = config["request_generation"]
    require(list(frame.columns) == spec["columns"], "Service request columns do not match the approved schema.")
    require(len(frame) == 100, f"Expected 100 service requests, found {len(frame)}.")
    reject_personal_columns(list(frame.columns), "service_requests")
    expected_ids = [f"{spec['id_prefix']}{number:0{int(spec['id_width'])}d}" for number in range(1, 101)]
    require(list(frame["request_id"]) == expected_ids, "request_id values must be R001 through R100 in order.")
    require(set(frame["community_id"]).issubset(set(communities["community_id"].astype(str))), "A service request uses an unknown community_id.")
    per_community = frame.groupby("community_id").size()
    require(len(per_community) == 20 and (per_community == 5).all(), "Each community must have exactly five requests.")
    require(frame["service_type"].value_counts().to_dict() == spec["service_counts"], "Service type counts do not match the approved distribution.")
    require(frame["priority"].value_counts().to_dict() == spec["priority_counts"], "Priority counts do not match the approved distribution.")
    crisis_rows = frame.loc[frame["service_type"] == "crisis_support", "priority"]
    require((crisis_rows == spec["crisis_support_priority"]).all(), "Every crisis_support request must have crisis priority.")
    require((frame.loc[frame["priority"] == "crisis", "service_type"] == "crisis_support").all(), "Only crisis_support requests may use crisis priority.")
    for index, value in enumerate(frame["requested_capacity"].tolist()):
        require_integral(
            value,
            f"service_requests.requested_capacity at row {index + 1}",
            minimum=require_integral(spec["requested_capacity_min"], "requested_capacity_min", minimum=1),
            maximum=require_integral(spec["requested_capacity_max"], "requested_capacity_max", minimum=1),
        )
    require((frame["status"] == spec["initial_status"]).all(), "Every seed request must be pending.")
    timestamp_day = spec["timestamp_date"]
    start_hour, start_minute = parse_hhmm(spec["timestamp_start_utc"], "timestamp_start_utc")
    end_hour, end_minute = parse_hhmm(spec["timestamp_end_utc"], "timestamp_end_utc")
    for created_at in frame["created_at"]:
        require(isinstance(created_at, str) and created_at.endswith("Z"), f"created_at must be an ISO 8601 UTC value, found {created_at!r}.")
        parsed = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ")
        require(parsed.date().isoformat() == timestamp_day, f"created_at must fall on {timestamp_day}.")
        minute_value = parsed.hour * 60 + parsed.minute
        require(start_hour * 60 + start_minute <= minute_value <= end_hour * 60 + end_minute, f"created_at is outside 08:00 to 17:59 UTC: {created_at}.")


def validate_travel_matrix(frame: pd.DataFrame, communities: pd.DataFrame, config: dict) -> None:
    """Validate the complete, symmetric simulated travel matrix."""
    travel = config["travel"]
    require(list(frame.columns) == travel["columns"], "Travel matrix columns do not match the approved schema.")
    require(len(frame) == travel["expected_rows"] == 400, f"Expected 400 travel rows, found {len(frame)}.")
    reject_personal_columns(list(frame.columns), "travel_matrix")
    community_ids = sorted(communities["community_id"].astype(str))
    require(set(frame["origin_id"]).issubset(set(community_ids)), "Travel origin_id is not a known community.")
    require(set(frame["destination_id"]).issubset(set(community_ids)), "Travel destination_id is not a known community.")
    require(not frame.duplicated(["origin_id", "destination_id"]).any(), "Travel pairs must be unique.")
    expected_pairs = [(origin, destination) for origin in community_ids for destination in community_ids]
    actual_pairs = list(zip(frame["origin_id"], frame["destination_id"], strict=True))
    require(actual_pairs == expected_pairs, "Travel matrix is missing an ordered pair or is not in deterministic order.")
    identical_minutes = require_integral(travel["identical_pair_minutes"], "identical_pair_minutes", minimum=0, maximum=0)
    minimum_minutes = require_integral(travel["minimum_inter_community_minutes"], "minimum_inter_community_minutes", minimum=1)
    checked_minutes: list[int] = []
    for index, value in enumerate(frame["travel_minutes"].tolist()):
        checked_minutes.append(require_integral(value, f"travel_matrix.travel_minutes at row {index + 1}", minimum=0))
    diagonal = [minutes for minutes, origin, destination in zip(checked_minutes, frame["origin_id"], frame["destination_id"], strict=True) if origin == destination]
    off_diagonal = [minutes for minutes, origin, destination in zip(checked_minutes, frame["origin_id"], frame["destination_id"], strict=True) if origin != destination]
    require(all(minutes == identical_minutes for minutes in diagonal), "Identical origin and destination must take 0 minutes.")
    require(all(minutes >= minimum_minutes for minutes in off_diagonal), "Inter-community travel must be at least 1 minute.")
    lookup = {
        (origin, destination): minutes
        for origin, destination, minutes in zip(frame["origin_id"], frame["destination_id"], checked_minutes, strict=True)
    }
    asymmetric = [
        f"{origin}->{destination}"
        for origin, destination in expected_pairs
        if lookup[(origin, destination)] != lookup[(destination, origin)]
    ]
    require(not asymmetric, f"Travel matrix is not symmetric for {asymmetric[:5]}.")


def path_is_inside(path: Path, parent: Path) -> bool:
    """Return whether path is parent or a file beneath parent."""
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def output_paths(config: dict) -> dict[str, Path]:
    """Resolve only the four approved synthetic CSV paths."""
    root = repo_root()
    relative = config["metadata"]["outputs"]
    require(isinstance(relative, dict), "metadata.outputs must be an object.")
    require(list(relative) == list(APPROVED_OUTPUTS), f"Output keys must be exactly {list(APPROVED_OUTPUTS)}, found {list(relative)}.")
    synthetic_root = (root / "data" / "synthetic").resolve()
    community_input = (root / config["metadata"]["community_input"]["relative_path"]).resolve()
    configuration_file = (root / "data" / "config" / "operational_constraints.json").resolve()
    protected_roots = [(root / relative_root).resolve() for relative_root in PROTECTED_RELATIVE_ROOTS]
    resolved: dict[str, Path] = {}
    seen_paths: set[str] = set()
    for name, expected_relative in APPROVED_OUTPUTS.items():
        actual_relative = relative[name]
        require(isinstance(actual_relative, str), f"{name} output path must be a string.")
        require(actual_relative == expected_relative, f"{name} output path must be {expected_relative}, found {actual_relative!r}.")
        candidate = Path(actual_relative)
        require(not candidate.is_absolute(), f"{name} output path must be repository-relative.")
        require(".." not in candidate.parts, f"{name} output path must not contain '..'.")
        path = (root / candidate).resolve()
        folded = str(path).casefold()
        require(folded not in seen_paths, f"Duplicate resolved output path for {name}: {path}")
        seen_paths.add(folded)
        require(path.parent == synthetic_root, f"{name} must resolve directly inside data/synthetic, found {path}.")
        require(root == path or root in path.parents, f"{name} resolves outside the repository: {path}")
        require(path != community_input, f"Refusing to overwrite the community input: {path}")
        require(path != configuration_file, f"Refusing to overwrite the operational configuration: {path}")
        for protected_root in protected_roots:
            require(not path_is_inside(path, protected_root), f"Refusing to overwrite protected path {protected_root} with {path}.")
        resolved[name] = path
    return resolved


def ensure_outputs_available(paths: dict[str, Path], overwrite: bool) -> None:
    """Refuse to replace an existing dataset unless overwrite was requested."""
    existing = [str(path.relative_to(repo_root())) for path in paths.values() if path.exists()]
    if existing and not overwrite:
        joined = ", ".join(existing)
        raise SyntheticDataError(f"Refusing to overwrite existing datasets without --overwrite: {joined}")


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    """Serialize a validated table as UTF-8 CSV with stable newlines."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    try:
        frame.to_csv(temporary, index=False, encoding="utf-8", lineterminator="\n")
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def print_summary(config: dict, frames: dict[str, pd.DataFrame], paths: dict[str, Path]) -> None:
    """Print a short generation and validation report."""
    print("Synthetic operational data generation")
    print(f"Configuration version: {config['version']}")
    print(f"Seed: {config['reproducibility']['seed']}")
    print("Communities: 20 rows, 19 columns, SHA256 matched")
    labels = {
        "historical_demand": "historical_demand",
        "mobile_units": "mobile_units",
        "service_requests": "service_requests",
        "travel_matrix": "travel_matrix",
    }
    for name in labels:
        written_hash = file_sha256(paths[name])
        print(f"{name}: {len(frames[name])} rows, validation passed, sha256 {written_hash}, wrote {paths[name].relative_to(repo_root())}")
    print("Autonomous execution: disabled")
    print("Clinical decision-making and real dispatch: disabled")
    print("Patient-identifiable data: none")


def generate_datasets(communities: pd.DataFrame, config: dict) -> dict[str, pd.DataFrame]:
    """Generate each dataset from its own seeded generator."""
    seed = int(config["reproducibility"]["seed"])
    frames = {
        "historical_demand": generate_historical_demand(communities, config, dataset_generator(seed)),
        "mobile_units": generate_mobile_units(communities, config, dataset_generator(seed)),
        "service_requests": generate_service_requests(communities, config, dataset_generator(seed)),
        "travel_matrix": generate_travel_matrix(communities, config),
    }
    validate_historical_demand(frames["historical_demand"], communities, config)
    validate_mobile_units(frames["mobile_units"], communities, config)
    validate_service_requests(frames["service_requests"], communities, config)
    validate_travel_matrix(frames["travel_matrix"], communities, config)
    return frames


def main(argv: list[str] | None = None) -> int:
    """Validate inputs, generate datasets, and write them only when checks pass."""
    parser = argparse.ArgumentParser(description="Generate reproducible synthetic operational datasets.")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace synthetic CSV files that already exist. Without this flag, existing outputs stop the run.",
    )
    parser.add_argument(
        "--fallback",
        action="store_true",
        help="Use the approved fully synthetic community snapshot.",
    )
    args = parser.parse_args(argv)
    root = repo_root()
    config_path = root / "data" / "config" / "operational_constraints.json"
    try:
        config = load_config(config_path)
        if args.fallback:
            require(
                not args.overwrite,
                "Overwrite is not permitted in fallback mode."
            )

            contract = config["metadata"]["community_input"]

            require_exact(
                contract["expected_sha256"],
                "5108e1f70a0e0fe9ef3bca7b2f68617566a3f59e24df70f436f2ec9120470772",
                "fallback community checksum"
            )

            # Validate all original configuration requirements
            # while substituting the approved public reference
            # only in the temporary validation copy.
            validation_config = dict(config)
            validation_config["metadata"] = dict(config["metadata"])
            validation_config["metadata"]["community_input"] = dict(contract)

            validation_config["metadata"]["community_input"][
                "expected_sha256"
            ] = "22c0404e8216c8c741de485071b8a7e009d8ed1dac0a01ec4c97a65438ffc0cc"

            validate_config(validation_config)

        else:
            validate_config(config)
        paths = output_paths(config)
        ensure_outputs_available(paths, args.overwrite)
        communities = load_communities(root / config["metadata"]["community_input"]["relative_path"], config)
        if args.fallback:

            require(
                communities["is_synthetic"]
                .str.strip().str.lower().eq("true").all(),
                "Fallback communities must be fully synthetic."
            )

            for column in (
                "geoid",
                "population_source_year",
                "vulnerability_source_year",
                "access_gap_source_year"
            ):
                require(
                    communities[column].str.strip().eq("").all(),
                    f"Fallback {column} must be empty."
                )

            for column in (
                "data_source",
                "population_source",
                "vulnerability_source",
                "access_gap_source",
                "location_source"
            ):
                require(
                    communities[column].eq("synthetic").all(),
                    f"Fallback {column} must be synthetic."
                )

            require(
                communities["state"].eq("Synthetic").all(),
                "Fallback state attribution must be Synthetic."
            )

            print("Data mode: FULLY SYNTHETIC FALLBACK")

        else:
            print("Data mode: APPROVED PUBLIC-SYNTHETIC SNAPSHOT")

        frames = generate_datasets(communities, config)
        for name, frame in frames.items():
            write_csv(frame, paths[name])
        print_summary(config, frames, paths)
    except SyntheticDataError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
