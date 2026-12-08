# Software Requirements

**Project:** An Intelligent and Equity-Aware Autonomous Coordination System for Mobile Health and Crisis Care Units in Underserved Communities

**Document:** `docs/requirements.md`

**Status date:** 6 December 2026

**Document status:** Requirements baseline for prototype planning. This document specifies required behavior. It does not report test results, and it does not treat any coordination function as implemented or verified.

## 1. Purpose

This document defines the functional requirements, nonfunctional requirements, data requirements, autonomy limits, development methodology, and milestones for a functional prototype. The prototype shall predict community healthcare demand, evaluate equity, optimize mobile healthcare resource allocation, and conditionally automate operational coordination with human oversight.

## 2. Status labels

These labels are used throughout this document. A requirement can carry more than one label.

| Label | Meaning |
| --- | --- |
| Confirmed design decision | Specified as binding for this prototype. |
| Proposed target | A measurable goal identified for the prototype and not yet demonstrated. |
| Pending resource verification | An external dataset or local tool whose availability and compatibility have not been checked in this project. |
| Completed implementation | Behavior present in the application. |
| Not implemented | No application behavior exists for this requirement. |
| Not verified | No recorded test or execution evidence exists for this requirement. |

## 3. Current baseline

Inspection of the application source and local environment on the status date shows:

- **Confirmed application frontend stack:** Next.js, React, TypeScript, and Tailwind CSS. The workspace contains a Next.js starter (`package.json` scripts `dev`, `build`, `start`, and `lint`; default home page) using that stack. The starter was not executed as part of this revision. Its presence is not evidence that deployment, performance, or domain behavior has been verified.
- **Verified Python interpreter:** Python 3.12.5, 64-bit Windows, in the project's isolated `.venv`. The `.venv` interpreter reports `3.12.5 (tags/v3.12.5:ff3bc82, Aug  6 2024, 20:45:27) [MSC v.1940 64 bit (AMD64)]`, with `sys.prefix` set to the project `.venv` and `sys.base_prefix` set to the separate Python 3.12 installation. This verifies the interpreter only. It does not verify Python package compatibility or model execution.
- **Git exclusion:** `.gitignore` excludes `.venv/`. `git check-ignore` matches `.venv` at that rule.
- **Synchronized Git commit:** `8d5dd4e` (`8d5dd4e8006463b6a3367c50da19eab7d841e764`), subject "Configure Python environment exclusions", dated 6 December 2026. This requirements document is not part of that commit.
- **Confirmed demand-prediction technology:** Python 3.12.5 and scikit-learn `PoissonRegressor`. Installation of scikit-learn and execution of `PoissonRegressor` remain pending verification.
- No community, request, mobile-unit, prediction, equity, matching, allocation, autonomy, rescheduling, crisis simulation, approval, dashboard, persistence, or audit behavior is implemented in the application source.
- No project tests, screenshots, generated-code explanation, or learning reflection for the coordination prototype are present.
- No synthetic operational dataset and no Census, CDC, or HRSA dataset are present in the application.
- Availability and compatibility of Census, CDC, and HRSA community data have not been verified.
- Local execution of scikit-learn `PoissonRegressor` and Google OR-Tools CP-SAT has not been verified. Those packages were not installed as part of this revision. A fallback algorithm does not satisfy either implementation requirement.

**Completed implementation:** none of FR-01 through FR-14.

**Not verified:** all functional and nonfunctional requirements in this document.

## 4. System boundary

The prototype coordinates simulated mobile health and crisis-care operations. It manages communities, healthcare service requests, and mobile units; predicts demand; assesses equity and vulnerability; matches units by capability compatibility, availability, and sufficient capacity; allocates resources; applies conditional autonomy; reschedules when conditions change; supports human approval, rejection, and override; and shows operational status.

The prototype does not perform autonomous clinical diagnosis, treatment, or medical triage. Those activities are outside the system boundary.

## 5. Functional requirements

### FR-01 Community management

| Field | Content |
| --- | --- |
| Description | The prototype shall manage the communities that are the subjects of demand prediction, equity assessment, and resource coordination. |
| Expected functionality | An operator can create, view, and update a community record and can list the communities known to the prototype. |
| Acceptance criteria | Given a new community, the operator can save it and then retrieve the same community from the community list. Updating a stored field and retrieving the community again shows the updated value. A community used by prediction, equity assessment, or allocation is one of the managed community records. |
| Applicable milestone | Stage 20 |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-02 Healthcare service request management

| Field | Content |
| --- | --- |
| Description | The prototype shall manage healthcare service requests that mobile units may be coordinated to serve. |
| Expected functionality | An operator can create, view, and update a healthcare service request and can list existing requests. Each request is associated with a managed community. |
| Acceptance criteria | Given a managed community, the operator can save a request for that community and retrieve it from the request list in the same session. Updating a stored request field and retrieving the request again shows the updated value. The Stage 12 submission includes this behavior, actual tests that exercise it, and screenshots of it. |
| Applicable milestone | Stage 12. The same behavior remains part of the Stage 20 prototype. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-03 Mobile unit management

