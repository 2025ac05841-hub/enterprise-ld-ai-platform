# 00 — Assignment Review: Five Reading Passes

**Document reviewed:** `Assignment 1.docx` (workspace copy)
**Reviewer role:** Principal AI Systems Architect
**Review date:** 2026-12-06
**Status:** Complete; findings feed the architecture package.

---

## 1. Reading method

The document was read end-to-end five times, each pass with a different lens. The full text (77 paragraphs plus the rubric table) was extracted directly from `word/document.xml` via `python-docx` so tables and headings were not lost.

| Pass | Lens | Output |
|---|---|---|
| 1 | Business requirements and user journeys | Business requirement inventory (BR-xx) |
| 2 | Six tasks and their deliverables | Task requirement inventory (T1-xx … T6-xx) |
| 3 | Technical constraints, submission rules and recommended stack | Constraint register (TC-xx, SUB-xx, NFR-xx) |
| 4 | Evaluation rubric | Rubric decomposition (RUB-xx) and evidence plan |
| 5 | Consistency, contradictions and ambiguity | Ambiguity register (AMB-xx) |

The requirement IDs defined here are used throughout the package and in the traceability matrix (`02-requirements-traceability-matrix.md`).

---

## 2. Pass 1 — Business requirements

### 2.1 Business problem

Enterprise L&D teams rely on **static, generic training catalogues** that do not match day-to-day job demands. The internal client is the **Enterprise L&D & Talent Platform Team**. The system must tailor learning to three real employee transitions and then evaluate and re-plan training when work schedules change.

### 2.2 Business requirement inventory

| ID | Requirement | Source |
|---|---|---|
| BR-01 | Support three employee transitions: new-hire onboarding, internal promotion/role growth, and temporary assignment/work-stack/PoC shifts. | Business Context |
| BR-02 | Onboarding must assess a new joiner using resume, interview feedback (positives and improvement areas), official JD, and Week-1 undocumented expectations (handoffs, legacy tool quirks, informal stakeholder expectations). | Business Context |
| BR-03 | Promotion must assess an existing employee using the target role JD, competency matrix, past appraisals, project delivery history, and 360/mentor feedback. | Business Context |
| BR-04 | Temporary assignments/PoCs must use current versus target technology stacks, assignment brief, and delivery deadlines so the employee ramps up without delivery delays. | Business Context |
| BR-05 | Generate a personalised training plan for every track. | Business Context |
| BR-06 | Define objective post-training evaluation criteria: practical tasks or demos, rubric scores, reviewer sign-off. | Business Context |
| BR-07 | Automatically adjust training timelines when work schedules change (release crunch, quarter-end close, shift duties, client travel, PoC deadlines, approved leave). | Business Context |
| BR-08 | Recommendations and timelines must be accurate, fair, auditable, and free from data leakage or training-serving skew. | Solution Scenario |
| BR-09 | AI recommends and drafts; humans review and approve. Never auto-approve promotions or fail probation. | Task 1 |
| BR-10 | The pipeline must be modular and governed. | Solution Scenario |
| BR-11 | Support batch, on-demand/online, and event-driven execution. | Solution Scenario |
| BR-12 | Use realistic synthetic data covering three employee cases plus a malformed record. | Additional Instructions |

### 2.3 Business success outcomes implied by the document

- Training is matched to actual job demand rather than a generic catalogue.
- New hires become productive faster, including undocumented local expectations.
- Promotion decisions are better informed, but remain human decisions.
- PoC/temporary staff ramp up within delivery windows.
- Training plans remain feasible when capacity drops.
- Recommendations are fair to shift workers and employees on approved leave.
- Every recommendation and timeline change is auditable.

These outcomes are **derived from the stated problem**, not new requirements. They are used to define KPIs in `01-conops-personas-and-metrics.md`.

---

## 3. Pass 2 — Six tasks and deliverables

### 3.1 Task-by-task decomposition

