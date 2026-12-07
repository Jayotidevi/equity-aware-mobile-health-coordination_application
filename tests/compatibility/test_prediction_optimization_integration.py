import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import PoissonRegressor
from sklearn.exceptions import ConvergenceWarning
from ortools.sat.python import cp_model


# ============================================================
# 1. PROJECT PATHS AND VALIDATED DATASETS
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

communities = pd.read_csv(
    ROOT / "data/processed/communities.csv",
    dtype={"geoid": str}
)

history = pd.read_csv(
    ROOT / "data/synthetic/historical_demand.csv"
)

units = pd.read_csv(
    ROOT / "data/synthetic/mobile_units.csv"
)

assert len(communities) == 20
assert len(history) == 36500
assert len(units) == 10

forecast_date = pd.Timestamp("2026-01-01")

services = sorted(history["service_type"].unique())
community_ids = communities["community_id"].tolist()

assert len(services) == 5


# ============================================================
# 2. PREPARE HISTORICAL TRAINING FEATURES
# ============================================================

community_features = [
    "community_id",
    "population",
    "vulnerability_index",
    "access_gap"
]

features = [
    "population",
    "vulnerability_index",
    "access_gap",
    "service_type",
    "is_weekend",
    "day_of_year_sin",
    "day_of_year_cos"
]

target = "request_count"


def prepare_temporal_features(frame):
    frame = frame.copy()

    frame["date"] = pd.to_datetime(
        frame["date"],
        errors="raise"
    )

    frame["is_weekend"] = (
        frame["date"].dt.day_of_week >= 5
    ).astype(int)

    day_of_year = frame["date"].dt.day_of_year

    frame["day_of_year_sin"] = np.sin(
        2 * np.pi * (day_of_year - 1) / 365
    )

    frame["day_of_year_cos"] = np.cos(
        2 * np.pi * (day_of_year - 1) / 365
    )

    return frame


training = history.merge(
    communities[community_features],
    on="community_id",
    how="left",
    validate="many_to_one"
)

training = prepare_temporal_features(training)

assert len(training) == 36500
assert training["date"].min() == pd.Timestamp("2025-01-01")
assert training["date"].max() == pd.Timestamp("2025-12-31")
assert training["date"].max() < forecast_date
assert not training[features + [target]].isna().any().any()

assert not training.duplicated(
    ["community_id", "date", "service_type"]
).any()

X_train = training[features]
y_train = training[target]


# ============================================================
# 3. APPROVED PREPROCESSING AND PREDICTION MODEL
# ============================================================

preprocessor = ColumnTransformer(
    transformers=[
        (
            "numerical",
            StandardScaler(),
            [
                "population",
                "vulnerability_index",
                "access_gap"
            ]
        ),
        (
            "categorical",
            OneHotEncoder(
                handle_unknown="error",
                sparse_output=False
            ),
            ["service_type"]
        ),
        (
            "temporal",
            "passthrough",
            [
                "is_weekend",
                "day_of_year_sin",
                "day_of_year_cos"
            ]
        )
    ],
    remainder="drop"
)

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "model",
            PoissonRegressor(
                alpha=0.1,
                max_iter=1000,
                solver="lbfgs",
                tol=0.0001,
                fit_intercept=True
            )
        )
    ]
)

with warnings.catch_warnings():
    warnings.simplefilter(
        "error",
        ConvergenceWarning
    )

    pipeline.fit(X_train, y_train)

transformed_training = (
    pipeline.named_steps["preprocessor"]
    .transform(X_train)
)

assert transformed_training.shape == (36500, 11)
assert np.isfinite(transformed_training).all()

print("===== PREDICTION MODEL TRAINING =====")
print("Training records:", len(training))
print("Training start:", training["date"].min().date())
print("Training end:", training["date"].max().date())
print("Original features:", len(features))
print("Transformed features:", transformed_training.shape[1])
print("Model iterations:", pipeline.named_steps["model"].n_iter_)
print("Model convergence: PASS")


# ============================================================
# 4. GENERATE NEXT-DAY FORECAST INPUTS
# ============================================================

forecast = pd.DataFrame(
    [
        {
            "community_id": cid,
            "service_type": service,
            "date": forecast_date
        }
        for cid in community_ids
        for service in services
    ]
)

forecast = forecast.merge(
    communities[community_features],
    on="community_id",
    how="left",
    validate="many_to_one"
)

