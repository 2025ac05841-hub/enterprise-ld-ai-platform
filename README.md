# L&D Competency, Onboarding and Career Progression Platform

**Repository:** https://github.com/2025ac05841-hub/enterprise-ld-ai-platform

Working local prototype for the BITS Pilani **Architecting AI Systems, Assignment I** use case. The system assesses employees, finds competency gaps, generates prerequisite-aware learning plans, scores rubric-based evaluations, and recalculates timelines when learning capacity or deadlines change.

The core runs with synthetic data and free/local technology: **Python, FastAPI, Streamlit, Pandas, Pydantic, SQLite, DuckDB, ChromaDB and Pytest**. No paid API or external model download is required.

## Verified demo outcomes

| Case | Track | Plan | Progress | Initial end | Event outcome |
|---|---|---|---:|---|---|
| `EMP-1001` Aarav Sharma | Onboarding | 70h, 8 modules | 20h done / 50h left | 2027-01-29 | 1.5h/week from 2026-12-14 -> **2027-08-06**, feasible |
| `EMP-2045` Meera Iyer | Promotion | 62h, 7 modules | 44h done / 18h left | 2027-01-29 | Approved; no pending schedule change |
| `EMP-3077` Rohan Verma | PoC | 48h, 6 modules | 28h done / 20h left | 2026-12-25 | 1.5h/week -> 2027-03-12, **infeasible** against 2026-12-28; escalation options generated |

Data quality evidence from the seeded run: **256 PASS / 12 QUARANTINE**, including PII exposure, feedback conflict, schema-invalid, outdated-version, low-extraction-confidence and prerequisite-cycle cases. Quarantined records are absent from Silver and visible only in the quarantine store.

## Quick start (Windows PowerShell)

```powershell
git clone https://github.com/2025ac05841-hub/enterprise-ld-ai-platform.git
cd enterprise-ld-ai-platform
python -m pip install -e .
python scripts\seed_synthetic_data.py --force
```

Run the API:

```powershell
python -m uvicorn ld_platform.api.app:app --reload --port 8000
```

Run the UI in a second terminal:

```powershell
streamlit run src\ld_platform\ui\app.py
```

Open `http://localhost:8501`. The first UI/API startup also bootstraps the demo if runtime data is empty.

If you prefer not to install the package:

```powershell
$env:PYTHONPATH="src"
python scripts\seed_synthetic_data.py --force
python -m uvicorn ld_platform.api.app:app --reload --port 8000
streamlit run src\ld_platform\ui\app.py
```

Run the tests:

```powershell
python -m pytest -q
```

Current result: **34 passed**.

## Run modes

| Mode | How to run | What it does |
|---|---|---|
| Batch | `python scripts\run_batch.py` | Refreshes features, OLAP, versions and drift from the current Silver data |
| On-demand | UI **Learning Plans**, or `POST /plans/{plan_id}/...` | Generates/approves plans, records progress and evaluations |
| Event-driven | UI **Scheduling**, or `POST /schedules/events` | Emits an idempotent `ScheduleChanged` event, recalculates a pending timeline, shows feasibility and HITL approval |
| Reset | `python scripts\seed_synthetic_data.py --force` | Clears runtime data, reseeds fixtures and rebuilds plans/events/index |

## Architecture

```text
Synthetic sources
  -> Bronze raw JSON + provenance
  -> Quality gates (schema, required fields, PII, conflicts, versions, cycles)
  -> Silver conformed SQLite
  -> DuckDB OLAP dimensions/facts + Parquet offline features
  -> ChromaDB document index (deterministic hashing embeddings)
  -> SQLite OLTP plans/evaluations/timelines/audit/outbox
  -> FastAPI + Streamlit
```

Key controls:

- Five storage layers: Bronze, Silver, DuckDB OLAP, ChromaDB vector store, SQLite OLTP.
- Quality quarantine keeps bad records out of Silver while preserving raw Bronze provenance.
- PII masking and role-based field filtering; no raw resume text is indexed.
- Shared point-in-time feature computation for online and offline paths, with parity checks.
- Leakage guards: plan outcomes, evaluations and post-as-of events are not used in pre-plan features.
- Capacity-only use of leave/shift signals; capability and gap features remain unchanged.
- Prerequisite DAG and rubric selection for every planned module.
- Event outbox with idempotency keys; timeline diffs preserve completed modules and prerequisites.
- HITL approval for plans and schedule changes; append-only audit events.
- Dataset, rule, feature, plan and timeline version manifests; plan rollback to a prior snapshot; PSI drift monitoring against a saved baseline.

## Demo flow (about 5 minutes)

1. Open the **Overview** page. Show the three plans, quality pass rate, feature parity and pending timelines.
2. Open **Employee Assessment** for `EMP-1001`. Show the feature table, competency gaps and offline/online parity.
3. Open **Learning Plans**. Show the 8-module onboarding plan, the 20h completed, the rubric per module, and evaluate a module with the rubric form.
4. Open **Scheduling**. Show the onboarding timeline: 2027-01-29 -> 2027-08-06 at 1.5h/week, 2 completed modules preserved, prerequisites intact. Approve it as L&D.
5. Show the PoC timeline: infeasible against 2026-12-28, required weekly hours 6.67, and the four escalation options.
6. Switch the sidebar role to `employee` and try to open another employee's plan; show the 403/visibility restriction. Switch to `auditor` and show the version manifest and masked audit trail.
7. Open **Data Quality** and **Observability** to show the 12 quarantined records, feature parity and stable drift baseline.

