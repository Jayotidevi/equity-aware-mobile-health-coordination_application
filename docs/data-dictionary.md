# Data dictionary — Stage 5.5.2

Status: schema approved by project owner, December 6, 2026. Dataset execution and source checks pending. Applies to An Intelligent and Equity-Aware Autonomous Coordination System for Mobile Health and Crisis Care Units in Underserved Communities.

## 1. Baseline contract

- 20 Virginia census tracts, or 20 fictional communities for the synthetic fallback; 10 synthetic mobile units; 100 initial synthetic requests.
- Historical period: 2025-01-01 through 2025-12-31 inclusive; daily observations for all five service types, including zeros. Forecast horizon: next day. Capacity planning period: one day. Simulation starts 2026-01-01. Timestamps: ISO 8601 UTC. Seed: 42.
- CSV files use UTF-8, header rows, decimal point for numbers, ISO dates, and empty fields for permitted nulls. IDs are strings, not numbers. JSON uses UTF-8. These serialization conventions are implementation defaults, not changes to approved fields.
- All fields required unless explicitly nullable. Integers must be integral; floats must be finite. No real patients, identifying information, clinical records or restricted sources.

| File | Rows (excluding header) | Key |
|---|---:|---|
| data/processed/communities.csv | 20 | community_id |
| data/synthetic/historical_demand.csv | 36500 | community_id, date, service_type |
| data/synthetic/mobile_units.csv | 10 | unit_id |
| data/synthetic/service_requests.csv | 100 | request_id |
| data/synthetic/travel_matrix.csv | 400 | origin_id, destination_id |
| data/config/operational_constraints.json | 1 JSON object | configuration version |

Total CSV records: 37030. Counts describe initial seed data, not runtime limits.

## 2. Shared service identifiers

| Identifier | Meaning |
|---|---|
| general_health | General healthcare access |
| preventive_screening | Preventive health screening |
| vaccination | Vaccination service access |
| mental_health_support | Mental health support access |
| crisis_support | Simulated crisis-care support and coordination |

These are service categories for operational coordination, not diagnoses, treatment instructions or clinical triage classifications.

## 3. Community profiles

File: `data/processed/communities.csv`.

| Field | Type | Constraint / interpretation |
|---|---|---|
| community_id | string | Primary key; nonempty unique stable ID |
| geoid | string, nullable | 11-digit Census tract GEOID, preserve leading zeros; Virginia state prefix 51 for public tracts; null for fictional fallback |
| community_name | string | Nonempty community label |
| state | string | Virginia (scenario geography for fictional communities) |
| county | string | County name or explicitly fictional county label |
| population | integer | Greater than zero |
| vulnerability_index | float | 0–1; larger means greater vulnerability |
| access_gap | float | 0–1; larger means poorer access; synthetic unless verified measured or derived indicator |
| latitude | float | -90 to 90; representative community coordinate, never individual address |
| longitude | float | -180 to 180; representative community coordinate |
| data_source | string | Summary of public, mixed or synthetic provenance |
| population_source | string | ACS release reference or synthetic designation |
| vulnerability_source | string | CDC SVI release reference or synthetic designation |
| access_gap_source | string | Verified public indicator reference or synthetic designation |
| location_source | string | Verified public geographic reference or synthetic designation |
| population_source_year | integer, nullable | Public release/reference year documented in source metadata; null for synthetic |
| vulnerability_source_year | integer, nullable | Public release/reference year documented in source metadata; null for synthetic |
| access_gap_source_year | integer, nullable | Public release/reference year documented in source metadata; null for synthetic |
| is_synthetic | boolean | True only when entire profile is synthetic; false for public or mixed profiles |

CSV boolean convention: `true` or `false`. Public GEOIDs unique and compatible with source geography/vintage. Document source release year separately from observation vintage when different. Public location and identity provenance, including year and geographic vintage, must be recorded in source metadata. Do not confuse a synthetic access gap with measured accessibility or vulnerability with actual service demand. Missing values require explicit handling and provenance; do not silently impute public observations. All mandatory numeric fields must be present in the final baseline. Fictional coordinates, if generated, are illustrative only.

## 4. Historical demand

File: `data/synthetic/historical_demand.csv`.

| Field | Type | Constraint |
|---|---|---|
| community_id | string | FK to communities.community_id |
| date | date | YYYY-MM-DD, within approved historical period |
| service_type | string | One of five service identifiers |
| request_count | integer | >= 0, synthetic daily count |

Composite primary key: (community_id, date, service_type). Exactly one row per combination; 1825 rows per community; 36500 overall. No missing dates or service combinations. Counts represent simulated requests, not actual utilization. Training features and chronological evaluation to be defined at the model implementation stage; no future-data leakage.

## 5. Mobile units

File: `data/synthetic/mobile_units.csv`.

