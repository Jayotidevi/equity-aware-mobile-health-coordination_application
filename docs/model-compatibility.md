# Model Compatibility Testing

## 1. Purpose

Stage: 5.5.7 — Model compatibility testing

Project: An Intelligent and Equity-Aware Autonomous Coordination
System for Mobile Health and Crisis Care Units in Underserved Communities.

This stage verifies the technical compatibility of demand prediction,
resource allocation optimization, and their integration using the
validated project datasets.

Status: Technical compatibility PASS.

All experiments are local, CPU-based simulations.
No real healthcare deployment or autonomous execution occurred.

## 2. Execution environment

- Python: 3.12.5
- scikit-learn: 1.9.1
- OR-Tools: 9.15.6755
- NumPy: 2.5.5
- Pandas: 3.1.2
- Environment: Existing project .venv
- GPU required: No
- Additional paid services: None

## 3. Validated input datasets

| Dataset | Records |
|---|---:|
| communities.csv | 20 |
| historical_demand.csv | 36500 |
| mobile_units.csv | 10 |
| service_requests.csv | 100 |
| travel_matrix.csv | 400 |
| Total | 37030 |

Historical demand covers January 1 through December 31, 2025,
with five service categories across 20 communities.

Eight mobile units are available, with a combined remaining
capacity of 275.

The travel matrix is part of the validated dataset inventory but
was not used as an optimization constraint during these tests.

## 4. Historical feature preparation

Approved prediction features:

1. population
2. vulnerability_index
3. access_gap
4. service_type
5. is_weekend
6. day_of_year_sin
7. day_of_year_cos

Target: request_count

Community identifiers are used for joining and reporting,
not as prediction features.

### Chronological separation

| Partition | Dates | Records | Feature shape |
|---|---|---:|---|
| Training | 2025-01-01 to 2025-09-30 | 27300 | (27300, 7) |
| Testing | 2025-10-01 to 2025-12-31 | 9200 | (9200, 7) |

Validated:

- Dataset merging
- Temporal separation
- Missing-value checks
- Duplicate checks
- Numerical feature validity
- Nonnegative integer target validity
- Community and service coverage
- Daily record completeness

Result: PASS.

## 5. Poisson regression compatibility

### 5.1 Preprocessing

ColumnTransformer and Pipeline were used to ensure that
preprocessing was fitted exclusively on training data.

- StandardScaler: population, vulnerability_index, access_gap
- OneHotEncoder: service_type, five categories
- Temporal features: passed through without scaling

Original features: 7
Transformed features: 11

### 5.2 Model configuration

| Parameter | Value |
|---|---|
| Estimator | PoissonRegressor |
| alpha | 0.1 |
| max_iter | 1000 |
| solver | lbfgs |
| tol | 0.0001 |
| fit_intercept | True |

The baseline predicts the historical training-set mean
for each service category.

No hyperparameter tuning was conducted.

### 5.3 Held-out evaluation results

| Metric | Poisson regression | Service-mean baseline |
|---|---:|---:|
| MAE | 1.614153 | 2.135426 |
| RMSE | 2.140264 | 2.996743 |
| Mean Poisson deviance | 1.183776 | 1.897953 |
| D2 score | 0.669285 | 0.469764 |
| Mean observed demand | 4.307500 | 4.307500 |
| Mean predicted demand | 4.387601 | 3.860989 |

Model iterations: 21
Convergence warnings: 0
Test predictions: 9200
Minimum prediction: 0.561718
Maximum prediction: 17.616004

All predictions were finite and strictly positive.

### 5.4 Service-specific results

| Service | Observed mean | Predicted mean | Model MAE | Baseline MAE |
|---|---:|---:|---:|---:|
| crisis_support | 0.9141 | 1.4756 | 0.9312 | 0.7992 |
| general_health | 9.1484 | 8.7435 | 2.4185 | 3.8596 |
| mental_health_support | 3.6446 | 3.7307 | 1.5592 | 1.9576 |
| preventive_screening | 4.8228 | 4.7813 | 1.7352 | 2.3426 |
| vaccination | 3.0076 | 3.2069 | 1.4267 | 1.7182 |

