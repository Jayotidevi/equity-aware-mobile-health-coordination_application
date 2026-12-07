import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import (
    mean_absolute_error,
    root_mean_squared_error,
    mean_poisson_deviance,
    d2_tweedie_score
)
from sklearn.exceptions import ConvergenceWarning


# 1. Resolve project root
ROOT = Path(__file__).resolve().parents[2]


# 2. Load validated datasets
communities = pd.read_csv(
    ROOT / "data/processed/communities.csv",
    dtype={"community_id": str, "geoid": str}
)

demand = pd.read_csv(
    ROOT / "data/synthetic/historical_demand.csv",
    dtype={"community_id": str}
)


# 3. Prepare prediction features
data = demand.merge(
    communities[
        [
            "community_id",
            "population",
            "vulnerability_index",
            "access_gap"
        ]
    ],
    on="community_id",
    how="left",
    validate="many_to_one"
)

data["date"] = pd.to_datetime(
    data["date"], errors="raise"
)

data["is_weekend"] = (
    data["date"].dt.day_of_week >= 5
).astype(int)

day_of_year = data["date"].dt.day_of_year

data["day_of_year_sin"] = np.sin(
    2 * np.pi * (day_of_year - 1) / 365
)

data["day_of_year_cos"] = np.cos(
    2 * np.pi * (day_of_year - 1) / 365
)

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


# 4. Chronological training/testing split
train = data[data["date"] < "2025-10-01"].copy()
test = data[data["date"] >= "2025-10-01"].copy()

X_train = train[features]
y_train = train[target]

X_test = test[features]
y_test = test[target]

assert len(data) == 36500
assert len(train) == 27300
assert len(test) == 9200

assert train["date"].max() < test["date"].min()

assert not data[features + [target]].isna().any().any()


# 5. Configure approved preprocessing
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


# 6. Configure approved Poisson regression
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


# 7. Train using training records only
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always", ConvergenceWarning)
    pipeline.fit(X_train, y_train)

convergence_warnings = [
    warning for warning in caught
    if issubclass(warning.category, ConvergenceWarning)
]

assert not convergence_warnings, (
    "Model convergence warning detected."
)

model = pipeline.named_steps["model"]


# 8. Verify transformed feature dimensions
X_train_transformed = (
    pipeline.named_steps["preprocessor"]
    .transform(X_train)
)

X_test_transformed = (
    pipeline.named_steps["preprocessor"]
    .transform(X_test)
)

assert X_train_transformed.shape == (27300, 11)
assert X_test_transformed.shape == (9200, 11)

assert np.isfinite(X_train_transformed).all()
assert np.isfinite(X_test_transformed).all()


# 9. Predict unseen test records
predictions = pipeline.predict(X_test)

assert len(predictions) == 9200
assert np.isfinite(predictions).all()
assert (predictions > 0).all()


# 10. Construct training-only baseline
service_means = train.groupby(
    "service_type"
)[target].mean()

baseline_predictions = (
    test["service_type"]
    .map(service_means)
    .to_numpy(dtype=float)
)

assert np.isfinite(baseline_predictions).all()
assert (baseline_predictions > 0).all()


# 11. Evaluate model and baseline
def evaluate(actual, predicted):
    return {
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": root_mean_squared_error(actual, predicted),
        "Mean Poisson deviance": mean_poisson_deviance(
            actual, predicted
        ),
        "D2 score": d2_tweedie_score(
            actual, predicted, power=1
        ),
        "Mean observed demand": np.mean(actual),
        "Mean predicted demand": np.mean(predicted)
    }


model_metrics = evaluate(
    y_test, predictions
)

baseline_metrics = evaluate(
    y_test, baseline_predictions
)

assert all(
    np.isfinite(list(model_metrics.values()))
)

assert all(
    np.isfinite(list(baseline_metrics.values()))
)


# 12. Report model compatibility
print("===== POISSON REGRESSION COMPATIBILITY =====")
print("Training records:", len(train))
print("Testing records:", len(test))
print("Original features:", len(features))
print("Transformed training shape:", X_train_transformed.shape)
print("Transformed testing shape:", X_test_transformed.shape)
print("Model iterations:", model.n_iter_)
print("Convergence warnings:", len(convergence_warnings))

print("\n===== PREDICTION VALIDITY =====")
print("Total predictions:", len(predictions))
print("Minimum prediction:", round(float(predictions.min()), 6))
print("Maximum prediction:", round(float(predictions.max()), 6))
print("All predictions finite: PASS")
print("All predictions strictly positive: PASS")


# 13. Model versus baseline comparison
print("\n===== MODEL VS BASELINE =====")

results = pd.DataFrame({
    "PoissonRegressor": model_metrics,
    "Service_mean_baseline": baseline_metrics
})

print(results.round(6).to_string())


# 14. Service-specific performance
print("\n===== MODEL PERFORMANCE BY SERVICE =====")

evaluation = test[
    ["community_id", "date", "service_type", target]
].copy()

evaluation["prediction"] = predictions

evaluation["baseline_prediction"] = (
    baseline_predictions
)

for service, group in evaluation.groupby("service_type"):

    mae = mean_absolute_error(
        group[target],
        group["prediction"]
    )

    baseline_mae = mean_absolute_error(
        group[target],
        group["baseline_prediction"]
    )

    print(
        f"{service}: "
        f"observed_mean={group[target].mean():.4f}, "
        f"predicted_mean={group['prediction'].mean():.4f}, "
        f"model_MAE={mae:.4f}, "
        f"baseline_MAE={baseline_mae:.4f}"
    )


# 15. Final validation
print("\n===== FINAL VALIDATION =====")
print("Training-only preprocessing: PASS")
print("Chronological separation: PASS")
print("Feature transformation: PASS")
print("Model convergence: PASS")
print("Prediction validity: PASS")
print("Evaluation metrics: PASS")
print("Baseline comparison: PASS")
print("Poisson regression compatibility: PASS")
print("GPU required: NO")
print("Model saved: NO")
print("Files modified by test: NONE")