| Field | Type | Constraint |
|---|---|---|
| unit_id | string | Primary key |
| unit_name | string | Nonempty fictional name |
| community_id | string | FK to communities; current location |
| capabilities | JSON array encoded in CSV field | Nonempty, unique approved service identifiers |
| capacity | integer | Nonnegative maximum daily service capacity |
| remaining_capacity | integer | 0 <= remaining_capacity <= capacity |
| status | string | available, deployed, maintenance, unavailable |

Only available units are eligible for new allocation, subject to capability, remaining capacity and other approved constraints. Capacity is a shared daily service capacity, not a separate capacity for every listed capability. The final allocation formulation is deferred to Stage 5.8.

## 6. Healthcare service requests

File: `data/synthetic/service_requests.csv`.

| Field | Type | Constraint |
|---|---|---|
| request_id | string | Primary key |
| community_id | string | FK to communities |
| service_type | string | Approved service identifier |
| requested_capacity | integer | > 0, required service capacity |
| priority | string | routine, urgent, crisis |
| created_at | datetime | ISO 8601 UTC; simulation begins 2026-01-01 |
| status | string | pending, assigned, review, completed, cancelled |

Routine requests may be eligible for conditional autonomous coordination; urgent requests prioritized for human review; crisis requests escalated for oversight. These priorities are simulated operational labels, not clinical triage. The seed data must not claim completed or assigned work without corresponding runtime records; recommend initializing requests as pending, with review handling demonstrated at runtime. Exact autonomy rules are deferred to Stage 5.9.

## 7. Travel matrix

File: `data/synthetic/travel_matrix.csv`.

| Field | Type | Constraint |
|---|---|---|
| origin_id | string | FK to communities |
| destination_id | string | FK to communities |
| travel_minutes | integer | >= 0; zero for identical origin and destination |

Composite primary key: (origin_id, destination_id). All 400 ordered pairs including 20 diagonal pairs required. Durations are simulated, not actual route estimates. Symmetry is not a mandatory constraint in the approved schema.

## 8. Operational constraints

File: `data/config/operational_constraints.json`. One versioned object. The following group names are proposed serialization conventions for the approved groups; no new algorithm thresholds are approved by this document.

| Proposed key | Type | Content |
|---|---|---|
| service_categories | array of strings | Exactly the five identifiers in section 2 |
| capacity_rules | object | Daily planning period, capacity validity and assignment limits |
| allocation_rules | object | Capability, availability, travel and coverage constraints |
| equity_parameters | object | Vulnerability and accessibility weights; exact values pending Stage 5.8 |
| autonomy_rules | object | Conditional assignment and rescheduling rules; exact conditions pending Stage 5.9 |
| oversight_rules | object | Human review, escalation and override; exact thresholds pending Stage 5.9 |
| reproducibility | object | Seed 42 and configuration version |

Unapproved weights, thresholds and travel limits must not be silently assigned production defaults. Mark them explicitly pending in preflight configuration; runtime activation requires approved values. Smoke-test parameters may be labeled separately as illustrative. A structurally valid configuration is not a validated final operational policy.

## 9. Relationships and runtime boundary

- Communities 1:N historical demand, mobile units and service requests. Travel matrix references communities twice (origin and destination).
- Historical counts and community attributes support demand forecasting. Forecast output, unit eligibility, travel and approved constraints support allocation. Requests support matching and coordination.
- Mobile-unit capabilities and request service types share the same controlled vocabulary. No patient entity or personal data fields.
- These six files define baseline inputs, not the complete runtime SQLite schema. Assignments, forecast results, audit logs, event records and oversight decisions are runtime entities to be specified at their designated stages; do not infer that those features already exist.

## 10. Acceptance checks

1. Verify expected filenames, exact headers, row counts, types, mandatory fields, enum values and unique keys.
2. Verify foreign keys, exact historical Cartesian product, complete travel matrix and valid temporal coverage.
3. Verify numeric ranges, capacity bounds, zero diagonal and service vocabulary.
4. Verify source identifiers, release/observation years, compatible geographic vintages, terms of use and documented provenance. Reject unsupported public claims.
5. Confirm absence of private/restricted data and individual-level records. Confirm operational records and demand are synthetic.
6. Verify model-input compatibility using actual generated data: nonnegative count targets and finite features; integer optimization coefficients and feasible/infeasible scenarios. This is not final accuracy or equity evaluation.
7. Generate twice using fixed dates and seed 42; compare deterministic dataset hashes and record manifest. Record actual outcomes, not expected results as passes.

## 11. Pending decisions and stage gate

Public source accessibility and terms (5.5.3), acquisition/preprocessing (5.5.4), synthetic generation (5.5.5), validation (5.5.6), model compatibility (5.5.7), manifest/reproducibility (5.5.8), documentation and Git closure (5.5.9). Equity policy and autonomy rules remain deferred to 5.8 and 5.9. Stage 12 minimum submission and Stage 20 full application milestones are unchanged. No datasets are claimed acquired or validated in this schema document.
