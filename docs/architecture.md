# System Architecture

**Project:** An Intelligent and Equity-Aware Autonomous Coordination System for Mobile Health and Crisis Care Units in Underserved Communities

**Document:** `docs/architecture.md`

**Status date:** 6 December 2026

**Source requirements:** `docs/requirements.md`

**Document status:** Architecture baseline. It defines how the approved prototype is structured. It does not implement FR-01 through FR-14, and it does not treat those requirements as verified.

This document does not modify `docs/requirements.md`. Where that baseline left a choice open, this document records the architectural decision and says so.

## 1. Architecture objectives and system boundaries

The architecture supports a local prototype that predicts community healthcare demand, evaluates equity, optimizes mobile healthcare resource allocation, and conditionally automates operational coordination with human oversight.

**In scope**

- Manage communities, healthcare service requests, and mobile units.
- Match a request to a unit only when capability, availability, and capacity all fit.
- Predict demand with scikit-learn `PoissonRegressor`.
- Assess community equity and vulnerability in Python and compare allocation outcomes across vulnerability levels.
- Allocate resources with Google OR-Tools CP-SAT.
- Apply Level B conditional autonomous coordination inside predefined operational constraints.
- Reschedule when operational inputs change.
- Simulate crisis-care coordination, including urgent-request prioritization and escalation to human oversight.
- Let a person approve, reject, or override a recommendation.
- Show operational status on a monitoring dashboard.
- Persist operational data and keep an audit trail.

**Outside the system boundary**

- Autonomous clinical diagnosis, treatment, and medical triage.
- Confidential patient records.
- Live dispatch to a real care unit.
- Mandatory paid APIs, a GPU, or a paid cloud subscription.

The current application source is a Next.js starter. It contains `src/app/layout.tsx`, `src/app/page.tsx`, `src/app/globals.css`, `next.config.ts`, and `package.json`. It has no coordination screens, no application API routes, and no Python application package. `AGENTS.md` records that this Next.js version can differ from older Next.js conventions. No domain behavior was inferred from the starter page.

## 2. Architecture diagram

```mermaid
flowchart LR
  operator[Operator]

  subgraph frontend [Frontend]
    ui[Next.js React TypeScript Tailwind CSS]
  end

  subgraph backend [Python backend]
    api[FastAPI REST JSON]
    validate[Pydantic validation]
    services[Coordination services]
    history[Historical demand and feature preparation]
    train[PoissonRegressor training and evaluation]
    predict[PoissonRegressor prediction]
    equity[Equity scoring]
    match[Capability match]
    solve[OR-Tools CP-SAT]
    autonomy[Level B rules]
    audit[Audit log]
    db[SQLite through sqlite3]
  end

  operator --> ui
  ui -->|HTTP JSON| api
  api --> validate
  validate --> services
  services --> match
  services --> predict
  history --> train
  train --> predict
  predict --> solve
  match --> solve
  equity --> solve
  services --> equity
  services --> solve
  services --> autonomy
  services --> audit
  services --> db
  api -->|HTTP JSON| ui
```

The diagram is the target Stage 20 structure. Stage 12 uses the same frontend, API, validation, matching, and storage path for requests, units, and matching, supported by seeded synthetic community records. Prediction, equity scoring, CP-SAT, autonomy, crisis simulation, and the full audit trail are Stage 20 components. They are drawn here so the later milestone extends the same architecture.

## 3. Architectural layers and responsibilities