| Task | Core requirement | Explicit deliverables | Implicit obligations found in the text |
|---|---|---|---|
| 1. CONOPS & problem framing | CONOPS for 3 journeys; personas; human-AI posture; constraints; must-not-do; data-source map; business/ML/NFR metrics | Architecture & CONOPS report section with boundaries, stakeholder flows, run modes, success metrics | Personas explicitly named: employee, reporting/hiring/PoC manager, L&D partner, SME assessor. "Never auto-approve promotions or fail probation" is a hard control. |
| 2. Ingestion & multi-layer storage | Ingestion for at least three categories; five storage layers; parse/reconcile unstructured inputs; provenance | Storage layout + ingestion diagram/spec; ingestion flow definitions/prototype assets with error handling, retries, audit logs | Four categories are actually listed, including adhoc documents (transcripts, KT docs, meeting notes). "At least three" conflicts with the four-item list; treat all four as required. |
| 3. Profiling, quality gates & privacy | Schema validation, missing fields, outdated JD/rubric versions, sharp feedback conflicts, missing schedule feeds, PII detection/masking; quarantine/fallback; RBAC/DPDP | Validation/quality-gate logic or prototype showing pass vs quarantine on valid and malformed records; DQ & governance summary | Visibility restrictions specifically called out for interview notes, promotion committee inputs, and calendar details. |
| 4. Feature engineering & feature store | Shared transformation logic; fitment/gap features; schedule/capacity features; skew, leakage and fairness prevention; offline/online consistent feature store | Feature logic/prototype; unified feature store; feature metadata docs (names, sources, formulas, safeguards) | Must explicitly demonstrate safeguards, not just describe them. |
| 5. Plan, evaluation & schedule engine | Decision/generation logic; ordered prerequisite-aware plans; evaluation criteria per module; event-driven recalculation; versioned timeline diff | Plan generation, rubric mapping, schedule recalculation prototype/flow; sample outputs for all 3 cases before/after disruption | Mandatory example: availability drops from 6 to 1.5 hours/week; prerequisites must be preserved; a versioned diff must be recorded. |
| 6. Versioning, observability & orchestration | Version datasets, feature definitions, scoring rules/prompts, generated plans; reproducibility/rollback; E2E automation with stage logging/failure handling; drift monitoring | Orchestration workflow/prototype + execution logs; versioning/monitoring/drift design in report | Continual-learning triggers must cover evolving JDs, changing promotion bars, new tech stacks/PoCs, and recurring schedule slippage. |

### 3.2 Deliverable inventory

| ID | Deliverable | Type | Owner task |
|---|---|---|---|
| DL-01 | Architecture & CONOPS report section | Report | 1 |
| DL-02 | Storage layout and ingestion architecture diagram/spec | Report + diagram | 2 |
| DL-03 | Ingestion flow definitions or prototype assets with error handling, retries, audit logs | Prototype assets | 2 |
| DL-04 | Validation/quality-gate logic or prototype with pass vs quarantine samples | Prototype + report | 3 |
| DL-05 | Data Quality & Governance summary | Report | 3 |
| DL-06 | Feature logic/prototype and unified feature store | Prototype | 4 |
| DL-07 | Feature metadata documentation | Report | 4 |
| DL-08 | Plan generation, rubric mapping, schedule recalculation prototype/flow | Prototype | 5 |
| DL-09 | Sample outputs for all three cases before/after disruption | Report + artifacts | 5 |
| DL-10 | Orchestration workflow/prototype + execution logs | Prototype + logs | 6 |
| DL-11 | Versioning, monitoring and drift-handling design | Report | 6 |
| DL-12 | Synthetic dataset for cases 1–4 | Data assets | Additional instructions |
| DL-13 | Architecture & Pipeline Report (PDF) | Report | Submission |
| DL-14 | Demo walkthrough (≤5 min video or live) | Demo | Submission |

---

## 4. Pass 3 — Technical constraints and submission rules

### 4.1 Constraints stated in the assignment

