-- Mobile Health Coordination
-- Relational schema version 1
-- Stage 5.6.4: Incremental schema implementation
-- SQLite STRICT tables
-- Foreign key enforcement is configured by the backend.

-- ============================================================
-- E01: Communities
-- ============================================================

CREATE TABLE communities (
    community_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(community_id)) > 0),

    geoid TEXT UNIQUE
        CHECK (
            geoid IS NULL OR (
                length(geoid) = 11
                AND geoid NOT GLOB '*[^0-9]*'
            )
        ),

    community_name TEXT NOT NULL
        CHECK (length(trim(community_name)) > 0),

    state TEXT NOT NULL
        CHECK (length(trim(state)) > 0),

    county TEXT NOT NULL
        CHECK (length(trim(county)) > 0),

    population INTEGER NOT NULL
        CHECK (population > 0),

    vulnerability_index REAL NOT NULL
        CHECK (vulnerability_index BETWEEN 0 AND 1),

    access_gap REAL NOT NULL
        CHECK (access_gap BETWEEN 0 AND 1),

    latitude REAL NOT NULL
        CHECK (latitude BETWEEN -90 AND 90),

    longitude REAL NOT NULL
        CHECK (longitude BETWEEN -180 AND 180),

    data_source TEXT NOT NULL,
    population_source TEXT NOT NULL,
    vulnerability_source TEXT NOT NULL,
    access_gap_source TEXT NOT NULL,
    location_source TEXT NOT NULL,

    population_source_year INTEGER,
    vulnerability_source_year INTEGER,
    access_gap_source_year INTEGER,

    is_synthetic INTEGER NOT NULL
        CHECK (is_synthetic IN (0, 1)),

    CHECK (
        population_source_year IS NULL
        OR population_source_year BETWEEN 1900 AND 9999
    ),

    CHECK (
        vulnerability_source_year IS NULL
        OR vulnerability_source_year BETWEEN 1900 AND 9999
    ),

    CHECK (
        access_gap_source_year IS NULL
        OR access_gap_source_year BETWEEN 1900 AND 9999
    )
) STRICT;


-- ============================================================
-- E02: Service categories
-- ============================================================

CREATE TABLE service_categories (
    service_type TEXT PRIMARY KEY NOT NULL
        CHECK (
            service_type IN (
                'general_health',
                'preventive_screening',
                'vaccination',
                'mental_health_support',
                'crisis_support'
            )
        )
) STRICT;


-- ============================================================
-- E03: Historical demand
-- ============================================================

CREATE TABLE historical_demand (
    community_id TEXT NOT NULL,

    date TEXT NOT NULL
        CHECK (
            length(date) = 10
            AND date(date, '+0 days') IS NOT NULL
            AND date(date, '+0 days') = date
        ),

    service_type TEXT NOT NULL,

    request_count INTEGER NOT NULL
        CHECK (request_count >= 0),

    PRIMARY KEY (
        community_id,
        date,
        service_type
    ),

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (service_type)
        REFERENCES service_categories(service_type)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E04: Mobile units
-- ============================================================

CREATE TABLE mobile_units (
    unit_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(unit_id)) > 0),

    unit_name TEXT NOT NULL
        CHECK (length(trim(unit_name)) > 0),

    community_id TEXT NOT NULL,

    capacity INTEGER NOT NULL
        CHECK (capacity > 0),

    remaining_capacity INTEGER NOT NULL
        CHECK (remaining_capacity >= 0),

    status TEXT NOT NULL
        CHECK (
            status IN (
                'available',
                'deployed',
                'maintenance',
                'unavailable'
            )
        ),

    CHECK (remaining_capacity <= capacity),

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E05: Unit capabilities
-- ============================================================

CREATE TABLE unit_capabilities (
    unit_id TEXT NOT NULL,
    service_type TEXT NOT NULL,

    PRIMARY KEY (unit_id, service_type),

    FOREIGN KEY (unit_id)
        REFERENCES mobile_units(unit_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (service_type)
        REFERENCES service_categories(service_type)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E06: Service requests
-- ============================================================

CREATE TABLE service_requests (
    request_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(request_id)) > 0),

    community_id TEXT NOT NULL,
    service_type TEXT NOT NULL,

    requested_capacity INTEGER NOT NULL
        CHECK (requested_capacity > 0),

    priority TEXT NOT NULL
        CHECK (
            priority IN (
                'routine',
                'urgent',
                'crisis'
            )
        ),

    created_at TEXT NOT NULL
        CHECK (
            length(created_at) = 20
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                created_at,
                '+0 seconds'
            ) IS NOT NULL
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                created_at,
                '+0 seconds'
            ) = created_at
        ),

    status TEXT NOT NULL
        CHECK (
            status IN (
                'pending',
                'assigned',
                'review',
                'completed',
                'cancelled'
            )
        ),

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (service_type)
        REFERENCES service_categories(service_type)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E07: Travel matrix
-- ============================================================

CREATE TABLE travel_matrix (
    origin_id TEXT NOT NULL,
    destination_id TEXT NOT NULL,

    travel_minutes INTEGER NOT NULL
        CHECK (travel_minutes >= 0),

    PRIMARY KEY (
        origin_id,
        destination_id
    ),

    CHECK (
        (origin_id = destination_id AND travel_minutes = 0)
        OR
        (origin_id <> destination_id AND travel_minutes > 0)
    ),

    FOREIGN KEY (origin_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (destination_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E21: Unit capacity periods
-- ============================================================

CREATE TABLE unit_capacity_periods (
    unit_id TEXT NOT NULL,

    period_date TEXT NOT NULL
        CHECK (
            length(period_date) = 10
            AND date(period_date, '+0 days') IS NOT NULL
            AND date(period_date, '+0 days') = period_date
        ),

    total_capacity INTEGER NOT NULL
        CHECK (total_capacity > 0),

    reserved_capacity INTEGER NOT NULL DEFAULT 0
        CHECK (reserved_capacity >= 0),

    consumed_capacity INTEGER NOT NULL DEFAULT 0
        CHECK (consumed_capacity >= 0),

    created_at TEXT NOT NULL
        CHECK (
            length(created_at) = 20
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                created_at,
                '+0 seconds'
            ) IS NOT NULL
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                created_at,
                '+0 seconds'
            ) = created_at
        ),

    updated_at TEXT NOT NULL
        CHECK (
            length(updated_at) = 20
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                updated_at,
                '+0 seconds'
            ) IS NOT NULL
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                updated_at,
                '+0 seconds'
            ) = updated_at
        ),

    PRIMARY KEY (
        unit_id,
        period_date
    ),

    CHECK (
        reserved_capacity <= total_capacity
        AND consumed_capacity <=
            total_capacity - reserved_capacity
    ),

    CHECK (updated_at >= created_at),

    FOREIGN KEY (unit_id)
        REFERENCES mobile_units(unit_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E08: Forecast runs
-- ============================================================

CREATE TABLE forecast_runs (
    forecast_run_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(forecast_run_id)) > 0),

    model_name TEXT NOT NULL
        CHECK (length(trim(model_name)) > 0),

    model_version TEXT NOT NULL
        CHECK (length(trim(model_version)) > 0),

    training_start_date TEXT NOT NULL
        CHECK (length(training_start_date) = 10
        AND date(training_start_date, '+0 days') IS NOT NULL
        AND date(training_start_date, '+0 days') = training_start_date),

    training_end_date TEXT NOT NULL
        CHECK (length(training_end_date) = 10
        AND date(training_end_date, '+0 days') IS NOT NULL
        AND date(training_end_date, '+0 days') = training_end_date),

    forecast_start_date TEXT NOT NULL
        CHECK (length(forecast_start_date) = 10
        AND date(forecast_start_date, '+0 days') IS NOT NULL
        AND date(forecast_start_date, '+0 days') = forecast_start_date),

    forecast_end_date TEXT NOT NULL
        CHECK (length(forecast_end_date) = 10
        AND date(forecast_end_date, '+0 days') IS NOT NULL
        AND date(forecast_end_date, '+0 days') = forecast_end_date),

    input_fingerprint TEXT NOT NULL
        CHECK (length(input_fingerprint) = 64
        AND input_fingerprint NOT GLOB '*[^0-9a-f]*'),

    input_snapshot_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(input_snapshot_json) = 1
            THEN json_type(input_snapshot_json) = 'object'
            ELSE 0
        END),

    model_parameters_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(model_parameters_json) = 1
            THEN json_type(model_parameters_json) = 'object'
            ELSE 0
        END),

    evaluation_metrics_json TEXT
        CHECK (
            evaluation_metrics_json IS NULL
            OR (CASE
            WHEN json_valid(evaluation_metrics_json) = 1
            THEN json_type(evaluation_metrics_json) = 'object'
            ELSE 0
        END)
        ),

    created_at TEXT NOT NULL
        CHECK (length(created_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) = created_at),

    completed_at TEXT
        CHECK (
            completed_at IS NULL
            OR (length(completed_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            completed_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            completed_at,
            '+0 seconds'
        ) = completed_at)
        ),

    status TEXT NOT NULL
        CHECK (
            status IN (
                'pending',
                'running',
                'completed',
                'failed'
            )
        ),

    error_message TEXT,

    CHECK (training_start_date <= training_end_date),
    CHECK (forecast_start_date <= forecast_end_date),
    CHECK (training_end_date < forecast_start_date),

    CHECK (
        completed_at IS NULL
        OR completed_at >= created_at
    ),

    CHECK (
        (
            status IN ('completed', 'failed')
            AND completed_at IS NOT NULL
        )
        OR
        (
            status IN ('pending', 'running')
            AND completed_at IS NULL
        )
    ),

    CHECK (
        status <> 'failed'
        OR (
            error_message IS NOT NULL
            AND length(trim(error_message)) > 0
        )
    )
) STRICT;


