# Stage 5.4 — Intelligence component smoke tests

Evidence: user-reported PowerShell execution, 6 December 2026. Stage 5.3 closed at befeda47b21c71418b0bacfb337f3bddb9945d93 (clean working tree and matching origin/main). Input: active root .venv and requirements.txt (72 pinned packages); Python 3.12.5, NumPy 2.5.5, scikit-learn 1.9.1 and OR-Tools 9.15.6755. CPU-only. All four tests passed with exit code 0. No application source files were created by the inline tests. Commands below reproduce the executed logic (comments and whitespace condensed); outputs are the reported results, not new executions.

## 5.4.1 — Poisson regression

Verify CPU fit/predict on six synthetic population/count observations. Population feature is in thousands; test inputs 3 and 5 are also training feature values, not held-out evaluation. Check shape, finite and nonnegative predictions.

**Execution (PowerShell, project root, active .venv):**

```powershell
@'
import numpy as np
from sklearn.linear_model import PoissonRegressor

X = np.array([[1], [2], [3], [4], [5], [6]])
y = np.array([2, 3, 5, 7, 10, 14])
model = PoissonRegressor(alpha=0.1, max_iter=1000)
model.fit(X, y)
X_test = np.array([[3], [5]])
predictions = model.predict(X_test)
assert predictions.shape == (2,)
assert np.all(np.isfinite(predictions))
assert np.all(predictions >= 0)
print("Model: PoissonRegressor")
print("Training samples:", len(X))
print("Test inputs:", X_test.flatten().tolist())
print("Predicted demand:", predictions.tolist())
print("Poisson regression smoke test: PASS")
'@ | python -
$LASTEXITCODE
```

**Actual output (PASS):**

```text
Model: PoissonRegressor
Training samples: 6
Test inputs: [3, 5]
Predicted demand: [4.659983979149146, 9.8450681124236]
Poisson regression smoke test: PASS
0
```

## 5.4.2 — CP-SAT feasible allocation

Verify capability, availability and capacity constraints with demand 15. Eligible units U1 and U2 supply 18 combined capacity. Minimize deployed units under strict full coverage.

**Execution (PowerShell, project root, active .venv):**

```powershell
@'
from ortools.sat.python import cp_model

units = {
    "U1": {"capacity": 10, "compatible": True, "available": True},
    "U2": {"capacity": 8, "compatible": True, "available": True},
    "U3": {"capacity": 15, "compatible": True, "available": False},
    "U4": {"capacity": 20, "compatible": False, "available": True},
}

demand = 15

model = cp_model.CpModel()
assigned = {
    unit_id: model.NewBoolVar(f"assign_{unit_id}")
    for unit_id in units
}
for unit_id, unit in units.items():
    if not unit["compatible"] or not unit["available"]:
        model.Add(assigned[unit_id] == 0)
model.Add(
    sum(units[u]["capacity"] * assigned[u] for u in units)
    >= demand
)
model.Minimize(sum(assigned.values()))
solver = cp_model.CpSolver()
solver.parameters.random_seed = 42
solver.parameters.num_search_workers = 1
status = solver.Solve(model)

assert status == cp_model.OPTIMAL
selected = [u for u in units if solver.Value(assigned[u]) == 1]
capacity = sum(units[u]["capacity"] for u in selected)
assert set(selected) == {"U1", "U2"}
assert capacity >= demand
assert all(units[u]["available"] for u in selected)
assert all(units[u]["compatible"] for u in selected)
print("Solver status:", solver.StatusName(status))
print("Community demand:", demand)
print("Selected units:", selected)
print("Combined capacity:", capacity)
print("CP-SAT feasible allocation smoke test: PASS")
'@ | python -
$LASTEXITCODE
```

**Actual output (PASS):**

```text
Solver status: OPTIMAL
Community demand: 15
Selected units: ['U1', 'U2']
Combined capacity: 18
CP-SAT feasible allocation smoke test: PASS
0
```

## 5.4.3 — CP-SAT infeasible allocation

Keep the same units and constraints, raise demand to 25. Eligible capacity 18 is insufficient by 7. Verify INFEASIBLE without querying solution values.

**Execution (PowerShell, project root, active .venv):**

```powershell
@'
from ortools.sat.python import cp_model

units = {
    "U1": {"capacity": 10, "compatible": True, "available": True},
    "U2": {"capacity": 8, "compatible": True, "available": True},
    "U3": {"capacity": 15, "compatible": True, "available": False},
    "U4": {"capacity": 20, "compatible": False, "available": True},
}

demand = 25

model = cp_model.CpModel()
assigned = {
    unit_id: model.NewBoolVar(f"assign_{unit_id}")
    for unit_id in units
}
for unit_id, unit in units.items():
    if not unit["compatible"] or not unit["available"]:
        model.Add(assigned[unit_id] == 0)
model.Add(
    sum(units[u]["capacity"] * assigned[u] for u in units)
    >= demand
)
model.Minimize(sum(assigned.values()))
solver = cp_model.CpSolver()
solver.parameters.random_seed = 42
solver.parameters.num_search_workers = 1
status = solver.Solve(model)

eligible_capacity = sum(
    unit["capacity"] for unit in units.values()
    if unit["compatible"] and unit["available"]
)
assert status == cp_model.INFEASIBLE
assert eligible_capacity < demand
print("Solver status:", solver.StatusName(status))
print("Community demand:", demand)
print("Eligible capacity:", eligible_capacity)
print("Capacity shortage:", demand - eligible_capacity)
print("CP-SAT infeasible allocation smoke test: PASS")
'@ | python -
$LASTEXITCODE
```

