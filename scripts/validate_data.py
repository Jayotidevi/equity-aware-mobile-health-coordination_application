"""Read-only data quality and referential integrity checks for Step 5.5.6.2.

This script does not import the synthetic-data generator. It hashes the approved
inputs, validates the five CSV datasets and the operational configuration, prints
descriptive statistics, and hashes the inputs again. It does not write data files.

Statistical results describe the simulation only. They are not real-world
healthcare evidence, and demand above capacity is not by itself a validation failure.
Configuration safety flags are not evidence that a coordination engine enforces them.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SECTIONS = (
    "File integrity",
    "Schema and record counts",
    "Required field completeness",
    "Primary key uniqueness",
    "Referential integrity",
    "Numerical validity",
    "Temporal validity",
    "Operational consistency",
    "Provenance",
    "Configuration and safety",
)

# Inclusive coordinate sanity checks. These are not a precise geographic boundary.
VIRGINIA_LATITUDE = (36.5, 39.6)
VIRGINIA_LONGITUDE = (-83.7, -75.0)

SERVICES = (
    "general_health",
    "preventive_screening",
    "vaccination",
    "mental_health_support",
    "crisis_support",
)
COMMUNITY_IDS = tuple(f"C{number:03d}" for number in range(1, 21))
COMMUNITY_COLUMNS = (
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
)
DEMAND_COLUMNS = ("community_id", "date", "service_type", "request_count")
UNIT_COLUMNS = (
    "unit_id",
    "unit_name",
    "community_id",
    "capabilities",
    "capacity",
    "remaining_capacity",
    "status",
)
REQUEST_COLUMNS = (
    "request_id",
    "community_id",
    "service_type",
    "requested_capacity",
    "priority",
    "created_at",
    "status",
)
TRAVEL_COLUMNS = ("origin_id", "destination_id", "travel_minutes")
APPROVED_UNITS = (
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
)
EXPECTED_FILES = {
    "data/processed/communities.csv": (5590, "22c0404e8216c8c741de485071b8a7e009d8ed1dac0a01ec4c97a65438ffc0cc"),
    "data/synthetic/historical_demand.csv": (1280786, "31046f7dcd3a8fafec939543c6fb857c35c1272779dae7cc916547bb95dba380"),
    "data/synthetic/mobile_units.csv": (1232, "ec7abbd4dbce011840cc8c183a0d1090c4d77894639265222f33ec19301bec6f"),
    "data/synthetic/service_requests.csv": (6668, "27c2c4f7c693257e982d58d071276a483420cf8eac4d7a0bb2a019b5e42d6384"),
    "data/synthetic/travel_matrix.csv": (5534, "99a12bd8695c06beb890a2a511960e7f952612e95138003f88dbbb556290fa01"),
    "data/config/operational_constraints.json": (10198, "8d333bb43675b92dace0803df2a615eb604a7f0c32d38c0c68037cea42931b66"),
}
FALLBACK_EXPECTED_FILES = {
    "data/processed/communities.csv": (3427, "5108e1f70a0e0fe9ef3bca7b2f68617566a3f59e24df70f436f2ec9120470772"),
    "data/synthetic/historical_demand.csv": (1281263, "11ebdf9e2e435ce3176259218c19447b71e4d259381dcaabdb0fccd9b9a15ca7"),
    "data/synthetic/mobile_units.csv": (1232, "ec7abbd4dbce011840cc8c183a0d1090c4d77894639265222f33ec19301bec6f"),
    "data/synthetic/service_requests.csv": (6668, "27c2c4f7c693257e982d58d071276a483420cf8eac4d7a0bb2a019b5e42d6384"),
    "data/synthetic/travel_matrix.csv": (5556, "299480a625c008825e95622fc2a8b2843cc31ef03fd411a43c74f06c14324380"),
    "data/config/operational_constraints.json": (10198, "943df0e99a2c327f788d1366e71e43e9ed63a43f75d808c5e1aeb107c6dbab33"),
}

VULNERABILITY_GROUPS = (
    ("low", 0.0, 0.25),
    ("moderate", 0.25, 0.50),
    ("high", 0.50, 0.75),
    ("very_high", 0.75, 1.01),
)


class CheckLog:
    """Collect mandatory check results without stopping at the first failure."""

    def __init__(self) -> None:
        self.failures: dict[str, list[str]] = {section: [] for section in SECTIONS}
        self.checks: dict[str, int] = {section: 0 for section in SECTIONS}

    def record(self, section: str, passed: bool, detail: str) -> None:
        if section not in self.failures:
            raise KeyError(f"Unknown validation section: {section}")
        self.checks[section] += 1
        if not passed:
            self.failures[section].append(detail)

    def passed(self, section: str) -> bool:
        return self.checks[section] > 0 and not self.failures[section]

    def all_passed(self) -> bool:
        return all(self.passed(section) for section in SECTIONS)


def repo_root() -> Path:
    """Return the repository root from this file's location."""
    return Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    """Hash file bytes without changing the file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint_files(root: Path) -> tuple[dict[str, tuple[bool, int | None, str | None]], list[str]]:
    """Record existence, size, and SHA256 for every approved input."""
    recorded: dict[str, tuple[bool, int | None, str | None]] = {}
    problems: list[str] = []
    for relative, _expected in EXPECTED_FILES.items():
        path = root / relative
        try:
            if not path.is_file():
                recorded[relative] = (False, None, None)
                continue
            recorded[relative] = (True, path.stat().st_size, sha256_file(path))
        except (OSError, UnicodeError) as exc:
            recorded[relative] = (False, None, None)
            problems.append(f"{relative} could not be read: {exc}")
    return recorded, problems


def check_fingerprints(log: CheckLog, label: str, recorded: dict[str, tuple[bool, int | None, str | None]]) -> None:
    """Compare a fingerprint snapshot with the approved size and SHA256."""
    for relative, (expected_size, expected_hash) in EXPECTED_FILES.items():
        exists, size, digest = recorded[relative]
        log.record("File integrity", exists, f"{label}: {relative} is missing.")
        if not exists:
            continue
        log.record("File integrity", size == expected_size, f"{label}: {relative} size {size} != {expected_size}.")
        log.record("File integrity", digest == expected_hash, f"{label}: {relative} SHA256 {digest} != {expected_hash}.")


def load_text_table(path: Path) -> pd.DataFrame:
    """Load a CSV as text so identifiers and empty nullable fields are preserved."""
    try:
        return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"{path.name} has no CSV rows.") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(f"{path.name} is not a valid CSV: {exc}") from exc


def is_missing(value: object) -> bool:
    """Return whether a text-loaded cell is empty."""
    return value is None or (isinstance(value, str) and value.strip() == "")


def parse_integral(value: object) -> int | None:
    """Return an integer token, rejecting Booleans, blanks, fractions, and nonfinite text."""
    if isinstance(value, (bool, np.bool_)):
        return None
    if not isinstance(value, str):
        return None
    token = value.strip()
    if token.lower() in {"true", "false", "nan", "inf", "-inf", "+inf", "infinity", "-infinity"}:
        return None
    if token.startswith("+"):
        token = token[1:]
    if not token.isdigit():
        return None
    return int(token)


def parse_finite_float(value: object) -> float | None:
    """Return a finite float, rejecting blanks, Booleans, and nonfinite tokens."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, str):
        return None
    token = value.strip()
    if token.lower() in {"true", "false", ""}:
        return None
    try:
        number = float(token)
    except ValueError:
        return None
    if not math.isfinite(number):
        return None
    return number