forecast = prepare_temporal_features(forecast)

assert len(forecast) == 100
assert not forecast[features].isna().any().any()

assert not forecast.duplicated(
    ["community_id", "service_type"]
).any()

X_forecast = forecast[features]

transformed_forecast = (
    pipeline.named_steps["preprocessor"]
    .transform(X_forecast)
)

assert transformed_forecast.shape == (100, 11)
assert np.isfinite(transformed_forecast).all()


# ============================================================
# 5. PREDICT AND CONVERT DEMAND
# ============================================================

predictions = pipeline.predict(X_forecast)

assert len(predictions) == 100
assert np.isfinite(predictions).all()
assert (predictions > 0).all()

forecast["predicted_demand"] = predictions

forecast["planning_demand"] = np.ceil(
    predictions
).astype(int)

assert (
    forecast["planning_demand"] >= predictions
).all()

assert (
    forecast["planning_demand"] - predictions < 1
).all()

assert (
    forecast["planning_demand"] > 0
).all()

continuous_total = float(
    forecast["predicted_demand"].sum()
)

planning_total = int(
    forecast["planning_demand"].sum()
)

rounding_overhead = (
    planning_total - continuous_total
)

assert 0 <= rounding_overhead < len(forecast)

print("\n===== NEXT-DAY DEMAND FORECAST =====")
print("Forecast date:", forecast_date.date())
print("Communities:", len(community_ids))
print("Service categories:", len(services))
print("Total predictions:", len(predictions))
print("Minimum prediction:", round(predictions.min(), 6))
print("Maximum prediction:", round(predictions.max(), 6))
print("Continuous expected demand:", round(continuous_total, 6))
print("Integer planning demand:", planning_total)
print("Rounding overhead:", round(rounding_overhead, 6))

print(
    "Rounding overhead percentage:",
    round(100 * rounding_overhead / continuous_total, 4)
)

print("Prediction validity: PASS")
print("Integer demand conversion: PASS")


# ============================================================
# 6. TRANSFER PREDICTIONS TO OPTIMIZATION
# ============================================================

demand_lookup = {
    (row["community_id"], row["service_type"]):
    int(row["planning_demand"])
    for row in forecast.to_dict("records")
}

assert len(demand_lookup) == 100

assert sum(
    demand_lookup.values()
) == planning_total

available = units[
    units["status"] == "available"
].copy()

available_capacity = int(
    available["remaining_capacity"].sum()
)

assert len(available) == 8
assert available_capacity == 275

unit_records = available.to_dict("records")

for unit in unit_records:
    unit["capabilities"] = set(
        json.loads(unit["capabilities"])
    )

unit_lookup = {
    unit["unit_id"]: unit
    for unit in unit_records
}

print("\n===== PREDICTION-OPTIMIZATION TRANSFER =====")
print("Community-service demand records:", len(demand_lookup))
print("Transferred planning demand:", sum(demand_lookup.values()))
print("Available units:", len(available))
print("Available capacity:", available_capacity)
print("Prediction-optimization transfer: PASS")


# ============================================================
# 7. INITIALIZE CP-SAT MODEL
# ============================================================

model = cp_model.CpModel()

deployment = {}
allocation = {}

for unit in unit_records:
    uid = unit["unit_id"]

    for cid in community_ids:
        deployment[uid, cid] = model.NewBoolVar(
            f"deploy_{uid}_{cid}"
        )

    model.Add(
        sum(
            deployment[uid, cid]
            for cid in community_ids
        ) <= 1
    )


# ============================================================
# 8. CREATE COMPATIBLE ALLOCATION VARIABLES
# ============================================================

for unit in unit_records:
    uid = unit["unit_id"]

    remaining = int(
        unit["remaining_capacity"]
    )

    for cid in community_ids:
        for service in services:

            required = demand_lookup[cid, service]

            if service not in unit["capabilities"]:
                continue

            if required <= 0 or remaining <= 0:
                continue

            upper = min(required, remaining)

            variable = model.NewIntVar(
                0,
                upper,
                f"allocate_{uid}_{cid}_{service}"
            )

            allocation[uid, cid, service] = variable

            model.Add(
                variable <= upper * deployment[uid, cid]
            )


# ============================================================
# 9. COMMUNITY-SERVICE DEMAND CONSTRAINTS
# ============================================================