| Field | Content |
| --- | --- |
| Description | The prototype shall manage information about mobile health and crisis-care units, including each unit's capabilities, availability, location, and capacity. |
| Expected functionality | An operator can create, view, and update a mobile unit record, including capabilities, availability, location, and capacity, and can list known units. |
| Acceptance criteria | The operator can save a unit with at least one capability, an availability state, a location, and a capacity, and retrieve those fields from the unit list in the same session. Updating a stored capability, availability, location, or capacity and retrieving the unit again shows the updated value. The Stage 12 submission includes this behavior, actual tests that exercise it, and screenshots of it. |
| Applicable milestone | Stage 12. The same behavior remains part of the Stage 20 prototype. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-04 Demand prediction using Poisson Regression

| Field | Content |
| --- | --- |
| Description | The prototype shall predict community healthcare demand with Poisson regression. |
| Expected functionality | For a managed community, the prototype produces a demand prediction from a Poisson regression model and makes that prediction available to resource allocation. |
| Acceptance criteria | On a fixed synthetic input set, the prototype outputs a nonnegative demand prediction produced by scikit-learn `PoissonRegressor`. Repeating the prediction on the same input and model specification produces the same prediction. The prediction and the model identification are available to the decision record required by FR-14. Installation of scikit-learn and execution of the model remain pending verification. A fallback algorithm does not satisfy this requirement. |
| Applicable milestone | Stage 5 verifies that Python 3.12.5 and scikit-learn `PoissonRegressor` run locally without a mandatory paid API, GPU, or cloud subscription. Stage 20 delivers the prediction behavior. |
| Status | Python 3.12.5 and scikit-learn `PoissonRegressor` are confirmed design decisions. The Python 3.12.5 interpreter in the isolated `.venv` is verified. Package installation and model execution are pending verification. Not implemented. Not verified. |

### FR-05 Community equity and vulnerability assessment

| Field | Content |
| --- | --- |
| Description | The prototype shall assess equity and vulnerability for each managed community and make that assessment available to coordination decisions. |
| Expected functionality | For each managed community, the prototype produces an equity and vulnerability assessment from the community data in use. Allocation and conditional assignment can read that assessment. |
| Acceptance criteria | Every community included in an allocation run has an assessment result. The result identifies the community and the inputs used to produce it. Changing an input used by the assessment and rerunning the assessment changes the recorded result or records that the result is unchanged, together with the inputs. The exact equity formula is not a confirmed design decision. It remains pending Stage 5.8 and shall be specified before implementation of this requirement. |
| Applicable milestone | Stage 20 |
| Status | The requirement to assess equity and vulnerability is a confirmed design decision. The exact equity formula is pending Stage 5.8. Not implemented. Not verified. |

### FR-06 Capability-aware unit matching

| Field | Content |
| --- | --- |
| Description | The prototype shall match healthcare service requests to mobile units only when the unit has compatible capabilities, is available, and has sufficient capacity. |
| Expected functionality | Given requests and units, the prototype proposes a match only when the unit's capabilities are compatible with the request, the unit is available, and the unit has sufficient capacity. A unit that fails any of those conditions is not proposed for that request. If no unit satisfies all three conditions, the result is no feasible match. |
| Acceptance criteria | Tests cover an incompatible unit, an unavailable unit, a unit with insufficient capacity, and a case in which every unit fails at least one condition. In that last case the result is no feasible match and no assignment is proposed. A compatible, available unit with sufficient capacity can be matched. The operator can see the request, the proposed unit, and the capability, availability, and capacity conditions that allowed the match. The Stage 12 submission includes this behavior, actual tests that exercise it, screenshots, a generated-code explanation, and a learning reflection. |
| Applicable milestone | Stage 12. The same behavior remains part of the Stage 20 prototype. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-07 Resource allocation using Google OR-Tools CP-SAT

| Field | Content |
| --- | --- |
| Description | The prototype shall allocate mobile healthcare resources by solving a constraint-programming model with Google OR-Tools CP-SAT. |
| Expected functionality | The allocator consumes managed requests, units that satisfy FR-06, demand predictions, and equity and vulnerability assessments, then returns an assignment that satisfies the implemented operational constraints. |
| Acceptance criteria | A recorded prototype instance is solved with Google OR-Tools CP-SAT. The result assigns a request only to a unit that FR-06 would accept. The result is reproducible for the same model and inputs. The solver name and the constraints given to the solver are available to the decision record required by FR-14. If the solver reports that the instance is infeasible, the prototype reports infeasibility and does not invent an assignment. A fallback algorithm does not satisfy this requirement. |
| Applicable milestone | Stage 5 verifies that CP-SAT runs locally without a mandatory paid API, GPU, or cloud subscription. Stage 20 delivers allocation behavior. |
| Status | Google OR-Tools CP-SAT is a confirmed design decision. Local availability and a solved instance are pending resource verification. Not implemented. Not verified. |