| Layer | Technology | Responsibility |
| --- | --- | --- |
| Presentation | Next.js, React, TypeScript, Tailwind CSS | Operator screens, text labels, keyboard access, and display of inputs, results, errors, and explanations. |
| API | FastAPI, Uvicorn, REST over HTTP, JSON | Local HTTP boundary between the browser and the coordination services. |
| Validation | Pydantic | Validate request bodies, query parameters, and response models before and after service calls. |
| Coordination | Python services | Communities, requests, units, matching, prediction, equity, allocation, autonomy, rescheduling, crisis simulation, and human decisions. |
| Optimization and prediction | scikit-learn `PoissonRegressor`; Google OR-Tools CP-SAT | Demand prediction and constraint-based allocation. A fallback algorithm does not replace either component. |
| Equity | Python scoring | Produce an assessment per community and compare service coverage and unmet demand. The exact formula is pending Stage 5.8. |
| Persistence | SQLite through Python `sqlite3` | Store operational records. File-backed persistence is required at Stage 20. |
| Audit | Python audit writer on SQLite | Append decision records for traceability. |

Each functional area stays behind its own service boundary so a change to matching does not require editing the Poisson regression implementation. That separation is the architectural response to NFR-09. The repository does not yet contain these boundaries.

## 4. Component descriptions, inputs, outputs, and dependencies

Components below are architectural responsibilities. None of them is implemented in the application source.

| Component | Requirement | Inputs | Outputs | Depends on |
| --- | --- | --- | --- | --- |
| Community service | FR-01 | Community create and update payloads | Stored community and community list | SQLite, Pydantic |
| Request service | FR-02 | Request payload linked to a community | Stored request and request list | Community records, SQLite, Pydantic |
| Unit service | FR-03 | Capabilities, availability, location, and capacity | Stored unit and unit list | SQLite, Pydantic |
| Prediction service | FR-04 | Historical demand, prepared features, and recorded training specification | Evaluated trained model, nonnegative demand prediction and model identification | scikit-learn `PoissonRegressor`, community data |
| Equity service | FR-05, NFR-06 | Community data and, after allocation, assignment results | Assessment inputs and result; service coverage and unmet demand by vulnerability level | Python scorer. Formula pending Stage 5.8 |
| Matching service | FR-06 | Requests and units | All eligible request–unit pairs, or no feasible match, with capability, availability, and capacity reasons | Unit and request records |
| Allocation service | FR-07 | Complete eligible request–unit pair set from matching, demand, equity results, and operational constraints | CP-SAT assignment, or an infeasible result with no invented assignment | Google OR-Tools CP-SAT, matching, prediction, equity |
| Autonomy service | FR-08 | Candidate assignment and predefined operational constraints | Conditional autonomous confirmation, or withheld confirmation with the failed constraint | Constraint list, which is not yet specified |
| Rescheduling service | FR-09 | Prior assignment and one changed operational input | New match and allocation result, previous result, and the changed input | Matching, allocation, autonomy, human decision |
| Crisis simulation | FR-10 | Stored scenario with urgent and non-urgent requests | Simulated coordination result, urgent priority, and operational escalation to human oversight | Matching, allocation, autonomy, human decision |
| Human decision service | FR-11 | Proposed assignment and approve, reject, or override | Distinct stored outcome. An override names the unit | Matching feasibility for an override |
| Dashboard | FR-12 | Latest stored run | Communities, requests, units, predictions, assessments, assignments, and pending human decisions | Read models from SQLite |
| Persistence | FR-13 | Records from the services above | Records readable after a Stage 20 process restart | Python `sqlite3` and a file-backed SQLite database |
| Audit log | FR-14 | Decision type, time, inputs, result, and autonomous or human source | Retrievable audit records | SQLite |
| Operator interface | NFR-01, NFR-05 | Service JSON | Labeled screens and explanations | Next.js frontend, API |

**Proposed directory layout, not implemented:** keep the existing Next.js App Router under `src/app/` for the frontend, and add a Python backend package outside `src/` for FastAPI, services, and `sqlite3` access. The exact package names and file paths are a proposed layout. They are not a confirmed requirement and are not present in the repository.

## 5. Frontend and backend communication

The browser interface and the Python services communicate by REST over HTTP using JSON.

- The Next.js interface sends JSON requests and renders JSON responses.
- FastAPI exposes the resources.
- Pydantic models validate incoming payloads and outgoing responses.
- Uvicorn is the local ASGI server for FastAPI.
- Invalid payloads fail validation and return an error response. The interface shows that error. The backend does not store a new autonomous assignment for a failed call.
- Match, prediction, equity, allocation, and autonomy responses include the explanation fields required by NFR-05.