for cid in community_ids:
    for service in services:

        variables = [
            variable
            for (uid, community, category), variable
            in allocation.items()
            if community == cid
            and category == service
        ]

        model.Add(
            sum(variables) <= demand_lookup[cid, service]
        )


# ============================================================
# 10. SHARED UNIT CAPACITY CONSTRAINTS
# ============================================================

for unit in unit_records:
    uid = unit["unit_id"]

    variables = [
        variable
        for (unit_id, cid, service), variable
        in allocation.items()
        if unit_id == uid
    ]

    model.Add(
        sum(variables) <= int(unit["remaining_capacity"])
    )


# ============================================================
# 11. PREVENT UNUSED DEPLOYMENT DECISIONS
# ============================================================

for unit in unit_records:
    uid = unit["unit_id"]

    for cid in community_ids:

        variables = [
            variable
            for (unit_id, community, service), variable
            in allocation.items()
            if unit_id == uid
            and community == cid
        ]

        model.Add(
            deployment[uid, cid] <= sum(variables)
        )


# ============================================================
# 12. STRENGTHENED OBJECTIVE UPPER BOUNDS
# ============================================================

max_communities = min(
    len(available),
    len(communities)
)

community_totals = (
    forecast.groupby("community_id")["planning_demand"]
    .sum()
    .sort_values(ascending=False)
)

community_capacity_bound = int(
    community_totals.head(max_communities).sum()
)

objective_upper_bound = min(
    planning_total,
    available_capacity,
    community_capacity_bound
)

objective_expression = sum(
    allocation.values()
)

model.Add(
    objective_expression <= objective_upper_bound
)

model.Maximize(objective_expression)

print("\n===== OPTIMIZATION CONFIGURATION =====")
print("Allocation variables:", len(allocation))
print("Deployment variables:", len(deployment))
print("Maximum communities:", max_communities)
print("Community demand upper bound:", community_capacity_bound)
print("Objective upper bound:", objective_upper_bound)


# ============================================================
# 13. EXECUTE APPROVED CP-SAT SOLVER
# ============================================================

solver = cp_model.CpSolver()

solver.parameters.random_seed = 42
solver.parameters.num_search_workers = 1
solver.parameters.max_time_in_seconds = 60.0

status = solver.Solve(model)
status_name = solver.StatusName(status)

print("\n===== SOLVER RESULTS =====")
print("Solver status:", status_name)

if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    raise RuntimeError(
        f"No feasible solution returned: {status_name}"
    )


# ============================================================
# 14. EXTRACT SIMULATED RECOMMENDATIONS
# ============================================================

recommendations = []

for (uid, cid, service), variable in allocation.items():

    allocated = solver.Value(variable)

    if allocated > 0:
        recommendations.append({
            "unit_id": uid,
            "community_id": cid,
            "service_type": service,
            "allocated_capacity": allocated
        })

result = pd.DataFrame(recommendations)

assert not result.empty


# ============================================================
# 15. INDEPENDENT OPERATIONAL VALIDATION
# ============================================================

assert set(result["unit_id"]).issubset(
    set(available["unit_id"])
)

assert (result["allocated_capacity"] > 0).all()

assert not result.duplicated(
    ["unit_id", "community_id", "service_type"]
).any()

for row in recommendations:

    unit = unit_lookup[row["unit_id"]]

    assert row["service_type"] in unit["capabilities"]

    assert (
        row["community_id"],
        row["service_type"]
    ) in demand_lookup

for uid, group in result.groupby("unit_id"):

    assert group["allocated_capacity"].sum() <= (
        unit_lookup[uid]["remaining_capacity"]
    )

    assert group["community_id"].nunique() <= 1

for (cid, service), group in result.groupby(
    ["community_id", "service_type"]
):

    assert group["allocated_capacity"].sum() <= (
        demand_lookup[cid, service]
    )


# ============================================================
# 16. ALLOCATION AND SOLVER ACCOUNTING
# ============================================================

fulfilled = int(
    result["allocated_capacity"].sum()
)

unmet = planning_total - fulfilled

minimum_aggregate_shortage = max(
    0,
    planning_total - available_capacity
)

bound = solver.BestObjectiveBound()

absolute_gap = max(
    0,
    bound - fulfilled
)

relative_gap = (
    100 * absolute_gap / bound
    if bound > 0 else 0
)

