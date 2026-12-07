# Stage 5.3 — Technology stack and dependency preflight

## Status and scope

Evidence: user-supplied PowerShell terminal outputs from the Windows development environment, 6 December 2026. Stage 5.3 technical checks and dependency commit passed; this documentation file is prepared for local placement and Git review. No healthcare feature code was added. Stages 5.4–5.12 remain mandatory before Stage 6. Stage 12 is the minimum submission gate; Stage 20 is full application completion.

Inputs: `package.json`, `package-lock.json`, existing Next.js starter, `AGENTS.md`, root `.venv`, `docs/requirements.md`, `docs/architecture.md`. Outputs: verified inventory, root `requirements.txt` (72 exact pins), this record and updated Word guide. Technology: PowerShell, npm, ESLint, TypeScript, Next.js, Python, pip and Git. All commands below use the repository root unless specified.

## 5.3.1–5.3.2 — Inventory and frontend dependencies

```powershell
node --version
npm --version
npm ls --depth=0
```

Actual: Node.js v26.7.0; npm 11.19.0; no missing or invalid top-level dependencies reported.

| Package | Version |
|---|---|
| @tailwindcss/turbopack | 4.3.3 |
| @types/node | 20.19.43 |
| @types/react-dom | 19.3.0 |
| @types/react | 19.3.3 |
| eslint-config-next | 16.5.0 |
| eslint | 10.16.0 |
| next | 16.5.0 |
| react-dom | 19.3.1 |
| react | 19.3.1 |
| tailwindcss | 4.3.3 |
| typescript | 5.9.3 |

Cursor and Git/GitHub already verified in earlier stages. No frontend packages installed or upgraded during this stage.

## 5.3.3 — Frontend verification

### 5.3.3.1 Lint

```powershell
npm run lint
$LASTEXITCODE
```

Actual: ESLint completed without reported errors or warnings; exit code 0.

### 5.3.3.2 TypeScript

```powershell
npx tsc --noEmit
$LASTEXITCODE
.\node_modules\.bin\tsc.cmd --noEmit
$LASTEXITCODE
```

The first pasted command appeared malformed (`npxtsc`); the direct installed compiler check was used for acceptance. Actual: no type errors reported, exit code 0.

### 5.3.3.3 Production build

Stop the development server first if running (Ctrl+C in its terminal; actual stop not separately reported).

```powershell
npm run build
$LASTEXITCODE
```

Actual: Next.js 16.5.0 (Turbopack), configuration 246 ms, Cache Components and Partial Prefetching enabled; compilation 7.4 s; TypeScript 3.9 s; page data collection 1898 ms with five workers; static generation 4/4 in 596 ms; optimization 98 ms; routes `/` and `/_not-found` static; exit code 0. Build output under `.next/`. This validates the starter, not healthcare functions or production server operation.

## 5.3.4 — Python dependencies

### 5.3.4.1 Primary environment

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip --version
python -m pip check
git status --short
```

Actual: Python 3.12.5, pip 24.2 under root `.venv/Lib/site-packages`, no broken requirements, clean tree.

### 5.3.4.2 Install approved intelligence dependencies

```powershell
python -m pip install scikit-learn ortools numpy pandas
```

Actual: successful installation. Protobuf changed from 7.36.2 to 6.33.6 during dependency resolution. No pip upgrade performed; upgrade notice informational.

### 5.3.4.3 Compatibility and imports

```powershell
python -m pip check
python -c "import sklearn, ortools, numpy, pandas, scipy, joblib; print('scikit-learn:', sklearn.__version__); print('OR-Tools:', ortools.__version__); print('NumPy:', numpy.__version__); print('Pandas:', pandas.__version__); print('SciPy:', scipy.__version__); print('Joblib:', joblib.__version__)"
python -c "from sklearn.linear_model import PoissonRegressor; from ortools.sat.python import cp_model; print('Intelligence component imports: PASS')"
python -c "import fastapi, uvicorn, pydantic, sqlite3; print('Backend component imports: PASS')"
git status --short
```

Actual: no broken requirements; intelligence and backend imports PASS; clean tree.

| Component | Version | Role |
|---|---|---|
| Python | 3.12.5 | Runtime |
| pip | 24.2 | Installer |
| FastAPI | 0.165.2 | REST API |
| Uvicorn | 0.55.0 | ASGI server |
| Pydantic | 2.14.4 | Validation |
| SQLite | 3.45.3 | Built-in database |
| scikit-learn | 1.9.1 | PoissonRegressor |
| OR-Tools | 9.15.6755 | CP-SAT |
| NumPy | 2.5.5 | Numerical arrays |
| Pandas | 3.1.2 | Data processing |
| SciPy | 1.18.1 | Scientific computation |
| Joblib | 1.6.0 | Model support |
| Protobuf | 6.33.6 | Resolved dependency |

Backend versions were reported in Stage 5.2 and retained in the frozen package list (SQLite is built in, not a pip package). Stage 5.2 FastAPI in-process health endpoint and SQLite in-memory read/write passed. Stage 5.3 confirms imports after dependency changes, not live HTTP, model fitting, solver execution or file persistence.

## 5.3.5 — Reproducibility

### 5.3.5.1–5.3.5.3 Freeze, inspect and compare

```powershell
python -m pip freeze | Set-Content -Path requirements.txt -Encoding ascii
Get-Content requirements.txt
(Get-Content requirements.txt).Count
git status --short
Get-Content .\requirements.txt -TotalCount 3
Write-Host "Total packages:" (Get-Content .\requirements.txt).Count
$differences = Compare-Object `
    -ReferenceObject @(python -m pip freeze) `
    -DifferenceObject @(Get-Content .\requirements.txt)
