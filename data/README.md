# Mobile health coordination — data workspace

Stage 5.5.2 | Approved schema baseline, December 6, 2026. This README describes intended files, not evidence of completed acquisition or generation. Authoritative fields and validation rules: `docs/data-dictionary.md` (repository-relative).

## Purpose and safety

This is a research simulation of equity-aware mobile health and crisis-care coordination with Level B conditional autonomy and human oversight. It is not a clinical system or live dispatch service. No patient records, individual addresses, names, medical histories, private healthcare data, restricted datasets or unauthorized scraping. Use only verified public aggregate government data and locally generated synthetic operational inputs. Public availability alone does not establish unrestricted reuse; verify terms, provenance and suitability before retaining or redistributing a source. Never label a generated value as observed public data.

## Planned workspace

```text
data/
  README.md
  raw/
    census/
    cdc/
    hrsa/                         # optional
  processed/
    communities.csv
  synthetic/
    historical_demand.csv
    mobile_units.csv
    service_requests.csv
    travel_matrix.csv
  config/
    operational_constraints.json
  manifest.json
scripts/
  download_public_data.py         # after source verification
  preprocess_data.py
  generate_synthetic_data.py
  validate_data.py
docs/
  data-dictionary.md
  data-source-checks.md
```

Directory entries and scripts other than this README and the data dictionary are planned, not asserted to exist. Additional validation or export helpers may be defined at the relevant implementation step.

## Data inventory

| File relative to data/ | Classification | Expected rows |
|---|---|---:|
| processed/communities.csv | Public aggregate or mixed; fully synthetic fallback | 20 |
| synthetic/historical_demand.csv | Synthetic | 36500 |
| synthetic/mobile_units.csv | Synthetic | 10 |
| synthetic/service_requests.csv | Synthetic | 100 |
| synthetic/travel_matrix.csv | Synthetic | 400 |
| config/operational_constraints.json | Project-defined | 1 object |

Total: 37030 CSV rows excluding headers. Historical observations cover every day of 2025 for every community and all five service types. The approved daily capacity period, next-day forecast horizon, simulation start 2026-01-01, UTC timestamps and seed 42 must remain consistent. Runtime data can grow beyond the seed counts.

## Candidate public sources (verification pending)

| Candidate | Intended use | Priority |
|---|---|---|
| https://www.census.gov/programs-surveys/acs | Tract population and aggregate characteristics | Primary |
| https://www.atsdr.cdc.gov/place-health/php/svi/index.html | Social vulnerability | Primary |
| https://data.hrsa.gov/ | Healthcare shortage/access indicators, only if easy to integrate | Optional |
| https://www.cdc.gov/places/ | Aggregate health indicators, only if needed | Optional |

Do not assume exact download URLs, release years, API access or license terms are verified. Stage 5.5.3 records those facts before acquisition. Prefer ACS and SVI; select 20 Virginia tracts after checking coverage, join keys and compatible geographic vintages. Keep 11-digit GEOIDs as strings. A shortage designation or health prevalence indicator is not automatically an access-gap score; any transformation must be documented and justified. If no suitable source is available, use explicitly synthetic access-gap values. Do not treat SVI or PLACES as measured mobile-service demand.

## Provenance and source handling

For each public input, record agency, dataset title, exact source/download URL, release year, observation period, geography/vintage, retrieval date, terms or license reference, original filename, SHA256, field mapping, filters, missing/suppressed values and join validation. Record in `docs/data-source-checks.md` and the manifest as appropriate. Keep raw input unchanged locally when terms permit. Review redistribution rights and file sizes before committing raw datasets; a reproducible acquisition script and provenance record may be preferable to committing downloads. Never commit credentials, restricted information or personal data.

Community profiles carry individual population, vulnerability, access-gap and location source fields, with approved source-year fields; use metadata for location and geographic reference years. Mark synthetic values individually, and set `is_synthetic=true` only for an entirely fictional profile. Preserve source identity even when combining public and synthetic attributes. Never silently substitute synthetic values for missing observations. Do not imply fictional units, requests or travel times are actual service availability.

## Synthetic baseline and fallback

Generate all operational inputs locally using Python 3.12.5, NumPy/Pandas or standard-library utilities as appropriate. The fully synthetic community fallback must satisfy the same schema, use stable identifiers, explicitly fictional labels, and null GEOIDs. No network access, paid service, GPU or cloud account is required for that baseline. Fixed seed 42, fixed dates, deterministic ordering and consistent serialization support reproducibility. Generator must include test cases for eligible, incompatible, unavailable and insufficient-capacity units; exact generator distributions and scenario design are to be established at Stage 5.5.5, not asserted here.

## Validation and manifest

Before use, validate exact headers, row counts, primary keys, foreign keys, numeric and date ranges, service vocabulary, status values, complete community/date/service combinations, complete travel pairs, provenance and absence of personal information. Verify model input compatibility with the already installed PoissonRegressor and CP-SAT libraries. Repeat generation and compare SHA256 of deterministic dataset files. Do not include volatile timestamps in deterministic generated files; record run times separately if necessary.

The proposed `data/manifest.json` records schema/configuration version, seed, historical interval, simulation start, planning period, file paths, row counts, byte sizes, SHA256 values, source references, generator version and validation status. Do not hash the manifest recursively into itself. Separate stable data hashes from run-specific metadata. Mark pending checks as pending; do not invent successful outputs.

## Execution and handoff

Stage 5.5.3: verify public source access, terms and compatibility. Stage 5.5.4: acquire/preprocess selected verified sources or document fallback. Stage 5.5.5: generate actual local data. Stage 5.5.6: validate. Stage 5.5.7: test compatibility with both intelligence components. Stage 5.5.8: reproduce and manifest. Stage 5.5.9: review documentation and Git checkpoint. Implement scripts in Cursor under approved scope, run in the project `.venv`, review changes and actual results before committing. Documentation is maintained in ChatGPT. Do not create empty placeholder CSVs and count them as validated datasets.

Equity weights, final allocation objective, autonomy thresholds and runtime assignment/audit schemas remain pending their designated stages. Synthetic demonstration results do not establish real-world clinical effectiveness, fairness or forecast accuracy. No change to Stage 12 submission or Stage 20 full release scope.