**Unresolved communication choice:** the browser may call Uvicorn directly, or Next.js may proxy the API on the same origin. Either choice uses the same REST JSON contract. The selected choice, host, port, and any cross-origin setting are proposed local configuration. They are not verified. Live HTTP server execution and frontend–backend integration are not verified.

A health response of `{"status": "ok"}` was produced by a FastAPI in-process endpoint smoke test. That result does not show a listening Uvicorn server or a Next.js client calling it.

## 6. End-to-end operational data flow

This flow is the Stage 20 target. It is not implemented.

1. The operator creates or updates communities, healthcare service requests, and mobile units. Requests reference a managed community. Units carry capabilities, availability, location, and capacity.
2. The prediction service prepares features from historical demand and community data, trains and evaluates a `PoissonRegressor`, and uses the trained model to produce and store demand predictions.
3. The equity service reads community data and writes an assessment that names the community and the inputs used. The formula applied in this step is the formula accepted at Stage 5.8.
4. The matching service identifies all eligible request–unit pairs for which capability, availability, and capacity pass. If none exist for a request, it returns no feasible match. Stage 12 may display one feasible recommendation without restricting the Stage 20 candidate set.
5. The allocation service sends the complete eligible request–unit pair set, demand, equity results, and operational constraints to CP-SAT for global allocation, including shared capacity constraints. An infeasible model returns infeasibility and does not create an assignment.
6. The autonomy service confirms the assignment only when every predefined operational constraint passes. Otherwise it withholds confirmation and leaves the recommendation for a person.
7. The operator approves, rejects, or overrides. An override names a feasible unit. Rejected and overridden recommendations are not left as the accepted assignment.
8. A later change to a request, unit capability or availability, demand prediction, or equity assessment can start rescheduling. The new result replaces an accepted assignment autonomously only when the Level B constraints pass.
9. A crisis scenario runs the same path on simulated data, prioritizes an urgent request ahead of a non-urgent request, and escalates defined operational cases to human oversight. The scenario is labeled as a simulation and does not send live dispatch.
10. The dashboard reads the latest stored result, including items pending human action.
11. Each prediction, assessment, match, allocation, autonomous action, reschedule, and human decision appends an audit record.

Stage 12 executes the request and unit portions of step 1 using seeded synthetic community records, and step 4 for matching, displaying a feasible recommendation and its reasons. Full community management remains Stage 20. It does not require the prediction, equity, CP-SAT, autonomy, crisis, dashboard, or full audit steps.

## 7. Demand prediction and resource optimization integration

Demand prediction and allocation are separate Python components with an explicit handoff.

- The prediction component prepares features and count targets from historical demand and community data, trains scikit-learn `PoissonRegressor`, evaluates the trained model on held-out data, and produces nonnegative predictions with model identification stored for FR-14. Exact features, training configuration, data split, and evaluation metrics remain pending their designated design and verification steps.
- The same inputs and model specification must produce the same prediction.
- The allocation component does not fit a different demand model. It reads the stored prediction.
- CP-SAT receives all eligible request–unit pairs identified under FR-06, plus demand, equity assessments, and operational constraints. Matching must not preselect a single unit per request for global allocation.
- CP-SAT returns a reproducible assignment for the same model and inputs, or reports infeasibility.
- The solver name and the constraints given to the solver are stored for the audit record.
- A fallback optimizer or a fallback regression does not satisfy FR-04 or FR-07.

Installation and execution of scikit-learn `PoissonRegressor` are not verified. Local execution of CP-SAT and a solved prototype instance are not verified.

## 8. Equity assessment integration

The equity component is a Python scoring service, not a clinical rule and not a solver callback hidden inside CP-SAT.

