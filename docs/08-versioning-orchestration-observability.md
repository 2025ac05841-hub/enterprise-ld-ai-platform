# 08 — Versioning, Orchestration, Observability & Drift Monitoring

**Assignment task:** 6 — Versioning, Observability & Pipeline Orchestration
**Requirements covered:** T6-01 … T6-11, NFR-03/06/09/10, DR-02
**Status:** Architecture baseline. No orchestration code implemented.

---

## 1. Purpose

Make every dataset, feature definition, rule/prompt, generated plan and timeline **reproducible, auditable and rollback-capable**; automate the end-to-end workflow with stage-level logging and failure handling; and define monitoring and continual-learning triggers for data, concept, catalogue and schedule drift.

---

## 2. Versioning model

### 2.1 Versioned artefacts

| Artefact | ID scheme (proposed) | Version scheme | Stored in | Required for reproducibility |
|---|---|---|---|---|
| Raw dataset snapshot | `ds_raw_<source>_<date>` | Date + checksum | Bronze manifest | Yes |
| Silver dataset | `ds_silver_<date>` | Date + schema hash | DuckDB/Parquet manifest | Yes |
| OLAP snapshot | `ds_olap_<date>` | Date + build ID | DuckDB manifest | Yes |
| Vector index | `idx_<collection>_<date>` | Date + embedding model | Chroma metadata | Yes |
| Feature definition | `feat_<name>` | Semver | Feature registry | Yes |
| Feature snapshot | `fs_<date>_<run>` | Run ID | Offline store | Yes |
| Rule/scoring policy | `rule_<domain>` | Semver | Rule registry | Yes |
| Prompt/template | `prompt_<name>` | Semver | Prompt registry | Yes |
| Model (if any) | `model_<name>` | Semver + hash | Model registry | Yes |
| Rubric | `rubric_<module>` | Semver | Catalogue | Yes |
| Plan | `plan_<employee>_<track>` | Integer | OLTP | Yes |
| Timeline | `timeline_<plan>` | Integer | OLTP | Yes |
| Config/policy | `cfg_<name>` | Semver | Config registry | Yes |
| Code | Git commit | SHA | Repository | Yes |
| Environment | Lock file hash | Hash | Run manifest | Yes |

### 2.2 Version manifest

Every plan/timeline records a manifest:

| Field | Description |
|---|---|
| `run_id` | Orchestration run |
| `correlation_id` | End-to-end trace |
| `code_git_sha` | Code version |
| `environment_hash` | Dependency lock hash |
| `dataset_versions` | Raw/Silver/OLAP snapshots |
| `schema_versions` | Input contracts |
| `feature_versions` | Features used |
| `rule_versions` | Scoring/scheduling policies |
| `prompt_versions` | Templates used |
| `catalogue_version` | Modules/prerequisites/rubrics |
| `model_versions` | Any models/embeddings |
| `plan_version` | Generated plan |
| `timeline_version` | Generated timeline |
| `approval_ids` | Human approvals |
| `created_at` | Timestamp |
| `created_by` | Actor/service |

### 2.3 Version lineage

```mermaid
flowchart LR
    A["Source snapshot vX"] --> B["Bronze batch vX"]
    B --> C["Silver dataset vY"]
    C --> D["Feature snapshot vZ"]
    C --> E["Vector index vZ"]
    D --> F["Plan v1"]
    E --> F
    F --> G["Timeline v1"]
    G --> H["Timeline v2 (event)"]
    F --> I["Evaluation v1"]
    H --> I
    J["Rule/feature/config versions"] --> F
    K["Human approvals"] --> G
    K --> H
```

### 2.4 Reproducibility

- A plan can be regenerated from its manifest: same inputs, same versions, same seeds, same policy.
- Deterministic ordering and tie-breaks (module priority, prerequisite depth, module ID).
- No wall-clock-dependent logic except explicit `as_of`/`effective_from`.
- Random seeds fixed and recorded (if any sampling).
- Environment lock file pinned.
- Golden-file regression tests for sample plans/timelines.
- Replay mode: run against historical snapshots without side effects.

### 2.5 Rollback

| Artefact | Rollback action | Impact analysis |
|---|---|---|
| Dataset snapshot | Point active dataset pointer to prior snapshot | Rebuild downstream features/plans |
| Feature version | Revert active version; plans keep their recorded version | New plans use prior version; old plans unchanged |
| Rule/policy | Revert version; re-generate affected drafts | Re-approval required |
| Model | Revert model pointer; shadow test | Re-evaluate outputs |
| Plan | Supersede with prior approved version (new version, not delete) | Notify approvers/employee |
| Timeline | Activate prior version with reason | Preserve audit; notify |
| Catalogue | Revert module/rubric version | Re-validate active plans |
| Config | Revert config version | Re-run tests |