### FR-08 Conditional autonomous assignment

| Field | Content |
| --- | --- |
| Description | The prototype shall apply Level B conditional autonomous coordination: it may confirm an operational assignment only inside predefined operational constraints. |
| Expected functionality | When a candidate assignment meets every predefined constraint, the prototype may record it as conditionally autonomous. When any constraint is not met, the prototype withholds autonomous confirmation and leaves the decision for a human under FR-11. |
| Acceptance criteria | For a fixture that meets all predefined constraints, the recorded outcome is conditional autonomous assignment and the constraints that were satisfied are listed. For a fixture that violates one predefined constraint, the recorded outcome is not autonomous and the violated constraint is listed. No path in the prototype can autonomously diagnose, treat, or medically triage a person. The predefined constraints are specified before this behavior is implemented. |
| Applicable milestone | Stage 5 confirms the autonomy boundary and the need for predefined constraints before implementation. Stage 20 delivers the behavior. |
| Status | Level B conditional autonomy is a confirmed design decision. The constraint list is not yet specified. Not implemented. Not verified. |

### FR-09 Dynamic rescheduling

| Field | Content |
| --- | --- |
| Description | The prototype shall reschedule operational assignments when relevant operational conditions change. |
| Expected functionality | After an assignment exists, a change to a request, unit capability or availability, demand prediction, or equity assessment can trigger a new matching and allocation run. The new result replaces the proposed schedule only according to FR-08 and FR-11. |
| Acceptance criteria | Starting from a recorded assignment, changing one operational input and requesting rescheduling produces a new result from FR-06 and FR-07. The audit record identifies the previous result, the changed input, and the new result. An autonomous replacement occurs only when FR-08 constraints are met; otherwise the new result waits for human action under FR-11. |
| Applicable milestone | Stage 20 |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-10 Simulated crisis-care coordination

| Field | Content |
| --- | --- |
| Description | The prototype shall coordinate crisis-care operations as a simulation on prototype data, including simulated urgent-request prioritization and escalation to human oversight. |
| Expected functionality | An operator can run a crisis-care scenario that uses managed communities, requests, and mobile units, including capability matching, allocation, conditional autonomy, and human oversight. In the simulation, urgent requests are prioritized ahead of non-urgent requests for operational coordination. A request that meets a defined operational escalation condition is sent to human oversight under FR-11. Prioritization and escalation are operational coordination. They are not clinical triage, diagnosis, or treatment. |
| Acceptance criteria | A stored scenario can be started, produces coordination results through the implemented FR-06, FR-07, FR-08, and FR-11 behavior, and is labeled as a simulation in the operator interface. In a scenario with one urgent request and one non-urgent request, the urgent request is prioritized for coordination ahead of the non-urgent request. When the defined operational escalation condition is met, the outcome is pending human oversight and is not an autonomous clinical decision. The scenario does not diagnose, treat, or medically triage a person, and it does not send live dispatch instructions to a real care unit. |
| Applicable milestone | Stage 20 |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-11 Human approval, rejection, and override

| Field | Content |
| --- | --- |
| Description | The prototype shall allow a human operator to approve, reject, or override a coordination recommendation. |
| Expected functionality | For a proposed assignment, the operator can approve it, reject it, or override it with a different feasible unit. The human decision is stored with the recommendation it acted on. |
| Acceptance criteria | In a test or demonstrated session, approve, reject, and override each produce a distinct stored outcome. An override names the selected unit. A rejected or overridden recommendation is not left recorded as the accepted assignment. The human action is included in the decision record required by FR-14. |
| Applicable milestone | Stage 20 |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-12 Operational monitoring dashboard

| Field | Content |
| --- | --- |
| Description | The prototype shall provide a dashboard for operational monitoring. |
| Expected functionality | An operator can view current communities, requests, mobile units, demand predictions, equity and vulnerability assessments, proposed or accepted assignments, and pending human decisions. |
| Acceptance criteria | After a completed coordination run, the dashboard shows each of those items for that run, including which assignments are pending human action. The dashboard reflects the latest stored result after rescheduling or a human decision. |
| Applicable milestone | Stage 20 |
| Status | Confirmed design decision. Not implemented. Not verified. |

### FR-13 Persistent data storage