if ($differences) { $differences } else { Write-Host "Dependency file integrity: PASS" }
```

Actual: 72 packages, only `?? requirements.txt`, comparison PASS. First pasted line appeared as `bsl-py==2.5.1`; installation reported `absl-py==2.5.1`. Exact comparisons and subsequent clean installation passed; no manual spelling change made. The committed file is the authoritative full pin list. The snapshot includes transitive dependencies and extras from `fastapi[standard]`, not a minimal direct-dependency manifest.

### 5.3.5.4.1 Create independent temporary environment

```powershell
$verifyEnv = Join-Path $env:TEMP ("mobile_health_verify_" + [guid]::NewGuid().ToString("N"))
py -3.12 -m venv "$verifyEnv"
$verifyPython = Join-Path $verifyEnv "Scripts\python.exe"
& $verifyPython --version
& $verifyPython -m pip --version
Write-Host "Verification environment:" $verifyEnv
```

Actual: independent environment under Windows TEMP, Python 3.12.5, pip 24.2 in temporary environment. Primary `.venv` remained active. Use same terminal for the following commands; do not activate temporary environment.

### 5.3.5.4.2–5.3.5.4.3 Install and verify

```powershell
& $verifyPython -m pip install -r .\requirements.txt
$LASTEXITCODE
& $verifyPython -m pip check
& $verifyPython -c "import fastapi, uvicorn, pydantic, sqlite3, sklearn, ortools, numpy, pandas, scipy, joblib; from sklearn.linear_model import PoissonRegressor; from ortools.sat.python import cp_model; print('All required imports: PASS')"
$differences = Compare-Object `
    -ReferenceObject @(Get-Content .\requirements.txt) `
    -DifferenceObject @(& $verifyPython -m pip freeze)
if ($differences) { $differences } else { Write-Host "Dependency reproducibility: PASS" }
```

Actual: installation exit code 0; `No broken requirements found.`; `All required imports: PASS`; `Dependency reproducibility: PASS`. Full installation log was not pasted; exit code and post-install checks were supplied. Exact environment reproduction verified on current Windows/Python 3.12.5 configuration, not across operating systems or future package availability.

### 5.3.5.4.4–5.3.5.5 Cleanup and primary verification

```powershell
if ($verifyEnv -and
    (Split-Path $verifyEnv -Parent) -eq $env:TEMP -and
    (Split-Path $verifyEnv -Leaf) -like "mobile_health_verify_*") {
    Remove-Item -LiteralPath $verifyEnv -Recurse -Force
    if (-not (Test-Path -LiteralPath $verifyEnv)) {
        Write-Host "Temporary environment cleanup: PASS"
    }
} else {
    Write-Host "Cleanup aborted: Invalid temporary environment path"
}
python --version
python -m pip check
git status --short
```

Actual: temporary cleanup PASS; primary Python 3.12.5, no broken requirements, only untracked `requirements.txt`. Do not rerun deletion after cleanup; never target primary `.venv`.

## 5.3.6.1 — Dependency Git checkpoint

```powershell
git add requirements.txt
git diff --cached --stat
git commit -m "Pin verified Python application dependencies"
git push origin main
git status
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

Actual: one file, 72 insertions, push succeeded, working tree clean, local and remote match `eb6ec50de28539b3913bcb3052af5e8507297de7`. Previous architecture checkpoint `72f8597f527842e3b5dcb1bd89edf16543fd81dd`.

## 5.3.6.2 — Documentation checkpoint (pending local execution)

This file is prepared in ChatGPT. Place it under `docs/preflight.md`, inspect content and Git diff, then commit only this reviewed file. Proposed commands (not yet executed):

```powershell
Copy-Item -LiteralPath "$HOME\Downloads\preflight.md" -Destination ".\docs\preflight.md"
Get-FileHash -LiteralPath .\docs\preflight.md -Algorithm SHA256
git status --short
git add docs/preflight.md
git diff --cached --stat
git diff --cached -- docs/preflight.md
git commit -m "Document verified technology stack and dependency preflight"
git push origin main
git status
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

Use the actual downloaded filename; do not overwrite an existing document without reviewing it. Review the hash against the delivered file before staging. Git checkpoint must be confirmed by actual output; no new commit claimed here. Maintain Word guide separately; no Word file needs to be committed for this checkpoint.

## Next stage and limitations

Stage 5.4: execute small PoissonRegressor fit/predict and CP-SAT feasible/infeasible tests using synthetic inputs; retain evidence and distinguish model/solver imports from execution. No fallback satisfies the approved intelligence gate. Data generation/validation, optional public-source access, persistent SQLite, live server/API integration, workflows, equity objective, autonomy rules, test tooling and local deployment remain pending at their designated Stage 5 substages. No new architectural decisions or scope changes are made here. Weekly lesson and exact semester-area confirmation remain open. No technical blocker reported in Stage 5.3; documentation synchronization remains outstanding.