- It runs for every community included in an allocation.
- Its output identifies the community, the inputs, and the assessment result.
- Allocation reads that result. An allocation run that lacks an assessment for an included community is not presented as complete.
- After allocation, the same service, or a report built from its stored results, records service coverage and unmet demand for each included community so communities with different vulnerability levels can be compared.
- The dashboard and the audit log can read those values.
- The exact equity formula remains pending Stage 5.8. No formula is selected in this document. Implementation of FR-05 and NFR-06 waits for that decision.

## 9. Conditional autonomous assignment, rescheduling, and human oversight

**Confirmed autonomy level:** Level B. The Python autonomy component may confirm an operational assignment only when every predefined operational constraint for that action is satisfied. Outside those constraints, the human decision component records approval, rejection, or override.

**Confirmed exclusion:** no component may diagnose, treat, or medically triage a person. Crisis-care prioritization and escalation are operational. Escalation sends the case to human oversight. It does not create a clinical triage score.

**Rescheduling:** a changed operational input starts a new matching and allocation run. The audit record stores the previous result, the changed input, and the new result. Autonomous replacement still passes through the Level B gate.

**Unresolved:** the constraint list that separates autonomous confirmation from human decision is not specified. The operational condition that triggers crisis escalation is not specified. Both must be specified before FR-08 and the escalation behavior in FR-10 are implemented. This document does not invent that list.

Stage 12 does not add an autonomous clinical path. It also does not deliver Level B confirmation. That behavior is Stage 20.

## 10. Data storage and audit architecture

`docs/requirements.md` requires persistent storage and leaves the database product unspecified. This architecture selects SQLite through Python's built-in `sqlite3` module.

- Stage 20 stores communities, requests, mobile units, predictions, assessments, assignments, human decisions, and audit records in a file-backed SQLite database.
- After a process restart, each saved Stage 20 record is readable with the same identifier and values.
- Stage 12 must retain request and unit information for the demonstrated session. Cross-restart persistence remains a Stage 20 acceptance criterion.
- Audit records store decision type, timestamp, inputs, result, and whether the actor was autonomous or human. Stage 12 still shows capability, availability, and capacity reasons for a match even before the full audit log exists.
- Synthetic operational data and, only after verification, public Census, CDC, or HRSA community data are inputs to these tables. They are not a substitute for the database. Until public files are verified, community data come from the local synthetic fallback.
- Stored fields are community and operational records. The schema does not include confidential patient records or direct patient identifiers.

**Recorded SQLite smoke test:** an in-memory table was created, a row was inserted, and the row was retrieved. That test passed. It does not verify a file-backed database, restart persistence, or the operational schema.

**Proposed and not confirmed:** table names, column definitions, the database file path, and whether Stage 12 uses the file-backed database or an equivalent session store. Those details do not change the selected engine.

## 11. Error handling, privacy, and operational safety

**Error handling**

- Pydantic rejects malformed JSON before a service writes a decision.
- Missing domain input, an infeasible CP-SAT model, and a prediction failure return an operator-visible error.
- A failed prediction, match, or allocation does not record a new autonomous assignment and does not change the prior accepted assignment.
- No feasible match is a successful negative result, distinct from an execution failure.

**Privacy**

- Data are reproducible synthetic operational data, plus public community data only after availability and compatibility are verified.
- The interface does not collect patient medical records.
- A data inventory lists every dataset, its source, and, for a public file, its version or access date.

**Operational safety**

- Level B confirmation is a separate gate after matching and allocation.
- A constraint violation cannot become an accepted autonomous assignment.
- Approve, reject, and override remain available when confirmation is withheld.
- The crisis path is labeled as a simulation and does not send live dispatch.
- No architectural component is assigned diagnosis, treatment, or medical triage.

These rules are binding. Their application behavior is not implemented and not verified.

## 12. Local execution architecture

The prototype runs on one local machine as two proposed processes:

- The Next.js development or production server serves the operator interface.
- Uvicorn serves the FastAPI application from the project's isolated `.venv`.

