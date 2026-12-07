# Mobile Health Coordination - Data Workspace

## 1. Purpose

Validated data foundation for the Intelligent and Equity-Aware
Autonomous Coordination System for Mobile Health and Crisis Care
Units in Underserved Communities.

This project is a research simulation. Clinical decision-making,
real healthcare dispatch and patient-identifiable data are excluded.

## 2. Implemented workspace

```text
data/
    README.md
    manifest.json
    config/
        operational_constraints.json
    raw/
        cdc/
            svi2022_va_batch_0.json
            svi2022_va_batch_1000.json
            svi2022_va_batch_2000.json
            svi2022_va_raw.csv
            svi2022_selected_centroids.json
    processed/
        selected_tracts.csv
        selected_centroids.csv
        communities.csv
    synthetic/
        historical_demand.csv
        mobile_units.csv
        service_requests.csv
        travel_matrix.csv

scripts/
    preprocess_data.py
    generate_synthetic_communities.py
    generate_synthetic_data.py
    validate_data.py

tests/
    compatibility/

docs/
    data-dictionary.md
    data-reproducibility.md
    model-compatibility.md
```

## 3. Supported data modes

| Mode | Description |
|---|---|
| Default | Mixed public and synthetic community profiles |
| Offline fallback | Fully synthetic community profiles |

The default mode uses public population, vulnerability and
centroid attributes from CDC/ATSDR SVI 2022 and ACS 2018-2022.

Access-gap values are synthetic.

All historical demand, mobile units, service requests and
travel durations are simulated.

The fallback mode requires no public-source snapshot or
external API. It is generated in an isolated external directory
using the approved configuration template.

## 4. Application dataset inventory

| Dataset | Records | Columns |
|---|---:|---:|
| Communities | 20 | 19 |
| Historical demand | 36500 | 4 |
| Mobile units | 10 | 7 |
| Service requests | 100 | 7 |
| Travel matrix | 400 | 3 |
| Total | 37030 | |

Both data modes use the same schemas and operational constraints.

## 5. Reproducibility configuration

- Configuration version: 1.0.0
- Manifest version: 1.0.0
- Random seed: 42
- Historical period: 2025-01-01 through 2025-12-31
- Simulation start: 2026-01-01
- Timezone: UTC
- Forecast horizon: one day
- Capacity planning period: one day
- Dependencies: requirements.txt
- Integrity verification: SHA256

The authoritative dataset inventory and fingerprints are
maintained in manifest.json.

## 6. Reusable implementation scripts

| Script | Purpose |
|---|---|
| preprocess_data.py | Reconstruct processed data from archived public responses |
| generate_synthetic_communities.py | Generate fully synthetic community profiles |
| generate_synthetic_data.py | Generate the four operational datasets |
| validate_data.py | Independently validate both approved data modes |

Public acquisition commands are documented rather than
maintained as an additional download script.

## 7. Execution and validation

From the repository root, activate the Python environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Validate the existing default dataset:

```powershell
python .\scripts\validate_data.py
```

Expected exit code: 0.

Complete public acquisition, preprocessing, default reproduction
and offline fallback commands are provided in
[Data Reproducibility](../docs/data-reproducibility.md).

Do not overwrite the approved repository datasets when
performing reproducibility experiments.

Fallback generation and validation require the explicit
--fallback argument and an isolated fallback configuration.

## 8. Verified results

| Verification | Result |
|---|---|
| Default dataset validation | PASS |
| Public preprocessing reproduction | 4/4 exact matches |
| Default operational regeneration | Two successful runs |
| Offline fallback regeneration | Two successful runs |
| Fallback independent validation | Both runs passed |
| Mandatory validation categories | 10/10 PASS in both modes |
| Incorrect-mode rejection | 4/4 PASS |
| Prediction and optimization compatibility | PASS |
| Final reproducibility audit | 45/45 PASS |
| Checksum mismatches | 0 |
| Orphan references | 0 |

Model compatibility experiments were conducted on the default
simulation dataset. Equivalent predictive performance has
not been established for the fallback dataset.

## 9. Documentation references

- [Data Dictionary](../docs/data-dictionary.md)
- [Data Reproducibility](../docs/data-reproducibility.md)
- [Model Compatibility](../docs/model-compatibility.md)
- [Data Manifest](manifest.json)
- [Operational Constraints](config/operational_constraints.json)

## 10. Limitations and safety

- Public community selection is not statistically representative.
- Social vulnerability does not independently establish underserved status.
- Synthetic access gaps are not measured healthcare access.
- Historical demand is simulated rather than observed.
- Travel estimates are not actual road-routing results.
- Aggregate capacity does not establish feasible service allocation.
- Model compatibility does not establish real-world predictive accuracy.
- Equity-aware optimization and runtime autonomy remain pending.
- Stored safety constraints are not yet enforced by an implemented
  coordination engine.

Production readiness has not been established.

## 11. Development status

Stages 5.5.1 through 5.5.8: COMPLETE.

Stage 5.5.9 documentation and technical audits: COMPLETE.
Git checkpoint and remote verification: Pending.

Application-level integration belongs to subsequent stages.