**Rules:** rollback never deletes history; it creates a new version/pointer change with audit. Rollback of a plan/timeline requires human approval.

---

## 3. Orchestration

### 3.1 End-to-end DAG

```mermaid
flowchart LR
    A["1 Acquire sources"] --> B["2 Land Bronze"]
    B --> C["3 Quality + privacy gates"]
    C -->|"pass"| D["4 Build Silver"]
    C -->|"fail"| Q["Quarantine + alert"]
    D --> E["5 Refresh OLAP"]
    D --> F["6 Refresh vector index"]
    D --> G["7 Materialize features"]
    G --> H["8 Generate plans / promotion sweep"]
    F --> H
    H --> I["9 Attach evaluations"]
    I --> J["10 Route for approval"]
    J -->|"approved"| K["11 Publish to OLTP"]
    K --> L["12 Schedule listener"]
    L --> M["13 Timeline versions + diff"]
    M --> N["14 Notify + audit"]
    E --> O["15 Metrics + drift"]
    N --> O
```

### 3.2 Execution modes

| Mode | Orchestration | Trigger | Example |
|---|---|---|---|
| Batch | Scheduler runs DAG stages 1–11 | Cron/nightly/quarterly | Pre-joining prep, promotion sweep |
| On-demand | API orchestrates a scoped subset (validate → features → plan → approval) | User request | Week-1 plan, PoC tagging |
| Event-driven | Listener handles event → schedule engine → diff → approval | Event/outbox | Leave/release/deadline change |

### 3.3 Stage contract

Every stage implements:

| Element | Requirement |
|---|---|
| Input contract | Versioned schema |
| Output contract | Versioned schema |
| Idempotency key | Deterministic for retries |
| Validation | Pre/post checks |
| Logging | Structured stage log |
| Metrics | Rows in/out, duration, errors |
| Failure behaviour | Retry/dead-letter/quarantine |
| Lineage | Input/output versions recorded |

### 3.4 Stage-level logging and failure handling

| Failure type | Behaviour |
|---|---|
| Transient (network, lock, timeout) | Retry 3× with exponential backoff + jitter |
| Permanent (schema, auth, referential) | Fail stage; dead-letter; alert; no partial publish |
| Partial batch | Per-record success/quarantine; stage succeeds with counts |
| Downstream dependency failure | Stop downstream; mark blocked; resume from checkpoint |
| Duplicate run | Idempotency check; skip or resume |
| Approval timeout | Reminder/escalation; plan remains draft; never auto-approve |
| Event duplicate | Deduplicate by idempotency key |
| Event out of order | Apply by `occurred_at`; stale events flagged |
| Storage full | Stop writes; alert; retention cleanup |

**No silent failures:** every failed stage produces a log, metric and alert; downstream stages do not consume incomplete outputs.

### 3.5 Run manifest and execution log

**Run manifest fields:** `run_id`, `mode`, `trigger`, `started_at`, `finished_at`, `status`, `stages[]`, `input_versions`, `output_versions`, `row_counts`, `error_count`, `quarantine_count`, `code_git_sha`, `environment_hash`, `correlation_id`.

**Stage log fields:** `run_id`, `stage`, `attempt`, `status`, `started_at`, `finished_at`, `duration_ms`, `rows_in`, `rows_out`, `quarantine_count`, `error_code`, `message` (redacted), `correlation_id`.

**Illustrative execution log:**

| Run | Stage | Attempt | Status | Rows in | Rows out | Quarantine | Duration |
|---|---|---|---:|---:|---:|---:|---:|
| RUN-20261206-01 | acquire_hrms | 1 | success | 120 | 120 | 0 | 1.2 s |
| RUN-20261206-01 | validate_profiles | 1 | success | 120 | 117 | 3 | 0.8 s |
| RUN-20261206-01 | build_silver | 1 | success | 117 | 117 | 0 | 2.1 s |
| RUN-20261206-01 | refresh_vector | 1 | success | 48 docs | 312 chunks | 0 | 6.4 s |
| RUN-20261206-01 | materialize_features | 1 | success | 117 | 117 | 0 | 1.9 s |
| RUN-20261206-01 | generate_plans | 1 | success | 12 | 12 | 0 | 3.7 s |
| RUN-20261206-01 | publish_plans | 1 | blocked | 12 | 0 | 0 | 0.1 s |
| RUN-20261206-01 | approval_gate | — | pending | 12 | 0 | 0 | — |