SQLite is a local file accessed by `sqlite3` in that same process. Prediction and CP-SAT run in that process when those packages are installed and verified. No GPU, paid API, or cloud service is required. Optional hosted deployment is outside the demonstration path.

The confirmed frontend packages declared in `package.json` are Next.js 16.5.0, React 19.3.1, React DOM 19.3.1, Tailwind CSS 4.3.3, and TypeScript 5. The previously recorded package manifest declares `@tailwindcss/turbopack`; the exact Tailwind configuration in `next.config.ts` has not been independently inspected for this revision. The Next.js development server previously started successfully at `http://localhost:3000`. Production build, lint, frontend–backend integration, and domain functionality remain unverified.

Python commands for the backend use the `.venv` interpreter, which is Python 3.12.5. A different `python` on `PATH` is not the project interpreter.

## 13. Stage 12 minimum submission architecture

Stage 12 is a slice of the same architecture, not a separate application.

**Runtime slice**

- Operator screens for healthcare service requests, mobile unit information, and match results. Seeded synthetic community records support request creation; full community management is deferred to Stage 20.
- FastAPI resources for those three functions, with Pydantic validation.
- The Python matching service, including tests for an incompatible unit, an unavailable unit, insufficient capacity, and no feasible match.
- A compatible, available unit with sufficient capacity can be matched, and the screen shows the reasons.
- Request and unit records remain available for the demonstrated session.
- Errors for missing or invalid Stage 12 input are visible and do not create an assignment.

**Submission artifacts, not runtime components**

- Actual test results for FR-02, FR-03, and FR-06.
- Screenshots, including computational input and output where the implemented part has them, with an explanation.
- A generated code fragment and an explanation of its role.
- A learning reflection in the student's own words.
- Written responses for course requirements A1 through A8.

**Course context recorded here:** the LinkedIn Learning course is Create Your Dream Apps with Cursor and Claude AI. This document does not supply the semester-area wording for A2 and does not name the week-specific tool for A4.

Stage 12 does not require prediction, CP-SAT, the equity formula, Level B confirmation, crisis simulation, the dashboard, or cross-restart persistence. Those remain Stage 20. Stage 12 still obeys privacy, local execution, explainable matching, and the clinical-autonomy exclusion.

The Stage 12 slice is not implemented and not verified.

## 14. Stage 20 complete application architecture

Stage 20 is the full diagram in Section 2 and the full data flow in Section 6.

It includes every component in Section 4, file-backed SQLite persistence, the audit log, the dashboard, Level B rules, rescheduling, and simulated crisis coordination. Stage 12 request, unit, and matching behavior remains in place.

Stage 20 is complete only when the recorded verification for FR-01 through FR-14 and the applicable nonfunctional requirements exists. Public community data are either verified and inventoried or explicitly replaced by the tested synthetic fallback. The equity formula, the autonomy constraint list, and the escalation condition are resolved before the functions that depend on them are claimed complete.

Stage 20 is not implemented and not verified. Stage 5 is still a prerequisite gate: mandatory prerequisites must pass actual verification before Stage 6 begins. Optional Census, CDC, and HRSA data may be absent only when the synthetic fallback has been tested. A fallback algorithm does not satisfy `PoissonRegressor` or CP-SAT.

## 15. Traceability to FR-01–FR-14 and NFR-01–NFR-12

