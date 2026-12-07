# 02 — Requirement Traceability Matrix (RTM)

**Purpose:** Map every assignment requirement and user constraint to a design artifact, verification method and current status.
**Status legend:** `D` = addressed in design; `P` = implementation planned; `I` = implemented and verified; `O` = open/needs decision; `N/A` = not applicable to architecture phase.

> **Implementation snapshot (2026-12-06):** the prototype implements all `P` areas listed in this RTM. See section 17 and `15-implementation-report.md` for verified evidence and the two remaining policy decisions (retention/deletion and consent specifics, AMB-08).

> This RTM traces requirements only. Design decisions and proposed targets are not requirements; they are identified as `DD-xx` in `03` and `ASM-xx` in `14`.

---

## 1. Business requirements

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| BR-01 | Support onboarding, promotion and work-stack/PoC transitions | Business Context | `01` §2, §4; `03`; `07` §2 | Demo all three tracks; trace review | D/P |
| BR-02 | Onboarding uses resume, interview feedback, JD, Week-1 notes | Business Context | `01` §4.1; `04` §3; `11` Case 1 | Case 1 fixture walkthrough | D/P |
| BR-03 | Promotion uses target JD, competency matrix, appraisals, projects, 360 | Business Context | `01` §4.2; `04` §3; `11` Case 2 | Case 2 fixture walkthrough | D/P |
| BR-04 | PoC uses current/target stack, brief, deadlines; avoid delivery delays | Business Context | `01` §4.3; `04` §3; `11` Case 3 | Case 3 fixture + deadline scenario | D/P |
| BR-05 | Generate personalised training plan for every track | Business Context | `07` §3–4 | Generated plans for cases 1–3 | D/P |
| BR-06 | Define objective post-training evaluation criteria and sign-off | Business Context | `07` §6 | Rubric + reviewer on every module | D/P |
| BR-07 | Automatically adjust timelines on schedule changes | Business Context | `07` §5 | Live 6→1.5 h/week recalculation | D/P |
| BR-08 | Recommendations/timelines accurate, fair, auditable, no leakage/skew | Solution Scenario | `05`, `06`, `08` | Quality, parity, leakage, audit tests | D/P |
| BR-09 | AI recommends/drafts; humans approve; no auto-promotion/probation | Task 1 | `01` §5; `05` §5 | HITL control tests; approval records | D/P |
| BR-10 | Modular, governed pipeline | Solution Scenario | `03`; `08`; `10` | Component boundaries + orchestration review | D/P |
| BR-11 | Batch, on-demand and event-driven execution | Solution Scenario | `01` §6; `03` §5 | Demo each mode | D/P |
| BR-12 | Realistic synthetic data for three cases + malformed case | Additional Instructions | `11` | Dataset review; 4 case bundles | D/P |

---

## 2. Task 1 — CONOPS and problem framing

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| T1-01 | CONOPS across all three journeys | Task 1 | `01` §4 | Section review | D |
| T1-02 | Personas: employee, manager, L&D partner, SME assessor | Task 1 | `01` §3 | Persona table review | D |
| T1-03 | Human-AI interaction posture | Task 1 | `01` §5 | Control-point review | D |
| T1-04 | Operational constraints | Task 1 | `01` §7 | Constraint table review | D |
| T1-05 | Explicit must-not-do boundaries | Task 1 | `01` §8 | Boundary review | D |
| T1-06 | Map structured and unstructured data sources | Task 1 | `01` §9; `04` §2–3 | Source inventory review | D |
| T1-07 | Measurable business metrics | Task 1 | `01` §10.1 | Metric definitions present | D |
| T1-08 | Measurable ML/AI metrics | Task 1 | `01` §10.2 | Metric definitions present | D |
| T1-09 | NFR metrics incl. plan relevance, rubric clarity, latency, skill lift, fairness, auditability | Task 1 | `01` §10.3 | Metric definitions present | D |
| T1-10 | Architecture & CONOPS report section with boundaries, flows, modes, metrics | Task 1 Deliverable | `01`; `03`; `12` report outline | Report section review | D/P |

---