The `publish_plans` stage is blocked by design until human approval; this demonstrates the HITL guardrail.

### 3.6 Scheduler

- Batch schedule in configuration (cron-like).
- Manual trigger via API/CLI for demo.
- Single-flight lock per job to prevent overlap.
- Checkpoint/resume for long jobs.
- Run history retained for audit.

---

## 4. Observability

### 4.1 Pillars

| Pillar | Implementation | Key fields |
|---|---|---|
| Logs | Structured JSON, redacted | timestamp, level, service, run_id, stage, correlation_id, message, error_code |
| Metrics | SQLite metrics tables / optional Prometheus | counts, latency, error rate, quality, drift |
| Traces | Correlation/causation IDs across API, stages, events | trace_id, span_id, parent_span_id |
| Audit | Append-only hash-chained events | actor, action, entity, before/after hash, purpose |
| Dashboards | Streamlit views | pipeline health, quality, plans, timelines, drift, fairness |

### 4.2 Key metrics

| Category | Metrics |
|---|---|
| Pipeline | Run success rate, stage duration, rows in/out, retries, dead-letters |
| Quality | Gate pass rate, quarantine rate, reason codes, MTTR |
| Plans | Generation latency, approval rate, gap coverage, prerequisite violations |
| Schedule | Recalculation latency, diff count, infeasibility escalations, slippage |
| Evaluation | Completion rate, pass rate, reviewer turnaround, appeals |
| Features | Freshness, missingness, parity mismatches, drift |
| Fairness | Parity gaps by group |
| Security | Access denials, PII incidents, export events |
| System | CPU/memory/disk, SQLite lock waits, DuckDB query times |

### 4.3 Alerting (proposed)

| Alert | Threshold | Severity |
|---|---|---|
| Pipeline run failed | Any stage failure | High |
| Quarantine spike | >5% of batch | High |
| PII exposure detected | Any | Critical |
| RBAC violation | Any successful unauthorized access | Critical |
| Offline/online mismatch | Any | High |
| Feature freshness breach | >TTL | Medium |
| Schedule recalculation p95 | >5 s API / >60 s E2E | Medium |
| Hard deadline infeasible | Any | High |
| Drift threshold exceeded | PSI >0.25 / KS p<0.05 | Medium/High |
| Fairness parity gap | >0.10 | High |
| Disk usage | >80% | Medium |

### 4.4 Dashboard views

1. **Pipeline health:** last runs, stage status, retries, quarantine.
2. **Quality:** gate pass/fail, reason codes, malformed case demo.
3. **Plans:** drafts, approvals, gap coverage, rubric coverage.
4. **Timelines:** versions, diffs, hard-deadline risks.
5. **Features:** freshness, parity, drift.
6. **Fairness:** parity metrics by group.
7. **Audit:** access/decision trail.

---

## 5. Drift monitoring

### 5.1 Drift types

| Drift type | What changes | Examples | Detection |
|---|---|---|---|
| **Data drift** | Input distributions | New tech stacks, changed resume formats, new locations | PSI, KS, chi-square, embedding centroid distance, missingness |
| **Concept drift** | Input→outcome relationship | Promotion bar changes, skill-lift patterns, plan acceptance | Outcome monitoring, error/acceptance trends |
| **Catalogue drift** | Modules/JDs/rubrics | New JD versions, retired modules, new PoC platforms | Version diffs, effective-date changes, embedding drift |
| **Schedule drift** | Capacity/availability | Recurring release crunches, chronic slippage | Slippage rate, capacity variance, event frequency |
| **Evaluation drift** | Rubric scoring | Reviewer leniency, rubric ambiguity | Score distributions, inter-rater agreement |
| **Fairness drift** | Group parity | Shift/leave disparities | Parity metrics over time |

### 5.2 Metrics and thresholds (proposed)

| Metric | Use | Stable | Monitor | Alert |
|---|---|---|---|---|
| PSI (numeric) | Feature distribution shift | <0.10 | 0.10–0.25 | >0.25 |
| KS test | Numeric distribution | p>0.05 | p 0.01–0.05 | p<0.01 |
| Chi-square | Categorical distribution | p>0.05 | p 0.01–0.05 | p<0.01 |
| Embedding centroid distance | JD/catalogue semantic drift | < baseline + 2σ | 2–3σ | >3σ |
| Missingness delta | Data quality drift | <2% | 2–5% | >5% |
| Plan acceptance drop | Concept/quality drift | <5% | 5–10% | >10% |
| Skill-lift drop | Outcome drift | <5% | 5–10% | >10% |
| Schedule slippage | Process drift | <10% | 10–20% | >20% |
| Fairness parity gap | Equity drift | ≤0.05 | 0.05–0.10 | >0.10 |