| Field | Content |
| --- | --- |
| Description | The prototype shall persist operational data so that it remains available after the application process restarts. |
| Expected functionality | Communities, requests, mobile units, predictions, assessments, assignments, human decisions, and audit records used by the Stage 20 prototype are stored and can be read back after a restart. |
| Acceptance criteria | After saving one record of each Stage 20 data type listed above, stopping the application process, and starting it again, each saved record can be retrieved with the same identifier and stored values. Stage 12 request and unit management shall retain records for the demonstrated session; cross-restart persistence is required at Stage 20. A specific database product is not a confirmed design decision. |
| Applicable milestone | Stage 20 for persistent storage. Stage 12 retains request and unit information for the demonstrated session. |
| Status | Persistent storage is a confirmed design decision. The storage technology is not confirmed. Not implemented. Not verified. |

### FR-14 Decision traceability and audit logging

| Field | Content |
| --- | --- |
| Description | The prototype shall record an audit trail that makes coordination decisions traceable. |
| Expected functionality | Each demand prediction, equity and vulnerability assessment, match, allocation, conditional autonomous action, reschedule, and human approval, rejection, or override writes an audit record. |
| Acceptance criteria | For one end-to-end scenario, an operator or tester can retrieve audit records that identify the decision type, timestamp, inputs used, result, and whether the result was autonomous or human. The records are sufficient to reconstruct why a request was assigned to a unit or why autonomous confirmation was withheld. |
| Applicable milestone | Stage 20. Stage 12 matching still shows the capability, availability, and capacity reasons required by FR-06. |
| Status | Confirmed design decision. Not implemented. Not verified. |

## 6. Nonfunctional requirements

### NFR-01 Usability and accessibility

| Field | Content |
| --- | --- |
| Description | Operator-facing prototype screens shall be usable and accessible for the coordination tasks in scope. |
| Expected functionality | Screens identify communities, requests, units, recommendations, and human actions in text. Core tasks can be completed from the keyboard. Status is not conveyed by color alone. |
| Acceptance criteria | A keyboard-only pass can open the Stage 12 request, unit, and matching views and the Stage 20 dashboard. Each form control and result used in those tasks has a visible text label. A matching or assignment state remains understandable if color is removed. A specific accessibility conformance level, such as a WCAG level, is not a confirmed design decision. |
| Applicable milestone | Stage 12 for request management, unit information, and matching. Stage 20 for the full operator interface. |
| Status | Confirmed design decision at the behavior described above. Conformance level not confirmed. Not implemented. Not verified. |

### NFR-02 Performance

| Field | Content |
| --- | --- |
| Description | Routine prototype operations should complete quickly enough for interactive demonstration. |
| Expected functionality | Routine create, retrieve, match, predict, assess, allocate, and dashboard refresh operations on the prototype dataset return a result within the proposed time target. |
| Acceptance criteria | **Proposed target:** each routine prototype operation completes in under five seconds on the local demonstration machine, excluding time spent waiting for a human decision. The target is measured on the synthetic dataset used for the demonstration and is recorded with the machine and dataset size. This target is not a verified result. |
| Applicable milestone | Stage 12 for request, unit, and matching operations. Stage 20 for the remaining routine operations. |
| Status | Proposed target. Not implemented. Not verified. |

### NFR-03 Reliability and error handling

| Field | Content |
| --- | --- |
| Description | The prototype shall handle operational failures without presenting an unverified result as a successful decision. |
| Expected functionality | Invalid input, missing data, and solver or model failure produce an operator-visible error. The prototype does not record a new autonomous assignment when the operation that would justify it has failed. |
| Acceptance criteria | A test with missing required input rejects the operation and stores no new assignment. A simulated infeasible allocation or model failure is reported as a failure and leaves the prior accepted assignment unchanged. |
| Applicable milestone | Stage 12 for request, unit, and matching failures. Stage 20 for prediction, allocation, autonomy, and persistence failures. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### NFR-04 Data privacy

| Field | Content |
| --- | --- |
| Description | The prototype shall not use confidential patient records. |
| Expected functionality | Operational data are limited to reproducible synthetic data and public community data accepted under the data requirements. Screens and stored records do not ask for or retain direct patient identifiers. |
| Acceptance criteria | A data inventory for the prototype lists every dataset in use and its source. The inventory contains no confidential patient records. Review of stored fields used by the prototype shows community and operational records rather than patient medical records. |
| Applicable milestone | Stage 5 before any external dataset is used. The constraint remains in force at Stage 12 and Stage 20. |
| Status | Confirmed design decision. Not verified. No coordination dataset is in the application. |

### NFR-05 Decision explainability

| Field | Content |
| --- | --- |
| Description | Coordination recommendations shall be explainable to the operator. |
| Expected functionality | For each recommendation, the operator can see the main inputs and the rule or model that produced it: capability, availability, and capacity for a match; scikit-learn `PoissonRegressor` for a demand prediction; the equity assessment for an equity result; CP-SAT constraints for an allocation; and the constraint outcome for an autonomy decision. |
| Acceptance criteria | A tester can point to a visible explanation for one Stage 12 match and, at Stage 20, for one prediction, one equity assessment, one allocation, and one withheld autonomous action. The explanation matches the corresponding audit record from FR-14 when that record exists. |
| Applicable milestone | Stage 12 for capability-aware matching. Stage 20 for all decision types. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### NFR-06 Equity evaluation