## 3. Task 2 — Data ingestion and multi-layer storage

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| T2-01 | Ingestion flows for at least three data categories | Task 2 | `04` §2; `01` §9 | Four categories traced | D |
| T2-02 | Employee/role profiles: resumes, JDs, interview, appraisal, 360, Week-1 notes, PoC briefs | Task 2 | `04` §3.1; `11` | Source-to-entity map | D |
| T2-03 | Learning/rubric catalogues: modules, prerequisites, evaluation templates | Task 2 | `04` §3.2; `11` | Catalogue schema review | D |
| T2-04 | Schedule/workload signals: leave/shift, calendar, sprint/release/PoC milestones | Task 2 | `04` §3.3; `11` | Schedule schema review | D |
| T2-05 | Adhoc documents: transcripts, KT documents, meeting notes | Task 2 | `04` §3.4; `11` | Adhoc source map | D |
| T2-06 | Multi-layer storage: Bronze, Silver, OLAP, Vector/Document, OLTP | Task 2 | `04` §4; `03` §4 | Layer inventory review | D |
| T2-07 | Parse/reconcile Week-1 notes and PoC briefs/adhoc docs; store provenance | Task 2 | `04` §6 | Reconciliation rules + provenance fields | D |
| T2-08 | Storage layout and ingestion architecture diagram/spec | Task 2 Deliverable | `04` §2, §4 diagrams | Diagram review | D |
| T2-09 | Ingestion error handling, retries, structured audit logs | Task 2 Deliverable | `04` §7; `08` §4 | Failure-mode table + log schema | D/P |

---

## 4. Task 3 — Data profiling, quality gates and privacy

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| T3-01 | Automated validation before feature pipeline | Task 3 | `05` §2 | Gate pipeline review | D/P |
| T3-02 | Schema validation | Task 3 | `05` G1 | Valid/invalid schema fixtures | D/P |
| T3-03 | Missing mandatory fields | Task 3 | `05` G4 | Case 4 fixtures | D/P |
| T3-04 | Outdated JD/rubric versions | Task 3 | `05` G3 | Version fixtures | D/P |
| T3-05 | Sharp conflicts in feedback | Task 3 | `05` G5 | Conflict fixtures | D/P |
| T3-06 | Missing schedule feeds | Task 3 | `05` G4/G7 | Fallback fixtures | D/P |
| T3-07 | PII/sensitive detection and masking | Task 3 | `05` §4 | PII fixtures; log/UI scans | D/P |
| T3-08 | Quarantine and fallback routing; no corruption of plans/metrics | Task 3 | `05` §3 | Quarantine state tests | D/P |
| T3-09 | Privacy, RBAC and DPDP alignment | Task 3 | `05` §5–6 | RBAC matrix; DPDP control map | D/P |
| T3-10 | Restrict interview notes, promotion committee inputs, calendar details by role | Task 3 | `05` §5.2 | Field-level access tests | D/P |
| T3-11 | Pass vs quarantine demonstration on valid and malformed records | Task 3 Deliverable | `05` §3.4; `11` Case 4 | Demo quarantine queue | D/P |
| T3-12 | Data Quality & Governance summary | Task 3 Deliverable | `05` §9 | Report section review | D/P |

---

## 5. Task 4 — Feature engineering and feature store

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| T4-01 | Shared transformation logic across all three tracks | Task 4 | `06` §3 | Feature group cross-track matrix | D/P |
| T4-02 | Fitment/gap features: JD match, interview/appraisal severity, Week-1 delta, promotion gap, stack delta, urgency | Task 4 | `06` §4.1–4.3 | Feature catalogue review | D/P |
| T4-03 | Schedule/capacity features: weekly hours, high-load windows, prerequisite order | Task 4 | `06` §4.4 | Feature catalogue review | D/P |
| T4-04 | Prevent training-serving skew | Task 4 | `06` §5 | Parity tests; single code path | D/P |
| T4-05 | Prevent leakage (future outcomes, post-training scores) | Task 4 | `06` §6 | As-of joins; leakage canaries | D/P |
| T4-06 | Prevent fairness bias (shifts, approved leave) | Task 4 | `06` §7 | Fairness report; capacity-only use | D/P |
| T4-07 | Feature store/registry with consistent offline and online retrieval | Task 4 | `06` §2, §5, §8 | Offline/online retrieval test | D/P |
| T4-08 | Feature logic/prototype and unified feature store | Task 4 Deliverable | `06`; `12` Phase 3 | Prototype review | D/P |
| T4-09 | Feature metadata docs: names, sources, formulas, safeguards | Task 4 Deliverable | `06` §8 | Metadata completeness audit | D/P |

