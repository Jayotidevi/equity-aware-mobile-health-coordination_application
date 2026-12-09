# Application pages and workflow design

**Project:** An Intelligent and Equity-Aware Autonomous Coordination System for Mobile Health and Crisis Care Units in Underserved Communities  
**Stage:** 5.7.1–5.7.5 | Design baseline, not implemented UI  
**Foundation:** Stage 5.6 verified commit `9d67c6b74f4d299d6ba749d1d23366cc10292771`

## 1. Scope and users (5.7.1)

This is a simulated operational coordination application, not clinical decision support or live dispatch. Use aggregate community data and synthetic operational records; never collect patient identifiers. Level B conditional autonomy remains disabled until its policy is implemented and verified. The initial dataset contains 20 communities, 100 requests, 10 mobile units (8 available), and 275 available capacity units on the simulation start date, 2026-01-01. These are initial values, not hard-coded dashboard metrics.

Healthcare coordinators manage requests, units, matching and deployment; healthcare administrators monitor allocation, equity and performance; authorized human reviewers approve, reject, override or escalate proposals. Reviewer is a responsibility exercised by authorized coordinators or administrators, consistent with the existing database role vocabulary. Patients and residents are beneficiaries, not direct users. These roles describe intended responsibilities, not an implemented authentication mechanism. Until authentication exists, any operator identity is explicitly simulated.

## 2. Navigation and routes (5.7.2)

Use Next.js App Router under `src/app/`, with a shared responsive layout, header, grouped sidebar and mobile navigation. Route `/` is the dashboard. The course milestone uses the same application as the full milestone; later features are clearly labeled planned, not presented as working controls.

| Group | Page | Route | Requirement | Milestone |
|---|---|---|---|---|
| Overview | Dashboard | `/` | FR-12 | Shell Stage 12; full dashboard Stage 20 |
| Operations | Communities | `/communities` | FR-01 | 20 |
| Operations | Service Requests | `/requests` | FR-02 | 12 |
| Operations | Mobile Units | `/units` | FR-03 | 12 |
| Operations | Intelligent Matching | `/matching` | FR-06 | 12 |
| Intelligence | Demand Prediction | `/prediction` | FR-04 | 20 |
| Intelligence | Equity Assessment | `/equity` | FR-05 | 20 |
| Intelligence | Resource Allocation | `/allocation` | FR-07 | 20 |
| Coordination | Deployment & Scheduling | `/deployment` | FR-08, FR-09 | 20 |
| Coordination | Crisis Coordination | `/crisis` | FR-10 | 20 |
| Coordination | Human Oversight | `/oversight` | FR-11 | 20 |
| Accountability | Audit & Decision History | `/audit` | FR-14 | 20 |

FR-13 persistence supports all pages. No separate persistence screen is needed. List, detail and edit views may share a page with a selected-record panel; avoid creating extra routes without a functional need.

## 3. Functional workflows (5.7.3)

### 3.1 Course submission: requests, units and matching

| Page | Inputs and actions | Processing | Visible outputs |
|---|---|---|---|
| Service Requests | Select managed community, service category, positive integer requested capacity, operational priority; create/view/update | Validate server-side; generate stable ID and timestamp; persist through SQLite; prevent unsafe edits to linked operational records | Saved request, request list, status, validation errors |
| Mobile Units | Name, managed location, one or more capabilities, positive capacity, availability status; create/view/update | Validate service categories; maintain capacity-period consistency atomically; reject changes inconsistent with existing reservations or consumption | Unit list, capabilities, location, status, total and remaining capacity |
| Intelligent Matching | Select stored pending request; run matching | Read current unit and capacity-period state; require compatible service, available status and enough remaining capacity; return all eligible candidates and rejection reasons | Selected request, proposed candidate(s), three condition checks, no feasible match where appropriate |

Matching is a recommendation, not authorization. A valid matching call must not reserve capacity or confirm an assignment. Use a deterministic presentation order (unit ID) rather than imply an unapproved ranking or optimization objective. A request outside the eligible workflow receives an explicit explanation; urgent/crisis matches are recommendations for human review only. Use the simulation planning date consistently, not the workstation's current date. Missing capacity-period information is an explicit unavailable/unknown condition, not an invented capacity. Recheck eligibility during later authorization, inside the write transaction.

Workflow: create or select request → view available units → run matching → display eligible candidates and reasons → record actual input/output evidence for the assignment. The operator can edit and retrieve request/unit records; subsequent matching reads the updated state. No live dispatch, autonomous confirmation, prediction or CP-SAT execution is required for Stage 12.

### 3.2 Full application workflows

