from pathlib import Path

import numpy as np
import pandas as pd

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

assert len(communities) == 20
assert len(demand) == 36500

# 3. Join historical demand and community features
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

assert len(data) == 36500

# 4. Prepare temporal features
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

# 5. Define approved features and target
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

# 6. Chronological training/testing split
train = data[
    data["date"] < "2025-10-01"
].copy()

test = data[
    data["date"] >= "2025-10-01"
].copy()

X_train = train[features]
y_train = train[target]

X_test = test[features]
y_test = test[target]

# 7. Validate dimensions and temporal separation
assert X_train.shape == (27300, 7)
assert X_test.shape == (9200, 7)

assert y_train.shape == (27300,)
assert y_test.shape == (9200,)

assert train["date"].min() == pd.Timestamp("2025-01-01")
assert train["date"].max() == pd.Timestamp("2025-09-30")

assert test["date"].min() == pd.Timestamp("2025-10-01")
assert test["date"].max() == pd.Timestamp("2025-12-31")

assert train["date"].max() < test["date"].min()

# 8. Validate feature and target quality
assert not data[features + [target]].isna().any().any()

assert not data.duplicated(
    ["community_id", "date", "service_type"]
).any()

numeric_features = [
    feature for feature in features
    if feature != "service_type"
]

assert np.isfinite(
    data[numeric_features].to_numpy(dtype=float)
).all()

target_values = data[target].to_numpy(dtype=float)

assert np.isfinite(target_values).all()
assert (target_values >= 0).all()
assert (target_values == np.floor(target_values)).all()

# 9. Verify community and service coverage
expected_communities = set(
    communities["community_id"]
)

expected_services = set(demand["service_type"])

assert len(expected_communities) == 20
assert len(expected_services) == 5

assert set(train["community_id"]) == expected_communities
assert set(test["community_id"]) == expected_communities

assert set(train["service_type"]) == expected_services
assert set(test["service_type"]) == expected_services

assert train.groupby("date").size().eq(100).all()
assert test.groupby("date").size().eq(100).all()

# 10. Report verified results
print("===== HISTORICAL FEATURE PREPARATION =====")
print("Historical records:", len(data))
print("Communities:", len(expected_communities))
print("Service categories:", len(expected_services))
print("Original features:", len(features))
print("Target:", target)

print("\n===== CHRONOLOGICAL SPLIT =====")
print("Training records:", len(train))
print("Training start:", train["date"].min().date())
print("Training end:", train["date"].max().date())
print("Testing records:", len(test))
print("Testing start:", test["date"].min().date())
print("Testing end:", test["date"].max().date())

print("\n===== FEATURE DIMENSIONS =====")
print("X_train:", X_train.shape)
print("y_train:", y_train.shape)
print("X_test:", X_test.shape)
print("y_test:", y_test.shape)

print("\n===== FINAL VALIDATION =====")
print("Dataset merge: PASS")
print("Chronological separation: PASS")
print("Feature dimensions: PASS")
print("Missing-value validation: PASS")
print("Duplicate validation: PASS")
print("Numerical feature validity: PASS")
print("Target validity: PASS")
print("Community coverage: PASS")
print("Service coverage: PASS")
print("Daily record completeness: PASS")
print("Historical feature preparation: PASS")
print("Model trained: NO")
print("GPU required: NO")
print("Files modified by test: NONE")