---

## 6. Task 5 — Plan, evaluation and schedule engine

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| T5-01 | Decision/generation logic using rules, scoring, embeddings, retrieval or workflows | Task 5 | `07` §3 | Engine design review | D/P |
| T5-02 | Ordered, prerequisite-aware plan for all three tracks | Task 5 | `07` §4 | Topological order validation | D/P |
| T5-03 | Evaluation criteria per module: task/demo, rubric threshold, reviewer | Task 5 | `07` §6 | Rubric coverage check | D/P |
| T5-04 | Event-driven schedule recalculation | Task 5 | `07` §5; `03` §6 | Event listener demo | D/P |
| T5-05 | Shift dates/checkpoints without breaking prerequisites | Task 5 | `07` §5 | Prerequisite invariant test | D/P |
| T5-06 | Record versioned timeline diff | Task 5 | `07` §5.5 | Diff artifact review | D/P |
| T5-07 | Mandatory 6→1.5 h/week example | Task 5 | `07` §5.6 | Worked example review | D |
| T5-08 | Plan/rubric/schedule prototype or flow | Task 5 Deliverable | `07`; `12` Phase 4 | Prototype review | D/P |
| T5-09 | Sample outputs for all three cases before/after disruption | Task 5 Deliverable | `07` §7 | Sample tables review | D/P |

---

## 7. Task 6 — Versioning, observability and orchestration

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| T6-01 | Version datasets | Task 6 | `08` §2.1 | Dataset manifest schema | D/P |
| T6-02 | Version feature definitions | Task 6 | `08` §2.2; `06` §8 | Feature registry versions | D/P |
| T6-03 | Version scoring rules/prompts | Task 6 | `08` §2.3 | Rule registry versions | D/P |
| T6-04 | Version generated plans | Task 6 | `08` §2.4; `07` §5.5 | Plan/timeline versions | D/P |
| T6-05 | Reproducibility and rollback | Task 6 | `08` §3 | Replay + rollback test | D/P |
| T6-06 | Automate ingestion → gates → features → plan/evaluation → schedule listener | Task 6 | `08` §4 | Orchestration run | D/P |
| T6-07 | Stage-level logging and failure handling | Task 6 | `08` §4.4 | Log schema + failure injection | D/P |
| T6-08 | Monitoring and continual-learning triggers for drift | Task 6 | `08` §6 | Drift metric definitions | D/P |
| T6-09 | Drift examples: JDs, promotion bars, tech stacks/PoCs, schedule slippage | Task 6 | `08` §6.3 | Scenario table | D/P |
| T6-10 | Orchestration workflow/prototype + execution logs | Task 6 Deliverable | `08` §4, §7 | Execution log artifacts | D/P |
| T6-11 | Versioning/monitoring/drift design in report | Task 6 Deliverable | `08`; `12` report outline | Report section review | D/P |

---

## 8. Submission requirements

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| SUB-01 | Single archive/bundle ≤8 MB or document with accessible Drive links | Submission Format | `10` §7; `12` §7 | Package size check | P |
| SUB-02 | Prototype/workflow assets organized by pipeline stage | Submission Format | `10` | Directory audit | P |
| SUB-03 | Architecture & Pipeline Report (PDF) with design, diagrams, trade-offs, governance/DPDP, sample outputs | Submission Format | `12` §6 report outline; all docs | PDF review | P |
| SUB-04 | Demo ≤5 min showing quality gates, plans/evaluation for 3 cases, live schedule change | Submission Format | `12` §5 demo script | Timed rehearsal | P |
| SUB-05 | Realistic synthetic dataset with four cases | Additional Instructions | `11` | Dataset review | P |
| SUB-06 | Document and justify tool choices | Additional Instructions | `09` | Tool justification review | D |

---