| Field | Content |
| --- | --- |
| Description | Equity evaluation shall compare allocation outcomes across communities with different vulnerability levels, including service coverage and unmet demand. |
| Expected functionality | Community equity and vulnerability results from FR-05 are inputs to allocation under FR-07 and are visible on the dashboard and in the audit trail. After an allocation, the prototype reports service coverage and unmet demand for communities at different vulnerability levels. |
| Acceptance criteria | An allocation run records the equity and vulnerability result used for every included community. Removing those results prevents the allocation from being presented as complete. The operator can compare the assessment values across the communities in the run. For a run that includes communities with different vulnerability levels, the recorded outcome includes service coverage and unmet demand for each included community. The exact equity formula remains pending Stage 5.8. |
| Applicable milestone | Stage 20 |
| Status | Confirmed design decision for comparison of service coverage and unmet demand across vulnerability levels. The exact equity formula is pending Stage 5.8. Not implemented. Not verified. |

### NFR-07 Operational safety and human oversight

| Field | Content |
| --- | --- |
| Description | Operational coordination shall remain inside Level B autonomy and under human oversight. |
| Expected functionality | Autonomous confirmation occurs only inside the predefined constraints required by FR-08. Humans can approve, reject, and override under FR-11. The prototype has no function for autonomous clinical diagnosis, treatment, or medical triage. |
| Acceptance criteria | A requirement and implementation review finds no diagnosis, treatment, or medical-triage function. A constraint-violation fixture cannot reach an accepted autonomous assignment. Approve, reject, and override remain available for recommendations that are not autonomously confirmed. |
| Applicable milestone | Stage 5 records the safety boundary before implementation. Stage 12 introduces no clinical autonomy. Stage 20 enforces conditional autonomy and human override together. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### NFR-08 Reproducibility

| Field | Content |
| --- | --- |
| Description | Prototype data generation and computational results shall be reproducible. |
| Expected functionality | Synthetic operational data can be regenerated from a recorded procedure and seed or equivalent fixed inputs. Public datasets, if used, are identified by source and version or access date. Prediction and allocation on fixed inputs can be repeated. |
| Acceptance criteria | Two generations of the synthetic operational dataset from the recorded procedure produce the same records. Two CP-SAT solves and two Poisson regression predictions on the same fixed inputs produce the same outputs. Any public file actually used is named in the data inventory with its source and version or access date. |
| Applicable milestone | Stage 5 for the generation and provenance procedure. Stage 20 for repeated prediction and allocation results. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### NFR-09 Maintainability

| Field | Content |
| --- | --- |
| Description | The prototype shall be structured so that later increments can change one coordination function without rewriting unrelated functions. |
| Expected functionality | Community management, request management, unit management, prediction, equity assessment, matching, allocation, autonomy, rescheduling, human decision, dashboard, storage, and audit logging are separable units of code with explicit inputs and outputs. |
| Acceptance criteria | A code review of the Stage 20 prototype can identify the module or equivalent boundary responsible for each functional requirement from FR-01 through FR-14. A change isolated to matching tests does not require editing the Poisson regression implementation. |
| Applicable milestone | Stage 20. Stage 12 code for requests, units, and matching uses the same separation for those three functions. |
| Status | Confirmed design decision. Not implemented. Not verified. |

### NFR-10 Testability

| Field | Content |
| --- | --- |
| Description | Coordination behavior shall be covered by executable tests, not only by manual inspection. |
| Expected functionality | Automated tests exercise healthcare request management, mobile unit information, and capability-aware matching at Stage 12, and the remaining functional behavior when it is implemented. |
| Acceptance criteria | The Stage 12 submission contains actual tests for FR-02, FR-03, and FR-06 and records that those tests were run, including the outcome. Stage 20 adds tests for each remaining functional requirement that has been implemented. Untested behavior is reported as not verified. |
| Applicable milestone | Stage 12 and Stage 20 |
| Status | Confirmed design decision. Not implemented. Not verified. No coordination tests are present. |

### NFR-11 No mandatory paid APIs, GPU, or cloud subscriptions

| Field | Content |
| --- | --- |
| Description | The prototype shall not require a paid API, a GPU, or a paid cloud subscription. |
| Expected functionality | Demand prediction, optimization, storage, and the operator interface run with locally available software and data. Optional hosted deployment is not required to demonstrate the prototype. |
| Acceptance criteria | The Stage 5 prerequisite record lists every mandatory runtime component and states that none of them requires a paid API, GPU, or cloud subscription. A local demonstration of Stage 12 and Stage 20 does not depend on those paid resources. |
| Applicable milestone | Stage 5, and it remains a constraint on Stage 12 and Stage 20. |
| Status | Confirmed design decision. Python 3.12.5 in the isolated `.venv` is verified. Installation and execution of scikit-learn `PoissonRegressor`, and local execution of Google OR-Tools CP-SAT, remain pending verification. Not verified. |