**Actual output (PASS):**

```text
Solver status: INFEASIBLE
Community demand: 25
Eligible capacity: 18
Capacity shortage: 7
CP-SAT infeasible allocation smoke test: PASS
0
```

## 5.4.4 — Prediction-to-optimization compatibility

Fit/predict, convert expected counts upward with math.ceil, then allocate each unit to at most one community. C1 needs 5 and receives U2 (capacity 8); C2 needs 10 and receives U1 (capacity 10). Verify optimal assignment and capacity.

**Execution (PowerShell, project root, active .venv):**

```powershell
@'
import math
import numpy as np
from sklearn.linear_model import PoissonRegressor
from ortools.sat.python import cp_model

X = np.array([[1], [2], [3], [4], [5], [6]])
y = np.array([2, 3, 5, 7, 10, 14])
predictor = PoissonRegressor(alpha=0.1, max_iter=1000)
predictor.fit(X, y)
X_test = np.array([[3], [5]])
predictions = predictor.predict(X_test)
assert predictions.shape == (2,)
assert np.all(np.isfinite(predictions))
assert np.all(predictions >= 0)
demand = {
    "C1": math.ceil(float(predictions[0])),
    "C2": math.ceil(float(predictions[1])),
}
units = {
    "U1": {"capacity": 10, "compatible": True, "available": True},
    "U2": {"capacity": 8, "compatible": True, "available": True},
    "U3": {"capacity": 15, "compatible": True, "available": False},
    "U4": {"capacity": 20, "compatible": False, "available": True},
}
model = cp_model.CpModel()
assigned = {
    (u, c): model.NewBoolVar(f"assign_{u}_{c}")
    for u in units for c in demand
}
for u in units:
    model.Add(sum(assigned[u, c] for c in demand) <= 1)
for u in units:
    if not units[u]["compatible"] or not units[u]["available"]:
        for c in demand:
            model.Add(assigned[u, c] == 0)
for c in demand:
    model.Add(
        sum(units[u]["capacity"] * assigned[u, c] for u in units)
        >= demand[c]
    )
model.Minimize(sum(assigned.values()))
solver = cp_model.CpSolver()
solver.parameters.random_seed = 42
solver.parameters.num_search_workers = 1
status = solver.Solve(model)
assert status == cp_model.OPTIMAL
allocation = {
    c: [u for u in units if solver.Value(assigned[u, c]) == 1]
    for c in demand
}
assert allocation == {"C1": ["U2"], "C2": ["U1"]}
for c in demand:
    capacity = sum(units[u]["capacity"] for u in allocation[c])
    assert capacity >= demand[c]
print("Predicted demand:", predictions.tolist())
print("Integer demand:", demand)
print("Solver status:", solver.StatusName(status))
print("Community allocation:", allocation)
print("Prediction-to-optimization smoke test: PASS")
'@ | python -
$LASTEXITCODE
```

**Actual output (PASS):**

```text
Predicted demand: [4.659983979149146, 9.8450681124236]
Integer demand: {'C1': 5, 'C2': 10}
Solver status: OPTIMAL
Community allocation: {'C1': ['U2'], 'C2': ['U1']}
Prediction-to-optimization smoke test: PASS
0
```

## Limitations and next stages

These are synthetic execution checks, not a trained application model, predictive accuracy evaluation, equity assessment, live API integration or autonomous dispatch. Alpha 0.1, max_iter 1000, seed 42, single solver worker, full coverage, minimum unit count and upward rounding are smoke-test settings only. No final equity objective, partial coverage policy or demand conversion rule is approved by these tests. Data generation/acquisition (5.5), persistence (5.6), workflows (5.7), equity methodology (5.8), autonomy (5.9), integration/testing (5.10), deployment (5.11) and readiness audit (5.12) remain pending. Stage 12 and Stage 20 milestones unchanged.

## 5.4.5–5.4.6 — Documentation and closure

Documentation prepared; local placement, integrity review and Git checkpoint pending. Download this file to docs/intelligence-smoke-tests.md; verify its SHA256 against the delivery message. Run the following only after reviewing the file; accept closure only when push succeeds, the tree is clean and local/remote hashes match.

```powershell
git status --short
Get-FileHash -LiteralPath .\docs\intelligence-smoke-tests.md -Algorithm SHA256
git add docs/intelligence-smoke-tests.md
git diff --cached --stat
git diff --cached -- docs/intelligence-smoke-tests.md
git commit -m "Document verified intelligence component smoke tests"
git push origin main
git status
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

No Stage 5.4 commit ID claimed yet. Next: Stage 5.5 data acquisition, generation and validation.