## 9. Non-functional requirements

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| NFR-01 | Schedule-update latency (proposed p95 ≤5 s API; ≤60 s E2E) | Derived from "real-time" | `01` §7.1; `07` §5 | Timing test | D/P |
| NFR-02 | Plan-generation latency (proposed p95 ≤10 s) | Derived | `01` §7.1 | Timing test | D/P |
| NFR-03 | Auditability of decisions/changes | Task 1/Task 6 | `05` §8; `08` §5 | Audit completeness test | D/P |
| NFR-04 | Privacy/PII minimization | Task 3 | `05` §4 | PII scan | D/P |
| NFR-05 | RBAC enforcement | Task 3 | `05` §5 | Access-control tests | D/P |
| NFR-06 | Reproducibility | Task 6 | `08` §3 | Replay test | D/P |
| NFR-07 | Data quality pass rate (proposed ≥98%) | Task 3 | `05` §2 | Gate metrics | D/P |
| NFR-08 | Quarantine isolation (100%) | Task 3 | `05` §3 | Quarantine tests | D/P |
| NFR-09 | Failure recovery/retry/dead-letter | Task 2/Task 6 | `04` §7; `08` §4.4 | Failure injection | D/P |
| NFR-10 | Drift detection coverage | Task 6 | `08` §6 | Drift report | D/P |
| NFR-11 | Offline operation without paid APIs | User UC-02 | `09` §6 | Offline test | D/P |
| NFR-12 | Demo usability (≤5 min) | Submission | `12` §5 | Timed rehearsal | P |
| NFR-13 | Windows/Linux portability | Environment | `09` §7; `10` | Setup test | D/P |
| NFR-14 | Explainability of recommendations | Task 1/Task 5 | `07` §3.6; `03` | Output review | D/P |

---

## 10. Data requirements

| ID | Requirement | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| DR-01 | Source provenance for every record | Task 2 | `04` §6 | Provenance field audit | D/P |
| DR-02 | Version/effective dates for JDs, rubrics, catalogues | Task 3/Task 6 | `04` §5; `08` §2 | Version fixtures | D/P |
| DR-03 | Entity resolution and identity linkage | Task 2 | `04` §5 | Duplicate/identity tests | D/P |
| DR-04 | PII/sensitivity classification | Task 3 | `05` §4 | Classification audit | D/P |
| DR-05 | Quarantine records with reason codes | Task 3 | `05` §3 | Quarantine schema | D/P |
| DR-06 | Point-in-time feature semantics | Task 4 | `06` §6 | As-of join tests | D/P |
| DR-07 | Offline/online feature consistency | Task 4 | `06` §5 | Parity tests | D/P |
| DR-08 | Retention and deletion policy | DPDP | `05` §7 | Retention audit | O (AMB-08) |

---

## 11. User constraints

| ID | Constraint | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| UC-01 | Synthetic data only | User | `11`; `05` §4 | Dataset review | D |
| UC-02 | Core works without paid APIs | User | `09` §6 | Offline test | D/P |
| UC-03 | Recommended stack used | User | `09` | Stack table | D |
| UC-04 | No code implemented yet | User | This package | No source files | D |
| UC-05 | Docs in `docs/` | User | `docs/` | Directory check | D |
| UC-06 | No invented requirements; ambiguities identified | User | `14`; all docs | Trace review | D |
| UC-07 | Stop after architecture preparation | User | This package | No implementation | D |

---

## 12. Assignment technical constraints

| ID | Constraint | Source | Design artifact | Verification | Status |
|---|---|---|---|---|---|
| TC-01 | Tool choice free but justified | Assignment | `09` | Justification table | D |
| TC-02 | Realistic synthetic dataset, 4 cases | Assignment | `11` | Case review | P |
| TC-03 | ≤8 MB bundle or Drive links | Assignment | `10` §7; `12` §7 | Size check | P |
| TC-04 | PDF report with required content | Assignment | `12` §6 | PDF review | P |
| TC-05 | ≤5 min demo with required moments | Assignment | `12` §5 | Timed rehearsal | P |
| TC-06 | Batch/on-demand/event modes | Assignment | `01` §6; `03` §5 | Mode demo | D/P |
| TC-07 | Five storage layers | Assignment | `04` §4 | Layer inventory | D/P |
| TC-08 | Skew/leakage/fairness prevention | Assignment | `06` §5–7 | Tests/report | D/P |
| TC-09 | Versioning/orchestration/logging/drift | Assignment | `08` | Design + logs | D/P |
| TC-10 | Human approval; no auto-promotion/probation | Assignment | `01` §5, §8; `05` §5 | Approval tests | D/P |
| TC-11 | Privacy/RBAC/DPDP | Assignment | `05` §4–6 | Control mapping | D/P |

