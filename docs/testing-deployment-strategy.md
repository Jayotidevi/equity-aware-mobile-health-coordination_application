# Testing, integration and deployment strategy

**Project:** An Intelligent and Equity-Aware Autonomous Coordination System for Mobile Health and Crisis Care Units in Underserved Communities

**Stages:** 5.10–5.11 | Design specification, not completed application acceptance testing.

## 1. Testing approach (5.10)

Test each feature when implemented, using a small set of positive, negative and integration cases. Retain reusable tests and record actual outcomes at the relevant milestone. Do not repeat the Stage 5.5 data experiments, Stage 5.6 index evaluation or integrity matrix unless a related change creates a regression risk. Existing verified database checkpoint: `9d67c6b74f4d299d6ba749d1d23366cc10292771`.

Use Python unittest for backend services and FastAPI endpoint tests (add an HTTP test dependency only if needed); use the existing Next.js lint, TypeScript and build commands, and manual browser end-to-end demonstrations. Add frontend automated tests where a consequential behavior warrants them, rather than introducing a new framework by default. Test writes using isolated initialized database copies. Use fixed simulation dates, explicit fixtures and recorded inputs; never reset or overwrite the working runtime database for a test. Do not collect patient identifiers. Verify rejected actions leave no partial writes.

### Stage 12: course submission acceptance

| Requirement | Essential cases | Expected result |
|---|---|---|
| FR-02 Requests | Create, retrieve and update; invalid community/service/capacity | Valid requests stored; invalid requests rejected without mutation |
| FR-03 Units | Create, retrieve and update; invalid capability/status/capacity or conflicting reservation edit | Correct capabilities and available capacity; unsafe changes rejected |
| FR-06 Matching | Compatible available sufficient unit; incompatible service; unavailable unit; insufficient capacity; all candidates fail | Eligible units and explicit reasons; no feasible match reported normally; no assignment or reservation created |
| Integration | Browser creates or selects request, reads units, runs matching, refreshes | Actual Next.js–FastAPI–SQLite path; saved records retained; actual outputs displayed |
| Failure handling | Invalid input and unavailable backend | Visible actionable error; no fabricated success; preserve inputs where appropriate |
| Usability and safety | Keyboard navigation, labels, simulation banner, responsive layout | Accessible basic interactions; no real dispatch, diagnosis or patient data |

Use real initialized data for read-only demonstrations and isolated fixtures for controlled negative tests. Stage 12 requires actual executed tests and screenshots of matching inputs/outputs, the generated matching code fragment and explanation, weekly tool integration and learning reflection in all eight assignment sections. A proposed design or database smoke test does not satisfy the matching requirement. The shared shell and request, unit and matching pages must work; later navigation entries may be explicitly labeled planned.

### Stage 20: full application acceptance

| Requirement | Essential acceptance evidence |
|---|---|
| FR-01 | Managed community records and provenance; invalid inputs rejected |
| FR-04 | Actual PoissonRegressor forecasts, valid horizon, nonnegative finite outputs, repeatable same-input prediction, recorded model/run |
| FR-05 | Valid bounded equity scores for every included community; missing/invalid inputs and weights rejected; exact stored inputs and method |
| FR-07 | CP-SAT recommendations satisfy capability, availability, capacity, demand and destination constraints; unusable solver outcome cannot create a recommendation; solver status and bound retained |
| FR-08 | Routine eligible authorization only with enabled complete policy; disabled autonomy, invalid data, urgent/crisis and failed constraints cannot auto-authorize |
| FR-09 | Operational change triggers new matching/allocation; replacement preserves history and capacity; rollback and repeat-event handling prevent partial or duplicated effects |
| FR-10 | Stored simulated crisis scenario prioritizes urgent over non-urgent requests and escalates to human review; no clinical triage |
| FR-11 | Approve, reject and override produce distinct stored outcomes; reviewer authorization and hard-constraint revalidation; infeasible override blocked |
| FR-12 | Dashboard reflects current persisted records and run outcomes; absent runs explicitly labeled |
| FR-13 | Restart preserves operational state; recovery from verified backup tested without overwriting active database |
| FR-14 | Success and failure evidence, authorization source, input and outcome traceability; successful operation and audit atomic; append-only protection |
| FR-02/03/06 | Retain and rerun course milestone regression tests when affected |

NFR acceptance: check usability/accessibility (NFR-01), record routine-operation timings against the proposed under-five-second target without claiming a measured result now (NFR-02), explicit failures and rollback (NFR-03), aggregate/synthetic data only (NFR-04), faithful explanations (NFR-05), distributional equity metrics (NFR-06), safety and oversight (NFR-07), pinned dependencies/configuration and reproducible inputs (NFR-08), separate service boundaries (NFR-09), executed tests (NFR-10), local CPU-only operation without mandatory paid services (NFR-11), and reproducible local startup (NFR-12).

### Intelligence evaluation

