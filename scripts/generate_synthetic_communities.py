"""Generate deterministic, fully synthetic community profiles.

This utility supports offline application setup and testing.
All generated community attributes are fictional.
The original public-data community dataset is never overwritten.
"""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

SEED = 42
COMMUNITY_COUNT = 20
MIN_POPULATION = 1000
MAX_POPULATION = 7000

COLUMNS = [
    "community_id",
    "geoid",
    "community_name",
    "state",
    "county",
    "population",
    "vulnerability_index",
    "access_gap",
    "latitude",
    "longitude",
    "data_source",
    "population_source",
    "vulnerability_source",
    "access_gap_source",
    "location_source",
    "population_source_year",
    "vulnerability_source_year",
    "access_gap_source_year",
    "is_synthetic"
]


# ============================================================
# 1. GENERATE SYNTHETIC COMMUNITY ATTRIBUTES
# ============================================================

def generate_communities():

    rng = np.random.default_rng(SEED)

    # Synthetic population counts
    populations = rng.integers(
        MIN_POPULATION,
        MAX_POPULATION + 1,
        size=COMMUNITY_COUNT
    )

    # Five communities in each vulnerability stratum
    vulnerability = np.concatenate([
        rng.integers(0, 2500, size=5),
        rng.integers(2500, 5000, size=5),
        rng.integers(5000, 7500, size=5),
        rng.integers(7500, 10001, size=5)
    ]) / 10000.0

    rng.shuffle(vulnerability)

    # Synthetic healthcare access-gap scores
    access_gaps = np.round(
        rng.uniform(
            0.10,
            0.90,
            size=COMMUNITY_COUNT
        ),
        4
    )

    # Fictional representative coordinates within a
    # Virginia-like bounding box, not real facility locations
    latitudes = np.round(
        rng.uniform(
            36.6,
            39.0,
            size=COMMUNITY_COUNT
        ),
        6
    )

    longitudes = np.round(
        rng.uniform(
            -82.8,
            -76.2,
            size=COMMUNITY_COUNT
        ),
        6
    )

    community_ids = [
        f"C{i:03d}"
        for i in range(1, COMMUNITY_COUNT + 1)
    ]

    communities = pd.DataFrame({
        "community_id": community_ids,

        "geoid": [pd.NA] * COMMUNITY_COUNT,

        "community_name": [
            f"Synthetic Community {i:03d}"
            for i in range(1, COMMUNITY_COUNT + 1)
        ],

        "state": "Synthetic",

        "county": [
            f"Synthetic County {(i - 1) // 5 + 1:02d}"
            for i in range(1, COMMUNITY_COUNT + 1)
        ],

        "population": populations,
        "vulnerability_index": vulnerability,
        "access_gap": access_gaps,
        "latitude": latitudes,
        "longitude": longitudes,

        "data_source": "synthetic",
        "population_source": "synthetic",
        "vulnerability_source": "synthetic",
        "access_gap_source": "synthetic",
        "location_source": "synthetic",

        "population_source_year": pd.NA,
        "vulnerability_source_year": pd.NA,
        "access_gap_source_year": pd.NA,

        "is_synthetic": True
    })

    return communities[COLUMNS]


# ============================================================
# 2. VALIDATE SYNTHETIC COMMUNITY PROFILES
# ============================================================