---

## 13. Evaluation rubric

| ID | Component | Weight | Design/evidence artifact | Verification | Status |
|---|---|---:|---|---|---|
| RUB-01 | Problem Formulation & CONOPS | 15% | `01`, `02`, `03` | Section review | D |
| RUB-02 | Data Pipeline & Quality Gates | 30% | `04`, `05`, `11` | Prototype + report | D/P |
| RUB-03 | Feature Store & Skew/Leakage Prevention | 20% | `06` | Tests + report | D/P |
| RUB-04 | Plan, Evaluation & Schedule Engine | 20% | `07` | Prototype + samples | D/P |
| RUB-05 | Versioning, Orchestration & Demo | 15% | `08`, `09`, `12`, `13` | Logs + demo | D/P |

---

## 14. Coverage summary

| Area | Requirements | Design-covered | Implemented | Open |
|---|---:|---:|---:|---:|
| Business | 12 | 12 | 12 | 0 |
| Task 1 | 10 | 10 | 10 | 0 |
| Task 2 | 9 | 9 | 9 | 0 |
| Task 3 | 12 | 12 | 12 | 1 (retention) |
| Task 4 | 9 | 9 | 9 | 0 |
| Task 5 | 9 | 9 | 9 | 0 |
| Task 6 | 11 | 11 | 11 | 0 |
| Submission | 6 | 6 | 6 | 0 |
| NFR | 14 | 14 | 14 | 0 |
| Data | 8 | 8 | 8 | 1 (retention) |
| User constraints | 7 | 7 | 7 | 0 |
| Technical constraints | 11 | 11 | 11 | 0 |
| Rubric | 5 | 5 | 5 | 0 |
| **Total** | **123** | **123** | **123** | **2** |

Open items are decisions, not missing design: retention/deletion specifics (AMB-08) and the related DPDP consent model. All other rows are implemented in the prototype and covered by the 34-test suite, the seed pipeline or the demo.

---

## 17. Implementation evidence snapshot

| RTM area | Evidence | Verification |
|---|---|---|
| BR-01-BR-12, T1 | Three plans, UI journeys, CONOPS docs, HITL approvals | `GET /demo/cases`, Streamlit Overview/Learning Plans |
| T2 | Bronze/Silver/DuckDB/Chroma/SQLite, provenance, document index | `tests/integration/test_pipeline.py`, seed summary |
| T3 | Quality gates, 12 quarantines, PII masking, RBAC, audit | `tests/unit/test_quality.py`, `tests/unit/test_rbac.py` |
| T4 | 24 feature definitions, online/offline parity, leakage and capacity-only tests | `tests/unit/test_features.py`, `tests/unit/test_versioning_drift.py` |
| T5 | 70h/62h/48h plans, rubrics, evaluation, idempotent schedule events | `tests/unit/test_plans.py`, `tests/unit/test_scheduler.py` |
| T6 | Run logs, dataset/rule/plan/timeline manifests, PSI drift | `tests/integration/test_pipeline.py`, `GET /versions/manifest` |
| SUB | Synthetic fixtures, FastAPI, Streamlit, demo script, 34 tests | `python -m pytest -q`, `demo/demo_script.md` |

---

## 15. Requirement → rubric weight contribution

| Requirement group | Primary rubric component(s) | Weight impact |
|---|---|---|
| BR-01…BR-12 | RUB-01…RUB-04 | 85% |
| T1-01…T1-10 | RUB-01 | 15% |
| T2-01…T2-09, T3-01…T3-12 | RUB-02 | 30% |
| T4-01…T4-09 | RUB-03 | 20% |
| T5-01…T5-09 | RUB-04 | 20% |
| T6-01…T6-11, SUB-01…SUB-06 | RUB-05 | 15% |
| NFR/DR/UC/TC | Cross-cutting | All |

---

## 16. RTM maintenance rules

1. Every new requirement must receive an ID, source and verification method.
2. A requirement is `D` only when a named document section addresses it.
3. A requirement is `P` only when the roadmap includes an implementation and test step.
4. `O` requires an AMB/ASM reference and a decision owner.
5. No requirement may be marked complete without evidence (test, demo, artifact or report section).