-- ============================================================
-- E09: Demand forecasts
-- ============================================================

CREATE TABLE demand_forecasts (
    forecast_run_id TEXT NOT NULL,

    community_id TEXT NOT NULL,

    forecast_date TEXT NOT NULL
        CHECK (length(forecast_date) = 10
        AND date(forecast_date, '+0 days') IS NOT NULL
        AND date(forecast_date, '+0 days') = forecast_date),

    service_type TEXT NOT NULL,

    predicted_demand REAL NOT NULL
        CHECK (
            predicted_demand >= 0
            AND (predicted_demand BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308)
        ),

    PRIMARY KEY (
        forecast_run_id,
        community_id,
        forecast_date,
        service_type
    ),

    FOREIGN KEY (forecast_run_id)
        REFERENCES forecast_runs(forecast_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (service_type)
        REFERENCES service_categories(service_type)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E10: Equity assessments
-- ============================================================

CREATE TABLE equity_assessments (
    assessment_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(assessment_id)) > 0),

    community_id TEXT NOT NULL,

    forecast_run_id TEXT,

    vulnerability_index REAL NOT NULL
        CHECK (vulnerability_index BETWEEN 0 AND 1),

    access_gap REAL NOT NULL
        CHECK (access_gap BETWEEN 0 AND 1),

    population INTEGER NOT NULL
        CHECK (population > 0),

    equity_score REAL NOT NULL
        CHECK (equity_score BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308),

    methodology_version TEXT NOT NULL
        CHECK (length(trim(methodology_version)) > 0),

    parameters_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(parameters_json) = 1
            THEN json_type(parameters_json) = 'object'
            ELSE 0
        END),

    assessment_inputs_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(assessment_inputs_json) = 1
            THEN json_type(assessment_inputs_json) = 'object'
            ELSE 0
        END),

    created_at TEXT NOT NULL
        CHECK (length(created_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) = created_at),

    UNIQUE (
        assessment_id,
        community_id
    ),

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (forecast_run_id)
        REFERENCES forecast_runs(forecast_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E11: Allocation runs
-- ============================================================

CREATE TABLE allocation_runs (
    allocation_run_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(allocation_run_id)) > 0),

    forecast_run_id TEXT,

    solver_name TEXT NOT NULL
        CHECK (length(trim(solver_name)) > 0),

    solver_version TEXT NOT NULL
        CHECK (length(trim(solver_version)) > 0),

    planning_date TEXT NOT NULL
        CHECK (length(planning_date) = 10
        AND date(planning_date, '+0 days') IS NOT NULL
        AND date(planning_date, '+0 days') = planning_date),

    input_fingerprint TEXT NOT NULL
        CHECK (length(input_fingerprint) = 64
        AND input_fingerprint NOT GLOB '*[^0-9a-f]*'),

    configuration_fingerprint TEXT NOT NULL
        CHECK (length(configuration_fingerprint) = 64
        AND configuration_fingerprint NOT GLOB '*[^0-9a-f]*'),

    input_snapshot_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(input_snapshot_json) = 1
            THEN json_type(input_snapshot_json) = 'object'
            ELSE 0
        END),

    configuration_snapshot_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(configuration_snapshot_json) = 1
            THEN json_type(configuration_snapshot_json) = 'object'
            ELSE 0
        END),

    solver_parameters_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(solver_parameters_json) = 1
            THEN json_type(solver_parameters_json) = 'object'
            ELSE 0
        END),

    objective_value REAL
        CHECK (
            objective_value IS NULL
            OR (objective_value BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308)
        ),

    objective_bound REAL
        CHECK (
            objective_bound IS NULL
            OR (objective_bound BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308)
        ),

    solver_status TEXT
        CHECK (
            solver_status IS NULL
            OR solver_status IN (
                'OPTIMAL',
                'FEASIBLE',
                'INFEASIBLE',
                'MODEL_INVALID',
                'UNKNOWN'
            )
        ),

    execution_time_seconds REAL
        CHECK (
            execution_time_seconds IS NULL
            OR (
                execution_time_seconds >= 0
                AND (execution_time_seconds BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308)
            )
        ),

    created_at TEXT NOT NULL
        CHECK (length(created_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) = created_at),

    completed_at TEXT
        CHECK (
            completed_at IS NULL
            OR (length(completed_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            completed_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            completed_at,
            '+0 seconds'
        ) = completed_at)
        ),

    status TEXT NOT NULL
        CHECK (
            status IN (
                'pending',
                'running',
                'completed',
                'failed'
            )
        ),

    error_message TEXT,

    CHECK (
        completed_at IS NULL
        OR completed_at >= created_at
    ),

    CHECK (
        (
            status IN ('completed', 'failed')
            AND completed_at IS NOT NULL
        )
        OR
        (
            status IN ('pending', 'running')
            AND completed_at IS NULL
        )
    ),

    CHECK (
        status <> 'completed'
        OR solver_status IS NOT NULL
    ),

    CHECK (
        status <> 'failed'
        OR (
            error_message IS NOT NULL
            AND length(trim(error_message)) > 0
        )
    ),

    FOREIGN KEY (forecast_run_id)
        REFERENCES forecast_runs(forecast_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E12: Allocation results
-- ============================================================

CREATE TABLE allocation_results (
    allocation_result_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(allocation_result_id)) > 0),

    allocation_run_id TEXT NOT NULL,
    community_id TEXT NOT NULL,
    unit_id TEXT NOT NULL,
    service_type TEXT NOT NULL,

    allocated_capacity INTEGER NOT NULL
        CHECK (allocated_capacity > 0),

    estimated_travel_minutes INTEGER NOT NULL
        CHECK (estimated_travel_minutes >= 0),

    explanation_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(explanation_json) = 1
            THEN json_type(explanation_json) = 'object'
            ELSE 0
        END),

    UNIQUE (
        allocation_run_id,
        community_id,
        unit_id,
        service_type
    ),

    UNIQUE (
        allocation_result_id,
        unit_id
    ),

    FOREIGN KEY (allocation_run_id)
        REFERENCES allocation_runs(allocation_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (unit_id)
        REFERENCES mobile_units(unit_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (service_type)
        REFERENCES service_categories(service_type)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E18: Allocation equity assessments
-- ============================================================

CREATE TABLE allocation_equity_assessments (
    allocation_run_id TEXT NOT NULL,
    community_id TEXT NOT NULL,
    assessment_id TEXT NOT NULL,

    PRIMARY KEY (
        allocation_run_id,
        community_id
    ),

    FOREIGN KEY (allocation_run_id)
        REFERENCES allocation_runs(allocation_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (
        assessment_id,
        community_id
    )
        REFERENCES equity_assessments(
            assessment_id,
            community_id
        )
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E13: Assignments
-- ============================================================

CREATE TABLE assignments (
    assignment_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(assignment_id)) > 0),

    request_id TEXT NOT NULL,
    unit_id TEXT NOT NULL,
    allocation_result_id TEXT,
    previous_assignment_id TEXT,

    capacity_period_date TEXT NOT NULL
        CHECK (length(capacity_period_date) = 10
        AND date(capacity_period_date, '+0 days') IS NOT NULL
        AND date(capacity_period_date, '+0 days') = capacity_period_date),

    assigned_capacity INTEGER NOT NULL
        CHECK (assigned_capacity > 0),

    consumed_capacity INTEGER NOT NULL DEFAULT 0
        CHECK (consumed_capacity >= 0),

    status TEXT NOT NULL
        CHECK (
            status IN (
                'proposed',
                'pending_review',
                'confirmed',
                'in_progress',
                'completed',
                'rejected',
                'cancelled',
                'superseded'
            )
        ),

    authorization_source TEXT
        CHECK (
            authorization_source IS NULL
            OR authorization_source IN (
                'autonomous',
                'human'
            )
        ),

    decision_reason TEXT NOT NULL
        CHECK (length(trim(decision_reason)) > 0),

    created_at TEXT NOT NULL
        CHECK (length(created_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) = created_at),

    authorized_at TEXT
        CHECK (
            authorized_at IS NULL
            OR (length(authorized_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            authorized_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            authorized_at,
            '+0 seconds'
        ) = authorized_at)
        ),

    updated_at TEXT NOT NULL
        CHECK (length(updated_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            updated_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            updated_at,
            '+0 seconds'
        ) = updated_at),

    UNIQUE (
        assignment_id,
        request_id
    ),

    CHECK (consumed_capacity <= assigned_capacity),

    CHECK (
        previous_assignment_id IS NULL
        OR previous_assignment_id <> assignment_id
    ),

    CHECK (updated_at >= created_at),

    CHECK (
        authorized_at IS NULL
        OR (
            authorized_at >= created_at
            AND authorized_at <= updated_at
        )
    ),

    CHECK (
        (
            authorization_source IS NULL
            AND authorized_at IS NULL
        )
        OR
        (
            authorization_source IS NOT NULL
            AND authorized_at IS NOT NULL
        )
    ),

    CHECK (
        status NOT IN (
            'confirmed',
            'in_progress',
            'completed'
        )
        OR authorization_source IS NOT NULL
    ),

    CHECK (
        status NOT IN (
            'proposed',
            'pending_review',
            'rejected'
        )
        OR authorization_source IS NULL
    ),

    CHECK (
        consumed_capacity = 0
        OR authorization_source IS NOT NULL
    ),

    FOREIGN KEY (request_id)
        REFERENCES service_requests(request_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (unit_id)
        REFERENCES mobile_units(unit_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (
        allocation_result_id,
        unit_id
    )
        REFERENCES allocation_results(
            allocation_result_id,
            unit_id
        )
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (
        previous_assignment_id,
        request_id
    )
        REFERENCES assignments(
            assignment_id,
            request_id
        )
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (
        unit_id,
        capacity_period_date
    )
        REFERENCES unit_capacity_periods(
            unit_id,
            period_date
        )
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E14: Deployment schedules
-- ============================================================

CREATE TABLE deployment_schedules (
    deployment_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(deployment_id)) > 0),

    unit_id TEXT NOT NULL,
    origin_community_id TEXT NOT NULL,
    destination_community_id TEXT NOT NULL,

    allocation_run_id TEXT,
    previous_deployment_id TEXT,

    scheduled_start_at TEXT NOT NULL
        CHECK (length(scheduled_start_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            scheduled_start_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            scheduled_start_at,
            '+0 seconds'
        ) = scheduled_start_at),

    scheduled_end_at TEXT NOT NULL
        CHECK (length(scheduled_end_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            scheduled_end_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            scheduled_end_at,
            '+0 seconds'
        ) = scheduled_end_at),

    actual_start_at TEXT
        CHECK (
            actual_start_at IS NULL
            OR (length(actual_start_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            actual_start_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            actual_start_at,
            '+0 seconds'
        ) = actual_start_at)
        ),

    actual_end_at TEXT
        CHECK (
            actual_end_at IS NULL
            OR (length(actual_end_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            actual_end_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            actual_end_at,
            '+0 seconds'
        ) = actual_end_at)
        ),

    estimated_travel_minutes INTEGER NOT NULL
        CHECK (estimated_travel_minutes >= 0),

    status TEXT NOT NULL
        CHECK (
            status IN (
                'proposed',
                'pending_review',
                'scheduled',
                'in_transit',
                'in_service',
                'completed',
                'rejected',
                'cancelled',
                'superseded'
            )
        ),

    authorization_source TEXT
        CHECK (
            authorization_source IS NULL
            OR authorization_source IN (
                'autonomous',
                'human'
            )
        ),

    authorized_at TEXT
        CHECK (
            authorized_at IS NULL
            OR (length(authorized_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            authorized_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            authorized_at,
            '+0 seconds'
        ) = authorized_at)
        ),

    decision_reason TEXT NOT NULL
        CHECK (length(trim(decision_reason)) > 0),

    created_at TEXT NOT NULL
        CHECK (length(created_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) = created_at),

    updated_at TEXT NOT NULL
        CHECK (length(updated_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            updated_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            updated_at,
            '+0 seconds'
        ) = updated_at),

    UNIQUE (
        deployment_id,
        unit_id
    ),

    CHECK (
        scheduled_end_at > scheduled_start_at
    ),

    CHECK (
        actual_end_at IS NULL
        OR (
            actual_start_at IS NOT NULL
            AND actual_end_at >= actual_start_at
        )
    ),

    CHECK (
        previous_deployment_id IS NULL
        OR previous_deployment_id <> deployment_id
    ),

    CHECK (
        updated_at >= created_at
    ),

    CHECK (
        authorized_at IS NULL
        OR (
            authorized_at >= created_at
            AND authorized_at <= updated_at
        )
    ),

    CHECK (
        (
            authorization_source IS NULL
            AND authorized_at IS NULL
        )
        OR
        (
            authorization_source IS NOT NULL
            AND authorized_at IS NOT NULL
        )
    ),

    CHECK (
        status NOT IN (
            'scheduled',
            'in_transit',
            'in_service',
            'completed'
        )
        OR authorization_source IS NOT NULL
    ),

    CHECK (
        status NOT IN (
            'proposed',
            'pending_review',
            'rejected'
        )
        OR authorization_source IS NULL
    ),

    CHECK (
        actual_start_at IS NULL
        OR (
            authorized_at IS NOT NULL
            AND actual_start_at >= authorized_at
            AND actual_start_at <= updated_at
        )
    ),

    CHECK (
        actual_end_at IS NULL
        OR actual_end_at <= updated_at
    ),

    CHECK (
        status NOT IN (
            'in_transit',
            'in_service',
            'completed'
        )
        OR actual_start_at IS NOT NULL
    ),

    CHECK (
        status <> 'completed'
        OR actual_end_at IS NOT NULL
    ),

    FOREIGN KEY (unit_id)
        REFERENCES mobile_units(unit_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (origin_community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (destination_community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (allocation_run_id)
        REFERENCES allocation_runs(allocation_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (
        previous_deployment_id,
        unit_id
    )
        REFERENCES deployment_schedules(
            deployment_id,
            unit_id
        )
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E19: Deployment assignments
-- ============================================================

CREATE TABLE deployment_assignments (
    deployment_id TEXT NOT NULL,
    assignment_id TEXT NOT NULL,

    linked_at TEXT NOT NULL
        CHECK (length(linked_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            linked_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            linked_at,
            '+0 seconds'
        ) = linked_at),

    PRIMARY KEY (
        deployment_id,
        assignment_id
    ),

    FOREIGN KEY (deployment_id)
        REFERENCES deployment_schedules(deployment_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (assignment_id)
        REFERENCES assignments(assignment_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E15: Operational events
-- ============================================================

CREATE TABLE operational_events (
    event_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(event_id)) > 0),

    event_type TEXT NOT NULL
        CHECK (
            event_type IN (
                'request_created',
                'request_updated',
                'request_cancelled',
                'unit_status_changed',
                'unit_capacity_changed',
                'unit_capability_changed',
                'demand_forecast_updated',
                'equity_assessment_updated',
                'deployment_disrupted',
                'crisis_event'
            )
        ),

    event_source TEXT NOT NULL
        CHECK (
            event_source IN (
                'system',
                'human',
                'simulation'
            )
        ),

    community_id TEXT,
    unit_id TEXT,
    request_id TEXT,
    deployment_id TEXT,
    allocation_run_id TEXT,
    forecast_run_id TEXT,
    assessment_id TEXT,
    assignment_id TEXT,

    priority TEXT NOT NULL
        CHECK (
            priority IN (
                'routine',
                'urgent',
                'crisis'
            )
        ),

    previous_state_json TEXT
        CHECK (
            previous_state_json IS NULL
            OR (CASE
            WHEN json_valid(previous_state_json) = 1
            THEN json_type(previous_state_json) = 'object'
            ELSE 0
        END)
        ),

    new_state_json TEXT
        CHECK (
            new_state_json IS NULL
            OR (CASE
            WHEN json_valid(new_state_json) = 1
            THEN json_type(new_state_json) = 'object'
            ELSE 0
        END)
        ),

    event_description TEXT NOT NULL
        CHECK (length(trim(event_description)) > 0),

    occurred_at TEXT NOT NULL
        CHECK (length(occurred_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            occurred_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            occurred_at,
            '+0 seconds'
        ) = occurred_at),

    recorded_at TEXT NOT NULL
        CHECK (length(recorded_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            recorded_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            recorded_at,
            '+0 seconds'
        ) = recorded_at),

    processed_at TEXT
        CHECK (
            processed_at IS NULL
            OR (length(processed_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            processed_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            processed_at,
            '+0 seconds'
        ) = processed_at)
        ),

    processing_status TEXT NOT NULL
        CHECK (
            processing_status IN (
                'pending',
                'processing',
                'processed',
                'pending_review',
                'failed',
                'dismissed'
            )
        ),

    resolution_message TEXT,

    CHECK (
        recorded_at >= occurred_at
    ),

    CHECK (
        processed_at IS NULL
        OR processed_at >= recorded_at
    ),

    CHECK (
        processing_status NOT IN (
            'processed',
            'failed',
            'dismissed'
        )
        OR processed_at IS NOT NULL
    ),

    CHECK (
        processing_status <> 'failed'
        OR (
            resolution_message IS NOT NULL
            AND length(trim(resolution_message)) > 0
        )
    ),

    CHECK (
        event_type NOT IN (
            'request_created',
            'request_updated',
            'request_cancelled'
        )
        OR request_id IS NOT NULL
    ),

    CHECK (
        event_type NOT IN (
            'unit_status_changed',
            'unit_capacity_changed',
            'unit_capability_changed'
        )
        OR unit_id IS NOT NULL
    ),

    CHECK (
        event_type <> 'demand_forecast_updated'
        OR forecast_run_id IS NOT NULL
    ),

    CHECK (
        event_type <> 'equity_assessment_updated'
        OR assessment_id IS NOT NULL
    ),

    CHECK (
        event_type <> 'deployment_disrupted'
        OR deployment_id IS NOT NULL
    ),

    FOREIGN KEY (community_id)
        REFERENCES communities(community_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (unit_id)
        REFERENCES mobile_units(unit_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (request_id)
        REFERENCES service_requests(request_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (deployment_id)
        REFERENCES deployment_schedules(deployment_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (allocation_run_id)
        REFERENCES allocation_runs(allocation_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (forecast_run_id)
        REFERENCES forecast_runs(forecast_run_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (assessment_id)
        REFERENCES equity_assessments(assessment_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (assignment_id)
        REFERENCES assignments(assignment_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E16: Oversight decisions
-- ============================================================

CREATE TABLE oversight_decisions (
    oversight_decision_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(oversight_decision_id)) > 0),

    assignment_id TEXT,
    deployment_id TEXT,
    event_id TEXT,

    reviewer_id TEXT NOT NULL
        CHECK (length(trim(reviewer_id)) > 0),

    reviewer_role TEXT NOT NULL
        CHECK (
            reviewer_role IN (
                'coordinator',
                'administrator'
            )
        ),

    decision_type TEXT NOT NULL
        CHECK (
            decision_type IN (
                'approve',
                'reject',
                'override',
                'defer',
                'escalate'
            )
        ),

    override_unit_id TEXT,

    decision_reason TEXT NOT NULL
        CHECK (length(trim(decision_reason)) > 0),

    previous_state_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(previous_state_json) = 1
            THEN json_type(previous_state_json) = 'object'
            ELSE 0
        END),

    resulting_state_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(resulting_state_json) = 1
            THEN json_type(resulting_state_json) = 'object'
            ELSE 0
        END),

    decided_at TEXT NOT NULL
        CHECK (length(decided_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            decided_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            decided_at,
            '+0 seconds'
        ) = decided_at),

    CHECK (
        (assignment_id IS NOT NULL)
        + (deployment_id IS NOT NULL)
        + (event_id IS NOT NULL)
        = 1
    ),

    CHECK (
        override_unit_id IS NULL
        OR decision_type = 'override'
    ),

    FOREIGN KEY (assignment_id)
        REFERENCES assignments(assignment_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (deployment_id)
        REFERENCES deployment_schedules(deployment_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (event_id)
        REFERENCES operational_events(event_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    FOREIGN KEY (override_unit_id)
        REFERENCES mobile_units(unit_id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
) STRICT;


-- ============================================================
-- E17: Audit logs
-- ============================================================

CREATE TABLE audit_logs (
    audit_id TEXT PRIMARY KEY NOT NULL
        CHECK (length(trim(audit_id)) > 0),

    correlation_id TEXT NOT NULL
        CHECK (length(trim(correlation_id)) > 0),

    action_type TEXT NOT NULL
        CHECK (
            action_type IN (
                'database_initialization',
                'schema_migration',
                'data_import',
                'community_update',
                'unit_update',
                'capability_update',
                'capacity_update',
                'capacity_period_transition',
                'travel_matrix_update',
                'request_create',
                'request_update',
                'request_cancel',
                'forecast_execution',
                'equity_assessment',
                'capability_matching',
                'allocation_execution',
                'assignment_proposal',
                'assignment_authorization',
                'assignment_update',
                'assignment_cancellation',
                'deployment_proposal',
                'deployment_authorization',
                'deployment_update',
                'deployment_cancellation',
                'rescheduling',
                'event_recording',
                'event_processing',
                'crisis_coordination',
                'oversight_decision',
                'validation_failure',
                'authorization_rejection',
                'backup',
                'recovery'
            )
        ),

    actor_type TEXT NOT NULL
        CHECK (
            actor_type IN (
                'system',
                'autonomous',
                'human',
                'simulation'
            )
        ),

    actor_id TEXT NOT NULL
        CHECK (length(trim(actor_id)) > 0),

    entity_type TEXT NOT NULL
        CHECK (
            entity_type IN (
                'application',
                'database',
                'communities',
                'service_categories',
                'historical_demand',
                'mobile_units',
                'unit_capabilities',
                'service_requests',
                'travel_matrix',
                'unit_capacity_periods',
                'forecast_runs',
                'demand_forecasts',
                'equity_assessments',
                'allocation_runs',
                'allocation_results',
                'allocation_equity_assessments',
                'assignments',
                'deployment_schedules',
                'deployment_assignments',
                'operational_events',
                'oversight_decisions',
                'audit_logs',
                'schema_migrations'
            )
        ),

    entity_id TEXT NOT NULL
        CHECK (length(trim(entity_id)) > 0),

    outcome TEXT NOT NULL
        CHECK (
            outcome IN (
                'success',
                'failure',
                'rejected',
                'pending_review'
            )
        ),

    input_snapshot_json TEXT NOT NULL
        CHECK (CASE
            WHEN json_valid(input_snapshot_json) = 1
            THEN json_type(input_snapshot_json) = 'object'
            ELSE 0
        END),

    previous_state_json TEXT
        CHECK (
            previous_state_json IS NULL
            OR (CASE
            WHEN json_valid(previous_state_json) = 1
            THEN json_type(previous_state_json) = 'object'
            ELSE 0
        END)
        ),

    resulting_state_json TEXT
        CHECK (
            resulting_state_json IS NULL
            OR (CASE
            WHEN json_valid(resulting_state_json) = 1
            THEN json_type(resulting_state_json) = 'object'
            ELSE 0
        END)
        ),

    configuration_fingerprint TEXT
        CHECK (
            configuration_fingerprint IS NULL
            OR (length(configuration_fingerprint) = 64
        AND configuration_fingerprint NOT GLOB '*[^0-9a-f]*')
        ),

    message TEXT NOT NULL
        CHECK (length(trim(message)) > 0),

    created_at TEXT NOT NULL
        CHECK (length(created_at) = 20
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) IS NOT NULL
        AND strftime(
            '%Y-%m-%dT%H:%M:%SZ',
            created_at,
            '+0 seconds'
        ) = created_at)
) STRICT;


-- ============================================================
-- E20: Schema migrations
-- ============================================================

CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY NOT NULL
        CHECK (version > 0),

    migration_name TEXT NOT NULL UNIQUE
        CHECK (length(trim(migration_name)) > 0),

    migration_checksum TEXT NOT NULL
        CHECK (
            length(migration_checksum) = 64
            AND migration_checksum NOT GLOB '*[^0-9a-f]*'
        ),

    applied_at TEXT NOT NULL
        CHECK (
            length(applied_at) = 20
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                applied_at,
                '+0 seconds'
            ) IS NOT NULL
            AND strftime(
                '%Y-%m-%dT%H:%M:%SZ',
                applied_at,
                '+0 seconds'
            ) = applied_at
        )
) STRICT;

-- ============================================================
-- BEGIN APPROVED QUERY-SUPPORTING INDEXES
-- Stage 5.6.5.3: experimentally evaluated index configuration.
-- Approved inventory: IX-01 through IX-37.
-- Evidence: docs/evidence/database-index-evaluation/
-- These indexes support query access paths and foreign-key
-- lookups. Integrity-specific indexes are implemented separately.
-- ============================================================

-- IX-01
CREATE INDEX "idx_historical_demand_service_type_date" ON "historical_demand" ("service_type", "date");

-- IX-02
CREATE INDEX "idx_mobile_units_community_id_status" ON "mobile_units" ("community_id", "status");

-- IX-03
CREATE INDEX "idx_unit_capabilities_service_type_unit_id" ON "unit_capabilities" ("service_type", "unit_id");

-- IX-04
CREATE INDEX "idx_service_requests_community_id_status_priority_created_at" ON "service_requests" ("community_id", "status", "priority", "created_at");

-- IX-05
CREATE INDEX "idx_demand_forecasts_community_id" ON "demand_forecasts" ("community_id");

-- IX-06
CREATE INDEX "idx_equity_assessments_community_id_created_at" ON "equity_assessments" ("community_id", "created_at");

-- IX-07
CREATE INDEX "idx_equity_assessments_forecast_run_id" ON "equity_assessments" ("forecast_run_id");

-- IX-08
CREATE INDEX "idx_allocation_runs_planning_date_status_created_at" ON "allocation_runs" ("planning_date", "status", "created_at");

-- IX-09
CREATE INDEX "idx_allocation_runs_forecast_run_id" ON "allocation_runs" ("forecast_run_id");

-- IX-10
CREATE INDEX "idx_allocation_results_unit_id_community_id" ON "allocation_results" ("unit_id", "community_id");

-- IX-11
CREATE INDEX "idx_allocation_results_community_id" ON "allocation_results" ("community_id");

-- IX-12
CREATE INDEX "idx_allocation_equity_assessments_assessment_id_community_id" ON "allocation_equity_assessments" ("assessment_id", "community_id");

-- IX-13
CREATE INDEX "idx_allocation_equity_assessments_community_id" ON "allocation_equity_assessments" ("community_id");

-- IX-14
CREATE INDEX "idx_assignments_request_id_created_at" ON "assignments" ("request_id", "created_at");

-- IX-15
CREATE INDEX "idx_assignments_unit_id_capacity_period_date" ON "assignments" ("unit_id", "capacity_period_date");

-- IX-16
CREATE INDEX "idx_assignments_previous_assignment_id_request_id" ON "assignments" ("previous_assignment_id", "request_id");

-- IX-17
CREATE INDEX "idx_assignments_allocation_result_id_unit_id" ON "assignments" ("allocation_result_id", "unit_id");

-- IX-18
CREATE INDEX "idx_deployment_schedules_unit_id_status_scheduled_start_at_scheduled_end_at" ON "deployment_schedules" ("unit_id", "status", "scheduled_start_at", "scheduled_end_at");

-- IX-19
CREATE INDEX "idx_deployment_schedules_previous_deployment_id_unit_id" ON "deployment_schedules" ("previous_deployment_id", "unit_id");

-- IX-20
CREATE INDEX "idx_deployment_schedules_allocation_run_id" ON "deployment_schedules" ("allocation_run_id");

-- IX-21
CREATE INDEX "idx_deployment_schedules_origin_community_id" ON "deployment_schedules" ("origin_community_id");

-- IX-22
CREATE INDEX "idx_deployment_schedules_destination_community_id" ON "deployment_schedules" ("destination_community_id");

-- IX-23
CREATE INDEX "idx_deployment_assignments_assignment_id" ON "deployment_assignments" ("assignment_id");

-- IX-24
CREATE INDEX "idx_operational_events_processing_status_priority_occurred_at" ON "operational_events" ("processing_status", "priority", "occurred_at");

-- IX-25
CREATE INDEX "idx_operational_events_request_id_occurred_at" ON "operational_events" ("request_id", "occurred_at");

-- IX-26
CREATE INDEX "idx_operational_events_community_id_occurred_at" ON "operational_events" ("community_id", "occurred_at");

-- IX-27
CREATE INDEX "idx_operational_events_unit_id_occurred_at" ON "operational_events" ("unit_id", "occurred_at");

-- IX-28
CREATE INDEX "idx_operational_events_deployment_id_occurred_at" ON "operational_events" ("deployment_id", "occurred_at");

-- IX-29
CREATE INDEX "idx_operational_events_allocation_run_id_occurred_at" ON "operational_events" ("allocation_run_id", "occurred_at");

-- IX-30
CREATE INDEX "idx_operational_events_forecast_run_id_occurred_at" ON "operational_events" ("forecast_run_id", "occurred_at");

-- IX-31
CREATE INDEX "idx_operational_events_assessment_id_occurred_at" ON "operational_events" ("assessment_id", "occurred_at");

-- IX-32
CREATE INDEX "idx_operational_events_assignment_id_occurred_at" ON "operational_events" ("assignment_id", "occurred_at");

-- IX-33
CREATE INDEX "idx_oversight_decisions_assignment_id_decided_at" ON "oversight_decisions" ("assignment_id", "decided_at");

-- IX-34
CREATE INDEX "idx_oversight_decisions_deployment_id_decided_at" ON "oversight_decisions" ("deployment_id", "decided_at");

-- IX-35
CREATE INDEX "idx_oversight_decisions_event_id_decided_at" ON "oversight_decisions" ("event_id", "decided_at");

-- IX-36
CREATE INDEX "idx_audit_logs_correlation_id_created_at_audit_id" ON "audit_logs" ("correlation_id", "created_at", "audit_id");

-- IX-37
CREATE INDEX "idx_audit_logs_entity_type_entity_id_created_at_audit_id" ON "audit_logs" ("entity_type", "entity_id", "created_at", "audit_id");

-- END APPROVED QUERY-SUPPORTING INDEXES
-- ============================================================

-- ============================================================
-- BEGIN INTEGRITY-SPECIFIC UNIQUE INDEXES
-- Stage 5.6.5.4: integrity-specific uniqueness enforcement.
-- UI-01 / IE-03: at most one active assignment per request.
-- Confirmed and in-progress assignments require authorization.
-- Historical and unauthorized proposal records remain permitted.
-- Experimental validation: 83 cases across 10 test groups.

CREATE UNIQUE INDEX uq_assignments_active_request
ON assignments (request_id)
WHERE status IN ('confirmed', 'in_progress');

-- END INTEGRITY-SPECIFIC UNIQUE INDEXES
-- ============================================================

-- BEGIN CONSOLIDATED INTEGRITY TRIGGERS (IE-04 through IE-15)
CREATE TRIGGER protect_audit_logs_update
BEFORE UPDATE ON audit_logs
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable audit_logs');
END;

CREATE TRIGGER protect_audit_logs_delete
BEFORE DELETE ON audit_logs
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable audit_logs');
END;

CREATE TRIGGER protect_audit_logs_replace
BEFORE INSERT ON audit_logs
WHEN EXISTS (SELECT 1 FROM audit_logs WHERE audit_id=NEW.audit_id)
BEGIN
    SELECT RAISE(ABORT, 'Immutable audit_logs');
END;

CREATE TRIGGER protect_oversight_decisions_update
BEFORE UPDATE ON oversight_decisions
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable oversight_decisions');
END;

CREATE TRIGGER protect_oversight_decisions_delete
BEFORE DELETE ON oversight_decisions
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable oversight_decisions');
END;

CREATE TRIGGER protect_oversight_decisions_replace
BEFORE INSERT ON oversight_decisions
WHEN EXISTS (SELECT 1 FROM oversight_decisions WHERE oversight_decision_id=NEW.oversight_decision_id)
BEGIN
    SELECT RAISE(ABORT, 'Immutable oversight_decisions');
END;

CREATE TRIGGER protect_schema_migrations_update
BEFORE UPDATE ON schema_migrations
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable schema_migrations');
END;

CREATE TRIGGER protect_schema_migrations_delete
BEFORE DELETE ON schema_migrations
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable schema_migrations');
END;

CREATE TRIGGER protect_schema_migrations_replace
BEFORE INSERT ON schema_migrations
WHEN EXISTS (SELECT 1 FROM schema_migrations WHERE version=NEW.version OR migration_name=NEW.migration_name)
BEGIN
    SELECT RAISE(ABORT, 'Immutable schema_migrations');
END;

CREATE TRIGGER protect_equity_assessments_update
BEFORE UPDATE ON equity_assessments
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable equity_assessments');
END;

CREATE TRIGGER protect_equity_assessments_delete
BEFORE DELETE ON equity_assessments
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable equity_assessments');
END;

CREATE TRIGGER protect_equity_assessments_replace
BEFORE INSERT ON equity_assessments
WHEN EXISTS (SELECT 1 FROM equity_assessments WHERE assessment_id=NEW.assessment_id)
BEGIN
    SELECT RAISE(ABORT, 'Immutable equity_assessments');
END;

CREATE TRIGGER protect_allocation_results_update
BEFORE UPDATE ON allocation_results
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable allocation_results');
END;

CREATE TRIGGER protect_allocation_results_delete
BEFORE DELETE ON allocation_results
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Immutable allocation_results');
END;

CREATE TRIGGER protect_allocation_results_replace
BEFORE INSERT ON allocation_results
WHEN EXISTS (SELECT 1 FROM allocation_results WHERE allocation_result_id=NEW.allocation_result_id OR (allocation_run_id=NEW.allocation_run_id AND community_id=NEW.community_id AND unit_id=NEW.unit_id AND service_type=NEW.service_type))
BEGIN
    SELECT RAISE(ABORT, 'Immutable allocation_results');
END;

CREATE TRIGGER final_forecast_runs_update
BEFORE UPDATE ON forecast_runs
WHEN OLD.status IN ('completed','failed')
BEGIN
    SELECT RAISE(ABORT, 'Finalized forecast_runs');
END;

CREATE TRIGGER final_forecast_runs_delete
BEFORE DELETE ON forecast_runs
WHEN OLD.status IN ('completed','failed')
BEGIN
    SELECT RAISE(ABORT, 'Finalized forecast_runs');
END;

CREATE TRIGGER final_forecast_runs_replace
BEFORE INSERT ON forecast_runs
WHEN EXISTS (SELECT 1 FROM forecast_runs WHERE forecast_run_id=NEW.forecast_run_id)
BEGIN
    SELECT RAISE(ABORT, 'Duplicate run identity');
END;

CREATE TRIGGER final_allocation_runs_update
BEFORE UPDATE ON allocation_runs
WHEN OLD.status IN ('completed','failed')
BEGIN
    SELECT RAISE(ABORT, 'Finalized allocation_runs');
END;

CREATE TRIGGER final_allocation_runs_delete
BEFORE DELETE ON allocation_runs
WHEN OLD.status IN ('completed','failed')
BEGIN
    SELECT RAISE(ABORT, 'Finalized allocation_runs');
END;

CREATE TRIGGER final_allocation_runs_replace
BEFORE INSERT ON allocation_runs
WHEN EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=NEW.allocation_run_id)
BEGIN
    SELECT RAISE(ABORT, 'Duplicate run identity');
END;

CREATE TRIGGER final_demand_insert
BEFORE INSERT ON demand_forecasts
WHEN EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND f.status IN ('completed','failed'))
BEGIN
    SELECT RAISE(ABORT, 'Finalized demand forecasts');
END;

CREATE TRIGGER final_demand_update
BEFORE UPDATE ON demand_forecasts
WHEN EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=OLD.forecast_run_id AND f.status IN ('completed','failed')) OR EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND f.status IN ('completed','failed'))
BEGIN
    SELECT RAISE(ABORT, 'Finalized demand forecasts');
END;

CREATE TRIGGER final_demand_delete
BEFORE DELETE ON demand_forecasts
WHEN EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=OLD.forecast_run_id AND f.status IN ('completed','failed'))
BEGIN
    SELECT RAISE(ABORT, 'Finalized demand forecasts');
END;

CREATE TRIGGER forecast_horizon_insert
BEFORE INSERT ON demand_forecasts
WHEN NOT EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND NEW.forecast_date BETWEEN f.forecast_start_date AND f.forecast_end_date)
BEGIN
    SELECT RAISE(ABORT, 'Forecast outside horizon');
END;

CREATE TRIGGER forecast_horizon_update
BEFORE UPDATE ON demand_forecasts
WHEN NOT EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND NEW.forecast_date BETWEEN f.forecast_start_date AND f.forecast_end_date)
BEGIN
    SELECT RAISE(ABORT, 'Forecast outside horizon');
END;

CREATE TRIGGER forecast_horizon_parent
BEFORE UPDATE ON forecast_runs
WHEN EXISTS (SELECT 1 FROM demand_forecasts d WHERE d.forecast_run_id=OLD.forecast_run_id AND d.forecast_date NOT BETWEEN NEW.forecast_start_date AND NEW.forecast_end_date)
BEGIN
    SELECT RAISE(ABORT, 'Forecast horizon conflicts with results');
END;

CREATE TRIGGER completed_forecast_equity_assessments_insert
BEFORE INSERT ON equity_assessments
WHEN NEW.forecast_run_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND f.status='completed')
BEGIN
    SELECT RAISE(ABORT, 'Completed forecast required');
END;

CREATE TRIGGER completed_forecast_equity_assessments_update
BEFORE UPDATE ON equity_assessments
WHEN NEW.forecast_run_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND f.status='completed')
BEGIN
    SELECT RAISE(ABORT, 'Completed forecast required');
END;

CREATE TRIGGER completed_forecast_allocation_runs_insert
BEFORE INSERT ON allocation_runs
WHEN NEW.forecast_run_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND f.status='completed' AND NEW.planning_date BETWEEN f.forecast_start_date AND f.forecast_end_date)
BEGIN
    SELECT RAISE(ABORT, 'Completed forecast required');
END;

CREATE TRIGGER completed_forecast_allocation_runs_update
BEFORE UPDATE ON allocation_runs
WHEN NEW.forecast_run_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM forecast_runs f WHERE f.forecast_run_id=NEW.forecast_run_id AND f.status='completed' AND NEW.planning_date BETWEEN f.forecast_start_date AND f.forecast_end_date)
BEGIN
    SELECT RAISE(ABORT, 'Completed forecast required');
END;

CREATE TRIGGER usable_allocation_insert
BEFORE INSERT ON allocation_results
WHEN NOT EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=NEW.allocation_run_id AND status='completed' AND solver_status IN ('OPTIMAL','FEASIBLE'))
BEGIN
    SELECT RAISE(ABORT, 'Usable allocation required');
END;

CREATE TRIGGER usable_allocation_update
BEFORE UPDATE ON allocation_results
WHEN NOT EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=NEW.allocation_run_id AND status='completed' AND solver_status IN ('OPTIMAL','FEASIBLE'))
BEGIN
    SELECT RAISE(ABORT, 'Usable allocation required');
END;

CREATE TRIGGER usable_deployment_insert
BEFORE INSERT ON deployment_schedules
WHEN NEW.allocation_run_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=NEW.allocation_run_id AND status='completed' AND solver_status IN ('OPTIMAL','FEASIBLE'))
BEGIN
    SELECT RAISE(ABORT, 'Usable allocation required');
END;

CREATE TRIGGER usable_deployment_update
BEFORE UPDATE ON deployment_schedules
WHEN NEW.allocation_run_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=NEW.allocation_run_id AND status='completed' AND solver_status IN ('OPTIMAL','FEASIBLE'))
BEGIN
    SELECT RAISE(ABORT, 'Usable allocation required');