| ID | Constraint | Implication |
|---|---|---|
| TC-01 | Students may choose tools, platforms and prototyping approaches. | Tool choice is free but must be justified. |
| TC-02 | Synthetic dataset must be realistic and cover four cases. | No production data; case 4 must be intentionally malformed. |
| TC-03 | Submission is a single archive/bundle ≤8 MB, or a document with Google Drive links accessible to professors and learning facilitators. | Large models/data must not be committed; use links or lightweight fixtures. |
| TC-04 | Report must be a PDF covering design, diagrams, trade-offs, governance/DPDP controls and sample outputs. | Documentation is a first-class deliverable. |
| TC-05 | Demo must be ≤5 minutes and show quality gates, plan/evaluation generation for three cases, and a live schedule change. | Demo script must be rehearsed and tightly scoped. |
| TC-06 | Batch, on-demand and event-driven execution are required. | Architecture must show all three modes. |
| TC-07 | Multi-layer storage (Raw/Bronze, Silver, OLAP, Vector/Document, OLTP) is required. | A single database is insufficient. |
| TC-08 | Offline/online feature consistency, skew/leakage prevention and fairness are required. | Feature store design and tests are mandatory. |
| TC-09 | Versioning, rollback, orchestration, logging and drift monitoring are required. | Metadata/registry and observability are mandatory. |
| TC-10 | Human approval is mandatory for promotions and probation; AI must not auto-approve. | Hard guardrails and approval workflows. |
| TC-11 | Privacy, RBAC and DPDP alignment are required. | Consent, purpose limitation, masking, access control and audit. |

### 4.2 Constraints added by the user (not in the assignment)

These are **user instructions**, not assignment requirements. They are treated as binding for this package.

| ID | User constraint |
|---|---|
| UC-01 | Use synthetic data only. |
| UC-02 | The core system must work without paid APIs. |
| UC-03 | Recommended stack: Python, FastAPI, Streamlit, Pandas, Pydantic, SQLite, DuckDB, ChromaDB, Pytest. |
| UC-04 | Do not implement code yet. |
| UC-05 | Create architecture and planning documents in `docs/`. |
| UC-06 | Do not invent requirements; identify ambiguities. |
| UC-07 | Stop after architecture preparation and report findings. |

### 4.3 Recommended-stack assessment

The recommended stack is coherent for a local prototype:

- **Python + FastAPI + Pydantic** give typed contracts, OpenAPI documentation and a clean API boundary.
- **Streamlit** provides a fast demo UI without front-end work.
- **Pandas** covers transformation logic; **DuckDB** provides SQL/OLAP over Parquet.
- **SQLite** covers OLTP, online feature values, events and audit.
- **ChromaDB** covers local vector retrieval with metadata filters.
- **Pytest** covers unit, integration, leakage, fairness and E2E tests.

The stack does **not** include an LLM, message broker, workflow engine or identity provider. The design therefore uses deterministic generation, an event outbox and local demo auth, with optional local models behind interfaces. This is documented in `09-technology-stack.md`.

### 4.4 Submission constraints that affect design

- The prototype must run **offline** after dependency installation.
- Embedding models must be cached or replaced by a deterministic fallback.
- The 8 MB limit means **no large model weights, no Chroma persistence blobs, no raw PDFs** in the submitted bundle; use synthetic fixtures and a Drive link if needed.
- The 5-minute demo forces a **pre-seeded synthetic dataset** and a **one-click event trigger**.

---

## 5. Pass 4 — Evaluation rubric decomposition

The rubric is a single table with five components. The assignment states weightage **EC1 - 10**, while the rubric weights sum to **100%**. The working interpretation is: EC1 contributes 10 marks, and each component contributes its percentage of those 10 marks.