### NFR-12 Local deployment capability

| Field | Content |
| --- | --- |
| Description | The prototype shall be deployable and demonstrable on a local machine. |
| Expected functionality | A documented local procedure installs the required free software, loads the synthetic data, starts the prototype, and reaches the operator functions for the current milestone. |
| Acceptance criteria | A person following the documented procedure on a local machine can start the Stage 12 functions and, at Stage 20, the full prototype without a remote hosted service. The confirmed frontend stack is Next.js, React, TypeScript, and Tailwind CSS. The local startup procedure is included in verification evidence only after it has been run and the result recorded. |
| Applicable milestone | Stage 5 confirms the local-deployment requirement and the components to install. Stage 12 and Stage 20 demonstrate the functions available at those milestones. |
| Status | Confirmed design decision. Not verified. Local startup of the current Next.js starter was not executed for this document. |

## 7. Data requirements

**Confirmed design decisions**

- Use reproducible synthetic operational datasets for prototype operations.
- Use public community datasets from the U.S. Census Bureau, the Centers for Disease Control and Prevention (CDC), and the Health Resources and Services Administration (HRSA) only where availability and compatibility with the prototype have been verified.
- If a public source is unavailable or incompatible, use locally generated synthetic community data as the fallback.
- Do not use confidential patient records.

**Pending resource verification**

- Census, CDC, and HRSA dataset availability has not been verified for this project.
- Compatibility of any specific Census, CDC, or HRSA file with community, demand, and equity records has not been verified.
- Until that verification is recorded, implementation shall use the local synthetic community-data fallback and shall not claim that a public dataset is integrated.

**Acceptance criteria**

- The data inventory names each synthetic generator, seed or fixed inputs, and output file.
- A public dataset appears in the prototype only after a written verification note records its source, the date or version accessed, the fields used, and the compatibility result.
- Regenerating synthetic data from the recorded procedure yields the same records.
- No stored prototype dataset contains confidential patient records.

**Applicable milestone:** Stage 5 for source verification and the synthetic fallback. Stage 12 may use synthetic request and unit data. Stage 20 uses the verified data set required for prediction, equity assessment, and allocation.

**Status:** Not implemented. Not verified. No dataset files were found in the application source on the status date.

## 8. Autonomy

**Confirmed design decision:** Level B conditional autonomous coordination within predefined operational constraints.

Under Level B, the prototype may confirm an operational assignment only when every predefined constraint for that action is satisfied. Outside those constraints, a person approves, rejects, or overrides the recommendation.

**Confirmed exclusion:** The prototype shall not autonomously perform clinical diagnosis, treatment, or medical triage.

**Not yet specified:** The list of operational constraints that separate autonomous confirmation from human decision. That list is a prerequisite for implementing FR-08 and is not a completed implementation.

**Applicable milestone:** The boundary is binding at Stage 5, Stage 12, and Stage 20. Autonomous assignment behavior is delivered at Stage 20.

**Status:** Not implemented. Not verified.

## 9. Development methodology

**Confirmed design decision:** Use prompt-based development through Cursor, incremental implementation, code review, verification, and Git checkpoints.

**Expected practice**

- Each increment has a stated requirement ID or milestone.
- Generated or edited code is reviewed before it is treated as complete.
- Verification evidence is recorded before a requirement is described as verified.
- Git checkpoints capture reviewed increments. The synchronized commit on the status date is `8d5dd4e`. This requirements document is not part of that commit.

**Acceptance criteria**

- Stage 12 and Stage 20 submissions can be traced to requirement IDs in this document.
- A requirement is described as verified only when a recorded test, demonstration, or review supports that statement.
- Git history for implementation increments identifies the checkpoint after review. No such implementation checkpoint exists for FR-01 through FR-14.

**Applicable milestone:** All stages, beginning before Stage 5 implementation work.

**Status:** The methodology is confirmed. Compliance is not verified beyond the existence of this requirements baseline.

## 10. Milestones

### Stage 5: Verify all mandatory implementation prerequisites

Stage 5 is a verification gate. It does not deliver the coordination prototype and shall not be reported as feature completion.

The prerequisite record shall check:

- NFR-04 and the data requirements, including the decision to use synthetic community data until Census, CDC, and HRSA availability and compatibility are verified.
- NFR-08 reproducibility procedure for synthetic data.
- NFR-11 and NFR-12 for a local, unpaid toolchain.
- Local execution of scikit-learn `PoissonRegressor` on the verified Python 3.12.5 interpreter, and local execution of Google OR-Tools CP-SAT. An installation that has not been run is not verification. A fallback algorithm does not satisfy either requirement.
- The Level B autonomy boundary and the absence of clinical diagnosis, treatment, and medical triage.
- The still-unspecified items that block related implementation: the exact equity formula, which remains pending Stage 5.8, the autonomy constraint list, and the persistence technology.

