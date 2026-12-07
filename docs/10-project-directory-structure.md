# 10 — Project Directory Structure (Planned)

**Status:** Implemented layout. The prototype follows this structure with a smaller modular-monolith footprint; the actual tree is summarised in the root `README.md` and `15-implementation-report.md`. Runtime data is generated under `data/runtime/` and gitignored.

---

## 1. Design goals

- Organise assets **by pipeline stage**, as required by the submission format.
- Keep code, configuration, data, artifacts and docs separate.
- Make the five storage layers and three execution modes obvious.
- Keep tests aligned with risk areas: quality, leakage, fairness, parity, RBAC, E2E.
- Avoid committing large/raw/model files (≤8 MB constraint).
- Support Windows and Linux paths.

---

## 2. Planned repository tree

```text
ld-competency-platform/
├── README.md
├── pyproject.toml
├── requirements.lock
├── .gitignore
├── .env.example
├── Makefile                      # optional convenience targets
│
├── config/
│   ├── settings.yaml             # paths, runtime, feature flags
│   ├── roles.yaml                # RBAC roles/scopes
│   ├── quality_rules.yaml        # gates, mandatory fields, severities
│   ├── fairness.yaml             # groups, metrics, thresholds
│   ├── schedule_policies.yaml    # buffers, calendars, hard/soft deadlines
│   ├── feature_registry.yaml     # seed definitions (or registry DB)
│   ├── rubric_catalogue.yaml     # seed rubrics
│   └── drift_thresholds.yaml
│
├── data/
│   ├── bronze/                   # raw landing (gitignored)
│   ├── silver/                   # conformed Parquet/DuckDB (gitignored)
│   ├── olap/                     # DuckDB warehouse (gitignored)
│   ├── vector/                   # Chroma persistence (gitignored)
│   ├── oltp/                     # SQLite DB (gitignored)
│   ├── features/                 # offline snapshots (gitignored)
│   ├── quarantine/               # isolated records (gitignored)
│   └── synthetic/                # committed small fixtures
│       ├── case1_onboarding/
│       ├── case2_promotion/
│       ├── case3_poc/
│       ├── case4_malformed/
│       └── catalogue/
│
├── src/
│   └── ld_platform/
│       ├── __init__.py
│       ├── main.py               # FastAPI app entry
│       ├── settings.py           # Pydantic settings
│       ├── api/
│       │   ├── routes_ingest.py
│       │   ├── routes_plans.py
│       │   ├── routes_events.py
│       │   ├── routes_quality.py
│       │   ├── routes_features.py
│       │   ├── routes_audit.py
│       │   └── dependencies.py   # auth, RBAC, purpose
│       ├── ingestion/
│       │   ├── batch_connectors.py
│       │   ├── document_api.py
│       │   ├── parsers/          # resume, jd, notes, brief, transcript
│       │   ├── chunking.py
│       │   └── manifests.py
│       ├── quality/
│       │   ├── gates.py          # G0–G10
│       │   ├── validators.py     # schema/business rules
│       │   ├── pii.py            # detection/masking
│       │   ├── quarantine.py
│       │   └── profiling.py
│       ├── storage/
│       │   ├── bronze.py
│       │   ├── silver.py
│       │   ├── olap.py
│       │   ├── vector.py
│       │   ├── oltp.py
│       │   └── registry.py
│       ├── features/
│       │   ├── definitions.py
│       │   ├── transforms.py     # shared offline/online logic
│       │   ├── materialize.py
│       │   ├── online.py
│       │   ├── parity.py
│       │   └── leakage.py
│       ├── planning/
│       │   ├── gaps.py
│       │   ├── retrieval.py
│       │   ├── selection.py
│       │   ├── prerequisites.py  # DAG
│       │   ├── scheduler.py
│       │   ├── rubrics.py
│       │   └── rationale.py
│       ├── schedule/
│       │   ├── events.py
│       │   ├── recalculator.py
│       │   ├── diff.py
│       │   └── feasibility.py
│       ├── evaluation/
│       │   ├── scoring.py
│       │   ├── reviewers.py
│       │   └── signoff.py
│       ├── governance/
│       │   ├── rbac.py
│       │   ├── purpose.py
│       │   ├── consent.py
│       │   ├── retention.py
│       │   └── audit.py
│       ├── orchestration/
│       │   ├── dag.py
│       │   ├── runner.py
│       │   ├── retries.py
│       │   ├── outbox.py
│       │   └── listener.py
│       ├── observability/
│       │   ├── logging.py
│       │   ├── metrics.py
│       │   ├── tracing.py
│       │   └── drift.py
│       ├── versioning/
│       │   ├── manifests.py
│       │   ├── registry.py
│       │   └── rollback.py
│       └── ui/
│           ├── app.py
│           ├── pages/
│           │   ├── quality.py
│           │   ├── plans.py
│           │   ├── timelines.py
│           │   ├── features.py
│           │   ├── drift.py
│           │   └── audit.py
│           └── components.py
│
├── pipelines/
│   ├── batch/
│   │   ├── nightly_ingest.py
│   │   ├── promotion_sweep.py
│   │   └── drift_report.py
│   ├── ondemand/
│   │   ├── week1_plan.py
│   │   ├── promotion_plan.py
│   │   └── poc_plan.py
│   └── events/
│       ├── schedule_change.py
│       ├── leave_approved.py
│       └── deadline_moved.py
│
├── tests/
│   ├── conftest.py
│   ├── fixtures/                 # synthetic records, golden outputs
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   ├── quality/                  # valid vs malformed gates
│   ├── leakage/                  # canaries
│   ├── fairness/                 # parity tests
│   ├── parity/                   # offline vs online
│   ├── rbac/                     # field-level access
│   └── reproducibility/          # replay/rollback
│
├── scripts/
│   ├── seed_synthetic_data.py
│   ├── build_vector_index.py
│   ├── run_batch.py
│   ├── run_demo.py
│   ├── export_report.py
│   └── check_submission_size.py
│
├── artifacts/                    # generated, gitignored except samples
│   ├── plans/
│   ├── timelines/
│   ├── evaluations/
│   ├── reports/
│   ├── logs/
│   └── sample_outputs/           # committed small examples
│
├── demo/
│   ├── demo_script.md
│   ├── demo_data_manifest.json
│   └── screenshots/
│
└── docs/
    ├── README.md
    ├── 00-assignment-review.md
    ├── 01-conops-personas-and-metrics.md
    ├── 02-requirements-traceability-matrix.md
    ├── 03-system-architecture.md
    ├── 04-data-ingestion-and-storage.md
    ├── 05-data-quality-privacy-governance.md
    ├── 06-feature-store-skew-leakage-fairness.md
    ├── 07-plan-evaluation-schedule-engine.md
    ├── 08-versioning-orchestration-observability.md
    ├── 09-technology-stack.md
    ├── 10-project-directory-structure.md
    ├── 11-synthetic-dataset-schema.md
    ├── 12-implementation-roadmap.md
    ├── 13-evaluation-rubric-mapping.md
    └── 14-ambiguities-and-open-questions.md
```

