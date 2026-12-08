# Database and Storage Design

## 1. Purpose and scope

This document defines the database and storage architecture for
the Intelligent and Equity-Aware Autonomous Coordination System
for Mobile Health and Crisis Care Units in Underserved Communities.

The design supports Stage 12 minimum application functionality
and Stage 20 full application functionality.

The database supports simulated healthcare coordination only.
It does not authorize clinical decisions or real-world dispatch.

## 2. Approved database requirements

| ID | Requirement |
| --- | --- |
| DB-01 | Persistent local SQLite storage |
| DB-02 | Primary and foreign key enforcement |
| DB-03 | Data type and domain constraints |
| DB-04 | Transaction-safe assignment operations |
| DB-05 | Prevention of duplicate and conflicting assignments |
| DB-06 | Reproducible database initialization |
| DB-07 | Historical data preservation |
| DB-08 | Runtime operational state management |
| DB-09 | Auditable coordination and oversight decisions |
| DB-10 | Backup and recovery capability |
| DB-11 | No patient-identifiable information |
| DB-12 | Compatibility with FastAPI, prediction and optimization |
| DB-13 | Schema versioning and migration support |
| DB-14 | Separation of baseline datasets and mutable runtime records |

These requirements are approved design specifications.
Their implementation and verification remain pending.


## 3. Storage architecture and ownership

### 3.1 Approved database architecture

- Database engine: SQLite 3.45.3.
- Database interface: Python built-in sqlite3 module.
- Python runtime: 3.12.5 in the project virtual environment.
- Database ownership: Python/FastAPI backend.
- Frontend access: Through validated backend API operations.
- Frontend components must not access SQLite directly.
- No paid API, GPU or cloud service is required.

Stage 12 requires session retention of requests and units.
Stage 20 requires persistence across application restarts.

Both milestones will use the same file-backed SQLite architecture.

### 3.2 Approved connection policy

| Configuration | Selected value |
| --- | --- |
| Foreign key enforcement | ON for every connection |
| Journal mode | WAL |
| Synchronous mode | FULL |
| Busy timeout | 5000 milliseconds |
| Transaction management | Explicit BEGIN, COMMIT and ROLLBACK |
| Transaction initiation for writes | BEGIN IMMEDIATE where appropriate |
| Row factory | sqlite3.Row |
| Thread checking | Enabled |
| Connection lifecycle | Per operation or request, as appropriate |
| SQL execution | Parameterized queries |

WAL mode is initialized on the database file and verified
on subsequent connections.

Foreign key enforcement, synchronous mode and busy timeout
are configured for each connection.

Connections must be created, used and closed within their
owning thread. A global shared mutable connection is prohibited.

SQLite permits concurrent readers but only one writer at a time.
The selected policy prioritizes integrity and durability.

### 3.3 Database location

- Schema definition: db/schema.sql.
- Versioned migrations: db/migrations/.
- Runtime storage directory: db/runtime/.
- Runtime database: db/runtime/mobile_health.sqlite3.

Schema definitions and migration scripts are version-controlled.

The entire db/runtime/ directory is excluded through .gitignore,
including database, WAL, SHM and rollback journal files.

The database path is resolved from the project root rather
than the terminal working directory.

The validated Stage 5.5 datasets remain separate from
mutable runtime storage.

### 3.4 Implementation boundaries

The database directory structure and Git exclusion rules
have been created and verified.

The runtime database, relational schema and reusable
backend connection module are not yet implemented.

Automatic project-root discovery will be implemented
and verified with the reusable database module.

## 4. Baseline and runtime data boundaries

### 4.1 Validated baseline datasets

| Dataset | Records |
| --- | ---: |
| Communities | 20 |
| Historical demand | 36500 |
| Mobile units | 10 |
| Service requests | 100 |
| Travel matrix | 400 |
| Total | 37030 |

The baseline datasets were prepared and independently validated
during Stage 5.5.

They remain immutable initialization and reproducibility inputs.
Runtime changes must not modify the committed baseline CSVs.

### 4.2 Proposed runtime entities

- Forecast results.
- Equity and vulnerability assessments.
- Allocation runs and results.
- Assignments.
- Deployment schedules.
- Operational events.
- Human oversight decisions.
- Audit records.

The exact entities, relationships and relational definitions
will be finalized during the subsequent design steps.

### 4.3 External configuration and provenance

The following remain version-controlled external artifacts:

- data/config/operational_constraints.json
- data/manifest.json
- Archived public source files.
- Validated baseline CSV datasets.

Runtime decisions must retain sufficient references to the
configuration, inputs and results used.

## 5. Entities and relationships

### 5.1 Entity design principles

The relational model separates validated baseline data,
runtime operational state, computational results and
decision traceability.

The original Stage 5.5 datasets remain immutable.

Seventeen core entities have been approved. Additional
supporting relationship tables may be introduced during
relational schema design when required for integrity.

### 5.2 Approved baseline entities

| ID | Entity | Responsibility | Initial records |
| --- | --- | --- | ---: |
| E01 | communities | Community profiles and provenance | 20 |
| E02 | service_categories | Controlled service vocabulary | 5 |
| E03 | historical_demand | Historical daily service demand | 36500 |
| E04 | mobile_units | Unit information and capacity | 10 |
| E05 | unit_capabilities | Unit-to-service relationships | 24 |
| E06 | service_requests | Healthcare service requests | 100 |
| E07 | travel_matrix | Community-to-community travel durations | 400 |
| | Total | | 37059 |

The five original datasets contain 37030 records.
Normalization adds five service category records and
24 unit capability relationship records.

### 5.3 Normalization decisions

Service categories are represented by a reference table
to enforce a shared controlled service vocabulary.

Mobile-unit capabilities are represented by a separate
relationship table instead of JSON arrays.

Each capability record associates one mobile unit with
one supported service category.

The semantic content of the original capability arrays
must be preserved during database initialization.

### 5.4 Verified normalization results

| Verification | Actual result |
| --- | --- |
| Baseline source datasets | 5/5 PASS |
| Original baseline records | 37030 |
| Dataset fingerprints | PASS |
| Exact source schemas | PASS |
| Service categories | 5 |
| Mobile units | 10 |
| Normalized capability records | 24 |
| Duplicate capabilities | 0 |
| Invalid service references | 0 |
| Capability reconstruction | 10/10 PASS |
| Normalization compatibility | PASS |