**Stage 5 acceptance:** All mandatory prerequisites must pass actual verification before Stage 6 begins. A checklist item left pending, blocked, or unchecked does not open Stage 6. Optional external resources, including Census, CDC, and HRSA data, may remain unavailable only when a suitable fallback has been tested. A tested local synthetic community dataset is the accepted fallback for those optional sources. A fallback algorithm does not satisfy the approved Poisson regression requirement, scikit-learn `PoissonRegressor`, or the approved allocation requirement, Google OR-Tools CP-SAT. On the status date this gate has not been completed. Python 3.12.5 in the isolated `.venv` is verified, as recorded in Section 3. scikit-learn installation, `PoissonRegressor` execution, and CP-SAT execution are not verified. Stage 5 is not verified.

### Stage 12: Minimum assignment submission

Stage 12 is the minimum submission. It includes:

- Healthcare request management (FR-02).
- Mobile unit information (FR-03), including capabilities, availability, location, and capacity.
- Capability-aware matching (FR-06), including the incompatible, unavailable, insufficient-capacity, and no-feasible-match tests.
- Actual tests (NFR-10 for those functions).
- Screenshots of the implemented behavior.
- A generated-code explanation.
- A learning reflection.
- All eight course assignment requirements, A1 through A8, specified below.

**LinkedIn Learning course:** Create Your Dream Apps with Cursor and Claude AI. This document records that course title only. It does not supply the exact semester-area wording, and it does not describe an unverified week-specific lesson.

The Stage 12 submission shall address these eight course assignment requirements:

- **A1.** Describe the project idea.
- **A2.** Explain why the project relates to the selected semester area. The submission uses the student's explanation. This document does not fix the semester-area wording.
- **A3.** Identify the selected platforms and justify their suitability. The confirmed platforms include the frontend stack (Next.js, React, TypeScript, and Tailwind CSS) and the demand-prediction technology (Python 3.12.5 and scikit-learn `PoissonRegressor`). The submission must justify suitability. Package installation and model execution are not yet verified.
- **A4.** Identify a tool or technology presented this week in Create Your Dream Apps with Cursor and Claude AI, and explain what will be integrated and how. This document does not name a week-specific lesson or tool, because those lesson details are not verified here.
- **A5.** Use the technology identified in A4 to implement a small relevant part of the project. That part is drawn from the Stage 12 behavior in FR-02, FR-03, and FR-06. Meeting A5 does not replace the Stage 12 requirement to include the rest of that behavior and its tests.
- **A6.** Provide an actual screenshot of the implemented part, including computational input and output where applicable, and explain the screenshot.
- **A7.** Provide a generated code fragment, such as a method or function, and explain its functionality and role.
- **A8.** Describe something learned this week in the student's own words.

Stage 12 also applies the constraints in NFR-01, NFR-03, NFR-04, NFR-05, NFR-07, NFR-11, and NFR-12 to the functions delivered at that stage. The proposed performance target in NFR-02 applies to those routine operations if performance is measured. Session retention of requests and units is required; full cross-restart persistence remains FR-13 at Stage 20.

**Stage 12 acceptance:** Request management, unit information, and capability-aware matching meet their acceptance criteria; actual tests have been run and their outcomes recorded, including the FR-06 cases for an incompatible unit, an unavailable unit, insufficient capacity, and no feasible match; screenshots, a generated-code explanation, and a learning reflection are included; and the submission addresses A1 through A8. None of this evidence exists on the status date. Stage 12 is not implemented and not verified.

### Stage 20: Complete functional application prototype

Stage 20 delivers the full prototype objective: community healthcare demand prediction, equity evaluation, optimized mobile healthcare resource allocation, and conditional operational coordination with human oversight.

Stage 20 includes every functional requirement FR-01 through FR-14 and the nonfunctional requirements that apply to the completed prototype. Behavior already required at Stage 12 remains present.

**Stage 20 acceptance:** Every functional requirement meets its acceptance criteria with recorded verification. Nonfunctional evidence is recorded for the applicable criteria, including the proposed performance measurements if they are collected. Public data are either verified and integrated or explicitly replaced by the synthetic fallback. Unspecified design items named in this document have been resolved before the related function is claimed complete. Stage 20 is not implemented and not verified.

## 11. Traceability