| ID | Component | Weight | Marks /10 | What evaluators will look for | Planned evidence |
|---|---|---:|---:|---|---|
| RUB-01 | Problem Formulation & CONOPS | 15% | 1.5 | Clear framing across all three transitions; personas; HITL; run modes; metrics | `01`, `02`, `03` |
| RUB-02 | Data Pipeline & Quality Gates | 30% | 3.0 | Multi-layer storage (OLTP, OLAP, Vector), robust ingestion, automated validation/quarantine, privacy/DPDP | `04`, `05`, `11` |
| RUB-03 | Feature Store & Skew/Leakage Prevention | 20% | 2.0 | Unified offline/online feature logic for skill gaps, stack deltas, schedule capacity; safeguards against skew, leakage, bias | `06` |
| RUB-04 | Plan, Evaluation & Schedule Engine | 20% | 2.0 | Working prototype with prerequisite-ordered plans, clear rubrics, accurate event-driven timeline updates | `07` |
| RUB-05 | Versioning, Orchestration & Demo | 15% | 1.5 | Reproducible lineage, orchestration, drift monitoring, tool justification, smooth end-to-end walkthrough | `08`, `09`, `12`, `13` |

### 5.1 Rubric-derived priorities

1. **Pipeline and quality gates carry 30%** — the largest single investment. Bronze/Silver, validation, quarantine, PII and DPDP must be demonstrably working.
2. **Feature store and plan engine together carry 40%** — offline/online parity, leakage tests and the 6→1.5 h/week recalculation are central.
3. **CONOPS is 15% but frames the whole report** — personas, HITL and metrics must be explicit, not implied.
4. **Versioning/orchestration/demo is 15%** — the demo is part of this component; a broken live demo can cost marks even if the design is strong.

### 5.2 Rubric risks

- Describing controls without demonstrating them (especially quarantine and leakage prevention).
- Treating the feature store as a table of features rather than a consistency mechanism.
- Showing a plan but not the **versioned diff** after the schedule change.
- Omitting tool justification because the stack was "recommended".
- A demo that exceeds 5 minutes or depends on network/paid APIs.

---

## 6. Pass 5 — Consistency, contradictions and ambiguity findings

### 6.1 Direct inconsistencies

| ID | Finding | Impact | Treatment |
|---|---|---|---|
| AMB-01 | Prompt says `Assignment 1(1).docx`; the workspace contains `Downloads\Assignment 1.docx`. | Risk of reviewing the wrong file. | Reviewed the only matching file; record the assumption. |
| AMB-02 | Assignment says "Weightage: EC1 - 10"; rubric weights sum to 100%. | Unclear whether 10 marks are distributed by percentage or each component is scored separately. | Interpret as 10 marks × percentage; map in `13`. |
| AMB-03 | Task 2 says "at least three distinct data categories", then lists four (including adhoc documents). | Scope ambiguity. | Treat all four as required; adhoc documents are explicit. |
| AMB-04 | "10-mark evaluation rubric" in the user prompt vs five weighted components in the document. | Reporting/mapping ambiguity. | Provide both percentage and marks/10 in `13`. |

### 6.2 Under-specified requirements (no invented answers)

| Area | What is missing | Where handled |
|---|---|---|
| Metrics | No formulas, thresholds or data sources for plan relevance, rubric clarity, schedule latency, skill lift, fairness parity, auditability. | `01` proposes definitions and targets, explicitly marked "proposed". |
| Fairness | No definition of parity, protected groups, or acceptable disparity. | `06` proposes options; `14` records decision needed. |
| DPDP | No consent model, retention periods, breach process, data-principal rights workflow, or cross-border stance. | `05` maps controls; `14` flags legal/HR decisions. |
| Quality rules | "Sharp conflicts", "outdated", "missing schedule feed" are not defined. | `05` proposes configurable rules and fallbacks. |
| Schedule policy | No rule for hard deadlines vs learning deadlines when capacity drops; no definition of "real-time". | `07` proposes escalation + versioned diff; `14` flags confirmation. |
| Scale | No employee/module/document volumes, concurrency, or retention horizon. | `11` proposes synthetic volumes; `14` flags assumption. |
| Auth | No SSO/OIDC requirement; no identity provider specified. | `03`/`05` propose demo auth + production evolution. |
| LLM/embeddings | No statement on whether generative AI is required or which embedding model to use. | `09` proposes deterministic core + optional local model. |
| Event transport | No broker/webhook standard specified. | `03` proposes outbox + poller, upgrade path to Kafka/SQS. |
| Catalogue format | No schema for modules, prerequisites, rubrics, competency matrices. | `11` defines proposed schemas. |
| Source formats | No HRMS/LMS/ATS file formats or APIs specified. | `11` defines synthetic contracts and adapters. |
| Reviewer assignment | No rule for choosing SME vs manager as evaluator. | `07` proposes role-based assignment and escalation. |
| Promotion workflow | No committee composition, quorum, or visibility rules beyond "restricted". | `05` proposes RBAC; `14` flags HR decision. |