END;

CREATE TRIGGER final_equity_link_insert
BEFORE INSERT ON allocation_equity_assessments
WHEN EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=NEW.allocation_run_id AND status IN ('completed','failed'))
BEGIN
    SELECT RAISE(ABORT, 'Finalized allocation equity links');
END;

CREATE TRIGGER final_equity_link_update
BEFORE UPDATE ON allocation_equity_assessments
WHEN EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=OLD.allocation_run_id AND status IN ('completed','failed')) OR EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=NEW.allocation_run_id AND status IN ('completed','failed'))
BEGIN
    SELECT RAISE(ABORT, 'Finalized allocation equity links');
END;

CREATE TRIGGER final_equity_link_delete
BEFORE DELETE ON allocation_equity_assessments
WHEN EXISTS (SELECT 1 FROM allocation_runs WHERE allocation_run_id=OLD.allocation_run_id AND status IN ('completed','failed'))
BEGIN
    SELECT RAISE(ABORT, 'Finalized allocation equity links');
END;

CREATE TRIGGER cycle_assignments_insert
BEFORE INSERT ON assignments
WHEN NEW.previous_assignment_id IS NOT NULL AND EXISTS (
    WITH RECURSIVE ancestors(id) AS (
        SELECT NEW.previous_assignment_id UNION SELECT t.previous_assignment_id FROM assignments t JOIN ancestors a ON t.assignment_id=a.id WHERE t.previous_assignment_id IS NOT NULL
    ) SELECT 1 FROM ancestors WHERE id=NEW.assignment_id)