The model outperformed the baseline in aggregate and in four
of five service categories.

Crisis-support prediction exhibited higher MAE and
overprediction of mean demand.

This limitation is deferred to Stage 13.

The saved test reproduced all previously reported metrics
at the displayed numerical precision.

Result: PASS.

## 6. CP-SAT optimization compatibility

### 6.1 Approved operational constraints

- Only available mobile units are eligible.
- Service capabilities must match requested services.
- Shared unit capacity cannot be exceeded.
- Each individual request is assigned at most once.
- Each unit serves at most one community per planning day.
- Aggregate allocation cannot exceed community-service demand.
- Partial aggregate fulfillment is permitted.
- All results are simulated recommendations.

Objective: Maximize fulfilled demand capacity.

### 6.2 Solver configuration

| Parameter | Value |
|---|---:|
| Random seed | 42 |
| Search workers | 1 |
| Maximum solving time | 60 seconds |

Equity weights, travel restrictions, operational priority
objectives, and autonomous execution are excluded at this stage.

### 6.3 Initial request allocation

Total requests: 100
Requested capacity: 194
Available capacity: 275
Compatible assignment variables: 425

| Metric | Original formulation |
|---|---:|
| Solver status | FEASIBLE |
| Objective value | 67 |
| Objective upper bound | 194 |
| Absolute gap | 127 |
| Relative gap (%) | 65.4639 |
| Recommended requests | 31 |
| Unfulfilled requests | 69 |
| Fulfilled capacity | 67 |
| Unmet capacity | 127 |
| Capacity fulfillment (%) | 34.5361 |
| Capacity utilization (%) | 24.3636 |
| Communities served | 8 |

Original inline solver time: 60.026749 seconds.
Saved-script solver time: 60.010896 seconds.

The saved script reproduced the original allocation
recommendations and objective value.

Result: PASS.

### 6.4 Strengthened optimization formulation

Mathematically valid redundant constraints were introduced
without changing the original feasible solution space.

Maximum communities: 8
Maximum fulfilled requests: 40
Derived capacity upper bound: 92

| Metric | Original | Strengthened |
|---|---:|---:|
| Solver status | FEASIBLE | FEASIBLE |
| Solver time (seconds) | 60.026749 | 60.011059 |
| Objective value | 67 | 64 |
| Objective upper bound | 194 | 92 |
| Absolute gap | 127 | 28 |
| Relative gap (%) | 65.4639 | 30.4348 |
| Recommended requests | 31 | 27 |
| Fulfilled capacity | 67 | 64 |
| Unmet capacity | 127 | 130 |
| Capacity fulfillment (%) | 34.5361 | 32.9897 |
| Communities served | 8 | 8 |

The strengthened formulation improved the objective bound,
but did not improve the feasible objective or execution time.

Combining the two valid runs establishes an optimal objective
interval of 67 through 92 for this initial request scenario.

Optimality was not established.

Result: PASS for technical compatibility.

### 6.5 Historical high-demand scenario

Peak demand date: 2025-12-10
Historical daily demand: 526
Community-service records: 100
Available capacity: 275
Allocation variables: 374
Deployment variables: 160

| Metric | Result |
|---|---:|
| Solver status | FEASIBLE |
| Solver time (seconds) | 60.005892 |
| Fulfilled demand | 169 |
| Unmet demand | 357 |
| Minimum aggregate shortage | 251 |
| Additional unmet demand | 106 |
| Objective upper bound | 275 |
| Absolute gap | 106 |
| Relative gap (%) | 38.5455 |
| Demand fulfillment (%) | 32.1293 |
| Capacity utilization (%) | 61.4545 |
| Communities served | 6 |