---

## 3. Directory-to-pipeline-stage mapping

| Assignment stage | Directories | Key artefacts |
|---|---|---|
| Ingestion | `src/ld_platform/ingestion/`, `pipelines/batch/`, `pipelines/ondemand/` | Connectors, parsers, manifests |
| Quality gates | `src/ld_platform/quality/`, `tests/quality/` | Gate rules, quarantine, PII |
| Storage | `src/ld_platform/storage/`, `data/{bronze,silver,olap,vector,oltp}/` | Layer repositories |
| Feature store | `src/ld_platform/features/`, `config/feature_registry.yaml` | Transforms, snapshots, parity |
| Plan & evaluation | `src/ld_platform/planning/`, `src/ld_platform/evaluation/` | Plans, rubrics, reviewers |
| Schedule engine | `src/ld_platform/schedule/`, `pipelines/events/` | Recalculation, diff |
| Governance | `src/ld_platform/governance/`, `config/roles.yaml` | RBAC, consent, audit |
| Orchestration | `src/ld_platform/orchestration/`, `pipelines/` | DAG, retries, outbox |
| Observability | `src/ld_platform/observability/`, `artifacts/logs/` | Logs, metrics, drift |
| Versioning | `src/ld_platform/versioning/`, `config/` | Manifests, registry, rollback |
| UI/demo | `src/ld_platform/ui/`, `demo/` | Streamlit screens, script |

---

## 4. Naming and coding conventions (planned)