BEGIN
    SELECT RAISE(ABORT, 'Predecessor cycle');
END;

CREATE TRIGGER cycle_assignments_update
BEFORE UPDATE ON assignments
WHEN NEW.previous_assignment_id IS NOT NULL AND EXISTS (
    WITH RECURSIVE ancestors(id) AS (
        SELECT NEW.previous_assignment_id UNION SELECT t.previous_assignment_id FROM assignments t JOIN ancestors a ON t.assignment_id=a.id WHERE t.previous_assignment_id IS NOT NULL
    ) SELECT 1 FROM ancestors WHERE id=NEW.assignment_id)
BEGIN
    SELECT RAISE(ABORT, 'Predecessor cycle');
END;

CREATE TRIGGER identity_assignments
BEFORE UPDATE ON assignments
WHEN NEW.assignment_id IS NOT OLD.assignment_id
BEGIN
    SELECT RAISE(ABORT, 'Stable record identity');
END;

CREATE TRIGGER replace_assignments
BEFORE INSERT ON assignments
WHEN EXISTS (SELECT 1 FROM assignments WHERE assignment_id=NEW.assignment_id)
BEGIN
    SELECT RAISE(ABORT, 'Duplicate operational identity');
END;

CREATE TRIGGER history_assignments
BEFORE DELETE ON assignments
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Operational history retained');
END;

