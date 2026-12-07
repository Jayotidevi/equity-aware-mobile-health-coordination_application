# Data Acquisition, Generation and Reproducibility

## 1. Purpose and scope

Stage 5.5 establishes the validated data foundation for the
Intelligent and Equity-Aware Autonomous Coordination System
for Mobile Health and Crisis Care Units in Underserved Communities.

The data supports a research simulation, not clinical decision-making
or real healthcare dispatch.

Two data modes are supported:

- Default: mixed public and synthetic community profiles.
- Offline fallback: fully synthetic community profiles.

Both modes use the same operational schemas and generation algorithms.

## 2. Environment requirements

- Python 3.12.5
- Project virtual environment: .venv
- Dependencies pinned in requirements.txt
- NumPy 2.5.5
- Pandas 3.1.2
- Scikit-learn 1.9.1
- OR-Tools 9.15.6755
- Random seed: 42

Activate the environment from the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip check
```

For a fresh environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

No GPU, paid API or cloud account is required.

## 3. Public data provenance

Primary source:

CDC/ATSDR Social Vulnerability Index 2022, United States
census tract dataset.

Population source:

American Community Survey 2018-2022, obtained through the
CDC SVI dataset rather than a separate Census API.

Documentation:

https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html

CDC materials and reuse reference:

https://www.cdc.gov/other/agencymaterials.html

Approved source endpoint:

https://onemap.cdc.gov/onemapservices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/FeatureServer/2/query

Geographic scope: Virginia census tracts.

Approved source fields:

- GRASP_ID
- FIPS
- ST
- STATE
- COUNTY
- LOCATION
- E_TOTPOP
- RPL_THEMES

Population, social vulnerability and centroid coordinates
are public aggregate attributes.

Access-gap values are synthetic and must not be interpreted
as observed healthcare accessibility measurements.

No HRSA or CDC PLACES data is used in the approved baseline.

## 4. Public data acquisition

The approved public-source snapshot is archived under:

data/raw/cdc/

The archived snapshot is the authoritative input for exact
reproduction. Reacquisition from a live endpoint is not
required for normal application operation.

The Virginia source query returned 2186 records in three
batches containing 1000, 1000 and 186 records.

The following PowerShell procedure reconstructs the acquisition
query in an isolated directory without overwriting archived data.

```powershell
$sourceEndpoint = "https://onemap.cdc.gov/onemapservices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/FeatureServer/2/query"

$acquisitionDir = Join-Path $env:TEMP `
    ("mobile_health_acquisition_" + [guid]::NewGuid().ToString("N"))

New-Item -ItemType Directory -Path $acquisitionDir | Out-Null

$fields = "GRASP_ID,FIPS,ST,STATE,COUNTY,LOCATION,E_TOTPOP,RPL_THEMES"

$encodedFields = [uri]::EscapeDataString($fields)

foreach ($offset in @(0, 1000, 2000)) {

    $query = "where=ST%3D%2751%27&outFields=$encodedFields&returnGeometry=false&orderByFields=GRASP_ID%20ASC&resultOffset=$offset&resultRecordCount=1000&f=json"

    $response = Invoke-WebRequest `
        -Uri "${sourceEndpoint}?${query}" `
        -ErrorAction Stop

    $parsed = $response.Content | ConvertFrom-Json

    if ($parsed.error) {
        throw "Source API returned an error."
    }

    $expectedCount = if ($offset -eq 2000) { 186 } else { 1000 }

    if ($parsed.features.Count -ne $expectedCount) {
        throw "Unexpected source record count."
    }

    $output = Join-Path $acquisitionDir `
        "svi2022_va_batch_$offset.json"

    [System.IO.File]::WriteAllText(
        $output,
        $response.Content,
        [System.Text.UTF8Encoding]::new($false)
    )

    Write-Host "Offset $offset records: $($parsed.features.Count)"
}