Capability distribution:

| Service category | Supporting units |
| --- | ---: |
| general_health | 6 |
| preventive_screening | 5 |
| vaccination | 4 |
| mental_health_support | 5 |
| crisis_support | 4 |
| Total capability relationships | 24 |

The distribution includes all mobile units, regardless
of current operational availability.

These results verify source normalization compatibility.
Actual SQL tables and database import remain pending.

### 5.5 Baseline entity relationships

| Parent entity | Child entity | Cardinality |
| --- | --- | --- |
| communities | historical_demand | 1:N |
| communities | mobile_units | 1:N |
| communities | service_requests | 1:N |
| communities | travel_matrix (origin) | 1:N |
| communities | travel_matrix (destination) | 1:N |
| service_categories | historical_demand | 1:N |
| service_categories | service_requests | 1:N |
| service_categories | unit_capabilities | 1:N |
| mobile_units | unit_capabilities | 1:N |

Mobile units and service categories have a many-to-many
relationship resolved through unit_capabilities.

### 5.6 Approved runtime entities

| ID | Entity | Responsibility | Implementation milestone |
| --- | --- | --- | --- |
| E08 | forecast_runs | Prediction execution metadata and model identification | Stage 13 |
| E09 | demand_forecasts | Predicted demand by community, date and service | Stage 13 |
| E10 | equity_assessments | Community-level equity assessment results | Stage 14 |
| E11 | allocation_runs | Optimization execution metadata and solver results | Stage 14 |
| E12 | allocation_results | Proposed resource allocation outcomes | Stage 14 |
| E13 | assignments | Mobile-unit assignment records and lifecycle | Stage 15 |
| E14 | deployment_schedules | Planned mobile-unit deployment | Stages 15-16 |
| E15 | operational_events | Changes affecting coordination and rescheduling | Stage 16 |
| E16 | oversight_decisions | Human approval, rejection and override history | Stage 17 |
| E17 | audit_logs | Traceable system and human actions | Progressive through Stage 20 |

The implementation milestones indicate functional delivery,
not necessarily when the supporting schema is introduced.

### 5.7 Approved runtime entity relationships

| Parent entity | Child entity | Cardinality |
| --- | --- | --- |
| forecast_runs | demand_forecasts | 1:N |
| communities | demand_forecasts | 1:N |
| service_categories | demand_forecasts | 1:N |
| communities | equity_assessments | 1:N |
| forecast_runs | allocation_runs | 1:N, optional forecast reference |
| allocation_runs | allocation_results | 1:N |
| communities | allocation_results | 1:N |
| mobile_units | allocation_results | 1:N |
| service_categories | allocation_results | 1:N |
| service_requests | assignments | 1:N |
| mobile_units | assignments | 1:N |
| allocation_results | assignments | 1:N, optional recommendation reference |
| mobile_units | deployment_schedules | 1:N |
| communities | deployment_schedules | 1:N |
| assignments | oversight_decisions | 1:N |

Operational events reference affected requests, units,
communities or previous operational results, as applicable.

Audit records identify the operation, timestamp, actor,
inputs, result and relevant entity references.

Each allocation run must preserve references to the exact
equity assessments used during optimization.

Exact foreign-key definitions and supporting relationships
will be finalized during Stage 5.6.4.

### 5.8 Operational integrity requirements

- At most one active assignment per service request.
- No conflicting mobile-unit deployments.
- Allocation recommendations remain distinct from authorized
  assignments.
- Historical computational results and oversight decisions
  remain traceable.
- Failed operations preserve previously accepted state.
- Urgent and crisis requests require human review.
- No patient-identifiable records.
- No real-world clinical decision-making or dispatch.

Historical one-to-many relationships do not authorize
conflicting active records.

### 5.9 Design status and remaining decisions

Baseline entities: APPROVED.
Runtime entities: APPROVED.
Conceptual entity relationships: APPROVED.
Baseline normalization compatibility: PASS.

Pending relational schema design:

- Column definitions and data types.
- Primary and foreign keys.
- Optional and mandatory references.
- Status and lifecycle constraints.
- Supporting relationship tables.
- Active assignment and deployment conflict prevention.
- Assessment snapshot references.
- Referential deletion policies.
- Indexes and migration strategy.

Equity formulas and autonomy authorization rules remain
deferred to Stages 5.8 and 5.9.

Database tables have not yet been created.

### Final physical schema additions and relationship refinement

The original 17 core entities are retained. The final physical
relational schema also contains four approved supporting entities.

| Entity | Supporting table | Columns | Responsibility |
|---|---|---:|---|
| E18 | allocation_equity_assessments | 3 | Exact allocation-equity assessment references |
| E19 | deployment_assignments | 3 | Historical and current deployment-assignment relationships |
| E20 | schema_migrations | 4 | Applied schema version and checksum metadata |
| E21 | unit_capacity_periods | 7 | Operational-date capacity accounting |

The original conceptual entity inventory is superseded, where
necessary, by the finalized physical schema in Section 6.

Final physical inventory: 21 tables and 193 columns.

The seven baseline entities retain their expected 37,059
normalized initial records. Runtime capacity-period and
migration metadata records are counted separately.

Approved additional attributes include:

- Forecast-run input snapshots.
- Allocation-run input and configuration snapshots.
- Assignment predecessor references.
- Assignment operational capacity-period dates.
- Assignment consumed capacity.
- Deployment authorization timestamps.
- Operational event references to forecast runs, equity
  assessments and assignments.

Finalized supporting relationships include:

- Allocation runs to exact community-consistent equity assessments.
- Deployments to request-level assignments.
- Assignments to unit-specific operational capacity periods.
- Replacement assignments to predecessors for the same request.
- Replacement deployments to predecessors for the same unit.
- Operational events to eight supported entity-reference types.
- Oversight decisions to exactly one primary review target.

The unit_capacity_periods table is the authoritative
period-specific capacity accounting structure.

Available capacity is derived as total capacity minus reserved
capacity minus consumed capacity.

The mobile_units remaining_capacity attribute must be synchronized
with the applicable operational period and unit status through
transactional services.

Allocation recommendations do not independently reserve capacity.

The physical schema supports these relationships. Complete
cross-table and transactional enforcement remains pending.

## 6. Relational schema

### 6.1 Implemented schema artifact