CREATE TRIGGER cycle_deployment_schedules_insert
BEFORE INSERT ON deployment_schedules
WHEN NEW.previous_deployment_id IS NOT NULL AND EXISTS (
    WITH RECURSIVE ancestors(id) AS (
        SELECT NEW.previous_deployment_id UNION SELECT t.previous_deployment_id FROM deployment_schedules t JOIN ancestors a ON t.deployment_id=a.id WHERE t.previous_deployment_id IS NOT NULL
    ) SELECT 1 FROM ancestors WHERE id=NEW.deployment_id)
BEGIN
    SELECT RAISE(ABORT, 'Predecessor cycle');
END;

CREATE TRIGGER cycle_deployment_schedules_update
BEFORE UPDATE ON deployment_schedules
WHEN NEW.previous_deployment_id IS NOT NULL AND EXISTS (
    WITH RECURSIVE ancestors(id) AS (
        SELECT NEW.previous_deployment_id UNION SELECT t.previous_deployment_id FROM deployment_schedules t JOIN ancestors a ON t.deployment_id=a.id WHERE t.previous_deployment_id IS NOT NULL
    ) SELECT 1 FROM ancestors WHERE id=NEW.deployment_id)
BEGIN
    SELECT RAISE(ABORT, 'Predecessor cycle');