Community coverage:

- Fully served: 1
- Partially served: 5
- Unserved: 14

Service-level results:

| Service | Demand | Fulfilled | Unmet |
|---|---:|---:|---:|
| crisis_support | 24 | 8 | 16 |
| general_health | 211 | 76 | 135 |
| mental_health_support | 96 | 29 | 67 |
| preventive_screening | 116 | 36 | 80 |
| vaccination | 79 | 20 | 59 |

All implemented allocation constraints passed validation.

The additional unmet demand cannot be attributed exclusively
to operational constraints because solver optimality remains
unresolved.

Result: PASS.

## 7. Prediction-optimization integration

### 7.1 Forecast methodology

The approved Poisson regression model was retrained using
all 36500 historical records from 2025.

Forecast date: 2026-01-01
Forecast horizon: One day
Communities: 20
Service categories: 5
Predictions: 100
Model iterations: 21

The previously reported held-out evaluation remains separate
from this full-dataset model fit.

### 7.2 Integer demand conversion

Ceiling rounding converts each continuous prediction to an
integer planning demand.

One predicted demand count is provisionally interpreted as
one operational capacity unit.

| Metric | Result |
|---|---:|
| Minimum prediction | 0.767740 |
| Maximum prediction | 17.544141 |
| Continuous predicted demand | 480.850325 |
| Integer planning demand | 525 |
| Rounding overhead | 44.149675 |
| Rounding overhead (%) | 9.1816 |

All 100 community-service planning demand values were
successfully transferred to the optimization engine.

### 7.3 Integrated optimization results

| Metric | Result |
|---|---:|
| Available units | 8 |
| Available capacity | 275 |
| Allocation variables | 400 |
| Deployment variables | 160 |
| Community demand upper bound | 287 |
| Objective upper bound | 275 |
| Solver status | FEASIBLE |
| Solver time (seconds) | 60.007965 |
| Fulfilled planning demand | 163 |
| Unmet planning demand | 362 |
| Minimum aggregate shortage | 250 |
| Additional unmet demand | 112 |
| Absolute optimality gap | 112 |
| Relative gap (%) | 40.7273 |
| Planning demand fulfillment (%) | 31.0476 |
| Capacity utilization (%) | 59.2727 |
| Communities served | 7 |

### 7.4 Integrated service-level results

| Service | Predicted | Planning | Fulfilled | Unmet |
|---|---:|---:|---:|---:|
| crisis_support | 32.0186 | 42 | 7 | 35 |
| general_health | 192.4248 | 201 | 75 | 126 |
| mental_health_support | 81.6627 | 90 | 23 | 67 |
| preventive_screening | 104.8084 | 114 | 34 | 80 |
| vaccination | 69.9359 | 78 | 24 | 54 |

All prediction, transfer, allocation, capacity, and
unmet-demand accounting checks passed.

Result: PASS.

## 8. Consolidated compatibility results

| Test | Runtime | Syntax | Exit code |
|---|---|---|---:|
| Historical feature preparation | PASS | PASS | 0 |
| Poisson regression | PASS | PASS | 0 |
| Initial allocation | PASS | PASS | 0 |
| Strengthened allocation | PASS | PASS | 0 |
| Historical high-demand allocation | PASS | PASS | 0 |
| Prediction-optimization integration | PASS | PASS | 0 |

All optimization scenarios returned FEASIBLE solutions.

Relative gaps reported in these experiments are normalized
by the objective upper bound, rather than representing the
solver's native relative-gap parameter.

Different demand scenarios are not controlled comparative
experiments and should not be interpreted as such.

## 9. Permanent test inventory

Directory: tests/compatibility/

| File | Bytes | Lines |
|---|---:|---:|
| test_prediction_features.py | 4505 | 179 |
| test_poisson_regression.py | 7353 | 319 |
| test_initial_allocation.py | 8884 | 331 |
| test_strengthened_allocation.py | 10075 | 401 |
| test_historical_demand_allocation.py | 10729 | 462 |
| test_prediction_optimization_integration.py | 19434 | 792 |
| Total | 60980 | 2484 |