Write-Host "Acquisition directory: $acquisitionDir"
```

Live-source responses may change in content or serialization.
Compare their fingerprints against data/manifest.json before
considering them equivalent to the approved snapshot.

Do not replace the original archived files automatically.

### 4.1 Selected community centroid acquisition

The approved 20 tract identifiers are retained in:

data/processed/selected_tracts.csv

The centroid request uses the selected FIPS values,
Virginia state filtering, and output spatial reference EPSG:4326.

```powershell
$selected = Import-Csv `
    -LiteralPath ".\data\processed\selected_tracts.csv"

if ($selected.Count -ne 20) {
    throw "Expected 20 selected tracts."
}

$fipsValues = @($selected | ForEach-Object { $_.FIPS })

if (@($fipsValues | Where-Object {
    $_ -notmatch '^51\d{9}$'
}).Count -ne 0) {
    throw "Invalid Virginia tract identifiers."
}

if (@($fipsValues | Select-Object -Unique).Count -ne 20) {
    throw "Duplicate tract identifiers."
}

$fipsList = ($fipsValues | ForEach-Object {
    "'$_'"
}) -join ","

$where = [uri]::EscapeDataString(
    "ST='51' AND FIPS IN ($fipsList)"
)

$query = "where=$where&outFields=FIPS%2CGRASP_ID&returnGeometry=false&returnCentroid=true&outSR=4326&f=json"

$response = Invoke-WebRequest `
    -Uri "${sourceEndpoint}?${query}" `
    -ErrorAction Stop

$parsed = $response.Content | ConvertFrom-Json

if ($parsed.error -or $parsed.features.Count -ne 20) {
    throw "Centroid acquisition failed."
}

$output = Join-Path $acquisitionDir `
    "svi2022_selected_centroids.json"

[System.IO.File]::WriteAllText(
    $output,
    $response.Content,
    [System.Text.UTF8Encoding]::new($false)
)
```

The above acquisition commands document the approved query
parameters. Exact reproduction relies on the archived responses,
not on assuming that a future live request is byte-identical.

Centroids represent geographic reference points, not actual
healthcare facilities or mobile-unit locations.

## 5. Public preprocessing

Reusable implementation:

scripts/preprocess_data.py

Preprocessing methodology:

- Consolidate the three archived source batches.
- Preserve 11-digit FIPS identifiers as strings.
- Exclude invalid population and vulnerability records.
- Require population of at least 1000.
- Divide eligible tracts into four vulnerability strata.
- Select five communities from each stratum using seed 42.
- Sort selected tracts and assign C001 through C020.
- Join centroid records one-to-one.
- Generate synthetic access-gap values from 0.10 to 0.90.
- Preserve field-specific provenance.

Verified selection results:

- Raw records: 2186.
- Valid records: 2162.
- Eligible sampling population: 2147.
- Selected communities: 20.
- Communities per vulnerability stratum: 5.

Reproduce preprocessing in a fresh external directory:

```powershell
$preprocessRoot = Join-Path $env:TEMP `
    ("mobile_health_preprocess_" + [guid]::NewGuid().ToString("N"))

python .\scripts\preprocess_data.py `
    --output-dir "$preprocessRoot"