END;

CREATE TRIGGER identity_deployment_schedules
BEFORE UPDATE ON deployment_schedules
WHEN NEW.deployment_id IS NOT OLD.deployment_id
BEGIN
    SELECT RAISE(ABORT, 'Stable record identity');
END;

CREATE TRIGGER replace_deployment_schedules
BEFORE INSERT ON deployment_schedules
WHEN EXISTS (SELECT 1 FROM deployment_schedules WHERE deployment_id=NEW.deployment_id)
BEGIN
    SELECT RAISE(ABORT, 'Duplicate operational identity');
END;

CREATE TRIGGER history_deployment_schedules
BEFORE DELETE ON deployment_schedules
WHEN 1
BEGIN
    SELECT RAISE(ABORT, 'Operational history retained');
END;

CREATE TRIGGER deployment_overlap_insert
BEFORE INSERT ON deployment_schedules
WHEN NEW.status IN ('scheduled','in_transit','in_service') AND EXISTS (
 SELECT 1 FROM deployment_schedules d WHERE d.unit_id=NEW.unit_id AND d.deployment_id<>NEW.deployment_id
 AND d.status IN ('scheduled','in_transit','in_service')
 AND d.scheduled_start_at<NEW.scheduled_end_at AND d.scheduled_end_at>NEW.scheduled_start_at)