| ID | Architectural home | Milestone in this architecture |
| --- | --- | --- |
| FR-01 | Community service and SQLite; seeded synthetic community records support FR-02 at Stage 12 | Stage 20 |
| FR-02 | Request service, API, and operator screens | Stage 12 and Stage 20 |
| FR-03 | Unit service storing capabilities, availability, location, and capacity | Stage 12 and Stage 20 |
| FR-04 | Historical demand, feature preparation, `PoissonRegressor` training, evaluation and prediction, then stored demand for allocation | Stage 5 execution check; Stage 20 behavior |
| FR-05 | Python equity service. Formula pending Stage 5.8 | Stage 20 |
| FR-06 | Complete eligible request–unit pair set and match explanation; Stage 12 feasible recommendation | Stage 12 and Stage 20 |
| FR-07 | CP-SAT allocation service consuming the complete FR-06 candidate set | Stage 5 execution check; Stage 20 behavior |
| FR-08 | Level B autonomy gate | Stage 20 behavior; constraint list still open |
| FR-09 | Rescheduling service calling matching, allocation, and the autonomy gate | Stage 20 |
| FR-10 | Simulation path with urgent priority and operational escalation | Stage 20 |
| FR-11 | Human decision service | Stage 20 |
| FR-12 | Dashboard read model | Stage 20 |
| FR-13 | `sqlite3` file-backed SQLite at Stage 20; session retention at Stage 12 | Stage 12 session; Stage 20 restart |
| FR-14 | Audit log. Stage 12 shows match reasons | Stage 20 |
| NFR-01 | Next.js screens with text labels and keyboard access. Conformance level not selected | Stage 12 and Stage 20 |
| NFR-02 | Proposed local target under five seconds for routine operations | Not a verified result |
| NFR-03 | Pydantic and service errors; no false autonomous success | Stage 12 and Stage 20 |
| NFR-04 | Synthetic and verified public community data only; no patient records | Stage 5 onward |
| NFR-05 | Explanation fields on match, prediction, equity, CP-SAT, and autonomy responses | Stage 12 for matching; Stage 20 for all decisions |
| NFR-06 | Coverage and unmet demand across vulnerability levels | Stage 20; formula pending Stage 5.8 |
| NFR-07 | Level B gate and human override; no clinical module | Binding now; enforced at Stage 20 |
| NFR-08 | Fixed seeds or inputs, repeated prediction and CP-SAT results, dataset inventory | Stage 5 and Stage 20 |
| NFR-09 | Separate services listed in Section 4 | Stage 12 for its three services; Stage 20 for all |
| NFR-10 | Automated tests around the services, including the four FR-06 cases | Stage 12 and Stage 20 |
| NFR-11 | Local Next.js, `.venv`, `sqlite3`, and unpaid solvers. No required GPU or cloud | Binding now |
| NFR-12 | Two local processes and a local SQLite file | Stage 12 and Stage 20 demonstration |

## 16. Technology verification status and remaining prerequisites

**Verified during inspection for this document**

- Python 3.12.5, 64-bit Windows, in the isolated project `.venv`. The interpreter reports `3.12.5 (tags/v3.12.5:ff3bc82, Aug  6 2024, 20:45:27) [MSC v.1940 64 bit (AMD64)]`.
- FastAPI 0.165.2, Uvicorn 0.55.0, and Pydantic 2.14.4 are installed in that `.venv`.
- SQLite 3.45.3 is the `sqlite3` library version reported by that interpreter.
- `python -m pip check` in that `.venv` completed with no broken requirements.
- Git HEAD at the recorded baseline was `e4f4c253769c9e04761c6c3fee47742867543b1a`, subject "Define functional and nonfunctional application requirements", dated 6 December 2026. This architecture document is not part of that commit.

**Recorded smoke tests and startup**

These results are recorded as passed. They were not re-executed while writing this document.

- Next.js development server startup at `http://localhost:3000` previously succeeded; production build and lint remain pending.
- FastAPI in-process endpoint smoke test: HTTP 200 and JSON body `{"status": "ok"}`.
- SQLite in-memory smoke test: table creation, insertion, and retrieval passed.

**Not verified**

- Live HTTP server execution, including a listening Uvicorn process.
- Persistent file-backed SQLite storage and retrieval after restart.
- Frontend–backend integration, including any Next.js call to FastAPI.
- Next.js production build, lint, and domain functionality.
- scikit-learn installation and `PoissonRegressor` execution.
- Google OR-Tools CP-SAT installation, execution, and a solved instance.
- Census, CDC, and HRSA dataset availability and compatibility.
- Any FR-01 through FR-14 behavior, Stage 5 completion, Stage 12 submission evidence, or Stage 20 behavior.

