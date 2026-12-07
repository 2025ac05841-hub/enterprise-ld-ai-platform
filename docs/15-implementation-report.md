# 15 - Implementation Report

**Status:** Working local prototype, verified on 2026-12-06.
**Scope:** Synthetic-data implementation of the assignment's six tasks plus the required demo and traceability evidence.

---

## 1. Executive status

The platform is implemented as a modular monolith with a FastAPI API, a Streamlit UI and 34 passing automated tests. It runs entirely locally with free software and does not call a paid API or download an external model.

| Area | Status | Evidence |
|---|---|---|
| CONOPS and three journeys | Implemented | Three generated plans and UI/API journeys |
| Ingestion and five storage layers | Implemented | Bronze JSON, Silver SQLite, DuckDB OLAP, ChromaDB, SQLite OLTP |
| Quality gates and quarantine | Implemented | 256 PASS / 12 QUARANTINE; malformed and cycle fixtures |
| PII, RBAC and DPDP controls | Implemented | Masking, role matrix, access-filtered API and audit |
| Feature store and parity | Implemented | 24 feature definitions, online/offline parity PASS for all 11 employees |
| Leakage and fairness guards | Implemented | Leakage canary test, capacity-only leave test, fairness report |
| Plans, rubrics and evaluation | Implemented | 70h/62h/48h plans, rubric per module, score/sign-off API |
| Event-driven scheduling | Implemented | Idempotent outbox, timeline diff, HITL approval/rejection |
| Versioning, orchestration, drift | Implemented | Dataset/rule/plan/timeline manifests, plan rollback, outbox retry, run logs, PSI baseline |
| Demo | Implemented | `demo/demo_script.md`, Streamlit pages and API endpoints |

---

## 2. Verified numbers

### 2.1 Data and quality

- 11 employees seeded, including `EMP-1001`, `EMP-2045`, `EMP-3077` and malformed case `EMP-4099`.
- 21 active learning modules; 24 module rows including retired and cycle fixtures.
- 22 rubric templates and 86 rubric criteria.
- 43 source documents; 42 reach Silver, 1 PII document is quarantined.
- Quality results: **256 PASS**, **12 QUARANTINE**.
- Quarantine reasons: 4 feedback conflicts, 3 PII exposures, 2 schema-invalid, 1 prerequisite cycle, 1 outdated version, 1 low extraction confidence.

### 2.2 Features

| Case | Weighted gap | Weekly capacity | Study index | Prerequisite depth |
|---|---:|---:|---:|---:|
| `EMP-1001` onboarding | 0.5758 | 5.0 | 0.8333 | 4 |
| `EMP-2045` promotion | 0.4417 | 6.0 | - | 3 |
| `EMP-3077` PoC | - | 4.9 | - | 5 |
| `EMP-4099` fallback | - | 4.0 | - | - |

- Online/offline parity: PASS for all 11 employees.
- Leakage canary: inserting a post-as-of completed evaluation and a high-scoring plan does not change pre-plan gap or readiness features.
- Leave test: adding an approved leave signal reduces capacity features but does not change capability or gap features.
- Fairness report: PASS under the documented 10% descriptive gap threshold, with small-cell suppression configured.

### 2.3 Plans and scheduling

| Plan | Hours | Modules | Start | Initial end | Status |
|---|---:|---:|---|---|---|
| `PLAN-EMP-1001-ONBOARDING-v1` | 70 | 8 | 2026-11-09 | 2027-01-29 | `change_pending_approval` |
| `PLAN-EMP-2045-PROMOTION-v1` | 62 | 7 | 2026-11-16 | 2027-01-29 | `approved` |
| `PLAN-EMP-3077-POC-v1` | 48 | 6 | 2026-11-02 | 2026-12-25 | `change_pending_approval` |

Mandatory onboarding example:

- 20h completed, 50h remaining.
- `ScheduleChanged` effective 2026-12-14 at 1.5h/week.
- New end: **2027-08-06** (34 weeks from the effective date).
- Completed modules preserved; prerequisites intact; capacity positive; feasible.
- Timeline starts as `PENDING`; L&D approval bumps the plan to version 2.

PoC deadline example:

- 28h completed, 20h remaining.
- `ScheduleChanged` effective 2026-12-07 at 1.5h/week.
- New end: **2027-03-12**, hard deadline 2026-12-28.
- Status: `INFEASIBLE`; required weekly hours **6.67**.
- Options include increasing weekly hours, moving the deadline, descoping/splitting, or escalating the capacity gap.

---

## 3. Implementation map