Reuse the Stage 5.5 chronological 2025 train/test split and preprocessing specification for the initial prediction evaluation. Compare against the documented baseline; report MAE, RMSE, Poisson deviance and service-level errors, including crisis support. Avoid leakage; distinguish synthetic predictive accuracy from real-world validity. Record refit configuration separately if forecasting the simulation date. Use matched input snapshots, constraints, settings and time budgets for lambda=0 versus lambda=1 allocation. Report overall and group fulfillment, unmet demand, coverage, utilization, travel, solver status and bounds as specified in `docs/intelligence-methodology.md`. Do not claim optimality from FEASIBLE or infer equity improvement from weighted objective alone. Test hard constraints before interpreting comparative outcomes. Research sensitivity analyses belong to implementation evaluation, not readiness experiments.

## 2. Integration strategy

Keep Python responsible for validation, persistence, matching and intelligence. Next.js uses the agreed REST contracts through a same-origin proxy; do not duplicate business rules or access SQLite directly from the browser. Implement in dependency order: shell and health connection, managed data services, requests and units, matching, assignment evidence, prediction, equity/allocation, autonomy/rescheduling, oversight, full integration. Preserve the existing Stage 6–20 roadmap; this sequence describes dependencies rather than renumbering stages.

Use normal JSON responses, validation/not-found/conflict errors and explicit no-feasible-match outcomes. API failures must propagate to visible UI error states. Use transactions for operational writes and audit. Revalidate mutable eligibility at authorization, not only at recommendation time. Test the browser-to-database workflow at Stage 11 and again for the full application in Stage 19. Record actual test commands, inputs, expected/observed results, outcome and commit in a compact milestone report. Keep screenshots for demonstrated functionality; avoid duplicate reports for the same evidence.

## 3. Deployment strategy (5.11)

The required deployment is a local Windows CPU-only simulation. Proposed loopback ports: Next.js 3000, FastAPI 8000; browser uses http://localhost:3000, Next.js proxies `/api/*` to http://127.0.0.1:8000 preserving the API path. Configure the backend origin server-side (proposed `BACKEND_URL`), not through a browser-accessible secret. No broad CORS policy is necessary with the same-origin proxy. Verify the port and proxy settings during implementation. Do not bind the backend to public interfaces or expose the database. No mandatory cloud deployment, GPU, paid API, Docker or new infrastructure.

### Reproducible setup and startup

Use the repository root, verified Python 3.12.5 and Node/npm environment, committed lockfile and requirements. For a fresh checkout only: create `.venv`, activate it, install `requirements.txt`, run `npm ci`, then run `python scripts/initialize_database.py` if the runtime database does not exist. The initializer validates baseline sources and refuses overwrite. Existing development checkout already has its environment and database; do not recreate them. Preserve `db/runtime/` outside version control and back up before intentional migration or recovery. Use existing recovery services and verify restored copies before switching databases.

Proposed startup commands once the corresponding entry point and proxy have been implemented:

```powershell
# Backend terminal, from repository root
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Frontend terminal, from repository root
$env:BACKEND_URL = "http://127.0.0.1:8000"
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open http://localhost:3000 (or http://127.0.0.1:3000 if localhost resolution differs). Verify backend health and actual proxied requests. For milestone demonstration use `npm run lint`, `npx tsc --noEmit`, `npm run build` and then `npm run start -- --hostname 127.0.0.1 --port 3000` instead of the dev server. Supply backend configuration before build and startup as needed by the implemented proxy. Stop servers normally with Ctrl+C. Document any port changes consistently. These are proposed commands, not verified application startup results: `backend.main:app` and the proxy still need implementation.

## 4. Release gates and remaining boundaries

Stage 12: working local shell, request/unit workflows, matching and required assignment evidence; essential tests pass, build succeeds, errors are visible. Stage 20: all FR-01–FR-14 and applicable NFRs demonstrated, full end-to-end workflow, intelligence evaluation and verified local deployment. Unimplemented or untested behavior must be identified, not marked PASS. Any essential failure blocks the corresponding milestone until resolved. Record actual Git checkpoint and update master/assignment Word documents at meaningful milestones.

Autonomy stays disabled until implemented and validated; maximum travel time, detailed scheduling rules and authenticated reviewer permissions are prerequisites for autonomous deployment, not resolved by this strategy. Synthetic access-gap and demand data do not demonstrate clinical effectiveness or readiness for real dispatch. The current persistence layer is verified but the HTTP endpoints, frontend and domain engines are not yet implemented. Stage 5.12 will reconcile readiness documents and identify remaining implementation dependencies without rerunning previously successful experiments.

**Design sources:** `docs/application-design.md`, `docs/intelligence-methodology.md`, `docs/requirements.md`, `docs/architecture.md` and verified Stage 5.6 checkpoint. This strategy supersedes earlier unresolved local communication proposals with the proposed loopback proxy configuration; actual execution will confirm it.
