import json
import pandas as pd
from ortools.sat.python import cp_model

# 1. Load validated datasets
units = pd.read_csv("data/synthetic/mobile_units.csv")
requests = pd.read_csv("data/synthetic/service_requests.csv")
communities = pd.read_csv(
    "data/processed/communities.csv",
    dtype={"geoid": str}
)

available = units[
    units["status"] == "available"
].copy()

assert len(units) == 10
assert len(available) == 8
assert len(requests) == 100
assert len(communities) == 20
assert available["remaining_capacity"].sum() == 275
assert requests["requested_capacity"].sum() == 194

unit_records = available.to_dict("records")
request_records = requests.to_dict("records")
community_ids = communities["community_id"].tolist()

for unit in unit_records:
    unit["capabilities"] = set(
        json.loads(unit["capabilities"])
    )

request_lookup = {
    r["request_id"]: r for r in request_records
}

unit_lookup = {
    u["unit_id"]: u for u in unit_records
}

# 2. Create optimization model
model = cp_model.CpModel()

assignment = {}
deployment = {}

# 3. Deployment variables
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

# 4. Compatible assignment variables
for unit in unit_records:
    uid = unit["unit_id"]

    for request in request_records:
        rid = request["request_id"]
        cid = request["community_id"]

        compatible = (
            request["service_type"]
            in unit["capabilities"]
        )

        sufficient_capacity = (
            request["requested_capacity"]
            <= unit["remaining_capacity"]
        )

        if compatible and sufficient_capacity:
            assignment[uid, rid] = model.NewBoolVar(
                f"assign_{uid}_{rid}"
            )

            model.Add(
                assignment[uid, rid]
                <= deployment[uid, cid]
            )

# 5. Request assignment uniqueness
for request in request_records:
    rid = request["request_id"]

    variables = [
        variable
        for (uid, request_id), variable
        in assignment.items()
        if request_id == rid
    ]

    if variables:
        model.Add(sum(variables) <= 1)

# 6. Unit capacity constraints
for unit in unit_records:
    uid = unit["unit_id"]

    model.Add(
        sum(
            variable * int(
                request_lookup[rid]["requested_capacity"]
            )
            for (unit_id, rid), variable
            in assignment.items()
            if unit_id == uid
        ) <= int(unit["remaining_capacity"])
    )

# 7. Prevent unused deployments
for unit in unit_records:
    uid = unit["unit_id"]

    for cid in community_ids:
        related = [
            variable
            for (unit_id, rid), variable
            in assignment.items()
            if unit_id == uid
            and request_lookup[rid]["community_id"] == cid
        ]

        model.Add(
            deployment[uid, cid] <= sum(related)
        )

# 8. Approved strengthened upper bounds
max_communities = min(
    len(available),
    len(communities)
)

community_totals = (
    requests.groupby("community_id")["requested_capacity"]
    .sum()
    .sort_values(ascending=False)
)

capacity_upper_bound = int(
    community_totals.head(max_communities).sum()
)

max_requests_per_community = int(
    requests.groupby("community_id").size().max()
)

request_upper_bound = (
    max_communities * max_requests_per_community
)

objective_expression = sum(
    variable * int(
        request_lookup[rid]["requested_capacity"]
    )
    for (uid, rid), variable
    in assignment.items()
)

model.Add(
    sum(assignment.values()) <= request_upper_bound
)

model.Add(
    objective_expression <= capacity_upper_bound
)

print("===== STRENGTHENED FORMULATION =====")
print("Maximum communities:", max_communities)
print("Request count upper bound:", request_upper_bound)
print("Capacity upper bound:", capacity_upper_bound)

# 9. Preserve original objective
model.Maximize(objective_expression)

# 10. Preserve approved solver configuration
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

# 11. Extract simulated recommendations
recommendations = []

for (uid, rid), variable in assignment.items():
    if solver.Value(variable) == 1:
        request = request_lookup[rid]

        recommendations.append({
            "unit_id": uid,
            "request_id": rid,
            "community_id": request["community_id"],
            "service_type": request["service_type"],
            "requested_capacity": request["requested_capacity"],
            "priority": request["priority"]
        })

result = pd.DataFrame(recommendations)

assert not result.empty
assert result["request_id"].is_unique

assert set(result["unit_id"]).issubset(
    set(available["unit_id"])
)

# 12. Independently verify constraints
for row in recommendations:
    unit = unit_lookup[row["unit_id"]]

    assert row["service_type"] in unit["capabilities"]

for uid, group in result.groupby("unit_id"):
    assert group["requested_capacity"].sum() <= (
        unit_lookup[uid]["remaining_capacity"]
    )

    assert group["community_id"].nunique() <= 1

