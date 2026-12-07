import json
from pathlib import Path

import pandas as pd
from ortools.sat.python import cp_model

# 1. Resolve project directory
ROOT = Path(__file__).resolve().parents[2]

# 2. Load validated datasets
demand = pd.read_csv(
    ROOT / "data/synthetic/historical_demand.csv"
)

units = pd.read_csv(
    ROOT / "data/synthetic/mobile_units.csv"
)

communities = pd.read_csv(
    ROOT / "data/processed/communities.csv",
    dtype={"geoid": str}
)

assert len(demand) == 36500
assert len(units) == 10
assert len(communities) == 20

# 3. Identify highest-demand historical date
daily_totals = (
    demand.groupby("date")["request_count"]
    .sum()
    .sort_index()
)

peak_date = daily_totals.idxmax()
peak_demand = int(daily_totals.max())

assert peak_demand == 526

peak = demand[
    demand["date"] == peak_date
].copy()

assert len(peak) == 100

assert not peak.duplicated(
    ["community_id", "service_type"]
).any()

assert (peak["request_count"] >= 0).all()

assert set(peak["community_id"]) == set(
    communities["community_id"]
)

print("===== HISTORICAL HIGH-DEMAND SCENARIO =====")
print("Selected date:", peak_date)
print("Total historical records:", len(demand))
print("Selected daily records:", len(peak))
print("Peak daily demand:", peak_demand)

# 4. Identify eligible mobile units
available = units[
    units["status"] == "available"
].copy()

available_capacity = int(
    available["remaining_capacity"].sum()
)

assert len(available) == 8
assert available_capacity == 275

unit_records = available.to_dict("records")
community_ids = communities["community_id"].tolist()

for unit in unit_records:
    unit["capabilities"] = set(
        json.loads(unit["capabilities"])
    )

unit_lookup = {
    unit["unit_id"]: unit
    for unit in unit_records
}

demand_lookup = {
    (row["community_id"], row["service_type"]):
    int(row["request_count"])
    for row in peak.to_dict("records")
}

services = sorted(
    peak["service_type"].unique()
)

# 5. Initialize CP-SAT model
model = cp_model.CpModel()

deployment = {}
allocation = {}

# 6. Unit deployment variables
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

# 7. Compatible integer allocation variables
for unit in unit_records:
    uid = unit["unit_id"]
    remaining = int(unit["remaining_capacity"])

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

# 8. Prevent allocation beyond community-service demand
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

# 9. Enforce shared unit capacity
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

# 10. Prevent unused deployments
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

# 11. Apply valid aggregate upper bounds
max_communities = min(
    len(available),
    len(communities)
)

community_totals = (
    peak.groupby("community_id")["request_count"]
    .sum()
    .sort_values(ascending=False)
)

community_capacity_bound = int(
    community_totals.head(max_communities).sum()
)

objective_upper_bound = min(
    peak_demand,
    available_capacity,
    community_capacity_bound
)

objective_expression = sum(allocation.values())

model.Add(
    objective_expression <= objective_upper_bound
)

# 12. Maximize fulfilled aggregate demand
model.Maximize(objective_expression)

print("\n===== OPTIMIZATION INPUT =====")
print("Available units:", len(available))
print("Available capacity:", available_capacity)
print("Maximum communities:", max_communities)
print("Community demand upper bound:", community_capacity_bound)
print("Objective upper bound:", objective_upper_bound)
print("Allocation variables:", len(allocation))
print("Deployment variables:", len(deployment))

# 13. Configure approved solver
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

# 14. Extract simulated allocation recommendations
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

# 15. Independently verify allocation constraints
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

# 16. Compute resource scarcity statistics
fulfilled = int(
    result["allocated_capacity"].sum()
)

unmet = peak_demand - fulfilled

minimum_theoretical_shortage = max(
    0,
    peak_demand - available_capacity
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
assert fulfilled <= peak_demand
assert unmet >= minimum_theoretical_shortage

assert result["community_id"].nunique() <= max_communities

print("Solver wall time:", round(solver.WallTime(), 6))
print("Objective value:", fulfilled)
print("Best objective bound:", bound)
print("Absolute optimality gap:", absolute_gap)
print("Relative optimality gap (%):", round(relative_gap, 4))

# 17. Report allocation summary
print("\n===== RESOURCE SCARCITY SUMMARY =====")
print("Historical date:", peak_date)
print("Total demand:", peak_demand)
print("Available capacity:", available_capacity)
print("Fulfilled demand:", fulfilled)
print("Unmet demand:", unmet)

print(
    "Minimum aggregate shortage:",
    minimum_theoretical_shortage
)

print(
    "Additional unmet demand above aggregate shortage:",
    unmet - minimum_theoretical_shortage
)

print(
    "Demand fulfillment percentage:",
    round(100 * fulfilled / peak_demand, 4)
)

print(
    "Capacity utilization percentage:",
    round(100 * fulfilled / available_capacity, 4)
)

print(
    "Communities served:",
    result["community_id"].nunique()
)

# 18. Unit-level allocation summary
print("\n===== UNIT ALLOCATION SUMMARY =====")

for uid, group in result.groupby("unit_id"):

    print(
        f"{uid}: "
        f"community={group['community_id'].iloc[0]}, "
        f"allocated={group['allocated_capacity'].sum()}, "
        f"capacity={unit_lookup[uid]['remaining_capacity']}"
    )

# 19. Community-level fulfillment
print("\n===== COMMUNITY-LEVEL FULFILLMENT =====")

for cid in community_ids:

    requested = int(
        peak.loc[
            peak["community_id"] == cid,
            "request_count"
        ].sum()
    )

    served = int(
        result.loc[
            result["community_id"] == cid,
            "allocated_capacity"
        ].sum()
    )

    print(
        f"{cid}: "
        f"demand={requested}, "
        f"fulfilled={served}, "
        f"unmet={requested - served}"
    )

# 20. Service-level fulfillment
print("\n===== SERVICE-LEVEL FULFILLMENT =====")

for service in services:

    requested = int(
        peak.loc[
            peak["service_type"] == service,
            "request_count"
        ].sum()
    )

    served = int(
        result.loc[
            result["service_type"] == service,
            "allocated_capacity"
        ].sum()
    )

    print(
        f"{service}: "
        f"demand={requested}, "
        f"fulfilled={served}, "
        f"unmet={requested - served}"
    )

# 21. Final validation
print("\n===== FINAL VALIDATION =====")
print("Historical peak-day selection: PASS")
print("Available-unit eligibility: PASS")
print("Service capability compatibility: PASS")
print("Shared unit capacity constraints: PASS")
print("Community-service demand constraints: PASS")
print("Single-community deployment: PASS")
print("Aggregate upper bounds: PASS")
print("Partial fulfillment accounting: PASS")
print("Resource scarcity accounting: PASS")
print("Historical demand optimization compatibility: PASS")
print("Actual assignments executed: NONE")
print("Autonomous execution: DISABLED")
print("GPU required: NO")
print("Files modified by test: NONE")