- Canonical initial schema: `db/schema.sql`.
- Schema design version: 1.
- Verified SQLite version: 3.45.3.
- Physical tables: 21 (17 core and 4 supporting).
- Columns: 193 (149 mandatory and 44 nullable).
- Foreign-key relationships: 47, including 5 composite relationships.
- STRICT tables: 21.
- Automatic indexes: 27.
- Query-supporting indexes: 37.
- Partial unique indexes: 1.
- Total indexes: 65.
- Integrity triggers: 72.
- Current schema size: 87,388 bytes.
- SHA256: `908f45e93457aa1cbf703b0b3b5e266446ff987c043eef7c1ee8c4162223c018`.

Selected database-level integrity mechanisms are implemented and tested.
Runtime initialization and dataset import completed in Step 5.6.6.

### 6.2 Relational design standards

| ID | Approved standard |
|---|---|
| RS-01 | SQLite STRICT tables |
| RS-02 | Preserve baseline identifiers |
| RS-03 | Explicit primary keys |
| RS-04 | Foreign-key relationship enforcement |
| RS-05 | NOT NULL for mandatory attributes |
| RS-06 | Record-level domain and numerical constraints |
| RS-07 | SQL NULL for optional missing values |
| RS-08 | Composite relationship keys where appropriate |
| RS-09 | Canonical UTC timestamps |
| RS-10 | Restrictive referential deletion policies |
| RS-11 | Historical computational and decision preservation |
| RS-12 | JSON for suitable structured metadata |
| RS-13 | Schema version and migration compatibility |
| RS-14 | Exclusion of patient-identifiable information |

These standards describe the approved design. Historical preservation, migration execution and privacy validation also require subsequent implementation.

### 6.3 Complete physical entity inventory

| Entity | Table | Columns | Purpose |
|---|---|---:|---|
| E01 | `communities` | 19 | Community demographics, vulnerability, accessibility, geography and provenance. |
| E02 | `service_categories` | 1 | Controlled healthcare service vocabulary. |
| E03 | `historical_demand` | 4 | Historical daily community-level service demand. |
| E04 | `mobile_units` | 6 | Mobile-unit location, operational status and shared capacity. |
| E05 | `unit_capabilities` | 2 | Normalized many-to-many unit-service capability relationships. |
| E06 | `service_requests` | 7 | Simulated service requests and operational states. |
| E07 | `travel_matrix` | 3 | Estimated travel duration between communities. |
| E08 | `forecast_runs` | 15 | Prediction execution metadata, inputs, parameters and outcomes. |
| E09 | `demand_forecasts` | 5 | Community-date-service demand predictions. |
| E10 | `equity_assessments` | 11 | Community equity assessment snapshots and methodology metadata. |
| E11 | `allocation_runs` | 18 | Optimization execution metadata, inputs, configuration and solver outcomes. |
| E12 | `allocation_results` | 8 | Resource allocation recommendations. |
| E13 | `assignments` | 14 | Request-level assignment lifecycle, authorization and capacity consumption. |
| E14 | `deployment_schedules` | 17 | Deployment scheduling, authorization and replacement history. |
| E15 | `operational_events` | 20 | Operational changes, processing states and affected entity references. |
| E16 | `oversight_decisions` | 12 | Human review, approval, rejection, override, deferral and escalation. |
| E17 | `audit_logs` | 14 | Operational accountability, correlated actions and decision metadata. |
| E18 | `allocation_equity_assessments` | 3 | Exact equity assessments used by allocation executions. |
| E19 | `deployment_assignments` | 3 | Current and historical deployment-assignment relationships. |
| E20 | `schema_migrations` | 4 | Applied schema version and migration checksum metadata. |
| E21 | `unit_capacity_periods` | 7 | Period-specific unit capacity reservation and consumption accounting. |

### 6.4 Detailed table definitions

The following column, primary-key, default-value and foreign-key specifications are generated directly from the verified SQL schema.

#### E01 - `communities`

**Purpose:** Community demographics, vulnerability, accessibility, geography and provenance.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `community_id` | TEXT | No | PK (1) | - |
| `geoid` | TEXT | Yes | - | - |
| `community_name` | TEXT | No | - | - |
| `state` | TEXT | No | - | - |
| `county` | TEXT | No | - | - |
| `population` | INTEGER | No | - | - |
| `vulnerability_index` | REAL | No | - | - |
| `access_gap` | REAL | No | - | - |
| `latitude` | REAL | No | - | - |
| `longitude` | REAL | No | - | - |
| `data_source` | TEXT | No | - | - |
| `population_source` | TEXT | No | - | - |
| `vulnerability_source` | TEXT | No | - | - |
| `access_gap_source` | TEXT | No | - | - |
| `location_source` | TEXT | No | - | - |
| `population_source_year` | INTEGER | Yes | - | - |
| `vulnerability_source_year` | INTEGER | Yes | - | - |
| `access_gap_source_year` | INTEGER | Yes | - | - |
| `is_synthetic` | INTEGER | No | - | - |

**Primary key:** `community_id`.

**Foreign-key relationships:**

- No conventional foreign-key relationships.

**Additional uniqueness constraints:**

- UNIQUE: `(geoid)`.

#### E02 - `service_categories`

**Purpose:** Controlled healthcare service vocabulary.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `service_type` | TEXT | No | PK (1) | - |

**Primary key:** `service_type`.

**Foreign-key relationships:**

- No conventional foreign-key relationships.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E03 - `historical_demand`

**Purpose:** Historical daily community-level service demand.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `community_id` | TEXT | No | PK (1), FK | - |
| `date` | TEXT | No | PK (2) | - |
| `service_type` | TEXT | No | PK (3), FK | - |
| `request_count` | INTEGER | No | - | - |

**Primary key:** `community_id`, `date`, `service_type`.

**Foreign-key relationships:**