fulfilled_capacity = int(
    result["requested_capacity"].sum()
)

total_requested = int(
    requests["requested_capacity"].sum()
)

unmet_capacity = total_requested - fulfilled_capacity

fulfilled_requests = len(result)
unfulfilled_requests = len(requests) - fulfilled_requests

assert fulfilled_capacity == round(solver.ObjectiveValue())
assert fulfilled_capacity <= capacity_upper_bound
assert fulfilled_capacity <= 275
assert fulfilled_requests <= request_upper_bound
assert result["community_id"].nunique() <= max_communities
assert unmet_capacity >= 0

objective_bound = solver.BestObjectiveBound()
absolute_gap = max(0, objective_bound - fulfilled_capacity)

relative_gap = (
    100 * absolute_gap / objective_bound
    if objective_bound > 0 else 0
)

print("Solver wall time:", round(solver.WallTime(), 6))
print("Objective value:", solver.ObjectiveValue())
print("Best objective bound:", objective_bound)
print("Absolute optimality gap:", absolute_gap)
print("Relative optimality gap (%):", round(relative_gap, 4))
print("Compatible assignment variables:", len(assignment))

# 13. Allocation summary
print("\n===== ALLOCATION SUMMARY =====")
print("Total requests:", len(requests))
print("Recommended requests:", fulfilled_requests)
print("Unfulfilled requests:", unfulfilled_requests)
print("Total requested capacity:", total_requested)
print("Fulfilled capacity:", fulfilled_capacity)
print("Unmet capacity:", unmet_capacity)
print("Available capacity:", 275)

print(
    "Capacity fulfillment percentage:",
    round(100 * fulfilled_capacity / total_requested, 4)
)

print(
    "Request fulfillment percentage:",
    round(100 * fulfilled_requests / len(requests), 4)
)

print(
    "Available capacity utilization percentage:",
    round(100 * fulfilled_capacity / 275, 4)
)

print(
    "Communities served:",
    result["community_id"].nunique()
)

# 14. Unit-level results
print("\n===== UNIT ALLOCATION SUMMARY =====")

for uid, group in result.groupby("unit_id"):
    print(
        f"{uid}: "
        f"community={group['community_id'].iloc[0]}, "
        f"requests={len(group)}, "
        f"allocated_capacity={group['requested_capacity'].sum()}, "
        f"available_capacity={unit_lookup[uid]['remaining_capacity']}"
    )

# 15. Service-level results
print("\n===== SERVICE-LEVEL FULFILLMENT =====")

for service, group in requests.groupby("service_type"):
    requested = int(group["requested_capacity"].sum())

    fulfilled = int(
        result.loc[
            result["service_type"] == service,
            "requested_capacity"
        ].sum()
    )

    print(
        f"{service}: "
        f"requested={requested}, "
        f"fulfilled={fulfilled}, "
        f"unmet={requested - fulfilled}"
    )

# 16. Priority-level results
print("\n===== PRIORITY-LEVEL RECOMMENDATIONS =====")

for priority in ["routine", "urgent", "crisis"]:
    total = int(
        (requests["priority"] == priority).sum()
    )

    recommended = int(
        (result["priority"] == priority).sum()
    )

    print(
        f"{priority}: "
        f"total={total}, "
        f"recommended={recommended}"
    )

# 17. Compare original and strengthened formulations
print("\n===== FORMULATION COMPARISON =====")

print(
    "Original solver status: FEASIBLE",
    "| Strengthened:", status_name
)

print(
    "Original execution time: 60.026749",
    "| Strengthened:", round(solver.WallTime(), 6)
)

print(
    "Original objective: 67",
    "| Strengthened:", fulfilled_capacity
)

print(
    "Original objective bound: 194",
    "| Strengthened:", objective_bound
)

print(
    "Original recommended requests: 31",
    "| Strengthened:", fulfilled_requests
)

print(
    "Original relative gap (%): 65.4639",
    "| Strengthened:", round(relative_gap, 4)
)

# 18. Final validation
print("\n===== FINAL VALIDATION =====")
print("Available-unit eligibility: PASS")
print("Service capability compatibility: PASS")
print("Unit capacity constraints: PASS")
print("Request assignment uniqueness: PASS")
print("Single-community deployment: PASS")
print("Strengthened upper bounds: PASS")
print("Objective consistency: PASS")
print("Unmet demand accounting: PASS")
print("Strengthened optimization compatibility: PASS")
print("Actual assignments executed: NONE")
print("Autonomous execution: DISABLED")
print("Files modified: NONE")