def vulnerability_group(index: float) -> str | None:
    """Map a vulnerability index to the approved four-group quartile rule."""
    for name, lower, upper in VULNERABILITY_GROUPS:
        if name == "very_high":
            if lower <= index <= 1.0:
                return name
        elif lower <= index < upper:
            return name
    return None


def expected_access_gaps(count: int) -> np.ndarray:
    """Reproduce synthetic access gaps from an independent NumPy generator."""
    generator = np.random.default_rng(42)
    draws = generator.uniform(0.10, 0.90, size=count)
    return np.round(draws, 4)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return the great-circle distance using Earth radius 6371 km."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    chord = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    chord = min(1.0, max(0.0, chord))
    return 6371.0 * 2.0 * math.atan2(math.sqrt(chord), math.sqrt(1.0 - chord))


def recalculated_travel_minutes(origin_id: str, destination_id: str, coordinates: dict[str, tuple[float, float]]) -> int:
    """Recalculate one symmetric simulated duration.

    The pair is measured from the lexicographically earlier community to the
    later one, then used in both directions. Distinct communities take at least
    one minute. Identical communities take zero minutes.
    """
    if origin_id == destination_id:
        return 0
    first, second = sorted((origin_id, destination_id))
    first_lat, first_lon = coordinates[first]
    second_lat, second_lon = coordinates[second]
    distance_km = haversine_km(first_lat, first_lon, second_lat, second_lon)
    raw_minutes = distance_km * 1.30 / 60.0 * 60.0
    return max(1, int(math.ceil(raw_minutes)))