BEGIN
    SELECT RAISE(ABORT, 'Overlapping deployment');
END;

CREATE TRIGGER deployment_overlap_update
BEFORE UPDATE ON deployment_schedules
WHEN NEW.status IN ('scheduled','in_transit','in_service') AND EXISTS (
 SELECT 1 FROM deployment_schedules d WHERE d.unit_id=NEW.unit_id AND d.deployment_id<>NEW.deployment_id
 AND d.status IN ('scheduled','in_transit','in_service')
 AND d.scheduled_start_at<NEW.scheduled_end_at AND d.scheduled_end_at>NEW.scheduled_start_at)
BEGIN
    SELECT RAISE(ABORT, 'Overlapping deployment');
END;

CREATE TRIGGER assignment_match_assignments_insert
AFTER INSERT ON assignments
WHEN EXISTS (SELECT 1 FROM assignments a JOIN service_requests r ON r.request_id=a.request_id LEFT JOIN allocation_results x ON x.allocation_result_id=a.allocation_result_id LEFT JOIN allocation_runs k ON k.allocation_run_id=x.allocation_run_id WHERE (a.assigned_capacity>r.requested_capacity OR (a.allocation_result_id IS NOT NULL AND (x.community_id IS NOT r.community_id OR x.service_type IS NOT r.service_type OR x.unit_id IS NOT a.unit_id OR k.planning_date IS NOT a.capacity_period_date OR a.assigned_capacity>x.allocated_capacity))) AND (a.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Assignment recommendation mismatch');
END;

CREATE TRIGGER assignment_match_assignments_update
AFTER UPDATE ON assignments
WHEN EXISTS (SELECT 1 FROM assignments a JOIN service_requests r ON r.request_id=a.request_id LEFT JOIN allocation_results x ON x.allocation_result_id=a.allocation_result_id LEFT JOIN allocation_runs k ON k.allocation_run_id=x.allocation_run_id WHERE (a.assigned_capacity>r.requested_capacity OR (a.allocation_result_id IS NOT NULL AND (x.community_id IS NOT r.community_id OR x.service_type IS NOT r.service_type OR x.unit_id IS NOT a.unit_id OR k.planning_date IS NOT a.capacity_period_date OR a.assigned_capacity>x.allocated_capacity))) AND (a.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Assignment recommendation mismatch');
END;

CREATE TRIGGER assignment_match_service_requests_insert
AFTER INSERT ON service_requests
WHEN EXISTS (SELECT 1 FROM assignments a JOIN service_requests r ON r.request_id=a.request_id LEFT JOIN allocation_results x ON x.allocation_result_id=a.allocation_result_id LEFT JOIN allocation_runs k ON k.allocation_run_id=x.allocation_run_id WHERE (a.assigned_capacity>r.requested_capacity OR (a.allocation_result_id IS NOT NULL AND (x.community_id IS NOT r.community_id OR x.service_type IS NOT r.service_type OR x.unit_id IS NOT a.unit_id OR k.planning_date IS NOT a.capacity_period_date OR a.assigned_capacity>x.allocated_capacity))) AND (r.request_id=NEW.request_id))
BEGIN
    SELECT RAISE(ABORT, 'Assignment recommendation mismatch');
END;

CREATE TRIGGER assignment_match_service_requests_update
AFTER UPDATE ON service_requests
WHEN EXISTS (SELECT 1 FROM assignments a JOIN service_requests r ON r.request_id=a.request_id LEFT JOIN allocation_results x ON x.allocation_result_id=a.allocation_result_id LEFT JOIN allocation_runs k ON k.allocation_run_id=x.allocation_run_id WHERE (a.assigned_capacity>r.requested_capacity OR (a.allocation_result_id IS NOT NULL AND (x.community_id IS NOT r.community_id OR x.service_type IS NOT r.service_type OR x.unit_id IS NOT a.unit_id OR k.planning_date IS NOT a.capacity_period_date OR a.assigned_capacity>x.allocated_capacity))) AND (r.request_id=NEW.request_id))
BEGIN
    SELECT RAISE(ABORT, 'Assignment recommendation mismatch');
END;

CREATE TRIGGER deployment_link_deployment_assignments_insert
AFTER INSERT ON deployment_assignments
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (l.deployment_id=NEW.deployment_id AND l.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER deployment_link_deployment_assignments_update
AFTER UPDATE ON deployment_assignments
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (l.deployment_id=NEW.deployment_id AND l.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER deployment_link_deployment_schedules_insert
AFTER INSERT ON deployment_schedules
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (d.deployment_id=NEW.deployment_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER deployment_link_deployment_schedules_update
AFTER UPDATE ON deployment_schedules
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (d.deployment_id=NEW.deployment_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER deployment_link_assignments_insert
AFTER INSERT ON assignments
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (a.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER deployment_link_assignments_update
AFTER UPDATE ON assignments
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (a.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER deployment_link_service_requests_insert
AFTER INSERT ON service_requests
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (r.request_id=NEW.request_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER deployment_link_service_requests_update
AFTER UPDATE ON service_requests
WHEN EXISTS (SELECT 1 FROM deployment_assignments l JOIN deployment_schedules d ON d.deployment_id=l.deployment_id JOIN assignments a ON a.assignment_id=l.assignment_id JOIN service_requests r ON r.request_id=a.request_id WHERE (d.unit_id IS NOT a.unit_id OR d.destination_community_id IS NOT r.community_id) AND (r.request_id=NEW.request_id))
BEGIN
    SELECT RAISE(ABORT, 'Deployment assignment mismatch');
END;

CREATE TRIGGER event_refs_operational_events_insert
AFTER INSERT ON operational_events
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (e.event_id=NEW.event_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;

CREATE TRIGGER event_refs_operational_events_update
AFTER UPDATE ON operational_events
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (e.event_id=NEW.event_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;

CREATE TRIGGER event_refs_assignments_insert
AFTER INSERT ON assignments
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (a.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;

CREATE TRIGGER event_refs_assignments_update
AFTER UPDATE ON assignments
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (a.assignment_id=NEW.assignment_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;

CREATE TRIGGER event_refs_service_requests_insert
AFTER INSERT ON service_requests
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (r.request_id=NEW.request_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;

CREATE TRIGGER event_refs_service_requests_update
AFTER UPDATE ON service_requests
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (r.request_id=NEW.request_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;

CREATE TRIGGER event_refs_deployment_schedules_insert
AFTER INSERT ON deployment_schedules
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (d.deployment_id=NEW.deployment_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;

CREATE TRIGGER event_refs_deployment_schedules_update
AFTER UPDATE ON deployment_schedules
WHEN EXISTS (SELECT 1 FROM operational_events e LEFT JOIN assignments a ON a.assignment_id=e.assignment_id LEFT JOIN service_requests r ON r.request_id=COALESCE(e.request_id,a.request_id) LEFT JOIN deployment_schedules d ON d.deployment_id=e.deployment_id LEFT JOIN equity_assessments q ON q.assessment_id=e.assessment_id LEFT JOIN allocation_runs k ON k.allocation_run_id=e.allocation_run_id WHERE ((e.request_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.request_id IS NOT a.request_id) OR (e.unit_id IS NOT NULL AND a.assignment_id IS NOT NULL AND e.unit_id IS NOT a.unit_id) OR (e.unit_id IS NOT NULL AND d.deployment_id IS NOT NULL AND e.unit_id IS NOT d.unit_id) OR (a.assignment_id IS NOT NULL AND d.deployment_id IS NOT NULL AND a.unit_id IS NOT d.unit_id) OR (e.community_id IS NOT NULL AND r.request_id IS NOT NULL AND e.community_id IS NOT r.community_id) OR (e.community_id IS NOT NULL AND q.assessment_id IS NOT NULL AND e.community_id IS NOT q.community_id) OR (e.forecast_run_id IS NOT NULL AND q.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT q.forecast_run_id) OR (e.forecast_run_id IS NOT NULL AND k.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT k.forecast_run_id) OR (e.allocation_run_id IS NOT NULL AND d.allocation_run_id IS NOT NULL AND e.allocation_run_id IS NOT d.allocation_run_id)) AND (d.deployment_id=NEW.deployment_id))
BEGIN
    SELECT RAISE(ABORT, 'Event reference mismatch');
END;
-- END CONSOLIDATED INTEGRITY TRIGGERS

-- IE-15: preserve event forecast references when allocation inputs change.
CREATE TRIGGER event_refs_allocation_runs_insert
AFTER INSERT ON allocation_runs
WHEN NEW.forecast_run_id IS NOT NULL AND EXISTS (
 SELECT 1 FROM operational_events e WHERE e.allocation_run_id=NEW.allocation_run_id
 AND e.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT NEW.forecast_run_id)
BEGIN
 SELECT RAISE(ABORT, 'Event reference mismatch');
END;
CREATE TRIGGER event_refs_allocation_runs_update
AFTER UPDATE ON allocation_runs
WHEN NEW.forecast_run_id IS NOT NULL AND EXISTS (
 SELECT 1 FROM operational_events e WHERE e.allocation_run_id=NEW.allocation_run_id
 AND e.forecast_run_id IS NOT NULL AND e.forecast_run_id IS NOT NEW.forecast_run_id)
BEGIN
 SELECT RAISE(ABORT, 'Event reference mismatch');
END;