assert fulfilled == round(solver.ObjectiveValue())
assert fulfilled <= objective_upper_bound
assert fulfilled <= available_capacity
assert fulfilled <= planning_total
assert unmet >= minimum_aggregate_shortage

assert result["community_id"].nunique() <= max_communities

print("Solver wall time:", round(solver.WallTime(), 6))
print("Objective value:", fulfilled)
print("Best objective bound:", bound)
print("Absolute optimality gap:", absolute_gap)
print("Relative optimality gap (%):", round(relative_gap, 4))


# ============================================================
# 17. INTEGRATED ALLOCATION SUMMARY
# ============================================================

print("\n===== INTEGRATED ALLOCATION SUMMARY =====")
print("Forecast date:", forecast_date.date())
print("Continuous predicted demand:", round(continuous_total, 6))
print("Integer planning demand:", planning_total)
print("Rounding overhead:", round(rounding_overhead, 6))
print("Available capacity:", available_capacity)
print("Fulfilled planning demand:", fulfilled)
print("Unmet planning demand:", unmet)
print("Minimum aggregate shortage:", minimum_aggregate_shortage)

print(
    "Additional unmet demand above aggregate shortage:",
    unmet - minimum_aggregate_shortage
)

print(
    "Planning demand fulfillment percentage:",
    round(100 * fulfilled / planning_total, 4)
)

print(
    "Capacity utilization percentage:",
    round(100 * fulfilled / available_capacity, 4)
)

print(
    "Communities served:",
    result["community_id"].nunique()
)


# ============================================================
# 18. UNIT-LEVEL RECOMMENDATIONS
# ============================================================

print("\n===== UNIT-LEVEL RECOMMENDATIONS =====")

for uid, group in result.groupby("unit_id"):

    print(
        f"{uid}: "
        f"community={group['community_id'].iloc[0]}, "
        f"allocated={group['allocated_capacity'].sum()}, "
        f"capacity={unit_lookup[uid]['remaining_capacity']}"
    )


# ============================================================
# 19. COMMUNITY-LEVEL RESULTS
# ============================================================

print("\n===== COMMUNITY-LEVEL RESULTS =====")

for cid in community_ids:

    subset = forecast[
        forecast["community_id"] == cid
    ]

    predicted = float(
        subset["predicted_demand"].sum()
    )

    requested = int(
        subset["planning_demand"].sum()
    )

    served = int(
        result.loc[
            result["community_id"] == cid,
            "allocated_capacity"
        ].sum()
    )

    print(
        f"{cid}: "
        f"predicted={predicted:.4f}, "
        f"planning_demand={requested}, "
        f"fulfilled={served}, "
        f"unmet={requested - served}"
    )


# ============================================================
# 20. SERVICE-LEVEL RESULTS
# ============================================================

print("\n===== SERVICE-LEVEL RESULTS =====")

for service in services:

    subset = forecast[
        forecast["service_type"] == service
    ]

    predicted = float(
        subset["predicted_demand"].sum()
    )

    requested = int(
        subset["planning_demand"].sum()
    )

    served = int(
        result.loc[
            result["service_type"] == service,
            "allocated_capacity"
        ].sum()
    )

    print(
        f"{service}: "
        f"predicted={predicted:.4f}, "
        f"planning_demand={requested}, "
        f"fulfilled={served}, "
        f"unmet={requested - served}"
    )


# ============================================================
# 21. FINAL INTEGRATION VALIDATION
# ============================================================

print("\n===== FINAL VALIDATION =====")
print("Historical training data: PASS")
print("Forecast temporal separation: PASS")
print("Feature transformation: PASS")
print("Model convergence: PASS")
print("Next-day prediction validity: PASS")
print("Integer demand conversion: PASS")
print("Rounding overhead accounting: PASS")
print("Prediction-optimization transfer: PASS")
print("Available-unit eligibility: PASS")
print("Service capability compatibility: PASS")
print("Shared unit capacity constraints: PASS")
print("Community-service demand constraints: PASS")
print("Single-community deployment: PASS")
print("Aggregate upper bounds: PASS")
print("Fulfilled and unmet demand accounting: PASS")
print("Prediction-optimization integration: PASS")
print("Actual assignments executed: NONE")
print("Autonomous execution: DISABLED")
print("GPU required: NO")
print("Model saved: NO")
print("Files modified by test: NONE")
