# L&D Competency, Onboarding & Career Progression Platform

**Architecture & Planning Package — Architecting AI Systems, Assignment I (EC1, 10 marks)**

> **Status:** Architecture and planning package plus a working local prototype. The implementation, verified demo outcomes and test evidence are in `15-implementation-report.md`.
> **Source reviewed:** `Assignment 1.docx` (77 paragraphs + 1 rubric table).
> The prompt referred to `Assignment 1(1).docx`; no file by that exact name exists in the workspace. The only matching assignment file is the one above. See `14-ambiguities-and-open-questions.md` (AMB-01).

---

## 1. Executive summary

This package defines a modular, governed, locally runnable data and feature pipeline for an enterprise L&D system that supports three employee transitions:

1. **New-hire onboarding** — resume, interview positives/gaps, official JD, and Week-1 undocumented expectations.
2. **Internal promotion / role growth** — target JD, competency matrix, appraisals, project history, 360/mentor feedback.
3. **Temporary assignment / PoC shift** — current versus target stack, assignment brief, and delivery deadlines.

A fourth synthetic **malformed** case proves that quality gates quarantine bad records instead of letting them corrupt plans or metrics.

The architecture separates **Bronze raw landing**, **Silver conformed data**, **OLAP analytics**, a **vector/document store**, and an **OLTP operational store**, with a unified **feature registry/store** and a **versioned plan + timeline engine**. It runs in **batch**, **on-demand**, and **event-driven** modes, enforces **human-in-the-loop (HITL)** approval, and aligns privacy/RBAC controls with India's **DPDP Act**.

The recommended stack is deliberately free and local: **Python, FastAPI, Streamlit, Pandas, Pydantic, SQLite, DuckDB, ChromaDB, Pytest**, with optional local embeddings and an optional local LLM behind an interface. The deterministic core works without paid APIs.

---

## 2. Document map

| # | Document | Purpose | Primary assignment task |
|---|---|---|---|
| 00 | [Assignment review (five passes)](00-assignment-review.md) | Five-pass reading log, requirement inventory, submission compliance | All |
| 01 | [CONOPS, personas & metrics](01-conops-personas-and-metrics.md) | Journeys, personas, HITL, run modes, constraints, must-not-do boundaries, KPIs | Task 1 |
| 02 | [Requirement traceability matrix](02-requirements-traceability-matrix.md) | Every requirement mapped to design artifact, verification and status | All |
| 03 | [System architecture](03-system-architecture.md) | Context/container views, layers, interfaces, ADRs, deployment, failure modes | Tasks 1–6 |
| 04 | [Data ingestion & storage](04-data-ingestion-and-storage.md) | Source map, ingestion flows, Bronze/Silver/OLAP/Vector/OLTP, provenance, parsing | Task 2 |
| 05 | [Data quality, privacy & governance](05-data-quality-privacy-governance.md) | Quality gates, quarantine, PII masking, RBAC, DPDP controls, audit | Task 3 |
| 06 | [Feature store, skew, leakage & fairness](06-feature-store-skew-leakage-fairness.md) | Feature catalogue, offline/online consistency, leakage guards, fairness controls | Task 4 |
| 07 | [Plan, evaluation & schedule engine](07-plan-evaluation-schedule-engine.md) | Prerequisite-aware plans, rubrics, event-driven recalculation, 6→1.5 h/week diff | Task 5 |
| 08 | [Versioning, orchestration & observability](08-versioning-orchestration-observability.md) | Artifact versions, rollback, DAG orchestration, logs, drift monitoring | Task 6 |
| 09 | [Technology stack & justification](09-technology-stack.md) | Chosen tools, rationale, alternatives, trade-offs, cost/licensing | All |
| 10 | [Project directory structure](10-project-directory-structure.md) | Repository layout and conventions (implemented) | All |
| 11 | [Synthetic dataset schema](11-synthetic-dataset-schema.md) | Entity schemas, four case bundles, malformed variants, volumes | Additional instructions |
| 12 | [Implementation roadmap](12-implementation-roadmap.md) | Phases, acceptance criteria, risks, demo script, report outline | All |
| 13 | [Evaluation rubric mapping](13-evaluation-rubric-mapping.md) | 10-mark rubric → evidence, demo moments, checklists | All |
| 14 | [Ambiguities & open questions](14-ambiguities-and-open-questions.md) | What the assignment does not specify, proposed resolutions, decisions needed | All |
| 15 | [Implementation report](15-implementation-report.md) | Built scope, verified numbers, test evidence, deviations and open items | All |

---

## 3. Assignment task → document map