Stage 5 remains open. Mandatory prerequisites must pass actual verification before Stage 6 begins. The in-process and in-memory smoke tests do not close Stage 5.

## 17. Architectural decisions and justification

| Decision | Status | Justification |
| --- | --- | --- |
| Next.js, React, TypeScript, and Tailwind CSS for the operator interface | Confirmed | Approved frontend stack. The repository already contains that starter. |
| Python 3.12.5 in the isolated `.venv` for coordination services | Confirmed | Approved prediction runtime. The interpreter is verified. |
| FastAPI for the HTTP API | Confirmed in this architecture | Provides a local JSON API in the same language as prediction, optimization, scoring, and `sqlite3`. Version 0.165.2 is installed. |
| REST over HTTP with JSON | Confirmed in this architecture | Keeps the existing browser frontend independent from the Python services without a paid remote API. |
| Pydantic for request and response validation | Confirmed in this architecture | Rejects invalid input at the boundary. Version 2.14.4 is installed. |
| Uvicorn as the local ASGI server | Confirmed in this architecture | Runs FastAPI locally. Version 0.55.0 is installed. Live server execution is not verified. |
| SQLite through built-in `sqlite3` | Confirmed in this architecture | Fills the storage choice left open in `docs/requirements.md` with a local engine and no separate database server. Library 3.45.3 is present. File persistence is not verified. |
| scikit-learn `PoissonRegressor` | Confirmed by requirements | Approved demand model. Execution is not verified. No fallback regressor is accepted. |
| Google OR-Tools CP-SAT | Confirmed by requirements | Approved allocator. Execution is not verified. No fallback solver is accepted. |
| Python equity scoring | Confirmed in this architecture | Keeps assessment explicit and available to allocation, the dashboard, and the audit log. The formula remains pending Stage 5.8. |
| Python Level B rules with human oversight | Confirmed by requirements | Matches the approved autonomy boundary and keeps clinical decisions outside the system. The constraint list is not yet specified. |
| Separate service boundaries | Confirmed as the maintainability approach | Supports NFR-09 and allows Stage 12 to ship matching without implementing prediction or CP-SAT. |

**Proposed decisions**

These are identified as proposals. They are not approved requirements and they are not implemented.

- Backend package path and module file names.
- REST resource paths, local ports, and whether Next.js proxies FastAPI or the browser calls Uvicorn directly.
- SQLite file path, table names, and column definitions.
- Whether Stage 12 session retention uses the same file-backed database as Stage 20.

**Unresolved decisions**

- The exact equity formula, pending Stage 5.8.
- The predefined operational constraints for Level B confirmation.
- The operational condition that escalates a simulated crisis request to human oversight.
- A formal accessibility conformance level.
- The semester-area wording for assignment A2.
- The week-specific tool or lesson for assignment A4 in Create Your Dream Apps with Cursor and Claude AI.
- Availability and compatibility of Census, CDC, and HRSA files. The synthetic community-data fallback remains the path until those sources are verified.
- Verification of scikit-learn `PoissonRegressor` and Google OR-Tools CP-SAT on this machine.

## Stage 5.6 implementation checkpoint

This checkpoint supersedes earlier proposed storage paths and database verification statuses. Both milestones use `db/runtime/mobile_health.sqlite3`, created by `scripts/initialize_database.py`. The physical schema has 21 tables, 65 indexes and 72 triggers. The backend package now contains `database.py`, `persistence.py` and `recovery.py`. The initialized database contains 37,071 records; read-only backend compatibility and six isolated persistence test groups passed. Public CDC SVI aggregate community attributes and synthetic operational inputs are the validated default; access gaps are synthetic. The separate Stage 5.5 model compatibility evidence remains in `docs/model-compatibility.md`. FastAPI operational endpoints, frontend integration, full autonomy and all-record application restart acceptance remain pending. Earlier architecture checks describe historical checkpoints, not current implementation status.