Thresholds are configurable and require L&D/HR approval.

### 5.3 Continual-learning triggers

| Trigger | Condition | Response |
|---|---|---|
| JD/catalogue change | New active JD version or >10% module changes | Re-index; re-validate mappings; review affected plans |
| Promotion bar change | Competency matrix version change | Recompute readiness; notify L&D |
| New tech stack/PoC | New target stack appears in briefs | Add modules; review retrieval coverage |
| Recurring schedule slippage | >20% plans slip for 2 cycles | Review capacity assumptions and plan buffers |
| Skill-lift decline | >10% drop vs baseline | Review module quality/rubrics; SME review |
| Plan acceptance decline | >10% drop | Review retrieval/scoring; gather feedback |
| Fairness breach | Parity gap >0.10 | Freeze affected scoring; review; mitigate |
| Data quality degradation | Quarantine >5% or missingness >5% | Fix source; pause affected plans |
| Embedding drift | Centroid distance >3σ | Re-embed/re-index; review model |
| Evaluation disagreement | Low inter-rater agreement | Clarify rubric; retrain reviewers |

**Continual learning posture:** triggers initiate **human review**, not automatic retraining. Any model/rule change goes through versioning, testing, shadow mode and approval. No training on employee data without consent and purpose approval.

### 5.4 Drift response playbook

```mermaid
flowchart TD
    A["Metric breach"] --> B["Alert + open review"]
    B --> C["Diagnose: data, catalogue, concept, schedule, fairness"]
    C --> D{"Root cause confirmed?"}
    D -->|"no"| E["Monitor / adjust threshold"]
    D -->|"yes"| F["Choose response: fix data, update rules, re-index, retrain, pause"]
    F --> G["Validate offline + shadow"]
    G --> H{"Human approval"}
    H -->|"approved"| I["Versioned deploy"]
    H -->|"rejected"| J["Revise / keep current"]
    I --> K["Monitor outcome"]
    K --> A
```

### 5.5 Drift report schema

| Field | Description |
|---|---|
| `report_id`, `generated_at` | Identity/time |
| `window` | Comparison period |
| `feature_versions`, `catalogue_version` | Versions compared |
| `metrics` | Metric, value, threshold, status |
| `affected_segments` | Groups/roles/regions |
| `root_cause` | Diagnosis |
| `recommended_action` | Fix/update/retrain/pause |
| `reviewer`, `decision` | Human sign-off |
| `linked_changes` | Versions/PRs/rules |

---

## 6. Failure and recovery matrix

| Scenario | Detection | Recovery | Evidence |
|---|---|---|---|
| Batch fails mid-stage | Stage error | Resume from checkpoint; idempotent | Run log |
| Duplicate event | Idempotency key | Skip; log duplicate | Event log |
| Out-of-order event | `occurred_at` check | Recompute from event date; flag stale | Timeline version |
| Approval missing | SLA timer | Remind/escalate; plan stays draft | Approval log |
| Feature mismatch | Parity test | Block serving; investigate | Test report |
| Drift alert | Threshold | Review playbook; no auto-change | Drift report |
| Corrupt vector index | Query/health check | Rebuild from Silver | Index manifest |
| SQLite lock | Timeout metric | Retry/queue; WAL tuning | Metrics |
| Disk full | Disk metric | Retention cleanup; alert | Ops log |
| PII leak | Scan/alert | Contain; redact; incident process | Incident record |
| Rollback needed | Human decision | Version pointer revert + audit | Rollback record |

---

## 7. Acceptance criteria

- [ ] Dataset, feature, rule/prompt, plan and timeline versions are defined.
- [ ] Every plan records a reproducibility manifest.
- [ ] Rollback procedures exist for each artefact without deleting history.
- [ ] Batch/on-demand/event orchestration is defined end-to-end.
- [ ] Stage-level logging, retries and dead-letter handling are specified.
- [ ] Human approval blocks publication; no auto-approval.
- [ ] Data, concept, catalogue, schedule and fairness drift are monitored.
- [ ] Continual-learning triggers require human review.
- [ ] Execution logs and drift reports are auditable.
- [ ] No paid/external API is required.

---

## 8. Related documents

- Plan/timeline versions: `07-plan-evaluation-schedule-engine.md`
- Feature registry: `06-feature-store-skew-leakage-fairness.md`
- Quality/audit: `05-data-quality-privacy-governance.md`
- Stack choices: `09-technology-stack.md`
- Open drift/retention questions: `14-ambiguities-and-open-questions.md`