### 6.3 Wording that must not be over-interpreted

- "AI-enabled" does **not** mandate an LLM. Rules, scoring, embeddings and retrieval are explicitly allowed ("using rules, scoring models, embeddings, retrieval, or workflows").
- "Real-time" is not defined; it should be treated as an event-driven latency target, not a hard sub-second guarantee.
- "Automatic adjustment" does **not** mean autonomous approval; the human-in-the-loop requirement still applies, especially when hard deadlines are at risk.
- "Fairness" is not defined as a specific statistical criterion; the design must make a defensible choice and document it.
- "Synthetic data" must still be realistic enough to exercise edge cases; it must not contain real PII.

---

## 7. Requirement inventory summary

| Category | Count | IDs |
|---|---:|---|
| Business requirements | 12 | BR-01 … BR-12 |
| Task 1 requirements | 10 | T1-01 … T1-10 |
| Task 2 requirements | 9 | T2-01 … T2-09 |
| Task 3 requirements | 12 | T3-01 … T3-12 |
| Task 4 requirements | 9 | T4-01 … T4-09 |
| Task 5 requirements | 9 | T5-01 … T5-09 |
| Task 6 requirements | 11 | T6-01 … T6-11 |
| Submission requirements | 6 | SUB-01 … SUB-06 |
| Non-functional requirements | 14 | NFR-01 … NFR-14 |
| Data requirements | 8 | DR-01 … DR-08 |
| Rubric components | 5 | RUB-01 … RUB-05 |
| Ambiguities | 30 | AMB-01 … AMB-30 |

The full mapping is in `02-requirements-traceability-matrix.md`.

---

## 8. Submission compliance checklist (from the assignment)

| Requirement | Status in this package | Evidence |
|---|---|---|
| Synthetic dataset with cases 1–4 | Schema and narratives defined; data files not yet generated | `11` |
| Architecture & Pipeline Report (PDF) | Content planned; PDF not yet produced | `12` report outline |
| Prototype/workflow assets by pipeline stage | Directory structure planned; no code yet | `10` |
| Demo ≤5 min | Script defined; not yet recorded | `12` |
| Quality gates pass vs quarantine | Design and malformed variants defined | `05`, `11` |
| Plans/evaluation for all three cases | Design and sample outputs defined | `07` |
| Live schedule change recalculation | Event design and 6→1.5 h/week example defined | `07` |
| Tool justification | Complete | `09` |
| DPDP/RBAC controls | Mapped | `05` |
| ≤8 MB or Drive link | Packaging guidance | `10`, `12` |

---

## 9. Readiness verdict

The assignment is **sufficiently understood to proceed with architecture**, but **not sufficiently specified to implement without assumptions**. The blocking ambiguities are:

1. Fairness definition and thresholds (AMB-07).
2. DPDP retention/consent specifics (AMB-08).
3. Hard-deadline policy when a capacity drop makes the plan infeasible (AMB-12).
4. Required scale/volumes (AMB-18).
5. Whether generative AI is expected or optional (AMB-15).

All other ambiguities have a safe, documented default that can be confirmed later. No requirement has been silently invented; every design proposal is labelled and traceable.