def historical_dates() -> list[str]:
    """Return every ISO date from 2025-01-01 through 2025-12-31."""
    start = datetime.strptime("2025-01-01", "%Y-%m-%d")
    return [(start + timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(365)]


def require_columns(log: CheckLog, frame: pd.DataFrame, columns: tuple[str, ...], dataset: str) -> None:
    """Record schema shape and exact column order."""
    log.record("Schema and record counts", list(frame.columns) == list(columns), f"{dataset} columns {list(frame.columns)} != {list(columns)}.")
    log.record("Schema and record counts", frame.shape[1] == len(columns), f"{dataset} has {frame.shape[1]} columns, expected {len(columns)}.")


def require_no_missing(log: CheckLog, frame: pd.DataFrame, columns: tuple[str, ...], dataset: str) -> None:
    """Record empty required cells."""
    for column in columns:
        missing = int(frame[column].map(is_missing).sum()) if column in frame.columns else len(frame)
        log.record("Required field completeness", missing == 0, f"{dataset}.{column} has {missing} missing values.")


def validate_communities(log: CheckLog, frame: pd.DataFrame, fallback: bool = False) -> dict[str, str]:
    """Validate community schema, provenance, coordinates, and synthetic access gaps."""
    require_columns(log, frame, COMMUNITY_COLUMNS, "communities")
    log.record("Schema and record counts", len(frame) == 20, f"communities has {len(frame)} rows, expected 20.")
    if list(frame.columns) != list(COMMUNITY_COLUMNS):
        return {}
    nullable_fields = {"access_gap_source_year"}

    if fallback:
        nullable_fields.update({
            "geoid",
            "population_source_year",
            "vulnerability_source_year"
        })

    require_no_missing(
        log,
        frame,
        tuple(
            column for column in COMMUNITY_COLUMNS
            if column not in nullable_fields
        ),
        "communities"
    )

    if fallback:
        for column in nullable_fields:
            log.record(
                "Required field completeness",
                bool(frame[column].map(is_missing).all()),
                f"Fallback {column} must be null."
            )
    nullable_year_blank = int(frame["access_gap_source_year"].map(is_missing).sum())
    log.record("Required field completeness", nullable_year_blank == 20, "access_gap_source_year must be null for every synthetic access gap.")
    log.record("Primary key uniqueness", frame["community_id"].is_unique, "community_id values are not unique.")
    log.record("Schema and record counts", list(frame["community_id"]) == list(COMMUNITY_IDS), "community_id values must be C001 through C020 in order.")
    if fallback:
        log.record(
            "Schema and record counts",
            bool(frame["geoid"].map(is_missing).all()),
            "Fallback GEOIDs must be null."
        )
    else:
        geoids = frame["geoid"]
        log.record("Primary key uniqueness", geoids.is_unique, "GEOID values are not unique.")
        log.record("Schema and record counts", bool(geoids.str.fullmatch(r"51\d{9}").all()), "GEOID values must be 11-digit Virginia strings beginning with 51.")

    groups: Counter[str] = Counter()
    coordinates: dict[str, tuple[float, float]] = {}
    for row in frame.to_dict(orient="records"):
        community_id = row["community_id"]
        population = parse_integral(row["population"])
        log.record("Numerical validity", population is not None and population >= 1000, f"{community_id} population must be an integer of at least 1000.")
        vulnerability = parse_finite_float(row["vulnerability_index"])
        access_gap = parse_finite_float(row["access_gap"])
        log.record("Numerical validity", vulnerability is not None and 0.0 <= vulnerability <= 1.0, f"{community_id} vulnerability_index must be finite and from 0 to 1.")
        log.record("Numerical validity", access_gap is not None and 0.0 <= access_gap <= 1.0, f"{community_id} access_gap must be finite and from 0 to 1.")
        if vulnerability is not None:
            group = vulnerability_group(vulnerability)
            log.record("Operational consistency", group is not None, f"{community_id} vulnerability_index is outside the approved groups.")
            if group is not None:
                groups[group] += 1
        latitude = parse_finite_float(row["latitude"])
        longitude = parse_finite_float(row["longitude"])
        in_box = (
            latitude is not None
            and longitude is not None
            and VIRGINIA_LATITUDE[0] <= latitude <= VIRGINIA_LATITUDE[1]
            and VIRGINIA_LONGITUDE[0] <= longitude <= VIRGINIA_LONGITUDE[1]
        )
        log.record("Numerical validity", in_box, f"{community_id} coordinates are not finite or are outside the latitude 36.5 to 39.6 and longitude -83.7 to -75.0 sanity checks.")
        if latitude is not None and longitude is not None:
            coordinates[community_id] = (latitude, longitude)
        if fallback:

            for field in (
                "geoid",
                "population_source_year",
                "vulnerability_source_year",
                "access_gap_source_year"
            ):
                log.record(
                    "Provenance",
                    is_missing(row[field]),
                    f"{community_id} {field} must be null."
                )

            for field in (
                "data_source",
                "population_source",
                "vulnerability_source",
                "access_gap_source",
                "location_source"
            ):
                log.record(
                    "Provenance",
                    row[field] == "synthetic",
                    f"{community_id} {field} must be synthetic."
                )

            log.record(
                "Provenance",
                row["state"] == "Synthetic",
                f"{community_id} state must be Synthetic."
            )

            log.record(
                "Provenance",
                row["is_synthetic"].strip().lower() == "true",
                f"{community_id} must be fully synthetic."
            )

            log.record(
                "Provenance",
                row["community_name"].startswith("Synthetic Community "),
                f"{community_id} name must be fictional."
            )

            log.record(
                "Provenance",
                row["county"].startswith("Synthetic County "),
                f"{community_id} county must be fictional."
            )

            log.record(
                "Numerical validity",
                population is not None and 1000 <= population <= 7000,
                f"{community_id} population is outside fallback bounds."
            )

            log.record(
                "Numerical validity",
                access_gap is not None and 0.10 <= access_gap <= 0.90,
                f"{community_id} access gap is outside fallback bounds."
            )

            log.record(
                "Numerical validity",
                latitude is not None
                and longitude is not None
                and 36.6 <= latitude <= 39.0
                and -82.8 <= longitude <= -76.2,
                f"{community_id} coordinates are outside fallback bounds."
            )

        else:
            for year_field in ("population_source_year", "vulnerability_source_year"):
                year = parse_integral(row[year_field])
                log.record("Provenance", year == 2022, f"{community_id} {year_field} must be the integer 2022.")
            log.record("Provenance", row["state"] == "Virginia", f"{community_id} state must be Virginia.")
            log.record("Provenance", str(row["county"]).strip() != "", f"{community_id} county must be nonempty.")
            log.record("Provenance", str(row["community_name"]).strip() != "", f"{community_id} community_name must be nonempty.")
            log.record("Provenance", row["data_source"] == "mixed_public_synthetic", f"{community_id} data_source must record a mixed public and synthetic profile.")
            log.record("Provenance", row["population_source"] == "ACS_2018_2022_via_CDC_SVI", f"{community_id} population_source is not the approved public source.")
            log.record("Provenance", row["vulnerability_source"] == "CDC_ATSDR_SVI_2022", f"{community_id} vulnerability_source is not the approved public source.")
            log.record("Provenance", row["location_source"] == "CDC_ATSDR_SVI_2022_centroid", f"{community_id} location_source is not the approved public centroid source.")
            log.record("Provenance", row["access_gap_source"] == "synthetic", f"{community_id} access_gap_source must be synthetic.")
            log.record("Provenance", row["is_synthetic"].strip().lower() == "false", f"{community_id} is_synthetic must be false for a mixed profile.")

    for name, _lower, _upper in VULNERABILITY_GROUPS:
        log.record("Operational consistency", groups[name] == 5, f"Vulnerability group {name} has {groups[name]} communities, expected 5.")
    ordered = frame.sort_values("community_id", kind="mergesort")
    parsed_gaps: list[float] = []
    gaps_valid = True
    for index, token in enumerate(ordered["access_gap"].tolist(), start=1):
        parsed = parse_finite_float(token)
        if parsed is None:
            gaps_valid = False
            log.record("Operational consistency", False, f"access_gap in community_id order at position {index} is missing or not a finite number.")
        else:
            parsed_gaps.append(parsed)
    if gaps_valid:
        if fallback:
            rng = np.random.default_rng(42)

            rng.integers(1000, 7001, size=20)

            vulnerability = np.concatenate([
                rng.integers(0, 2500, size=5),
                rng.integers(2500, 5000, size=5),
                rng.integers(5000, 7500, size=5),
                rng.integers(7500, 10001, size=5)
            ]) / 10000.0

            rng.shuffle(vulnerability)

            expected_gaps = np.round(
                rng.uniform(0.10, 0.90, size=20),
                4
            )

        else:
            expected_gaps = expected_access_gaps(
                len(parsed_gaps)
            )
        matches = bool(np.allclose(np.asarray(parsed_gaps, dtype=float), expected_gaps, rtol=0, atol=1e-12))
        log.record(
            "Operational consistency",
            matches,
            "Synthetic access gaps do not numerically match NumPy default_rng(42) uniform draws from 0.10 to 0.90 rounded to four decimals.",
        )
    return coordinates


def validate_historical_demand(log: CheckLog, frame: pd.DataFrame) -> pd.Series | None:
    """Validate the 2025 community-date-service demand grid."""
    require_columns(log, frame, DEMAND_COLUMNS, "historical_demand")
    log.record("Schema and record counts", len(frame) == 36500, f"historical_demand has {len(frame)} rows, expected 36500.")
    if list(frame.columns) != list(DEMAND_COLUMNS):
        return None
    require_no_missing(log, frame, DEMAND_COLUMNS, "historical_demand")
    duplicate_keys = int(frame.duplicated(["community_id", "date", "service_type"]).sum())
    log.record("Primary key uniqueness", duplicate_keys == 0, f"historical_demand has {duplicate_keys} duplicate composite keys.")
    dates = historical_dates()
    log.record("Temporal validity", sorted(frame["date"].unique()) == dates, "historical_demand dates do not cover 2025-01-01 through 2025-12-31.")
    log.record("Schema and record counts", set(frame["community_id"]) == set(COMMUNITY_IDS), "historical_demand does not contain exactly the 20 approved communities.")
    log.record("Schema and record counts", set(frame["service_type"]) == set(SERVICES), "historical_demand does not contain exactly the five approved services.")
    per_community = frame.groupby("community_id").size()
    per_service = frame.groupby("service_type").size()
    per_date = frame.groupby("date").size()
    log.record("Schema and record counts", bool((per_community == 1825).all()) and len(per_community) == 20, "Each community must have 1825 historical records.")
    log.record("Schema and record counts", bool((per_service == 7300).all()) and len(per_service) == 5, "Each service must have 7300 historical records.")
    log.record("Schema and record counts", bool((per_date == 100).all()) and len(per_date) == 365, "Each date must have 100 historical records.")
    expected_keys = [(community_id, day, service) for community_id in COMMUNITY_IDS for day in dates for service in SERVICES]
    actual_keys = list(zip(frame["community_id"], frame["date"], frame["service_type"], strict=False))
    log.record("Operational consistency", actual_keys == expected_keys, "historical_demand is not the complete Cartesian product in community, date, service order.")
    counts: list[int] = []
    numeric_ok = True
    for index, token in enumerate(frame["request_count"].tolist(), start=1):
        parsed = parse_integral(token)
        if parsed is None or parsed < 0:
            numeric_ok = False
            log.record("Numerical validity", False, f"historical_demand.request_count at row {index} is not a nonnegative integer.")
            break
        counts.append(parsed)
    if numeric_ok:
        log.record("Numerical validity", True, "historical_demand request counts are nonnegative integers.")
        zero_count = sum(count == 0 for count in counts)
        log.record("Operational consistency", zero_count > 0, "historical_demand does not retain any zero-demand record.")
        return pd.Series(counts, index=frame.index, dtype="int64")
    log.record("Operational consistency", False, "Zero-demand retention was not evaluated because request counts are invalid.")
    return None


def validate_mobile_units(log: CheckLog, frame: pd.DataFrame) -> pd.DataFrame | None:
    """Validate the approved ten-unit fleet and capacity rules."""
    require_columns(log, frame, UNIT_COLUMNS, "mobile_units")
    log.record("Schema and record counts", len(frame) == 10, f"mobile_units has {len(frame)} rows, expected 10.")
    if list(frame.columns) != list(UNIT_COLUMNS):
        return None
    require_no_missing(log, frame, UNIT_COLUMNS, "mobile_units")
    log.record("Primary key uniqueness", frame["unit_id"].is_unique, "unit_id values are not unique.")
    log.record("Schema and record counts", list(frame["unit_id"]) == [unit["unit_id"] for unit in APPROVED_UNITS], "unit_id values must be U001 through U010 in order.")
    log.record("Operational consistency", frame["community_id"].nunique() == 10, "Mobile units must occupy 10 distinct communities.")
    available_services: set[str] = set()
    nominal_total = 0
    available_remaining = 0
    parsed_rows: list[dict[str, object]] = []
    numeric_ok = True
    for actual, approved in zip(frame.to_dict(orient="records"), APPROVED_UNITS, strict=False):
        unit_id = actual["unit_id"]
        log.record("Operational consistency", actual["unit_name"] == approved["unit_name"], f"{unit_id} name does not match the approved fictional name.")
        log.record("Operational consistency", actual["status"] == approved["status"], f"{unit_id} status does not match the approved status.")
        try:
            capabilities = json.loads(actual["capabilities"])
        except json.JSONDecodeError:
            capabilities = None
        log.record("Operational consistency", capabilities == approved["capabilities"], f"{unit_id} capabilities are not the approved JSON array.")
        if isinstance(capabilities, list) and actual["status"] == "available":
            available_services.update(str(item) for item in capabilities)
        capacity = parse_integral(actual["capacity"])
        remaining = parse_integral(actual["remaining_capacity"])
        row_ok = capacity is not None and capacity > 0 and remaining is not None and 0 <= remaining <= capacity
        if not row_ok:
            numeric_ok = False
        log.record("Numerical validity", row_ok, f"{unit_id} capacity must be a positive integer and remaining_capacity must be an integer from 0 through capacity.")
        if capacity is not None and remaining is not None and row_ok:
            nominal_total += capacity
            expected_remaining = capacity if approved["status"] == "available" else 0
            log.record("Operational consistency", remaining == expected_remaining, f"{unit_id} remaining_capacity does not follow its status rule.")
            log.record("Operational consistency", capacity == approved["capacity"], f"{unit_id} nominal capacity does not match the approved value.")
            if actual["status"] == "available":
                available_remaining += remaining
            parsed_rows.append(actual)
    log.record("Operational consistency", available_services == set(SERVICES), "Available units do not collectively support all five services.")
    status_counts = frame["status"].value_counts().to_dict()
    log.record("Operational consistency", status_counts.get("available") == 8, "Expected exactly eight available units.")
    log.record("Operational consistency", status_counts.get("maintenance") == 1, "Expected exactly one maintenance unit.")
    log.record("Operational consistency", status_counts.get("unavailable") == 1, "Expected exactly one unavailable unit.")
    log.record("Operational consistency", nominal_total == 330, f"Nominal capacity totals {nominal_total}, expected 330.")
    log.record("Operational consistency", available_remaining == 275, f"Available remaining capacity totals {available_remaining}, expected 275.")
    if not numeric_ok:
        return None
    return frame


def validate_service_requests(log: CheckLog, frame: pd.DataFrame) -> pd.Series | None:
    """Validate the 100 pending simulated service requests."""
    require_columns(log, frame, REQUEST_COLUMNS, "service_requests")
    log.record("Schema and record counts", len(frame) == 100, f"service_requests has {len(frame)} rows, expected 100.")
    if list(frame.columns) != list(REQUEST_COLUMNS):
        return None
    require_no_missing(log, frame, REQUEST_COLUMNS, "service_requests")
    expected_ids = [f"R{number:03d}" for number in range(1, 101)]
    log.record("Primary key uniqueness", frame["request_id"].is_unique and list(frame["request_id"]) == expected_ids, "request_id values must be unique and equal R001 through R100 in order.")
    per_community = frame.groupby("community_id").size()
    log.record("Schema and record counts", len(per_community) == 20 and bool((per_community == 5).all()), "Each community must have exactly five service requests.")
    service_counts = frame["service_type"].value_counts().to_dict()
    priority_counts = frame["priority"].value_counts().to_dict()
    expected_services = {"general_health": 35, "preventive_screening": 25, "vaccination": 15, "mental_health_support": 15, "crisis_support": 10}
    expected_priorities = {"routine": 75, "urgent": 15, "crisis": 10}
    log.record("Operational consistency", service_counts == expected_services, f"Service counts {service_counts} do not match the approved distribution.")
    log.record("Operational consistency", priority_counts == expected_priorities, f"Priority counts {priority_counts} do not match the approved distribution.")
    crisis_service = frame.loc[frame["service_type"] == "crisis_support", "priority"]
    crisis_priority = frame.loc[frame["priority"] == "crisis", "service_type"]
    log.record("Operational consistency", bool((crisis_service == "crisis").all()) and bool((crisis_priority == "crisis_support").all()), "crisis_support requests and crisis priority must match exactly.")
    log.record("Operational consistency", bool((frame["status"] == "pending").all()), "Every initial service request status must be pending.")
    capacities: list[int] = []
    numeric_ok = True
    for index, token in enumerate(frame["requested_capacity"].tolist(), start=1):
        parsed = parse_integral(token)
        if parsed is None or not 1 <= parsed <= 3:
            numeric_ok = False
            log.record("Numerical validity", False, f"service_requests.requested_capacity at row {index} must be an integer from 1 to 3.")
            break
        capacities.append(parsed)
    if numeric_ok:
        log.record("Numerical validity", True, "requested_capacity values are integers from 1 to 3.")
    timestamp_ok = True
    for created_at in frame["created_at"].tolist():
        if not isinstance(created_at, str):
            timestamp_ok = False
            break
        try:
            parsed = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            timestamp_ok = False
            break
        minute_value = parsed.hour * 60 + parsed.minute
        if parsed.strftime("%Y-%m-%d") != "2026-01-01" or not (8 * 60 <= minute_value <= 17 * 60 + 59) or parsed.second != 0:
            timestamp_ok = False
            break
    log.record("Temporal validity", timestamp_ok, "created_at must be ISO 8601 UTC on 2026-01-01 between 08:00 and 17:59 with zero seconds.")
    if not numeric_ok:
        return None
    return pd.Series(capacities, index=frame.index, dtype="int64")


def validate_travel(log: CheckLog, frame: pd.DataFrame, coordinates: dict[str, tuple[float, float]]) -> pd.Series | None:
    """Validate pair coverage, symmetry, and independently recalculated durations."""
    require_columns(log, frame, TRAVEL_COLUMNS, "travel_matrix")
    log.record("Schema and record counts", len(frame) == 400, f"travel_matrix has {len(frame)} rows, expected 400.")
    if list(frame.columns) != list(TRAVEL_COLUMNS):
        return None
    require_no_missing(log, frame, TRAVEL_COLUMNS, "travel_matrix")
    duplicate_keys = int(frame.duplicated(["origin_id", "destination_id"]).sum())
    log.record("Primary key uniqueness", duplicate_keys == 0, f"travel_matrix has {duplicate_keys} duplicate composite keys.")
    expected_pairs = [(origin, destination) for origin in COMMUNITY_IDS for destination in COMMUNITY_IDS]
    actual_pairs = list(zip(frame["origin_id"], frame["destination_id"], strict=False))
    log.record("Operational consistency", actual_pairs == expected_pairs, "travel_matrix is not the complete ordered community grid.")
    minutes: list[int] = []
    numeric_ok = True
    for index, token in enumerate(frame["travel_minutes"].tolist(), start=1):
        parsed = parse_integral(token)
        if parsed is None or parsed < 0:
            numeric_ok = False
            log.record("Numerical validity", False, f"travel_matrix.travel_minutes at row {index} is not a nonnegative integer.")
            break
        minutes.append(parsed)
    if not numeric_ok or len(minutes) != len(frame):
        return None
    log.record("Numerical validity", True, "travel_minutes values are nonnegative integers.")
    series = pd.Series(minutes, index=frame.index, dtype="int64")
    diagonal_mask = frame["origin_id"] == frame["destination_id"]
    diagonal = series.loc[diagonal_mask]
    off_diagonal = series.loc[~diagonal_mask]
    log.record("Operational consistency", int(diagonal_mask.sum()) == 20 and bool((diagonal == 0).all()), "The travel diagonal must contain exactly 20 zero-duration records.")
    log.record("Numerical validity", bool((off_diagonal >= 1).all()), "Distinct communities must have positive integer travel durations.")
    lookup = {(origin, destination): value for origin, destination, value in zip(frame["origin_id"], frame["destination_id"], minutes, strict=False)}
    asymmetric = [f"{origin}->{destination}" for origin, destination in expected_pairs if lookup.get((origin, destination)) != lookup.get((destination, origin))]
    log.record("Operational consistency", not asymmetric, f"Travel durations are not symmetric for {asymmetric[:5]}.")
    if len(coordinates) != 20:
        log.record("Operational consistency", False, "Travel durations were not recalculated because community coordinates are incomplete.")
        return series
    mismatches = []
    for origin, destination, stored in zip(frame["origin_id"], frame["destination_id"], minutes, strict=False):
        if origin not in coordinates or destination not in coordinates:
            mismatches.append(f"{origin}->{destination}")
            continue
        if stored != recalculated_travel_minutes(origin, destination, coordinates):
            mismatches.append(f"{origin}->{destination}")
    log.record("Operational consistency", not mismatches, f"Stored travel durations do not match independent Haversine recalculation for {mismatches[:5]}.")
    return series


def orphan_count(values: pd.Series, valid_ids: set[str]) -> int:
    """Count references that are not approved community identifiers."""
    return int((~values.isin(valid_ids)).sum())


def validate_references(
    log: CheckLog,
    communities: pd.DataFrame,
    demand: pd.DataFrame,
    units: pd.DataFrame,
    requests: pd.DataFrame,
    travel: pd.DataFrame,
) -> None:
    """Report orphan community references against identifiers loaded from communities.csv."""
    reference_fields = (
        ("historical_demand.community_id", demand, "community_id"),
        ("mobile_units.community_id", units, "community_id"),
        ("service_requests.community_id", requests, "community_id"),
        ("travel_matrix.origin_id", travel, "origin_id"),
        ("travel_matrix.destination_id", travel, "destination_id"),
    )
    parent_ready = isinstance(communities, pd.DataFrame) and "community_id" in communities.columns and len(communities) > 0
    print("Referential integrity orphan counts")
    if not parent_ready:
        for label, _frame, _column in reference_fields:
            print(f"  {label}: not evaluated")
            log.record("Referential integrity", False, f"{label} was not evaluated because communities.csv is missing or has no community_id values.")
        return
    valid_ids = set(communities["community_id"].astype(str))
    for label, frame, column in reference_fields:
        if not isinstance(frame, pd.DataFrame) or column not in frame.columns:
            print(f"  {label}: not evaluated")
            log.record("Referential integrity", False, f"{label} was not evaluated because the reference column is missing.")
            continue
        count = orphan_count(frame[column], valid_ids)
        print(f"  {label}: {count}")
        log.record("Referential integrity", count == 0, f"{label} has {count} orphan records.")


def expect_exact(log: CheckLog, passed: bool, detail: str) -> None:
    """Record one configuration or safety result."""
    log.record("Configuration and safety", passed, detail)


def validate_configuration(log: CheckLog, config: object) -> None:
    """Validate approved parameters and safety flags without claiming runtime enforcement."""
    print("Configuration and safety note: these flags are stored constraints. The coordination engine is not implemented and is not claimed to enforce them.")
    if not isinstance(config, dict):
        expect_exact(log, False, "Operational configuration root is not a JSON object.")
        return
    expect_exact(log, config.get("version") == "1.0.0", "Configuration version must be 1.0.0.")
    expect_exact(log, config.get("service_categories") == list(SERVICES), "Configuration service identifiers do not match the approved order.")
    reproducibility = config.get("reproducibility", {})
    expect_exact(log, isinstance(reproducibility, dict) and type(reproducibility.get("seed")) is int and reproducibility.get("seed") == 42, "Configuration seed must be the integer 42.")
    planning = config.get("planning", {})
    expect_exact(log, isinstance(planning, dict) and planning.get("forecast_horizon_days") == 1 and planning.get("capacity_planning_period_days") == 1, "Forecast horizon and capacity planning period must be one day.")
    demand = config.get("demand_generation", {})
    expected_rates = {"general_health": 1.5, "preventive_screening": 0.8, "vaccination": 0.5, "mental_health_support": 0.6, "crisis_support": 0.15}
    expect_exact(
        log,
        isinstance(demand, dict)
        and demand.get("start_date") == "2025-01-01"
        and demand.get("end_date") == "2025-12-31"
        and demand.get("expected_days") == 365
        and demand.get("expected_rows") == 36500
        and demand.get("baseline_daily_rates_per_1000") == expected_rates
        and demand.get("vulnerability_coefficient") == 0.5
        and demand.get("access_gap_coefficient") == 0.4
        and demand.get("weekday_factor") == 1.0
        and demand.get("weekend_factor") == 0.8
        and demand.get("weekend_day_numbers") == [5, 6]
        and demand.get("seasonal_amplitude") == 0.15
        and demand.get("seasonal_divisor_days") == 365,
        "Approved historical demand generation parameters do not match.",
    )
    units = config.get("mobile_units", {})
    expect_exact(log, isinstance(units, dict) and units.get("units") == [dict(unit) for unit in APPROVED_UNITS], "Approved mobile unit definitions do not match the configuration.")
    requests = config.get("request_generation", {})
    expect_exact(
        log,
        isinstance(requests, dict)
        and requests.get("service_counts") == {"general_health": 35, "preventive_screening": 25, "vaccination": 15, "mental_health_support": 15, "crisis_support": 10}
        and requests.get("priority_counts") == {"routine": 75, "urgent": 15, "crisis": 10}
        and requests.get("requested_capacity_min") == 1
        and requests.get("requested_capacity_max") == 3
        and requests.get("timestamp_date") == "2026-01-01"
        and requests.get("timestamp_start_utc") == "08:00"
        and requests.get("timestamp_end_utc") == "17:59",
        "Approved service-request generation parameters do not match.",
    )
    travel = config.get("travel", {})
    expect_exact(
        log,
        isinstance(travel, dict)
        and travel.get("expected_rows") == 400
        and travel.get("earth_radius_km") == 6371
        and travel.get("distance_multiplier") == 1.3
        and travel.get("speed_kmh") == 60
        and travel.get("minimum_inter_community_minutes") == 1
        and travel.get("identical_pair_minutes") == 0
        and travel.get("require_symmetry") is True
        and travel.get("max_travel_minutes") is None,
        "Approved travel parameters do not match, or the unresolved travel limit is not null.",
    )
    allocation = config.get("allocation", {})
    expect_exact(
        log,
        isinstance(allocation, dict)
        and allocation.get("require_capability_compatibility") is True
        and allocation.get("require_availability") is True
        and allocation.get("require_sufficient_remaining_capacity") is True
        and allocation.get("prevent_duplicate_active_assignments") is True,
        "Mandatory allocation constraints must all be enabled.",
    )
    equity = config.get("equity", {})
    expect_exact(log, isinstance(equity, dict) and equity.get("vulnerability_weight") is None and equity.get("accessibility_weight") is None, "Unresolved equity weights must remain null.")
    autonomy = config.get("autonomy", {})
    metadata = config.get("metadata", {})
    expect_exact(log, isinstance(autonomy, dict) and autonomy.get("level") == "B", "Autonomy level must be B.")
    expect_exact(log, isinstance(autonomy, dict) and autonomy.get("autonomous_execution_enabled") is False, "Autonomous execution must be disabled.")
    expect_exact(log, isinstance(autonomy, dict) and autonomy.get("clinical_decision_making_enabled") is False, "Clinical decision-making must be disabled in autonomy settings.")
    expect_exact(log, isinstance(autonomy, dict) and autonomy.get("real_dispatch_enabled") is False, "Real-world dispatch must be disabled in autonomy settings.")
    expect_exact(log, isinstance(metadata, dict) and metadata.get("clinical_decision_making_enabled") is False, "Clinical decision-making must be disabled in metadata.")
    expect_exact(log, isinstance(metadata, dict) and metadata.get("real_dispatch_enabled") is False, "Real-world dispatch must be disabled in metadata.")
    expect_exact(log, isinstance(metadata, dict) and metadata.get("patient_identifiable_data_allowed") is False, "Patient-identifiable data must be prohibited.")
    oversight = config.get("oversight", {})
    expect_exact(log, isinstance(oversight, dict) and oversight.get("human_override_required") is True, "Human override must be required.")
    expect_exact(log, isinstance(oversight, dict) and oversight.get("audit_trail_required") is True, "Audit trail must be required.")
    expect_exact(log, isinstance(autonomy, dict) and autonomy.get("urgent_requests") == "require_human_review", "Urgent requests must require human review.")
    expect_exact(log, isinstance(autonomy, dict) and autonomy.get("crisis_requests") == "require_escalation", "Crisis requests must require escalation.")
    expect_exact(log, isinstance(oversight, dict) and oversight.get("urgent_requests") == "human_review", "Oversight must require human review for urgent requests.")
    expect_exact(log, isinstance(oversight, dict) and oversight.get("crisis_requests") == "escalation", "Oversight must require escalation for crisis requests.")


def print_descriptive_statistics(
    communities: pd.DataFrame,
    demand_counts: pd.Series | None,
    demand: pd.DataFrame,
    units: pd.DataFrame | None,
    request_capacities: pd.Series | None,
    requests: pd.DataFrame,
    travel_minutes: pd.Series | None,
    travel: pd.DataFrame,
) -> None:
    """Print simulation summaries. These numbers are not pass/fail checks."""
    print("Descriptive statistical analysis")
    print("These figures describe the simulation dataset. They are not real-world healthcare evidence.")
    if demand_counts is None:
        print("Historical demand statistics were not computed because request counts did not validate.")
    else:
        daily = demand.assign(request_count=demand_counts).groupby("date")["request_count"].sum()
        total = int(demand_counts.sum())
        zero_count = int((demand_counts == 0).sum())
        zero_percentage = 100.0 * zero_count / len(demand_counts)
        print(f"Historical total annual demand: {total}")
        print(f"Daily system-wide demand mean: {float(daily.mean()):.4f}")
        print(f"Daily system-wide demand minimum: {int(daily.min())}")
        print(f"Daily system-wide demand maximum: {int(daily.max())}")
        print(f"Daily system-wide demand population standard deviation: {float(daily.std(ddof=0)):.4f}")
        print(f"Zero-demand records: {zero_count} ({zero_percentage:.2f}%)")
        by_service = demand.assign(request_count=demand_counts).groupby("service_type")["request_count"].sum()
        print("Demand totals by service:")
        for service in SERVICES:
            print(f"  {service}: {int(by_service.get(service, 0))}")
        by_community = demand.assign(request_count=demand_counts).groupby("community_id")["request_count"].sum()
        print("Demand totals by community:")
        for community_id in COMMUNITY_IDS:
            print(f"  {community_id}: {int(by_community.get(community_id, 0))}")
        group_by_id = {}
        for row in communities.to_dict(orient="records"):
            vulnerability = parse_finite_float(row["vulnerability_index"])
            if vulnerability is not None:
                group_by_id[row["community_id"]] = vulnerability_group(vulnerability)
        grouped = demand.assign(request_count=demand_counts, vulnerability_group=demand["community_id"].map(group_by_id))
        print("Mean daily demand by vulnerability group:")
        for name, _lower, _upper in VULNERABILITY_GROUPS:
            group_total = int(grouped.loc[grouped["vulnerability_group"] == name, "request_count"].sum())
            print(f"  {name}: {group_total / 365.0:.4f}")
        mean_daily = float(daily.mean())
        ratio = mean_daily / 275.0
        print(f"Mean daily system-wide historical demand {mean_daily:.4f} compared with available daily capacity 275.")
        print(f"Historical demand-to-capacity ratio: {ratio:.4f}")
        print("This is an aggregate capacity comparison, not a feasible service-by-service allocation.")
        print("Shared multi-service unit capacity is counted once in the available capacity of 275.")
    if units is None:
        print("Mobile unit statistics were not computed because unit capacity did not validate.")
    else:
        nominal = int(sum(parse_integral(value) or 0 for value in units["capacity"].tolist()))
        available = units.loc[units["status"] == "available"]
        available_capacity = int(sum(parse_integral(value) or 0 for value in available["remaining_capacity"].tolist()))
        print(f"Mobile unit nominal capacity: {nominal}")
        print(f"Mobile unit available remaining capacity: {available_capacity}")
        print("Available unit counts by supported service:")
        for service in SERVICES:
            supported = 0
            for capabilities_text in available["capabilities"].tolist():
                try:
                    capabilities = json.loads(capabilities_text)
                except json.JSONDecodeError:
                    capabilities = []
                if service in capabilities:
                    supported += 1
            print(f"  {service}: {supported}")
    if request_capacities is None:
        print("Service request capacity statistics were not computed because requested capacities did not validate.")
    else:
        attached = requests.assign(requested_capacity=request_capacities)
        total_requested = int(request_capacities.sum())
        print(f"Total initial requested capacity: {total_requested}")
        print("Requested capacity by service:")
        for service in SERVICES:
            print(f"  {service}: {int(attached.loc[attached['service_type'] == service, 'requested_capacity'].sum())}")
        print("Requested capacity by priority:")
        for priority in ("routine", "urgent", "crisis"):
            print(f"  {priority}: {int(attached.loc[attached['priority'] == priority, 'requested_capacity'].sum())}")
        print("Request counts by priority:")
        for priority in ("routine", "urgent", "crisis"):
            print(f"  {priority}: {int((attached['priority'] == priority).sum())}")
        print(f"Total initial requested capacity {total_requested} compared with available daily capacity 275.")
        print("This comparison is not a feasible allocation of requests to units.")
    if travel_minutes is None:
        print("Travel statistics were not computed because travel durations did not validate.")
        return
    off_diagonal = travel_minutes.loc[travel["origin_id"] != travel["destination_id"]]
    print(f"Off-diagonal travel minimum: {int(off_diagonal.min())}")
    print(f"Off-diagonal travel mean: {float(off_diagonal.mean()):.4f}")
    print(f"Off-diagonal travel median: {float(off_diagonal.median()):.4f}")
    print(f"Off-diagonal travel maximum: {int(off_diagonal.max())}")


def record_fingerprint_problems(log: CheckLog, label: str, problems: list[str]) -> None:
    """Record file-reading failures without treating them as successful hashes."""
    for problem in problems:
        log.record("File integrity", False, f"{label}: {problem}")


def main() -> int:
    """Validate approved inputs without modifying them."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Validate approved operational datasets."
    )

    parser.add_argument(
        "--fallback",
        action="store_true",
        help="Validate the approved fully synthetic fallback."
    )

    args = parser.parse_args()

    global EXPECTED_FILES

    if args.fallback:
        EXPECTED_FILES = FALLBACK_EXPECTED_FILES.copy()

    root = repo_root()
    log = CheckLog()

    print(
        "Data mode:",
        "FULLY SYNTHETIC FALLBACK"
        if args.fallback
        else "APPROVED PUBLIC-SYNTHETIC SNAPSHOT"
    )
    before: dict[str, tuple[bool, int | None, str | None]] = {}
    communities = pd.DataFrame()
    demand = pd.DataFrame()
    units = pd.DataFrame()
    requests = pd.DataFrame()
    travel = pd.DataFrame()
    coordinates: dict[str, tuple[float, float]] = {}
    demand_counts = None
    validated_units = None
    request_capacities = None
    travel_minutes = None
    config: object = None
    actual_rows = 0
    read_errors = (OSError, UnicodeError, json.JSONDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError, ValueError, TypeError, KeyError)
    try:
        before, before_problems = fingerprint_files(root)
        record_fingerprint_problems(log, "Before validation", before_problems)
        check_fingerprints(log, "Before validation", before)
        loaded: dict[str, pd.DataFrame] = {}
        for relative in EXPECTED_FILES:
            path = root / relative
            if not path.is_file():
                continue
            if relative.endswith(".json"):
                try:
                    config = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
                    log.record("Configuration and safety", False, f"Operational configuration could not be read or parsed: {exc}")
                continue
            try:
                loaded[relative] = load_text_table(path)
            except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError, ValueError) as exc:
                log.record("Schema and record counts", False, f"{relative} could not be read or parsed: {exc}")

        communities = loaded.get("data/processed/communities.csv", pd.DataFrame())
        demand = loaded.get("data/synthetic/historical_demand.csv", pd.DataFrame())
        units = loaded.get("data/synthetic/mobile_units.csv", pd.DataFrame())
        requests = loaded.get("data/synthetic/service_requests.csv", pd.DataFrame())
        travel = loaded.get("data/synthetic/travel_matrix.csv", pd.DataFrame())
        if "community_id" not in communities.columns:
            log.record("Schema and record counts", False, "communities.csv could not be loaded.")
            coordinates = {}
        else:
            coordinates = validate_communities(log, communities, fallback=args.fallback)
        if demand.empty or "request_count" not in demand.columns:
            log.record("Schema and record counts", False, "historical_demand.csv could not be loaded.")
        else:
            demand_counts = validate_historical_demand(log, demand)
        if units.empty or "unit_id" not in units.columns:
            log.record("Schema and record counts", False, "mobile_units.csv could not be loaded.")
        else:
            validated_units = validate_mobile_units(log, units)
        if requests.empty or "request_id" not in requests.columns:
            log.record("Schema and record counts", False, "service_requests.csv could not be loaded.")
        else:
            request_capacities = validate_service_requests(log, requests)
        if travel.empty or "origin_id" not in travel.columns:
            log.record("Schema and record counts", False, "travel_matrix.csv could not be loaded.")
        else:
            travel_minutes = validate_travel(log, travel, coordinates)
        validate_references(log, communities, demand, units, requests, travel)
        if config is None:
            log.record("Configuration and safety", False, "Operational configuration could not be loaded.")
        else:
            validate_configuration(log, config)
        actual_rows = sum(len(frame) for frame in (communities, demand, units, requests, travel))
        log.record("Schema and record counts", actual_rows == 37030, f"Total CSV records are {actual_rows}, expected 37030.")
    except read_errors as exc:
        log.record("File integrity", False, f"Validation stopped because an input could not be read or parsed: {exc}")

    try:
        after, after_problems = fingerprint_files(root)
    except read_errors as exc:
        after = {}
        after_problems = [f"inputs could not be fingerprinted: {exc}"]
    record_fingerprint_problems(log, "After validation", after_problems)
    if before and set(EXPECTED_FILES) <= set(after):
        log.record("File integrity", before == after, "One or more input files changed during validation.")
    if set(EXPECTED_FILES) <= set(after):
        check_fingerprints(log, "After validation", after)
    for section in SECTIONS:
        if log.checks[section] == 0:
            log.record(section, False, "This section did not complete because input reading or parsing failed.")

    required_data_valid = (
        demand_counts is not None
        and validated_units is not None
        and request_capacities is not None
        and travel_minutes is not None
        and not communities.empty
    )
    if log.all_passed() and required_data_valid:
        print_descriptive_statistics(communities, demand_counts, demand, validated_units, request_capacities, requests, travel_minutes, travel)
    else:
        print("Descriptive statistics were skipped because mandatory validation failed or required data is invalid.")
    print(f"Total CSV records: {actual_rows}")
    print("Mandatory validation results")
    for section in SECTIONS:
        status = "PASS" if log.passed(section) else "FAIL"
        print(f"{section}: {status}")
        for detail in log.failures[section]:
            print(f"  - {detail}")
    return 0 if log.all_passed() else 1


if __name__ == "__main__":
    sys.exit(main())