def validate_communities(communities):

    assert communities.shape == (
        COMMUNITY_COUNT, len(COLUMNS)
    )

    assert list(communities.columns) == COLUMNS

    expected_ids = [
        f"C{i:03d}"
        for i in range(1, COMMUNITY_COUNT + 1)
    ]

    assert communities["community_id"].tolist() == expected_ids

    assert communities["community_id"].is_unique

    assert communities["community_name"].is_unique

    assert communities["population"].between(
        MIN_POPULATION,
        MAX_POPULATION
    ).all()

    assert pd.api.types.is_integer_dtype(
        communities["population"]
    )

    assert communities["vulnerability_index"].between(
        0, 1
    ).all()

    assert communities["access_gap"].between(
        0.10, 0.90
    ).all()

    numeric_columns = [
        "population",
        "vulnerability_index",
        "access_gap",
        "latitude",
        "longitude"
    ]

    assert np.isfinite(
        communities[numeric_columns].to_numpy(dtype=float)
    ).all()

    assert communities["latitude"].between(
        36.6, 39.0
    ).all()

    assert communities["longitude"].between(
        -82.8, -76.2
    ).all()

    assert not communities.duplicated(
        ["latitude", "longitude"]
    ).any()

    # Validate balanced vulnerability distribution
    groups = pd.cut(
        communities["vulnerability_index"],
        bins=[0, 0.25, 0.50, 0.75, np.inf],
        right=False,
        labels=[
            "low",
            "moderate",
            "high",
            "very_high"
        ]
    )

    counts = groups.value_counts(sort=False)

    assert len(counts) == 4
    assert counts.eq(5).all()

    # Verify that no public source identifiers are claimed
    nullable_columns = [
        "geoid",
        "population_source_year",
        "vulnerability_source_year",
        "access_gap_source_year"
    ]

    for column in nullable_columns:
        assert communities[column].isna().all()

    mandatory_columns = [
        column for column in COLUMNS
        if column not in nullable_columns
    ]

    assert not communities[
        mandatory_columns
    ].isna().any().any()

    source_columns = [
        "data_source",
        "population_source",
        "vulnerability_source",
        "access_gap_source",
        "location_source"
    ]

    for column in source_columns:
        assert communities[column].eq("synthetic").all()

    assert communities["is_synthetic"].eq(True).all()

    assert communities["community_name"].str.startswith(
        "Synthetic Community "
    ).all()

    assert communities["state"].eq("Synthetic").all()

    print("===== SYNTHETIC COMMUNITY VALIDATION =====")
    print("Community profiles:", len(communities))
    print("Schema columns:", len(communities.columns))
    print("Community identifiers: PASS")
    print("Population constraints: PASS")
    print("Vulnerability constraints: PASS")
    print("Access-gap constraints: PASS")
    print("Coordinate constraints: PASS")
    print("Missing-value constraints: PASS")
    print("Synthetic source attribution: PASS")
    print("Public GEOIDs absent: PASS")
    print("Public source years absent: PASS")

    print("\n===== VULNERABILITY DISTRIBUTION =====")

    for group, count in counts.items():
        print(f"{group}: {count}")

    print("Balanced vulnerability distribution: PASS")

    return communities


# ============================================================
# 3. SAFE FILE EXPORT
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Generate fully synthetic community profiles."
    )

    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="New isolated directory outside the repository."
    )

    args = parser.parse_args()

    output_dir = args.output_dir.resolve()

    if output_dir.exists():
        raise FileExistsError(
            f"Output directory already exists: {output_dir}"
        )

    if output_dir == ROOT or ROOT in output_dir.parents:
        raise ValueError(
            "Output must be outside the original repository."
        )

    # Complete generation and validation before writing
    communities = generate_communities()

    validate_communities(communities)

    destination = (
        output_dir
        / "data"
        / "processed"
        / "communities.csv"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=False
    )

    communities.to_csv(
        destination,
        index=False,
        encoding="utf-8",
        lineterminator="\n",
        mode="x"
    )

    checksum = hashlib.sha256(
        destination.read_bytes()
    ).hexdigest()

    print("\n===== SYNTHETIC COMMUNITY SUMMARY =====")
    print("Output:", destination)
    print("Records:", len(communities))
    print("Columns:", len(communities.columns))
    print("Random seed:", SEED)
    print("File size:", destination.stat().st_size, "bytes")
    print("SHA256:", checksum)
    print("Synthetic communities:", COMMUNITY_COUNT)
    print("External API calls: NONE")
    print("Original datasets overwritten: NONE")
    print("Synthetic community generation: PASS")


if __name__ == "__main__":
    main()
