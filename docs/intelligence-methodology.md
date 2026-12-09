# Intelligence and coordination methodology

**Project:** An Intelligent and Equity-Aware Autonomous Coordination System for Mobile Health and Crisis Care Units in Underserved Communities

**Scope:** Stages 5.8–5.9 — approved initial design, not implementation or empirical validation. Simulation only; no clinical diagnosis, triage or real-world dispatch.

## 1. Equity assessment (5.8)

For community i, define E_i = 0.5 V_i + 0.5 A_i, where V_i is the normalized CDC social vulnerability index and A_i is the synthetic healthcare access gap. Both inputs must be finite and in [0,1]. The general form is E_i = w_v V_i + w_a A_i, with nonnegative weights summing to one. The initial weights are simulation assumptions, not validated healthcare policy. Population enters demand prediction, not the equity score. Assess every included community, including those receiving no allocation. Store inputs, score, methodology version, parameters and exact assessment references in the existing equity and allocation tables. Reject missing or invalid required inputs rather than silently imputing them.

## 2. Demand and allocation

Use the selected scikit-learn PoissonRegressor with the established population, vulnerability, access gap, service and temporal features. Predict nonnegative expected service counts; preserve continuous predictions and explicitly document integer demand conversion (initial planning approach: ceiling per community-service cell). Actual request matching remains distinct from aggregate forecast allocation. Do not add overlapping forecasts and observed requests without an explicit reconciliation rule.

For a daily planning period, let x_ius be nonnegative integer allocated service capacity for community i, unit u and service s. Let D_is denote represented integer demand and C_u the available capacity from the authoritative capacity period. Let y_iu be a binary destination selection variable. Maximize sum_i,u,s (1 + lambda E_i) x_ius. Use lambda=1 for the initial equity-aware run and lambda=0 for the fulfillment-only baseline. Convert coefficients to integers using a documented common scale and rounding convention (implementation default proposal: 10000, nearest integer); retain the same scale and constraints for comparisons.

Hard constraints:

- Sum over units of x_ius <= D_is.
- Sum over communities and services of x_ius <= C_u.
- x_ius = 0 for unavailable units or unsupported services.
- x_ius <= min(C_u,D_is) y_iu; sum over communities of y_iu <= 1 for each unit.
- Exclude destinations that violate applicable travel or scheduling constraints. Maximum travel time remains unset until an explicit simulation policy is established; do not authorize autonomous deployments with an unresolved required travel policy.
- Assignment authorization separately enforces request uniqueness, current capability, capacity, status, schedule and oversight constraints. Aggregate recommendations are not authorization or an individual assignment.

Use OR-Tools CP-SAT. Record solver status, objective, bound, runtime and configuration. Only FEASIBLE or OPTIMAL completed runs can supply recommendations; do not claim optimality for FEASIBLE. Secondary travel minimization may be performed with primary objective fixed at the established value; label it conditional on that value if optimality was not established. Use selected destination travel burden consistently (e.g., total travel minutes per unit deployment, not multiplied by allocated service count). Record the exact convention during implementation.

## 3. Evaluation plan

Compare lambda=0 and lambda=1 on identical input snapshots, constraints, solver settings and time budgets. Report overall fulfilled capacity / represented demand, unmet demand, group-specific fulfillment rates, high-vulnerability community coverage, unit utilization and travel burden. Use existing vulnerability strata [0,.25), [.25,.5), [.5,.75), [.75,1]; report numerator and denominator and mark zero-denominator rates not applicable. Define coverage as the fraction of communities with positive demand receiving positive allocation. Define utilization as allocated capacity divided by eligible available capacity. Report both absolute results and trade-offs. Sensitivity to weights and lambda belongs to implementation evaluation, not a preliminary experiment. Compare solver bounds when solutions are not optimal. A higher weighted objective does not by itself demonstrate equity improvement. Synthetic demand and access gap cannot establish real healthcare effectiveness.

## 4. Conditional autonomy (5.9)

Level B: conditional autonomous coordination with human oversight. Recommendations are distinct from authorization. The initial default remains autonomy disabled until implementation, policy completion and validation. The existing routine simulated human authorization service is a foundation, not authenticated production oversight.

| Condition | Decision |
|---|---|
| Routine assignment or rescheduling, enabled policy and all checks pass | Eligible for automatic authorization |
| Urgent request | Human review |
| Crisis request | Human review and escalation |
| Capability mismatch or invalid candidate | Reject candidate |
| Insufficient capacity or schedule conflict | Alternative feasible recommendation or unmet request/review |
| Missing, invalid or stale required information | Block automatic execution |
| Autonomy disabled or required policy unset | Recommendation only; human execution only where allowed and feasible |
| Human override | Revalidate hard constraints before execution |

Check current request state, priority, unit availability, capability, shared capacity, active assignment uniqueness, schedule, travel, applicable configuration and authorization. Recheck mutable state inside the write transaction before committing. No human override bypasses hard constraints. No automatic clinical triage or clinical decisions. Authenticated reviewer identity and permissions must be implemented before representing reviewer authorization as authenticated.

## 5. Dynamic coordination and persistence

Reassess on changes to request status, unit availability/capability/capacity, demand or deployment disruption. Preserve predecessors and historical records; release only unused reservations and retain consumed capacity. Replacement assignment/deployment and capacity changes must be atomic. Ensure repeated event handling does not duplicate operational effects. Record successful action and audit together; rollback failed operational changes and record failure separately where possible. Use existing SQLite transaction services, extending them in the designated implementation stages for rescheduling, daily capacity transitions and oversight. Do not treat unimplemented operations as available.

## 6. Explainability and interface integration

Display candidate eligibility and rejection reasons, requested service and capacity, selected unit, equity contribution where applicable, solver status, relevant operational constraints, authorization source and decision reason. Clearly distinguish recommendations, pending review and authorized execution. Store configuration/input snapshots and decision evidence using the existing schema. The Next.js interface and FastAPI backend will implement the approved routes and workflows in docs/application-design.md.

## 7. Implementation acceptance criteria

- Equity score bounds, valid endpoints, weight validation and missing-input rejection.
- Allocation respects demand, capability, availability, shared capacity and destination constraints; unusable solver outcomes cannot authorize actions.
- Matched baseline/equity comparison reports distributional outcomes and solver limitations.
- Routine eligible decisions succeed only with enabled, complete policy; urgent/crisis and invalid data cannot auto-authorize.
- Human override cannot violate hard constraints; rescheduling rollback and repeat-event handling preserve state and history.
- Explanations and audits reflect actual inputs, decisions and outcomes.

These are essential implementation tests, not completed results. No additional preliminary experiments are required.

## 8. Configuration and remaining decisions

Approved initial settings: vulnerability weight 0.50, access gap weight 0.50, lambda 1.00, daily planning, Level B autonomy, mandatory human review for urgent/crisis, autonomy disabled by default. Maximum travel time and detailed scheduling policy remain unresolved and must be explicitly set before autonomous deployment. Integer coefficient scaling and demand conversion conventions are implementation details to record and verify. Apply the approved settings to operational_constraints.json when implementing the respective engines; this document does not modify the validated baseline configuration or its manifest. Preserve source datasets and update provenance when changing versioned configuration.

**Status:** Methodology approved; installation of this design document pending. Prediction, allocation, autonomy, rescheduling and interface functionality remain to be implemented and evaluated. Next: consolidated Stages 5.10–5.11 testing, integration and deployment strategy.