| Element | Convention | Example |
|---|---|---|
| Python modules | snake_case | `quality/gates.py` |
| Classes | PascalCase | `QuarantineService` |
| Functions | snake_case | `recalculate_timeline` |
| Constants | UPPER_SNAKE | `MAX_RETRIES` |
| Business IDs | Prefix + number | `EMP-1001`, `JD-045`, `MOD-JAVA-101`, `PLAN-1001` |
| Event types | PascalCase | `ScheduleChanged` |
| Feature names | snake_case, unit-suffixed where useful | `weekly_available_learning_hours` |
| Config | YAML, versioned | `quality_rules.yaml` |
| Tests | `test_<behaviour>.py` | `test_prerequisite_invariant.py` |
| Artifacts | `<type>_<id>_v<n>.<ext>` | `plan_PLAN-1001_v2.json` |

---

## 5. Configuration and secrets

| Item | Approach |
|---|---|
| Paths | `config/settings.yaml` + env overrides |
| Roles/scopes | `config/roles.yaml` |
| Quality thresholds | `config/quality_rules.yaml` |
| Fairness groups/thresholds | `config/fairness.yaml` |
| Schedule buffers/calendars | `config/schedule_policies.yaml` |
| Drift thresholds | `config/drift_thresholds.yaml` |
| Secrets | `.env` (gitignored); none required for core demo |
| Demo auth | Local tokens/users in a demo config, clearly labelled |
| Environment | Python 3.10+, pinned dependencies |

**Rule:** no secrets, real PII, or production credentials in the repository.

---

## 6. Data and artifact hygiene

| Path | Committed? | Reason |
|---|---|---|
| `data/synthetic/` | Yes (small fixtures) | Reproducible demo |
| `data/{bronze,silver,olap,vector,oltp}/` | No | Generated/large |
| `artifacts/{plans,timelines,logs}/` | No (except samples) | Generated |
| `artifacts/sample_outputs/` | Yes (small) | Report/demo evidence |
| `demo/screenshots/` | Yes (small) | Report/demo |
| Model weights | No | Size/licence |
| Chroma persistence | No | Rebuildable |
| `.env` | No | Secrets |
| `__pycache__`, `.pytest_cache`, `.ruff_cache` | No | Noise |

`.gitignore` will cover data, caches, artifacts (except samples), models and secrets.

---

## 7. Packaging for ≤8 MB / Drive link

### 7.1 In the bundle

- Source code (`src/`, `pipelines/`, `scripts/`).
- Config (`config/`).
- Small synthetic fixtures (`data/synthetic/`, `tests/fixtures/`).
- Docs (`docs/`) and report PDF.
- Demo script/screenshots.
- Sample outputs (plans, diffs, logs).
- `pyproject.toml`, lock file, README.

### 7.2 Excluded / linked

- Embedding model weights.
- Chroma persistence and generated indexes.
- Large raw/Parquet files.
- Full logs (include excerpts).
- Demo video (link if >8 MB).

### 7.3 Size check

- `scripts/check_submission_size.py` (planned) walks the bundle and fails if >8 MB.
- If exceeded, upload to Google Drive and include access instructions for professors/learning facilitators, as the assignment allows.

---

## 8. Test directory mapping

| Test area | Directory | What it proves |
|---|---|---|
| Unit | `tests/unit/` | Formulas, DAG, diff, masking |
| Integration | `tests/integration/` | Storage + API + orchestration |
| E2E | `tests/e2e/` | Three tracks + malformed case |
| Quality | `tests/quality/` | Pass/quarantine/fallback |
| Leakage | `tests/leakage/` | Future/outcome exclusion |
| Fairness | `tests/fairness/` | Parity thresholds |
| Parity | `tests/parity/` | Offline/online equality |
| RBAC | `tests/rbac/` | Field/role restrictions |
| Reproducibility | `tests/reproducibility/` | Replay/rollback |

---

## 9. Acceptance criteria

- [ ] Tree maps every assignment stage to a directory.
- [ ] Data, code, config, docs and artifacts are separated.
- [ ] Large files are excluded and packaging rules defined.
- [ ] Tests cover quality, leakage, fairness, parity, RBAC and reproducibility.
- [ ] Naming/config conventions are explicit.
- [ ] No code or data directories are created during architecture phase.

---

## 10. Related documents

- Stack: `09-technology-stack.md`
- Roadmap: `12-implementation-roadmap.md`
- Dataset schemas: `11-synthetic-dataset-schema.md`
- Submission checklist: `13-evaluation-rubric-mapping.md`