### SHA256 checksums

test_prediction_features.py:
e5b11ea583c69cb20b5cf196ecc4894201dcdaa99ffe78b0a70a29e4dd6adf19

test_poisson_regression.py:
a9c75518413e8da48e5ddee05b98c8c988dc3c4ea87f39330c4b9101468b683e

test_initial_allocation.py:
534d8ca4308c00617c66d7ac7efa5b7820dfd903b2092fc327921c08dd03ed54

test_strengthened_allocation.py:
695171d44c19733f9232e399160010c5e58e91ce72f0c5972731a4c8a2791355

test_historical_demand_allocation.py:
c4fb4df95f9408c1fff484a7ff0b72a6aaedcbb596d0f8c5a0ebf8e81814b12d

test_prediction_optimization_integration.py:
b1e63c82961c756b59a49fbd433b0106f8f6b638f432c9eb752857f0da58829d

Checksums identify the locally audited file versions.
They are not yet Git commit identifiers.

## 10. Reproduction commands

From the repository root with the existing .venv active:

    python tests/compatibility/test_prediction_features.py
    python tests/compatibility/test_poisson_regression.py
    python tests/compatibility/test_initial_allocation.py
    python tests/compatibility/test_strengthened_allocation.py
    python tests/compatibility/test_historical_demand_allocation.py
    python tests/compatibility/test_prediction_optimization_integration.py

These are standalone executable compatibility scripts,
not yet a formal Pytest test suite.

Time-limited CP-SAT runs may produce different feasible
solutions despite identical seeds and worker configuration.

## 11. Limitations and deferred development

| Limitation | Planned resolution stage |
|---|---|
| Crisis-support prediction weakness | Stage 13 |
| Synthetic demand and limited forecast evidence | Stage 13 |
| Ceiling rounding overhead | Stage 13-14 |
| Provisional demand-to-capacity conversion | Stage 13-14 |
| Solver efficiency and unresolved optimality | Stage 14 |
| Equity-aware allocation objectives | Stage 5.8 and 14 |
| Travel-time restrictions | Stage 5.8 and 14 |
| Conditional autonomous execution | Stage 5.9 and 15 |
| Crisis coordination and rescheduling | Stage 16 |
| Human oversight and audit workflow | Stage 17 |

Historical demand is synthetically generated using a Poisson
process. Prediction performance does not establish real-world
forecasting accuracy.

No observed January 1, 2026 demand is available to evaluate
the integrated next-day forecast.

The current optimization objective is not equity-aware.
Uneven community coverage is an experimental observation,
not sufficient evidence of unfairness.

All results represent simulated planning recommendations,
not actual delivered healthcare.

## 12. Conclusion

The prediction and optimization components are technically
compatible with the validated project datasets.

The complete prediction-to-optimization pipeline successfully:

- Prepares historical and forecast features.
- Trains a Poisson regression model.
- Generates valid demand predictions.
- Converts predictions into integer planning demand.
- Transfers demand to CP-SAT.
- Produces feasible capacity-constrained recommendations.
- Accounts for fulfilled and unmet demand.

No model artifacts were saved.
No existing datasets were modified by the tests.
No GPU or paid external services were required.
Autonomous execution remained disabled.

Technical compatibility: PASS.
Production readiness: Not yet established.
Data reproducibility audit: PASS (45/45 physical file checks).
Data documentation: Available.
Repository file integrity and documentation audit: PASS.
Git checkpoint and remote verification: Pending.

Related documentation:

- [Data Dictionary](data-dictionary.md)
- [Data Reproducibility](data-reproducibility.md)
- [Data Manifest](../data/manifest.json)
- [Data Workspace](../data/README.md)