| Assignment task | Implemented modules | Notes |
|---|---|---|
| 1. CONOPS | `api/app.py`, `ui/app.py`, `docs/01`, `docs/03` | Three journeys, personas, HITL and metrics exposed through UI/API |
| 2. Ingestion and storage | `ingestion/`, `storage/`, `quality/` | Bronze -> Silver -> OLAP/Vector/OLTP; provenance and manifests |
| 3. Quality and privacy | `quality/gates.py`, `quality/service.py`, `governance/rbac.py` | Schema, required fields, PII, conflicts, versions, cycles; masking and RBAC |
| 4. Feature store | `features/definitions.py`, `features/compute.py`, `features/store.py`, `features/fairness.py` | Shared point-in-time compute; DuckDB + Parquet offline; SQLite online; parity and fairness |
| 5. Plans and schedules | `planning/`, `schedule/` | DAG selection, scheduling, rubrics, evaluation, event outbox, timeline diff |
| 6. Versioning and observability | `versioning/`, `observability/`, `orchestration/` | Dataset/rule/plan/timeline versions, plan rollback, failed-event retry, run logs, PSI drift, metrics |
| Demo | `ui/app.py`, `demo/demo_script.md` | Role switch, quality, features, plans, timelines, governance |

---

## 4. Test evidence

`python -m pytest -q` -> **34 passed**.

Coverage areas:

- Quality: valid/malformed counts, quarantine reasons, Silver exclusion, masked preview, Bronze provenance.
- Features: case values, online/offline parity, duplicate prevention, leakage canary, capacity-only leave, fairness availability.
- Plans: demo totals, prerequisites, rubrics, approval, progress cap, evaluation scoring.
- Scheduler: mandatory 6 -> 1.5 example, PoC infeasibility, idempotency, approval versioning, rollback, failed-event retry, rejection.
- RBAC: own/team/all scopes, PII masking, quarantine/audit access.
- Versioning/drift: manifest completeness, plan snapshot integrity, stable baseline, drift detection after a baseline change.
- Integration: pipeline stages and outputs, dashboard/fairness/parity, full API flow, event emission.
- UI: Streamlit `AppTest` run produced no exceptions.

---

## 5. Deliberate deviations and defaults

| Topic | Decision | Reason |
|---|---|---|
| Architecture style | Modular monolith | Keeps the prototype runnable locally while preserving service boundaries |
| Embeddings | Deterministic hashing embedder | Offline, reproducible, no model download |
| LLM | Not required | Core is deterministic; optional local AI is documented but not needed |
| Case 1 event date | 2026-12-14 | Produces the assignment's 2027-08-06 end date at 1.5h/week |
| Case 3 event date | 2026-12-07 | Produces a close approximation to the assignment's ~2027-03-08 learning end |
| Plan approvals in seed | All three plans approved | Lets the demo focus on timeline HITL; Case 1/Case 3 timelines remain pending |
| Fairness | Descriptive gaps with small-cell suppression | No protected-class ground truth in synthetic data; avoids a false statistical claim |
| Auth | Demo actor headers | Production SSO/JWT is out of scope for a local prototype |
| Runtime data | Gitignored | Regenerated deterministically by the seed script |

---

## 6. Open items and limitations

- The P0 ambiguity register in `docs/14-ambiguities-and-open-questions.md` remains open; defaults are documented rather than silently assumed.
- No production identity provider, encryption-at-rest/KMS, retention scheduler or consent workflow. These are designed but not implemented.
- No OCR/PDF parsing pipeline for arbitrary real documents; synthetic documents are already structured text.
- No transformer embedding model or local LLM; the vector index demonstrates retrieval and access control with a deterministic embedder.
- Fairness is descriptive, not an adverse-impact statistical test.
- The dataset is small by design; the design documents the scale-out path to Postgres, object storage, Spark and a managed vector database.
- The workspace is not a git repository, so the manifest records `no-git-repository`.

---

## 7. How to reproduce

```powershell
cd enterprise-ld-ai-platform
python -m pip install -e .
python scripts\seed_synthetic_data.py --force
python -m pytest -q
python -m uvicorn ld_platform.api.app:app --reload --port 8000
streamlit run src\ld_platform\ui\app.py
```

The seed command prints the pipeline summary, plan statuses, timeline IDs and stage results. The UI defaults to the L&D partner role and can switch roles in the sidebar.

---

## 8. Submission readiness

| Requirement | Status |
|---|---|
| Working local prototype | Ready |
| Synthetic data for three cases plus malformed case | Ready |
| Five storage layers | Ready |
| Quality gates and quarantine | Ready |
| Feature store, parity, leakage and fairness evidence | Ready |
| Plan, rubric and schedule engine | Ready |
| Versioning, orchestration and drift | Ready |
| API and UI demo | Ready |
| Automated tests | 34 passing |
| Architecture report content and diagrams | In `docs/` |
| 5-minute demo script | `demo/demo_script.md` |
| <=8 MB submission check | `python scripts\check_submission_size.py` |