- `(service_type)` references `service_categories(service_type)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E04 - `mobile_units`

**Purpose:** Mobile-unit location, operational status and shared capacity.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `unit_id` | TEXT | No | PK (1) | - |
| `unit_name` | TEXT | No | - | - |
| `community_id` | TEXT | No | FK | - |
| `capacity` | INTEGER | No | - | - |
| `remaining_capacity` | INTEGER | No | - | - |
| `status` | TEXT | No | - | - |

**Primary key:** `unit_id`.

**Foreign-key relationships:**

- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E05 - `unit_capabilities`

**Purpose:** Normalized many-to-many unit-service capability relationships.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `unit_id` | TEXT | No | PK (1), FK | - |
| `service_type` | TEXT | No | PK (2), FK | - |

**Primary key:** `unit_id`, `service_type`.

**Foreign-key relationships:**

- `(service_type)` references `service_categories(service_type)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(unit_id)` references `mobile_units(unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E06 - `service_requests`

**Purpose:** Simulated service requests and operational states.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `request_id` | TEXT | No | PK (1) | - |
| `community_id` | TEXT | No | FK | - |
| `service_type` | TEXT | No | FK | - |
| `requested_capacity` | INTEGER | No | - | - |
| `priority` | TEXT | No | - | - |
| `created_at` | TEXT | No | - | - |
| `status` | TEXT | No | - | - |

**Primary key:** `request_id`.

**Foreign-key relationships:**

- `(service_type)` references `service_categories(service_type)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E07 - `travel_matrix`

**Purpose:** Estimated travel duration between communities.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `origin_id` | TEXT | No | PK (1), FK | - |
| `destination_id` | TEXT | No | PK (2), FK | - |
| `travel_minutes` | INTEGER | No | - | - |

**Primary key:** `origin_id`, `destination_id`.

**Foreign-key relationships:**

- `(destination_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(origin_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E08 - `forecast_runs`

**Purpose:** Prediction execution metadata, inputs, parameters and outcomes.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `forecast_run_id` | TEXT | No | PK (1) | - |
| `model_name` | TEXT | No | - | - |
| `model_version` | TEXT | No | - | - |
| `training_start_date` | TEXT | No | - | - |
| `training_end_date` | TEXT | No | - | - |
| `forecast_start_date` | TEXT | No | - | - |
| `forecast_end_date` | TEXT | No | - | - |
| `input_fingerprint` | TEXT | No | - | - |
| `input_snapshot_json` | TEXT | No | - | - |
| `model_parameters_json` | TEXT | No | - | - |
| `evaluation_metrics_json` | TEXT | Yes | - | - |
| `created_at` | TEXT | No | - | - |
| `completed_at` | TEXT | Yes | - | - |
| `status` | TEXT | No | - | - |
| `error_message` | TEXT | Yes | - | - |

**Primary key:** `forecast_run_id`.

**Foreign-key relationships:**

- No conventional foreign-key relationships.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E09 - `demand_forecasts`

**Purpose:** Community-date-service demand predictions.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `forecast_run_id` | TEXT | No | PK (1), FK | - |
| `community_id` | TEXT | No | PK (2), FK | - |
| `forecast_date` | TEXT | No | PK (3) | - |
| `service_type` | TEXT | No | PK (4), FK | - |
| `predicted_demand` | REAL | No | - | - |

**Primary key:** `forecast_run_id`, `community_id`, `forecast_date`, `service_type`.

**Foreign-key relationships:**

- `(service_type)` references `service_categories(service_type)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(forecast_run_id)` references `forecast_runs(forecast_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E10 - `equity_assessments`

**Purpose:** Community equity assessment snapshots and methodology metadata.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `assessment_id` | TEXT | No | PK (1) | - |
| `community_id` | TEXT | No | FK | - |
| `forecast_run_id` | TEXT | Yes | FK | - |
| `vulnerability_index` | REAL | No | - | - |
| `access_gap` | REAL | No | - | - |
| `population` | INTEGER | No | - | - |
| `equity_score` | REAL | No | - | - |
| `methodology_version` | TEXT | No | - | - |
| `parameters_json` | TEXT | No | - | - |
| `assessment_inputs_json` | TEXT | No | - | - |
| `created_at` | TEXT | No | - | - |

**Primary key:** `assessment_id`.

**Foreign-key relationships:**

- `(forecast_run_id)` references `forecast_runs(forecast_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- UNIQUE: `(assessment_id, community_id)`.

#### E11 - `allocation_runs`

**Purpose:** Optimization execution metadata, inputs, configuration and solver outcomes.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `allocation_run_id` | TEXT | No | PK (1) | - |
| `forecast_run_id` | TEXT | Yes | FK | - |
| `solver_name` | TEXT | No | - | - |
| `solver_version` | TEXT | No | - | - |
| `planning_date` | TEXT | No | - | - |
| `input_fingerprint` | TEXT | No | - | - |
| `configuration_fingerprint` | TEXT | No | - | - |
| `input_snapshot_json` | TEXT | No | - | - |
| `configuration_snapshot_json` | TEXT | No | - | - |
| `solver_parameters_json` | TEXT | No | - | - |
| `objective_value` | REAL | Yes | - | - |
| `objective_bound` | REAL | Yes | - | - |
| `solver_status` | TEXT | Yes | - | - |
| `execution_time_seconds` | REAL | Yes | - | - |
| `created_at` | TEXT | No | - | - |
| `completed_at` | TEXT | Yes | - | - |
| `status` | TEXT | No | - | - |
| `error_message` | TEXT | Yes | - | - |

**Primary key:** `allocation_run_id`.

**Foreign-key relationships:**

- `(forecast_run_id)` references `forecast_runs(forecast_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E12 - `allocation_results`

**Purpose:** Resource allocation recommendations.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `allocation_result_id` | TEXT | No | PK (1) | - |
| `allocation_run_id` | TEXT | No | FK | - |
| `community_id` | TEXT | No | FK | - |
| `unit_id` | TEXT | No | FK | - |
| `service_type` | TEXT | No | FK | - |
| `allocated_capacity` | INTEGER | No | - | - |
| `estimated_travel_minutes` | INTEGER | No | - | - |
| `explanation_json` | TEXT | No | - | - |

**Primary key:** `allocation_result_id`.

**Foreign-key relationships:**

- `(service_type)` references `service_categories(service_type)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(unit_id)` references `mobile_units(unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(allocation_run_id)` references `allocation_runs(allocation_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- UNIQUE: `(allocation_result_id, unit_id)`.
- UNIQUE: `(allocation_run_id, community_id, unit_id, service_type)`.

#### E13 - `assignments`

**Purpose:** Request-level assignment lifecycle, authorization and capacity consumption.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `assignment_id` | TEXT | No | PK (1) | - |
| `request_id` | TEXT | No | FK | - |
| `unit_id` | TEXT | No | FK | - |
| `allocation_result_id` | TEXT | Yes | FK | - |
| `previous_assignment_id` | TEXT | Yes | FK | - |
| `capacity_period_date` | TEXT | No | FK | - |
| `assigned_capacity` | INTEGER | No | - | - |
| `consumed_capacity` | INTEGER | No | - | `0` |
| `status` | TEXT | No | - | - |
| `authorization_source` | TEXT | Yes | - | - |
| `decision_reason` | TEXT | No | - | - |
| `created_at` | TEXT | No | - | - |
| `authorized_at` | TEXT | Yes | - | - |
| `updated_at` | TEXT | No | - | - |

**Primary key:** `assignment_id`.

**Foreign-key relationships:**

- `(unit_id, capacity_period_date)` references `unit_capacity_periods(unit_id, period_date)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(previous_assignment_id, request_id)` references `assignments(assignment_id, request_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(allocation_result_id, unit_id)` references `allocation_results(allocation_result_id, unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(unit_id)` references `mobile_units(unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(request_id)` references `service_requests(request_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- UNIQUE: `(assignment_id, request_id)`.

#### E14 - `deployment_schedules`

**Purpose:** Deployment scheduling, authorization and replacement history.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `deployment_id` | TEXT | No | PK (1) | - |
| `unit_id` | TEXT | No | FK | - |
| `origin_community_id` | TEXT | No | FK | - |
| `destination_community_id` | TEXT | No | FK | - |
| `allocation_run_id` | TEXT | Yes | FK | - |
| `previous_deployment_id` | TEXT | Yes | FK | - |
| `scheduled_start_at` | TEXT | No | - | - |
| `scheduled_end_at` | TEXT | No | - | - |
| `actual_start_at` | TEXT | Yes | - | - |
| `actual_end_at` | TEXT | Yes | - | - |
| `estimated_travel_minutes` | INTEGER | No | - | - |
| `status` | TEXT | No | - | - |
| `authorization_source` | TEXT | Yes | - | - |
| `authorized_at` | TEXT | Yes | - | - |
| `decision_reason` | TEXT | No | - | - |
| `created_at` | TEXT | No | - | - |
| `updated_at` | TEXT | No | - | - |

**Primary key:** `deployment_id`.

**Foreign-key relationships:**

- `(previous_deployment_id, unit_id)` references `deployment_schedules(deployment_id, unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(allocation_run_id)` references `allocation_runs(allocation_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(destination_community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(origin_community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(unit_id)` references `mobile_units(unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- UNIQUE: `(deployment_id, unit_id)`.

#### E15 - `operational_events`

**Purpose:** Operational changes, processing states and affected entity references.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `event_id` | TEXT | No | PK (1) | - |
| `event_type` | TEXT | No | - | - |
| `event_source` | TEXT | No | - | - |
| `community_id` | TEXT | Yes | FK | - |
| `unit_id` | TEXT | Yes | FK | - |
| `request_id` | TEXT | Yes | FK | - |
| `deployment_id` | TEXT | Yes | FK | - |
| `allocation_run_id` | TEXT | Yes | FK | - |
| `forecast_run_id` | TEXT | Yes | FK | - |
| `assessment_id` | TEXT | Yes | FK | - |
| `assignment_id` | TEXT | Yes | FK | - |
| `priority` | TEXT | No | - | - |
| `previous_state_json` | TEXT | Yes | - | - |
| `new_state_json` | TEXT | Yes | - | - |
| `event_description` | TEXT | No | - | - |
| `occurred_at` | TEXT | No | - | - |
| `recorded_at` | TEXT | No | - | - |
| `processed_at` | TEXT | Yes | - | - |
| `processing_status` | TEXT | No | - | - |
| `resolution_message` | TEXT | Yes | - | - |

**Primary key:** `event_id`.

**Foreign-key relationships:**

- `(assignment_id)` references `assignments(assignment_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(assessment_id)` references `equity_assessments(assessment_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(forecast_run_id)` references `forecast_runs(forecast_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(allocation_run_id)` references `allocation_runs(allocation_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(deployment_id)` references `deployment_schedules(deployment_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(request_id)` references `service_requests(request_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(unit_id)` references `mobile_units(unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E16 - `oversight_decisions`

**Purpose:** Human review, approval, rejection, override, deferral and escalation.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `oversight_decision_id` | TEXT | No | PK (1) | - |
| `assignment_id` | TEXT | Yes | FK | - |
| `deployment_id` | TEXT | Yes | FK | - |
| `event_id` | TEXT | Yes | FK | - |
| `reviewer_id` | TEXT | No | - | - |
| `reviewer_role` | TEXT | No | - | - |
| `decision_type` | TEXT | No | - | - |
| `override_unit_id` | TEXT | Yes | FK | - |
| `decision_reason` | TEXT | No | - | - |
| `previous_state_json` | TEXT | No | - | - |
| `resulting_state_json` | TEXT | No | - | - |
| `decided_at` | TEXT | No | - | - |

**Primary key:** `oversight_decision_id`.

**Foreign-key relationships:**

- `(override_unit_id)` references `mobile_units(unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(event_id)` references `operational_events(event_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(deployment_id)` references `deployment_schedules(deployment_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(assignment_id)` references `assignments(assignment_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E17 - `audit_logs`

**Purpose:** Operational accountability, correlated actions and decision metadata.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `audit_id` | TEXT | No | PK (1) | - |
| `correlation_id` | TEXT | No | - | - |
| `action_type` | TEXT | No | - | - |
| `actor_type` | TEXT | No | - | - |
| `actor_id` | TEXT | No | - | - |
| `entity_type` | TEXT | No | - | - |
| `entity_id` | TEXT | No | - | - |
| `outcome` | TEXT | No | - | - |
| `input_snapshot_json` | TEXT | No | - | - |
| `previous_state_json` | TEXT | Yes | - | - |
| `resulting_state_json` | TEXT | Yes | - | - |
| `configuration_fingerprint` | TEXT | Yes | - | - |
| `message` | TEXT | No | - | - |
| `created_at` | TEXT | No | - | - |

**Primary key:** `audit_id`.

**Foreign-key relationships:**

- No conventional foreign-key relationships.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E18 - `allocation_equity_assessments`

**Purpose:** Exact equity assessments used by allocation executions.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `allocation_run_id` | TEXT | No | PK (1), FK | - |
| `community_id` | TEXT | No | PK (2), FK | - |
| `assessment_id` | TEXT | No | FK | - |

**Primary key:** `allocation_run_id`, `community_id`.

**Foreign-key relationships:**

- `(assessment_id, community_id)` references `equity_assessments(assessment_id, community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(community_id)` references `communities(community_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(allocation_run_id)` references `allocation_runs(allocation_run_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E19 - `deployment_assignments`

**Purpose:** Current and historical deployment-assignment relationships.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `deployment_id` | TEXT | No | PK (1), FK | - |
| `assignment_id` | TEXT | No | PK (2), FK | - |
| `linked_at` | TEXT | No | - | - |

**Primary key:** `deployment_id`, `assignment_id`.

**Foreign-key relationships:**

- `(assignment_id)` references `assignments(assignment_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.
- `(deployment_id)` references `deployment_schedules(deployment_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

#### E20 - `schema_migrations`

**Purpose:** Applied schema version and migration checksum metadata.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `version` | INTEGER | No | PK (1) | - |
| `migration_name` | TEXT | No | - | - |
| `migration_checksum` | TEXT | No | - | - |
| `applied_at` | TEXT | No | - | - |

**Primary key:** `version`.

**Foreign-key relationships:**

- No conventional foreign-key relationships.

**Additional uniqueness constraints:**

- UNIQUE: `(migration_name)`.

#### E21 - `unit_capacity_periods`

**Purpose:** Period-specific unit capacity reservation and consumption accounting.

| Column | SQLite type | Nullable | Key role | Default |
|---|---|---|---|---|
| `unit_id` | TEXT | No | PK (1), FK | - |
| `period_date` | TEXT | No | PK (2) | - |
| `total_capacity` | INTEGER | No | - | - |
| `reserved_capacity` | INTEGER | No | - | `0` |
| `consumed_capacity` | INTEGER | No | - | `0` |
| `created_at` | TEXT | No | - | - |
| `updated_at` | TEXT | No | - | - |

**Primary key:** `unit_id`, `period_date`.

**Foreign-key relationships:**

- `(unit_id)` references `mobile_units(unit_id)`; ON UPDATE RESTRICT; ON DELETE RESTRICT.

**Additional uniqueness constraints:**

- No additional uniqueness constraints.

## 7. Constraints and indexes

### 7.1 Implemented and structurally verified constraints

| Mechanism | Verified implementation |
|---|---|
| STRICT table definitions | 21 tables |
| Primary keys | 21 |
| Foreign-key relationships | 47 |
| Composite foreign keys | 5 |
| Mandatory columns | 149 |
| Nullable columns | 44 |
| Additional required uniqueness constraints | 7 |
| Capacity accounting defaults | 3 |
| Referential update policy | RESTRICT |
| Referential deletion policy | RESTRICT |
| Record-level CHECK constraints | Implemented and selectively tested |
| Audit action vocabulary | 33 controlled values |
| Audit entity vocabulary | 23 controlled values |
| Audit actor vocabulary | 4 controlled values |
| Audit outcome vocabulary | 4 controlled values |

Existing constraints validate numerical ranges, dates, UTC
timestamps, controlled vocabularies, JSON object structure,
SHA256 fingerprints, authorization metadata and selected
entity-specific relationships.

Foreign-key enforcement must be enabled on every database connection.

### 7.2 Verified negative constraint coverage

| Category | Passed tests |
|---|---:|
| CHECK | 46 |
| FOREIGN KEY | 7 |
| NOT NULL | 1 |
| PRIMARY KEY | 2 |
| RESTRICT | 2 |
| STRICT DATATYPE | 1 |
| UNIQUE | 2 |
| Total | 61 |

All 61 targeted invalid operations were rejected using the
expected SQLite extended constraint error codes.

All 27 original control records were preserved after each test
through isolated savepoint rollback.

These results establish targeted constraint behavior, not
exhaustive correctness of every possible database operation.

### 7.3 Implemented indexes and cross-table integrity

#### Query-supporting indexes

The approved 37 ordinary indexes supplement 27 automatic indexes.
Nonpartial leading-prefix FK coverage increased from 8/47 to 42/47;
the five remaining relationships still have foreign-key constraints.
The controlled experiments used 62,800 records per configuration.
Canonical query-result and query-plan equivalence: 61/61 each;
index utilization: 37/37; combined scans: 48 to 1; sorts: 19 to 0.
Full versus reduced index configuration: combined read latency
reduction 10.38%, storage increase 3.47%, and write latency increases
6.41% and 2.65% for the two tested workloads. These are descriptive
measurements on synthetic workloads, not production guarantees.

#### Active-assignment uniqueness (UI-01 / IE-03)

```sql
CREATE UNIQUE INDEX uq_assignments_active_request
ON assignments (request_id)
WHERE status IN ('confirmed', 'in_progress');
```

At most one active assignment per request is permitted. Historical
records can coexist. Initial experiments: 83/83 PASS; canonical
behavioral regression: 219/219 PASS; controlled file-backed transaction
tests: 4/4 PASS; durable recovery: PASS.

#### Cross-table integrity

72 triggers implement selected database-level protections IE-04–IE-15:
active deployment schedule overlap; assignment and deployment predecessor
cycles; append-only audit, oversight and migration history; finalized
computational records; forecast horizons and execution states; usable
allocation solver outcomes; assignment-recommendation and deployment-
assignment relationships; selected event references and reverse checks.
The initial 70-trigger implementation passed targeted smoke tests.
Integrated validation exposed an allocation-to-forecast reverse-reference
gap affecting events. Two additional triggers corrected it; integrated
validation reported 30/30 PASS, including reproduction of the original gap.
These checks do not replace operational lifecycle or authorization policy.

### 7.4 Pending transactional and operational enforcement

The following requirements also require application-level
transactional services and subsequent policy implementation:

- Atomic assignment authorization and capacity reservation.
- Capacity consumption, cancellation and release.
- Capacity-period initialization and transitions.
- Synchronization of unit remaining capacity.
- Recommendation capacity-budget enforcement.
- Atomic assignment and deployment rescheduling.
- Event-processing idempotency.
- Human-review and authorization validation.
- Atomic success-audit recording.
- Failure auditing after transaction rollback.

Exact equity scoring and conditional autonomy policies remain
deferred to Steps 5.8 and 5.9 respectively.

Database connections must enable `foreign_keys` and `recursive_triggers`.
Persistence services must use explicit transactions and avoid destructive
replacement of historical records. Routine simulation transaction services implemented in Step 5.6.7; full operational policies remain pending.

## 8. Initialization and dataset import

`scripts/initialize_database.py` validates five source CSVs and imports 37,059 baseline records: 20 communities, 5 service categories, 36,500 historical observations, 10 units, 24 normalized capabilities, 100 requests and 400 travel pairs. Boolean community flags are converted to SQLite integers. Ten capacity periods begin on 2026-01-01; nominal capacity is 330 and initially available capacity is 275. One migration and one audit record bring the initial total to 37,071. The actual local import, integrity checks and durable reopen passed. Runtime file: `db/runtime/mobile_health.sqlite3`; initialization refuses overwrite.

## 9. Transaction management

`backend/database.py` resolves the database relative to the package and provides explicit connections and BEGIN IMMEDIATE transactions. Foreign keys and recursive triggers are enabled, busy timeout is 5000 ms, and writes require WAL and FULL synchronous mode. `backend/persistence.py` supports simulated human authorization of eligible full routine requests, reservation, consumption, completion, cancellation, unused capacity release and audit logging. Success audit and operational writes share a transaction; rejected or failed operations roll back before separate failure auditing. Urgent and crisis requests, autonomous authorization, daily capacity transitions and deployment-linked changes are not enabled by these services. Actor labels are not authenticated identities.

## 10. Schema versioning and migrations

Initial schema version 1 is registered in `schema_migrations` and SQLite user_version. The canonical schema is `db/schema.sql`. Later schema upgrades require explicit migrations; upgrade execution for future versions is not implemented.

## 11. Backup and recovery

`backend/recovery.py` implements SQLite backup and recovery with integrity verification and overwrite prevention. Controlled tests against an isolated database copy passed. Recovery restores to a new target, not silently over an existing runtime database. Backup-operation audit logging and production recovery drills remain pending.

## 12. Privacy and safety

- No confidential patient records.
- No direct patient identifiers.
- No clinical diagnosis, treatment or medical triage.
- No real-world emergency dispatch.
- Conditional autonomous coordination remains subject
  to approved operational constraints and human oversight.
- Equity methodology remains deferred to Stage 5.8.
- Autonomy and oversight policies remain deferred to Stage 5.9.


## 13. Compatibility tests and verified results

### 13.1 Previously completed verification

- Python 3.12.5.
- SQLite 3.45.3.
- SQLite in-memory table creation, insertion and retrieval.
- Stage 5.5 data validation and reproducibility.
- Poisson regression and CP-SAT compatibility tests.

### 13.2 SQLite runtime capabilities (5.6.2.1)

| Test | Actual result |
| --- | --- |
| Python environment | PASS |
| SQLite runtime | PASS |
| Foreign key support | Available |
| Trigger support | Available |
| Thread safety level | 3 |
| Default foreign key enforcement | Disabled |
| Explicit foreign key enforcement | PASS |
| STRICT table creation | PASS |
| Parameterized insertion | PASS |
| Record retrieval | PASS |
| Exit code | 0 |

STRICT table support is verified. Its use in the operational
schema will be finalized during relational schema design.

### 13.3 File-backed persistence (5.6.2.2)

| Test | Actual result |
| --- | --- |
| Temporary database creation | PASS |
| Database size | 12288 bytes |
| Committed records | 3 |
| Writer process termination | PASS |
| Independent reader process retrieval | PASS |
| Exact record equality | 3/3 PASS |
| Database integrity | PASS |
| Temporary database cleanup | PASS |
| Exit code | 0 |

Retrieved records:

- U001, 40, available
- U002, 35, available
- U003, 30, maintenance

The test establishes committed-data persistence across
independent Python processes.

### 13.4 Transaction and rollback verification (5.6.2.3)

| Test | Actual result |
| --- | --- |
| Successful assignment | PASS |
| Initial unit capacity | 10 |
| Assigned capacity | 4 |
| Final remaining capacity | 6 |
| Insufficient capacity rejection | PASS |
| Duplicate assignment prevention | PASS |
| Transaction rollback | PASS |
| Invalid foreign key rejection | PASS |
| Database integrity | PASS |
| Foreign key integrity | PASS |
| Exit code | 0 |

Failed transactions preserved the previously committed
assignment and capacity state.

### 13.5 Database connection policy (5.6.2.4)

| Test | Actual result |
| --- | --- |
| Foreign key setting | 1 |
| Journal mode | wal |
| Synchronous setting | 2 (FULL) |
| Busy timeout | 5000 milliseconds |
| Independent connection configuration | PASS |
| Reopened connection configuration | PASS |
| Named-column retrieval | PASS |
| Explicit transactions | PASS |
| Uncommitted write isolation | PASS |
| Rollback state preservation | PASS |
| Database integrity | PASS |
| Temporary database cleanup | PASS |
| Exit code | 0 |

### 13.6 Storage location and ownership (5.6.2.5)

| Test | Actual result |
| --- | --- |
| Database directories | 3/3 PASS |
| Runtime file exclusions | 4/4 PASS |
| Schema and migration eligibility | 2/2 PASS |
| Database path consistency | 4/4 PASS |
| Runtime storage boundary | PASS |
| Baseline dataset separation | PASS |
| Working directory restoration | PASS |
| Runtime database created | No |
| Exit code | 0 |

### 13.7 Remaining verification

The populated database and reusable persistence modules are verified at the database layer. Remaining application-level verification includes FastAPI endpoints and frontend integration, full operational workflows, all-record application restart acceptance, daily capacity transitions, future schema migrations and integrated application validation.

### Relational schema implementation and structural verification

The following results were verified from actual terminal
execution during Step 5.6.4.

#### Consolidated structural verification

| Verification | Result |
|---|---|
| Exact physical table inventory | 21/21 PASS |
| Exact column definitions | 193/193 PASS |
| Primary keys | 21/21 PASS |
| STRICT tables | 21/21 PASS |
| Foreign-key relationships | 47/47 PASS |
| Composite foreign keys | 5/5 PASS |
| Required uniqueness constraints | 7/7 PASS |
| Capacity accounting defaults | 3/3 PASS |
| Audit vocabularies | PASS |
| Empty-database integrity | PASS |

The initial consolidated verification encountered an audit
column specification mismatch. Independent diagnostic
verification confirmed the audit schema matched all 14 approved
column definitions.

A revised consolidated verifier subsequently passed all checks
without changing the SQL schema. The precise cause of the
original mismatch was not established.

#### Populated structural verification

| Substep | Verification | Result |
|---|---|---|
| 5.6.4.9.1 | Baseline fixture insertion | 20 records; 7 tables; PASS |
| 5.6.4.9.2 | Prediction and equity fixtures | 16 records; 5 tables; PASS |
| 5.6.4.9.3 | Allocation and assignment fixtures | 30 records; 12 tables; PASS |
| 5.6.4.9.4 | Deployment and event fixtures | 32 records; 16 tables; PASS |
| 5.6.4.9.5 | Oversight, audit and migration fixtures | 29 records; 12 tables; PASS |
| 5.6.4.9.6 | Existing constraint rejection tests | 61/61 PASS |
| 5.6.4.9.7 | Integrated populated relational verification | 21 records; 21 tables; PASS |

Each test used an independent temporary in-memory database.
Record counts across these experiments must not be interpreted
as unique persistent application records.

#### Negative constraint verification

- Valid control tables: 21/21 PASS.
- Valid control records: 27/27 PASS.
- Invalid operations rejected: 61/61 PASS.
- Expected SQLite error-code checks: 61/61 PASS.
- Post-test fixture state preservation: 61/61 PASS.
- Invalid operations accepted: 0.
- Final populated database integrity: PASS.

#### Integrated relational verification

The final integrated test populated all 21 tables simultaneously
using a connected synthetic workflow.

Verified computational trace:

Community and historical demand -> forecast -> equity
assessment -> allocation execution -> recommendation.

Verified operational trace:

Service request -> capable mobile unit -> assignment ->
deployment -> operational event -> human oversight -> audit.

Additional verified results:

- Capacity accounting consistency: PASS.
- Travel relationship consistency: PASS.
- Integrated event references: 8/8 PASS.
- Reproducibility fingerprint checks: 5/5 PASS.
- Integrated chronology: PASS.
- Human oversight and audit traceability: PASS.
- Exact record recovery: 21/21 PASS.
- Populated foreign-key integrity: PASS.
- Schema artifact unchanged: PASS.
- Runtime directory empty: PASS.

These are structural and fixture-consistency tests. No actual
forecasting, optimization, human authorization, autonomous
coordination, deployment, event processing or migration execution
was performed by these tests.

The tested schema artifact is db/schema.sql, with SHA256:
656ab1ffd6a01c7f55a707977d501211110840a87e80d3992515500133f9fe1f.

### Consolidated index and integrity verification

| Verification | Result |
|---|---|
| Query-supporting indexes | 37 implemented |
| Nonpartial FK leading-prefix coverage | 42/47 |
| Canonical query results and plans | 61/61 PASS each |
| Candidate index utilization | 37/37 PASS |
| Partial unique index experiments | 83/83 PASS |
| Canonical behavioral regression | 219/219 PASS |
| Controlled transaction tests | 4/4 PASS |
| Durable transaction recovery | PASS |
| Integrity triggers | 72 implemented |
| Integrated validation | 30/30 PASS |
| Populated relational integrity | 21/21 tables PASS |

Permanent evidence: 12 JSON reports in `docs/evidence/database-index-evaluation/`
and `docs/evidence/database-integrity/`, including
`docs/evidence/database-integrity/integrated_integrity_report.json`
(SHA256 `812cc2b22e64b2384abf8d6c6eb7788a345381ce8cca4edf37dc89ca7391c5b0`).
Current schema SHA256: `908f45e93457aa1cbf703b0b3b5e266446ff987c043eef7c1ee8c4162223c018`.

Tests establish selected relational invariants, not model accuracy,
optimization optimality, real-world clinical validity or complete application correctness.

## 14. Limitations and completion status

### 14.1 Verified database preparation progress

| Step | Activity | Status |
|---|---|---|
| 5.6.1 | Database requirements and storage boundaries | Complete |
| 5.6.2 | Database technology and architecture | Complete |
| 5.6.3 | Entity identification and relationships | Complete |
| 5.6.4.1-5.6.4.7 | Relational design and dependency approval | Complete |
| 5.6.4.8 | Consolidated SQL implementation | Complete |
| 5.6.4.9 | Structural verification | Complete |
| 5.6.4.10 | Relational schema documentation | Complete |
| 5.6.5 | Constraints, indexes and cross-table integrity | Complete |
| 5.6.6 | Dataset import and initialization | Complete |
| 5.6.7 | Transaction management and persistence | Complete |
| 5.6.8 | Database compatibility testing | Complete |
| 5.6.9 | Documentation and Git checkpoint | Documentation complete; Git verification pending |

### 14.2 Verified implementation checkpoint

- 21 STRICT tables, 193 columns, 47 foreign-key relationships, 65 indexes and 72 triggers.
- Previous schema, index and integrity evidence retained (12 JSON reports).
- 37,059 baseline records; 37,071 total initialized records.
- Schema migration version 1; durable reopen and integrity checks passed.
- Six persistence integration test groups passed locally in 5.144 seconds; tests used isolated copies.
- Read-only backend compatibility check passed in Step 5.6.8.
- Git checkpoint pending external verification.

### 14.3 Remaining limitations

The implemented schema establishes relational representation
and selected database-level constraints. It does not by itself
establish complete application correctness.

Full operational policy enforcement, future migration execution, production recovery drills and API integration remain pending.
Controlled contention tests are not production workload stress tests.

The original baseline dataset contains public aggregate
community attributes and synthetic operational data.

Synthetic access-gap values, healthcare demand, optimization
fixtures and equity scores must not be interpreted as validated
real-world healthcare findings.

The equity methodology remains pending Step 5.8.

Conditional autonomy and human-authorization policies remain
pending Step 5.9.

Autonomous authorization remains disabled.

The application is a research and educational simulation.
No real-world clinical decision-making, emergency triage,
patient-identifiable data processing or operational dispatch
is authorized.

### 14.4 Documentation reconciliation

The canonical physical schema is documented in Section 6.
Implemented constraints and pending enforcement are
distinguished in Section 7.

Earlier conceptual descriptions should be interpreted as
historical design checkpoints where they differ from the
finalized physical schema.

Architecture and requirements documentation will be reconciled
during the final database documentation and Git checkpoint.

All approved database requirements remain in force.


### Stage 5.6 database readiness checkpoint

Database-layer preparation is complete; this does not establish full application correctness or clinical validity. Stage 12 and Stage 20 use the same file-backed SQLite foundation. See Sections 8–11 for implemented services and remaining limitations.