The same flow is documented in `demo/demo_script.md`.

## API highlights

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Runtime and storage status |
| GET | `/dashboard` | Counts, quality, parity, drift, fairness summary |
| GET | `/employees` | RBAC-filtered employee list |
| GET | `/employees/{id}/features` | Online, offline, parity and feature catalogue |
| GET | `/plans` | RBAC-filtered plans |
| GET | `/plans/{plan_id}` | Plan, modules, evaluations and timelines |
| POST | `/plans/{plan_id}/approve` | HITL plan approval |
| POST | `/plans/{plan_id}/progress` | Record module progress |
| POST | `/plans/{plan_id}/evaluate` | Submit rubric scores |
| POST | `/plans/{plan_id}/rollback` | Restore a prior plan snapshot as a new version |
| POST | `/schedules/events` | Emit a `ScheduleChanged` event |
| POST | `/schedules/retry` | Retry failed outbox events |
| GET | `/timelines?approval_status=PENDING` | Pending schedule changes |
| POST | `/timelines/{id}/approve` | Apply a timeline and bump plan version |
| POST | `/timelines/{id}/reject` | Reject a timeline |
| GET | `/quality/summary` | Quality totals and reasons |
| GET | `/quality/quarantine` | RBAC-filtered quarantine records |
| POST | `/documents/search` | Access-controlled local RAG search |
| GET | `/governance/fairness` | Fairness report with small-cell suppression |
| GET | `/observability/drift` | Latest PSI metrics |
| GET | `/versions/manifest` | Dataset/rule/feature/plan/timeline manifest |
| GET | `/audit/events` | Masked or full audit trail by role |

Actor headers:

```text
X-Actor-Id: EMP-7001
X-Actor-Role: lnd_partner
```

Supported roles: `employee`, `manager`, `lnd_partner`, `sme`, `hr`, `auditor`, `data_steward`, `administrator`.

## Synthetic data

- 11 employees, including the three main cases and a malformed case `EMP-4099`.
- 21 active learning modules (24 module rows including retired/cycle fixtures), 22 rubrics, 43 source documents.
- Four source categories: employee/role profiles, learning/rubric catalogues, schedule/workload signals, and ad-hoc documents.
- Malformed variants include schema-invalid records, PII leakage, feedback conflicts, an outdated JD, low-confidence resume extraction and a prerequisite cycle.
- Fixtures are generated deterministically by `src/ld_platform/ingestion/synthetic.py`; runtime data is written under `data/runtime/` and is gitignored.

## Project layout

```text
config/                     Quality, RBAC, fairness, schedule and drift rules
data/runtime/               Generated SQLite, DuckDB, Chroma, Bronze, Parquet, drift baseline
data/synthetic/             Generated synthetic fixture JSON
docs/                       Architecture, RTM, design, ambiguities and implementation report
demo/demo_script.md         5-minute walkthrough
scripts/                    Seed, batch, vector-index and submission-size helpers
src/ld_platform/
  api/                      FastAPI app and request schemas
  features/                 Feature definitions, shared compute, store, fairness
  governance/               RBAC and PII masking
  ingestion/                Synthetic fixtures, seeder, document indexer
  observability/            Metrics and PSI drift
  orchestration/            End-to-end pipeline and run logs
  planning/                 Module selection, scheduler, rubrics, plans/evaluations
  quality/                  Gates and ingestion/quarantine service
  schedule/                 Event outbox and timeline recalculation
  storage/                  Bronze, Silver, OLAP, vector and OLTP adapters
  ui/                       Streamlit app
  versioning/               Dataset/rule/plan/timeline registry
tests/                      Unit and integration tests
```

## Assumptions and limitations

- The assignment's P0 ambiguities are still documented in `docs/14-ambiguities-and-open-questions.md`; the implementation uses explicit defaults (for example, capacity-only leave use and a 10% fairness gap threshold).
- Authentication is a demo actor header, not production SSO/JWT. RBAC and masking are implemented in the service layer.
- The vector index uses a deterministic local hashing embedder, not a transformer embedding model. This keeps the demo offline and reproducible.
- ChromaDB is local and single-node; the design documents the production replacement path.
- Fairness reporting is descriptive with small-cell suppression, not a statistical adverse-impact test.
- Synthetic data is intentionally small. The architecture is designed to scale, but the demo does not run Spark/Postgres/cloud infrastructure.
- The repository is not a git repository yet; `code_git_sha` in the version manifest records `no-git-repository`.

## Documentation

Start with `docs/README.md`, then:

- `docs/02-requirements-traceability-matrix.md` for requirement coverage.
- `docs/03-system-architecture.md` for context/container views and ADRs.
- `docs/05-data-quality-privacy-governance.md` for gates, PII, RBAC and DPDP.
- `docs/06-feature-store-skew-leakage-fairness.md` for feature definitions and guards.
- `docs/07-plan-evaluation-schedule-engine.md` for plan/rubric/schedule logic.
- `docs/15-implementation-report.md` for what was built, verified and left open.