| Page | Inputs | Processing | Outputs |
|---|---|---|---|
| Communities | Community fields and provenance | Validate and persist managed profile | Profile list/detail, vulnerability/access inputs and source labels |
| Demand Prediction | Managed community/service/date range, model specification | scikit-learn PoissonRegressor using verified feature pipeline; record run and forecasts | Nonnegative estimates, model/run identifiers, horizon, evaluation metrics where available |
| Equity Assessment | Managed community inputs and approved methodology | Compute and store assessment under Stage 5.8 methodology | Inputs, score, method version, community coverage |
| Resource Allocation | Planning date, demand, feasible units, equity assessments, constraints | OR-Tools CP-SAT; retain run metadata, exact assessment links and solver status | Recommendations, allocated/unmet capacity, coverage by vulnerability, objective/bound if available, infeasibility explanation |
| Deployment & Scheduling | Recommendation or changed operational event, unit, destination, time interval | Check eligibility, capacity, travel, schedule and Stage 5.9 autonomy gate; use atomic persistence | Proposed/authorized schedule, prior and replacement links, status and decision reasons |
| Crisis Coordination | Explicit synthetic scenario and operational urgency | Prioritize urgent over non-urgent operational requests; match, allocate and route to human review under approved escalation policy | Simulation result, priorities, unmet needs, escalation and review status |
| Human Oversight | Pending proposal, approve/reject/override/defer/escalate, reason | Verify reviewer authorization when implemented; revalidate override feasibility; record decision and apply allowed state change atomically | Decision, reason, affected assignment/schedule and current status |
| Dashboard | Simulation date, selected/latest stored runs | Read persisted aggregate counts and available outputs | Communities, requests, units, forecasts, equity, assignments, pending review; absent results labeled not run |
| Audit & Decision History | Filters by entity, action, outcome, time and correlation ID | Read append-only audit records and linked decision history | Actor/source, time, input, result, reason and related records |

End-to-end: managed records → prediction and equity → matching eligibility → CP-SAT allocation → conditional autonomy gate or human review → authorized assignment/deployment → event-driven rescheduling → dashboard and audit. Preserve historical records and use existing backend transactions. Do not claim FEASIBLE is OPTIMAL; do not invent allocation when no usable solver solution exists. Equity formula/weights, travel constraints and autonomy/escalation policy remain pending Stages 5.8–5.9. Scenario storage details and event-processing contracts are deferred to implementation; no new table is mandated by this page design.

## 4. Interface and implementation blueprint (5.7.4)

- Desktop-first responsive administrative layout; dark teal navigation, light content, consistent typography and restrained status colors. Use clear labels and text status, not color alone. Keyboard-accessible controls and visible focus; scrollable tables or stacked detail panels on smaller screens.
- Shared header: product title, persistent **Simulation mode** indicator and explicit simulation date. No real patient data, real dispatch controls or false live status.
- Reusable elements only where needed: page heading, labeled form fields, data table, status text, error/empty/loading state, metric card and matching explanation panel. Avoid a new component library unless needed.
- Each data page supports loading, empty, success and error states. Validate required fields inline and on the server; keep user inputs when validation fails. Disable duplicate submissions while a write is pending. Refresh data after a successful mutation. Backend failures must not display fabricated success or substitute sample results.
- Stage 12 dashboard may show a simple landing page and links, optionally initial live database summaries; full FR-12 monitoring is Stage 20. Planned pages must remain clearly unavailable until implemented.
- Next.js/TypeScript/Tailwind frontend; FastAPI/Pydantic REST JSON; existing `backend/database.py`, `backend/persistence.py`, `backend/recovery.py`, SQLite runtime. Keep database access in Python; do not duplicate business rules in the browser. Use existing schema rather than new storage. Read installed Next.js documentation before implementing routes, per repository guidance.

### Minimal API design (proposed contracts)

| Method and path | Purpose |
|---|---|
| GET `/api/health` | Backend availability |
| GET `/api/communities` | Community selection for forms |
| GET, POST `/api/requests` | List/create requests |
| GET, PATCH `/api/requests/{request_id}` | View/update request |
| GET, POST `/api/units` | List/create units |
| GET, PATCH `/api/units/{unit_id}` | View/update unit |
| POST `/api/matching` | Read-only matching evaluation for request ID and planning date |

Later endpoints follow the same service boundaries for prediction, equity, allocation, deployment, crisis, oversight, dashboard and audit; define exact schemas when implementing each feature. Matching response includes request ID, planning date, outcome (`matched` or `no_feasible_match`), eligible units and per-unit capability/availability/capacity checks with reasons. Invalid data uses validation errors, missing IDs use not-found errors, conflicting state uses conflict errors; no feasible match is a normal computational result, not a server error. Local integration choice: proposed same-origin Next.js proxy to FastAPI, configurable backend URL, with final port/proxy settings verified during Stages 5.10–5.11 or integration. No direct browser SQLite access.

## 5. Essential acceptance and design checkpoint (5.7.5)

| Area | Essential checks at implementation |
|---|---|
| FR-02 | Create, retrieve, update request; reject invalid community/service/capacity |
| FR-03 | Create, retrieve, update unit; reject invalid capability/capacity/status or conflicting reservation change |
| FR-06 | Compatible available sufficient unit accepted; incompatible, unavailable, insufficient units excluded; all fail → no feasible match; reasons visible; no assignment created |
| Integration | Actual frontend → FastAPI → SQLite path; data survives refresh; errors visible; no destructive testing of runtime data |
| Assignment | Actual screenshot of computational input and output, explanation, generated matching code fragment and student learning reflection; preserve eight required sections |
| Full application | Verify FR-01–FR-14 and applicable nonfunctional requirements at corresponding stages; scientifically meaningful model/equity evaluation rather than redundant tests |

Design sources: existing project `docs/requirements.md`, `docs/architecture.md`, Stage 5.6 checkpoint and approved Stage 5.7 page/role decisions. Earlier source documents describe planned behavior; verified database progress supersedes their old status statements, not their functional requirements.

Status: page inventory and roles approved; route naming, component blueprint and minimal API contracts specified here as implementation decisions. No UI or HTTP endpoints are claimed implemented. Stage 5.7 documentation completes once this file is installed and confirmed in the repository. Next: combined Stage 5.8–5.9 equity and conditional autonomy methodology. Update working Word documents at the next meaningful milestone. No repeated database tests or separate design experiments required.