| Task | Required outcome | Where addressed |
|---|---|---|
| 1. CONOPS & problem framing | Three journeys, personas, HITL, run modes, constraints, must-not-do, metrics | `01`, `02`, `03` |
| 2. Ingestion & multi-layer storage | Four source categories, five storage layers, parsing/reconciliation, provenance, error handling | `04`, `03`, `11` |
| 3. Profiling, quality gates & privacy | Validation, quarantine/fallback, PII, RBAC, DPDP, pass-vs-quarantine evidence | `05`, `02`, `11` |
| 4. Feature engineering & feature store | Shared features, offline/online consistency, skew/leakage/fairness safeguards | `06`, `02` |
| 5. Plan, evaluation & schedule | Prerequisite-aware plans, rubrics, event-driven recalculation, versioned diff | `07`, `02` |
| 6. Versioning, observability & orchestration | Version/rollback, automated E2E, logging, drift monitoring | `08`, `02` |
| Submission | Synthetic 4-case dataset, PDF report, ≤5-min demo, ≤8 MB or Drive links | `11`, `12`, `13` |

---

## 4. Rubric → evidence map (summary)

| Rubric component | Weight | Marks /10 | Primary evidence |
|---|---:|---:|---|
| Problem Formulation & CONOPS | 15% | 1.5 | `01`, `02`, `03` |
| Data Pipeline & Quality Gates | 30% | 3.0 | `04`, `05`, `11`, `03` |
| Feature Store & Skew/Leakage Prevention | 20% | 2.0 | `06`, `02` |
| Plan, Evaluation & Schedule Engine | 20% | 2.0 | `07`, `02` |
| Versioning, Orchestration & Demo | 15% | 1.5 | `08`, `09`, `12`, `13` |

Full mapping, including demo moments and pre-submission checklist: `13-evaluation-rubric-mapping.md`.

---

## 5. Key architecture decisions at a glance

| ID | Decision | Rationale |
|---|---|---|
| DD-01 | Modular monolith for the prototype | Fits a 10-mark assignment, local-only runtime and ≤8 MB bundle; boundaries are service-ready |
| DD-02 | Embedded storage: SQLite + DuckDB + ChromaDB + Parquet/filesystem | Zero-ops, free, reproducible, no paid services |
| DD-03 | Deterministic rules/scoring core; retrieval-assisted drafting | Works without paid APIs; explainable and testable |
| DD-04 | Optional local LLM/embeddings behind interfaces | Adds language capability without vendor lock-in; deterministic fallback |
| DD-05 | Event outbox + poller instead of a broker | Event-driven behaviour with SQLite only; upgrade path to Kafka/SQS |
| DD-06 | HITL approval at plan, promotion, probation and hard-deadline changes | Assignment's explicit human-review posture and "never auto-approve" boundary |
| DD-07 | Point-in-time feature joins + single transformation code path | Prevents training-serving skew and future-outcome leakage |
| DD-08 | Immutable versions for datasets, features, rules, plans and timelines | Reproducibility, rollback and auditability |
| DD-09 | Field-level RBAC + PII redaction before indexing/logging | DPDP-aligned minimization and purpose limitation |
| DD-10 | Capacity-aware scheduling with prerequisite DAG and versioned diff | Mandatory 6→1.5 h/week scenario; no prerequisite breakage |

Full ADR detail: `03-system-architecture.md` §11.

---

## 6. Top open questions (full register in `14`)

| ID | Question | Why it matters | Default proposal |
|---|---|---|---|
| AMB-02 | Are the five rubric percentages also the 10-mark split? | Affects effort allocation | Treat EC1=10 marks; component marks = weight × 10 |
| AMB-05 | What exactly counts as "real-time" schedule recalculation? | KPI and design target | p95 ≤ 5 s API; ≤ 60 s end-to-end event (proposed) |
| AMB-07 | How is "fairness parity" defined and measured? | Task 4 and rubric | Parity of plan quality/coverage across shift/leave groups; proposed thresholds |
| AMB-08 | What are the retention periods and consent rules under DPDP? | Governance and storage design | Propose per-class retention; require HR/legal sign-off |
| AMB-10 | Which fields are mandatory for each source? | Quality gates and schemas | Propose contracts in `11`; confirm with data owners |
| AMB-12 | What happens when a hard PoC deadline becomes infeasible after a capacity drop? | Schedule engine policy | Escalate with options; never silently move hard deadline |
| AMB-15 | Is an LLM allowed/required, or is deterministic generation sufficient? | Tooling and offline constraint | Deterministic core; optional local LLM |
| AMB-18 | What scale/volumes must the prototype support? | NFRs and storage choices | Propose small synthetic scale for demo; design for growth |

---

## 7. What is deliberately not included yet

- No application code, notebooks, database files, API implementations or tests.
- No actual synthetic data files; only schemas, narratives and illustrative records.
- No PDF report or demo video; the roadmap defines how they will be produced.
- No final legal interpretation of the DPDP Act; controls are proposed for review.

---

## 8. Recommended next step

1. Review `14-ambiguities-and-open-questions.md` and confirm the blocking decisions (especially metrics, retention, hard-deadline policy and fairness definition).
2. Approve the schemas in `11` and the feature catalogue in `06`.
3. Proceed to implementation in the phase order defined in `12`, starting with Bronze/Silver ingestion and quality gates (highest rubric weight, 30%).