if ($LASTEXITCODE -ne 0) {
    throw "Preprocessing failed."
}
```

Expected reproduced files:

- data/raw/cdc/svi2022_va_raw.csv
- data/processed/selected_tracts.csv
- data/processed/selected_centroids.csv
- data/processed/communities.csv

All four outputs previously matched the original files exactly.

## 6. Operational data configuration

Authoritative configuration:

data/config/operational_constraints.json

Configuration version: 1.0.0.

Historical period: 2025-01-01 through 2025-12-31.

Simulation start: 2026-01-01.

Planning horizon and capacity period: one day.

Timezone: UTC.

Approved service categories:

1. general_health
2. preventive_screening
3. vaccination
4. mental_health_support
5. crisis_support

The current configuration stores safety restrictions.
Runtime enforcement by the coordination engine is not
yet implemented.

Equity weights, maximum travel limits and autonomy rules
remain deferred to their designated development stages.

## 7. Synthetic operational generation

Reusable implementation:

scripts/generate_synthetic_data.py

The generator produces four operational datasets.

### 7.1 Historical demand

Historical demand contains 36500 records:

20 communities x 365 days x 5 service categories.

Request counts are drawn from a Poisson distribution.

Expected demand incorporates:

- Community population.
- Service-specific baseline rates.
- Social vulnerability.
- Synthetic access gap.
- Weekday/weekend adjustment.
- Seasonal adjustment.

Baseline daily rates per 1000 residents:

| Service | Rate |
|---|---:|
| general_health | 1.50 |
| preventive_screening | 0.80 |
| vaccination | 0.50 |
| mental_health_support | 0.60 |
| crisis_support | 0.15 |

The vulnerability coefficient is 0.5, access-gap coefficient
is 0.4, weekend multiplier is 0.8, and seasonal amplitude
is 0.15.

These are simulation assumptions, not clinically estimated rates.

### 7.2 Mobile units

Ten fictional units are defined.

Eight are available, one is under maintenance, and one
is unavailable.

Total nominal capacity: 330.

Available shared daily capacity: 275.

Capabilities, availability and remaining capacity are
validated against the approved configuration.

### 7.3 Service requests

The baseline contains 100 requests, five per community.

Service counts:

- General health: 35.
- Preventive screening: 25.
- Vaccination: 15.
- Mental health support: 15.
- Crisis support: 10.

Priority counts:

- Routine: 75.
- Urgent: 15.
- Crisis: 10.

Requested capacity ranges from 1 to 3.

Initial request status is pending.

### 7.4 Travel matrix

The matrix contains all 400 ordered community pairs.

Travel is calculated using Haversine distance, Earth
radius 6371 km, distance multiplier 1.30 and assumed
speed 60 km/h.

Travel durations are rounded upward to whole minutes.

Diagonal values are zero; distinct communities have
positive symmetric travel durations.

These are estimated simulation durations, not actual road routes.

## 8. Default-mode reproduction

The existing repository contains the validated default datasets.

To reproduce them without overwriting those datasets, create
a fresh external directory containing the generator, validator,
community profiles and operational configuration.

```powershell
$defaultRoot = Join-Path $env:TEMP `
    ("mobile_health_default_" + [guid]::NewGuid().ToString("N"))

$inputs = @(
    "scripts/generate_synthetic_data.py",
    "scripts/validate_data.py",
    "data/processed/communities.csv",
    "data/config/operational_constraints.json"
)

foreach ($relative in $inputs) {

    $destination = Join-Path $defaultRoot $relative

    New-Item -ItemType Directory `
        -Path (Split-Path -Parent $destination) `
        -Force | Out-Null

    Copy-Item -LiteralPath $relative `
        -Destination $destination -ErrorAction Stop

    if ((Get-FileHash -LiteralPath $relative).Hash -ne
        (Get-FileHash -LiteralPath $destination).Hash) {

        throw "Copy integrity failure: $relative"
    }
}

python (Join-Path $defaultRoot "scripts/generate_synthetic_data.py")

if ($LASTEXITCODE -ne 0) {
    throw "Default generation failed."
}

python (Join-Path $defaultRoot "scripts/validate_data.py")

if ($LASTEXITCODE -ne 0) {
    throw "Default validation failed."
}
```

Do not use the overwrite flag for reproducibility testing.

## 9. Fully synthetic offline fallback

The fallback requires no public-source snapshot, public
community CSV or network access.

It uses the approved configuration template and three
permanent reusable scripts:

- scripts/generate_synthetic_communities.py
- scripts/generate_synthetic_data.py
- scripts/validate_data.py

Synthetic community requirements:

- 20 fictional communities.
- Same 19-column schema.
- Stable identifiers C001 through C020.
- Population from 1000 to 7000.
- Five communities per vulnerability stratum.
- Access-gap range 0.10 to 0.90.
- Synthetic coordinates.
- Null GEOIDs and public source years.
- Synthetic provenance fields.
- is_synthetic set to true.

### 9.1 Generate fallback communities

```powershell
$fallbackRoot = Join-Path $env:TEMP `
    ("mobile_health_fallback_" + [guid]::NewGuid().ToString("N"))

python .\scripts\generate_synthetic_communities.py `
    --output-dir "$fallbackRoot"

