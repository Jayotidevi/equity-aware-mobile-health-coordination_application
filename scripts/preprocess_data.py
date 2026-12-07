"""Rebuild community datasets from archived CDC SVI source snapshots.

Supports offline preprocessing without modifying original datasets.
Uses the approved stratified sampling and synthetic access-gap methodology.
"""

import argparse
import json
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

SEED = 42
MIN_POPULATION = 1000
TRACTS_PER_GROUP = 5

FIELDS = [
    "GRASP_ID",
    "FIPS",
    "ST",
    "STATE",
    "COUNTY",
    "LOCATION",
    "E_TOTPOP",
    "RPL_THEMES"
]

GROUPS = [
    "low",
    "moderate",
    "high",
    "very_high"
]

COMMUNITY_COLUMNS = [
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
# 1. RECONSTRUCT ARCHIVED SOURCE RECORDS
# ============================================================

def reconstruct_source(source_dir):

    records = []

    expected_batches = {
        0: 1000,
        1000: 1000,
        2000: 186
    }

    for offset, expected_count in expected_batches.items():

        path = source_dir / f"svi2022_va_batch_{offset}.json"

        with path.open(encoding="utf-8-sig") as file:
            payload = json.load(file)

        if "error" in payload:
            raise ValueError(f"Invalid source response: {path}")

        features = payload["features"]

        if len(features) != expected_count:
            raise ValueError(f"Unexpected batch count: {path}")

        for feature in features:

            attributes = feature["attributes"]

            if not set(FIELDS).issubset(attributes):
                raise ValueError("Required source fields missing.")

            records.append({
                field: attributes[field]
                for field in FIELDS
            })

    raw = pd.DataFrame(records, columns=FIELDS)

    if raw.shape != (2186, 8):
        raise ValueError("Unexpected raw dataset dimensions.")

    if not raw["FIPS"].is_unique:
        raise ValueError("Duplicate FIPS identifiers.")

    if not raw["GRASP_ID"].is_unique:
        raise ValueError("Duplicate GRASP identifiers.")

    if not raw["ST"].astype(str).eq("51").all():
        raise ValueError("Non-Virginia records detected.")

    print("Raw source reconstruction: PASS")
    print("Raw records:", len(raw))

    return raw


# ============================================================
# 2. VALIDATE AND FILTER SOURCE RECORDS
# ============================================================

def filter_records(raw):

    data = raw.copy()

    data["FIPS"] = data["FIPS"].astype(str)
    data["ST"] = data["ST"].astype(str)

    population = pd.to_numeric(
        data["E_TOTPOP"], errors="coerce"
    )

    vulnerability = pd.to_numeric(
        data["RPL_THEMES"], errors="coerce"
    )

    valid = (
        data["FIPS"].str.fullmatch(r"51\d{9}", na=False)
        & data["ST"].eq("51")
        & data["STATE"].eq("Virginia")
        & np.isfinite(population)
        & population.gt(0)
        & population.eq(np.floor(population))
        & np.isfinite(vulnerability)
        & vulnerability.between(0, 1)
    )

    for column in ["STATE", "COUNTY", "LOCATION"]:

        valid &= (
            data[column].notna()
            & data[column].astype(str).str.strip().ne("")
        )

    eligible = data.loc[valid].copy()

    eligible["E_TOTPOP"] = (
        population.loc[valid].astype(int)
    )

    eligible["RPL_THEMES"] = vulnerability.loc[valid]

    pool = eligible[
        eligible["E_TOTPOP"] >= MIN_POPULATION
    ].copy()

    if len(eligible) != 2162:
        raise ValueError("Unexpected eligible record count.")

    if len(pool) != 2147:
        raise ValueError("Unexpected sampling pool count.")

    print("Eligible source records:", len(eligible))
    print("Excluded source records:", len(raw) - len(eligible))
    print("Sampling pool records:", len(pool))
    print("Source quality filtering: PASS")

    return pool


# ============================================================
# 3. REPRODUCE STRATIFIED TRACT SELECTION
# ============================================================

def select_tracts(pool):

    pool = pool.sort_values("FIPS").copy()

    pool["vulnerability_group"] = pd.cut(
        pool["RPL_THEMES"],
        bins=[0, 0.25, 0.50, 0.75, np.inf],
        right=False,
        labels=GROUPS
    )

    samples = []

    expected_counts = {
        "low": 754,
        "moderate": 596,
        "high": 483,
        "very_high": 314
    }

    for group in GROUPS:

        subset = pool[
            pool["vulnerability_group"] == group
        ]

        if len(subset) != expected_counts[group]:
            raise ValueError(
                f"Unexpected sampling pool size: {group}"
            )

        sample = subset.sample(
            n=TRACTS_PER_GROUP,
            replace=False,
            random_state=SEED
        )

        samples.append(sample)

        print(
            f"{group}: pool={len(subset)}, "
            f"selected={len(sample)}"
        )

    selected = (
        pd.concat(samples, ignore_index=True)
        .sort_values("FIPS")
        .reset_index(drop=True)
    )

    selected.insert(
        0,
        "community_id",
        [
            f"C{i:03d}"
            for i in range(1, len(selected) + 1)
        ]
    )

    selected = selected[
        ["community_id"] + FIELDS + ["vulnerability_group"]
    ]

    assert len(selected) == 20
    assert selected["FIPS"].is_unique
    assert selected["community_id"].is_unique

    assert selected[
        "vulnerability_group"
    ].value_counts().eq(5).all()

    print("Stratified tract selection: PASS")

    return selected


# ============================================================
# 4. PROCESS ARCHIVED CENTROID COORDINATES
# ============================================================

def process_centroids(source_dir, selected):

    path = source_dir / "svi2022_selected_centroids.json"

    with path.open(encoding="utf-8-sig") as file:
        payload = json.load(file)

    if "error" in payload:
        raise ValueError("Invalid centroid source response.")

    records = []

    for feature in payload["features"]:

        records.append({
            "FIPS": str(feature["attributes"]["FIPS"]),
            "GRASP_ID": feature["attributes"]["GRASP_ID"],
            "latitude": feature["centroid"]["y"],
            "longitude": feature["centroid"]["x"]
        })

    source = pd.DataFrame(records)

    assert len(source) == 20
    assert source["FIPS"].is_unique

    assert set(source["FIPS"]) == set(selected["FIPS"])

    centroids = selected[
        ["community_id", "FIPS", "GRASP_ID"]
    ].merge(
        source,
        on=["FIPS", "GRASP_ID"],
        validate="one_to_one"
    )

    assert len(centroids) == 20

    assert np.isfinite(
        centroids[["latitude", "longitude"]]
        .to_numpy(dtype=float)
    ).all()

    assert centroids["latitude"].between(36.5, 39.6).all()

    assert centroids["longitude"].between(-83.7, -75).all()

    assert not centroids.duplicated(
        ["latitude", "longitude"]
    ).any()

    centroids["location_source"] = (
        "CDC_ATSDR_SVI_2022_centroid"
    )

    centroids = (
        centroids.sort_values("community_id")
        .reset_index(drop=True)
    )

    print("Centroid preprocessing: PASS")

    return centroids


# ============================================================
# 5. BUILD FINAL COMMUNITY PROFILES
# ============================================================

def build_communities(selected, centroids):

    merged = selected.merge(
        centroids,
        on=["community_id", "FIPS", "GRASP_ID"],
        validate="one_to_one"
    )

    merged = (
        merged.sort_values("community_id")
        .reset_index(drop=True)
    )

    access_gaps = np.round(
        np.random.default_rng(SEED).uniform(
            0.10, 0.90, size=len(merged)
        ),
        4
    )

    communities = pd.DataFrame({
        "community_id": merged["community_id"],
        "geoid": merged["FIPS"],
        "community_name": merged["LOCATION"],
        "state": merged["STATE"],
        "county": merged["COUNTY"],
        "population": merged["E_TOTPOP"].astype(int),
        "vulnerability_index": merged["RPL_THEMES"],
        "access_gap": access_gaps,
        "latitude": merged["latitude"],
        "longitude": merged["longitude"],
        "data_source": "mixed_public_synthetic",
        "population_source": "ACS_2018_2022_via_CDC_SVI",
        "vulnerability_source": "CDC_ATSDR_SVI_2022",
        "access_gap_source": "synthetic",
        "location_source": merged["location_source"],
        "population_source_year": 2022,
        "vulnerability_source_year": 2022,
        "access_gap_source_year": pd.NA,
        "is_synthetic": False
    })

    communities = communities[COMMUNITY_COLUMNS]

    assert communities.shape == (20, 19)

    assert communities["community_id"].is_unique
    assert communities["geoid"].is_unique

    assert communities["population"].ge(
        MIN_POPULATION
    ).all()

    assert communities["vulnerability_index"].between(
        0, 1
    ).all()

    assert communities["access_gap"].between(
        0.10, 0.90
    ).all()

    mandatory = [
        column for column in COMMUNITY_COLUMNS
        if column != "access_gap_source_year"
    ]

    assert not communities[mandatory].isna().any().any()

    print("Final community profile generation: PASS")

    return communities


# ============================================================
# 6. SAFE OUTPUT AND CHECKSUM REPORTING
# ============================================================

def report_file(path):

    checksum = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    print(f"\nFile: {path}")
    print("Size:", path.stat().st_size, "bytes")
    print("SHA256:", checksum)


def main():

    parser = argparse.ArgumentParser(
        description="Offline CDC community preprocessing"
    )

    parser.add_argument(
        "--source-dir",
        type=Path,
        default=ROOT / "data/raw/cdc"
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="New isolated output directory; must not exist."
    )

    args = parser.parse_args()

    source_dir = args.source_dir.resolve()
    output_dir = args.output_dir.resolve()

    if not source_dir.is_dir():
        raise FileNotFoundError(source_dir)

    if output_dir.exists():
        raise FileExistsError(
            f"Output directory already exists: {output_dir}"
        )

    if output_dir == ROOT or ROOT in output_dir.parents:
        raise ValueError(
            "Use an isolated output directory outside the repository."
        )

    # Complete validation before creating output directories.
    raw = reconstruct_source(source_dir)

    pool = filter_records(raw)

    selected = select_tracts(pool)

    centroids = process_centroids(
        source_dir, selected
    )

    communities = build_communities(
        selected, centroids
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    raw_dir = output_dir / "data/raw/cdc"
    processed_dir = output_dir / "data/processed"

    raw_dir.mkdir(parents=True)
    processed_dir.mkdir(parents=True)

    outputs = {
        raw_dir / "svi2022_va_raw.csv": raw,
        processed_dir / "selected_tracts.csv": selected,
        processed_dir / "selected_centroids.csv": centroids,
        processed_dir / "communities.csv": communities
    }

    for path, frame in outputs.items():

        frame.to_csv(
            path,
            index=False,
            encoding="utf-8",
            mode="x"
        )

        report_file(path)

    print("\n===== PREPROCESSING SUMMARY =====")
    print("Raw records:", len(raw))
    print("Selected tracts:", len(selected))
    print("Centroid records:", len(centroids))
    print("Final community profiles:", len(communities))
    print("Output files:", len(outputs))
    print("Sampling seed:", SEED)
    print("External API calls: NONE")
    print("Original datasets overwritten: NONE")
    print("Offline preprocessing: PASS")


if __name__ == "__main__":
    main()