| ID | Applicable milestone | Confirmed scope | Not yet confirmed | Implementation on status date |
| --- | --- | --- | --- | --- |
| FR-01 | Stage 20 | Community records | — | Not implemented, not verified |
| FR-02 | Stage 12 and Stage 20 | Healthcare service requests | — | Not implemented, not verified |
| FR-03 | Stage 12 and Stage 20 | Mobile unit capabilities, availability, location, and capacity | — | Not implemented, not verified |
| FR-04 | Stage 5 check; Stage 20 behavior | Poisson regression with scikit-learn `PoissonRegressor` on Python 3.12.5 | Package installation and model execution | Not implemented, not verified |
| FR-05 | Stage 20 | Equity and vulnerability assessment | Exact equity formula, pending Stage 5.8 | Not implemented, not verified |
| FR-06 | Stage 12 and Stage 20 | Matching requires capability compatibility, availability, and sufficient capacity, with tests for incompatible, unavailable, insufficient capacity, and no feasible match | — | Not implemented, not verified |
| FR-07 | Stage 5 check; Stage 20 behavior | Google OR-Tools CP-SAT | Local solver run and solved instance | Not implemented, not verified |
| FR-08 | Stage 5 boundary; Stage 20 behavior | Level B conditional autonomy | Constraint list | Not implemented, not verified |
| FR-09 | Stage 20 | Rescheduling after operational change | — | Not implemented, not verified |
| FR-10 | Stage 20 | Simulated crisis-care coordination, urgent-request prioritization, and escalation to human oversight; no clinical triage | — | Not implemented, not verified |
| FR-11 | Stage 20 | Approve, reject, and override | — | Not implemented, not verified |
| FR-12 | Stage 20 | Operational monitoring dashboard | — | Not implemented, not verified |
| FR-13 | Stage 20; Stage 12 session retention only | Persistent operational storage | Storage technology | Not implemented, not verified |
| FR-14 | Stage 20 | Decision audit trail | — | Not implemented, not verified |
| NFR-01 | Stage 12 and Stage 20 | Usable, text-labeled, keyboard-operable screens | Formal conformance level | Not implemented, not verified |
| NFR-02 | Stage 12 and Stage 20 | — | Under-five-second target is proposed only | Not verified |
| NFR-03 | Stage 12 and Stage 20 | Visible failure; no false success | — | Not implemented, not verified |
| NFR-04 | Stage 5 onward | No confidential patient records | — | Not verified |
| NFR-05 | Stage 12 and Stage 20 | Explainable recommendations | — | Not implemented, not verified |
| NFR-06 | Stage 20 | Allocation outcomes compared across vulnerability levels, including service coverage and unmet demand | Exact equity formula, pending Stage 5.8 | Not implemented, not verified |
| NFR-07 | Stage 5 onward; enforced at Stage 20 | Human oversight; no clinical autonomy | Constraint list | Not implemented, not verified |
| NFR-08 | Stage 5 and Stage 20 | Reproducible synthetic data and repeated results | Public dataset versions until selected | Not verified |
| NFR-09 | Stage 12 separation for its functions; Stage 20 overall | Separable coordination functions | — | Not implemented, not verified |
| NFR-10 | Stage 12 and Stage 20 | Actual automated tests | — | Not implemented, not verified |
| NFR-11 | Stage 5 onward | No mandatory paid API, GPU, or cloud subscription. Python 3.12.5 in the isolated `.venv` is verified | scikit-learn installation and execution; CP-SAT local run | Interpreter verified; packages and model execution not verified |
| NFR-12 | Stage 5, Stage 12, and Stage 20 | Local demonstration on the confirmed Next.js, React, TypeScript, and Tailwind CSS frontend | — | Not verified |

## 12. Items intentionally left unspecified

The following are not confirmed design decisions. They are recorded so implementation does not treat an unstated choice as required:

- The exact equity and vulnerability formula, which remains pending Stage 5.8.
- The predefined constraint list for Level B autonomous confirmation.
- Persistent storage technology.
- A formal accessibility conformance level.
- The exact semester-area wording required by assignment A2.
- The week-specific lesson or tool in Create Your Dream Apps with Cursor and Claude AI required by assignment A4.

The following are confirmed and are not open choices: the frontend stack (Next.js, React, TypeScript, and Tailwind CSS); demand prediction with Python 3.12.5 and scikit-learn `PoissonRegressor`; allocation with Google OR-Tools CP-SAT; and course assignment requirements A1 through A8. Python 3.12.5 in the isolated `.venv`, 64-bit Windows, `.venv/` Git exclusion, and synchronized commit `8d5dd4e` are verified environment facts. scikit-learn installation, `PoissonRegressor` execution, and CP-SAT execution are not verified. A fallback algorithm does not satisfy the Poisson regression or CP-SAT requirements.

No additional product scope is introduced by this list.

## Stage 5.6 storage implementation note

SQLite is the selected database for both milestones. Database initialization and routine simulation persistence services are implemented and tested at the database layer; see `docs/database-design.md`. The original FR-13 application-level acceptance criteria and all other functional and nonfunctional requirements remain unchanged. No full application requirement is marked complete on the basis of these database tests alone.