if ($LASTEXITCODE -ne 0) {
    throw "Fallback community generation failed."
}
```

### 9.2 Prepare isolated scripts

```powershell
$scripts = @(
    "scripts/generate_synthetic_data.py",
    "scripts/validate_data.py"
)

foreach ($relative in $scripts) {

    $destination = Join-Path $fallbackRoot $relative

    New-Item -ItemType Directory `
        -Path (Split-Path -Parent $destination) `
        -Force | Out-Null

    Copy-Item -LiteralPath $relative `
        -Destination $destination -ErrorAction Stop

    if ((Get-FileHash -LiteralPath $relative).Hash -ne
        (Get-FileHash -LiteralPath $destination).Hash) {

        throw "Script copy integrity failure: $relative"
    }
}
```

### 9.3 Prepare isolated fallback configuration

The following terminal command derives the approved fallback
configuration from the original configuration template.

Only the community input checksum changes.

The original repository configuration must remain unchanged.

```powershell
$env:MOBILE_HEALTH_FALLBACK_ROOT = $fallbackRoot

python -c "import os, pathlib, hashlib; root=pathlib.Path.cwd(); base=pathlib.Path(os.environ['MOBILE_HEALTH_FALLBACK_ROOT']).resolve(); assert base != root and root not in base.parents; source=root/'data/config/operational_constraints.json'; target=base/'data/config/operational_constraints.json'; raw=source.read_bytes(); assert hashlib.sha256(raw).hexdigest()=='8d333bb43675b92dace0803df2a615eb604a7f0c32d38c0c68037cea42931b66'; old=b'22c0404e8216c8c741de485071b8a7e009d8ed1dac0a01ec4c97a65438ffc0cc'; new=b'5108e1f70a0e0fe9ef3bca7b2f68617566a3f59e24df70f436f2ec9120470772'; assert raw.count(old)==1; result=raw.replace(old,new,1); assert hashlib.sha256(result).hexdigest()=='943df0e99a2c327f788d1366e71e43e9ed63a43f75d808c5e1aeb107c6dbab33'; target.parent.mkdir(parents=True,exist_ok=True); handle=target.open('xb'); handle.write(result); handle.close(); print('Fallback configuration: PASS')"

if ($LASTEXITCODE -ne 0) {
    throw "Fallback configuration preparation failed."
}
```

### 9.4 Generate and validate fallback operational datasets

```powershell
python (Join-Path $fallbackRoot "scripts/generate_synthetic_data.py") --fallback

if ($LASTEXITCODE -ne 0) {
    throw "Fallback generation failed."
}

python (Join-Path $fallbackRoot "scripts/validate_data.py") --fallback

if ($LASTEXITCODE -ne 0) {
    throw "Fallback validation failed."
}
```

The fallback flag is mandatory for the fallback configuration.

Never replace the default repository datasets with fallback
datasets. Keep the two modes isolated.

## 10. Independent validation

Validate the repository default datasets:

```powershell
python .\scripts\validate_data.py

if ($LASTEXITCODE -ne 0) {
    throw "Repository data validation failed."
}
```

Mandatory categories:

1. File integrity.
2. Schema and record counts.
3. Required field completeness.
4. Primary key uniqueness.
5. Referential integrity.
6. Numerical validity.
7. Temporal validity.
8. Operational consistency.
9. Provenance.
10. Configuration and safety.

Both modes passed all ten categories.

All foreign-key orphan counts were zero.

## 11. Manifest and fingerprints

Authoritative inventory:

data/manifest.json

Manifest version: 1.0.0.

The manifest records:

- Public-source provenance.
- Default and fallback data modes.
- File paths and byte sizes.
- SHA256 fingerprints.
- CSV columns and record counts.
- Reproducibility requirements.
- Validation evidence.
- Implementation script fingerprints.
- Safety boundaries and limitations.

Fallback file paths are relative to the isolated fallback
root, not the repository root.

The manifest does not hash itself recursively.

Mutable documentation is referenced by path.

## 12. Verified dataset statistics

| Metric | Default | Fallback |
|---|---:|---:|
| Communities | 20 | 20 |
| Historical records | 36500 | 36500 |
| Mobile units | 10 | 10 |
| Service requests | 100 | 100 |
| Travel pairs | 400 | 400 |
| Total application CSV records | 37030 | 37030 |
| Annual historical demand | 145034 | 151905 |
| Mean daily demand | 397.3534 | 416.1781 |
| Available daily capacity | 275 | 275 |
| Demand-to-capacity ratio | 1.4449 | 1.5134 |
| Initial requested capacity | 194 | 194 |
| Zero-demand records | 5055 | 5043 |
| Mean off-diagonal travel minutes | 305.5895 | 264.7421 |

These aggregate statistics do not establish service-level
allocation feasibility, healthcare effectiveness or fairness.

## 13. Prediction and optimization compatibility

Detailed experimental evidence is maintained in:

docs/model-compatibility.md

Six compatibility tests are retained under:

tests/compatibility/

Verified components:

- Prediction feature preparation.
- Temporal training and test split.
- Poisson regression.
- Initial request allocation using CP-SAT.
- Strengthened allocation formulation.
- Historical demand allocation.
- Prediction-to-optimization integration.

Poisson regression was evaluated on the default synthetic
historical demand dataset.

Temporal test MAE: 1.614153.

Service-mean baseline MAE: 2.135426.

The prediction and optimization pipeline produced valid,
feasible simulated recommendations.

Solver optimality was not established for time-limited
FEASIBLE solutions.

Fallback datasets passed structural and operational validation.
Equivalent model-performance testing on the fallback dataset
has not been established.

## 14. Reproducibility and regression evidence

Completed checks:

- Public preprocessing reproduction: 4/4 exact matches.
- Default operational reproduction: two independent runs.
- Fallback reproduction: two independent runs.
- Fallback validation: both runs passed all ten categories.
- Default-mode regression: passed.
- Incorrect-mode rejection: four of four tests passed.
- Original data and configuration integrity: preserved.

Final reproducibility audit:

| Component | Verified files |
|---|---:|
| Repository data | 13 |
| Reusable implementation scripts | 4 |
| Preprocessing outputs | 4 |
| Default regeneration outputs | 8 |
| Fallback files | 12 |
| Regression outputs | 4 |
| Total | 45 |

Checksum mismatches: 0.

Final reproducibility audit: PASS.

The audit verified previously generated reproduction artifacts
and recorded validation evidence. It did not rerun every
experiment.

## 15. Limitations and development boundaries

- Selected Virginia communities are not representative of
  all underserved communities.
- SVI scores do not independently establish underserved status.
- Access-gap values and demand are synthetic.
- Travel durations are approximate simulation values.
- Fictional units and requests do not represent real service
  availability.
- Prediction results do not establish real-world accuracy.
- Aggregate capacity does not establish feasible allocation.
- The present optimization objective is not equity-aware.
- Clinical decision-making and real dispatch remain disabled.
- Runtime autonomy and human oversight mechanisms remain
  pending implementation.

## 16. Stage status

Stages 5.5.1 through 5.5.8: COMPLETE.

Data preparation, validation, model compatibility and
reproducibility checks: PASS.

Repository file integrity and documentation audit: PASS.

Git byte-preservation rules are defined in .gitattributes.
Checksum-sensitive files use the -text attribute to prevent
automatic line-ending conversion.

Stage 5.5.9 Git checkpoint and remote verification:
IN PROGRESS.

Application-level data integration belongs to later stages.

Production readiness: NOT ESTABLISHED.
