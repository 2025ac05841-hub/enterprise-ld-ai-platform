# 06 — Feature Engineering, Unified Feature Store, Skew/Leakage & Fairness

**Assignment task:** 4 — Feature Engineering & Unified Feature Store
**Requirements covered:** T4-01 … T4-09, BR-08, NFR-06/14, DR-06/07
**Status:** Architecture baseline; feature formulas and fairness thresholds are proposed and configurable.

---

## 1. Purpose

Define shared feature transformations across onboarding, promotion and PoC tracks; a feature registry/store that serves consistent offline and online values; and explicit safeguards against training-serving skew, data leakage and fairness bias.

The feature store is not just a table of columns. It is a **contract + computation + materialization + validation** system:

- **Contract:** name, entity, dtype, source, formula, as-of policy, freshness, owner.
- **Computation:** one implementation used by batch and online paths.
- **Materialization:** offline snapshots for analysis/backtesting; online values for plan generation.
- **Validation:** parity, leakage, freshness and fairness tests.

---

## 2. Feature store architecture

```mermaid
flowchart LR
    S["Silver conformed tables"] --> T["Shared transformation library"]
    T --> O["Offline snapshots - Parquet/DuckDB"]
    T --> ON["Online values - SQLite"]
    O --> TR["Training / backtesting / analytics"]
    ON --> INF["Plan generation / scoring / UI"]
    T --> REG["Feature registry"]
    REG --> O
    REG --> ON
    O <-->|"parity tests"| ON
    REG --> MON["Freshness / drift / fairness monitoring"]
```

### 2.1 Store components

| Component | Technology | Responsibility |
|---|---|---|
| Transformation library | Python/Pandas | One code path for offline and online computation |
| Offline store | Parquet + DuckDB | Point-in-time feature snapshots for training/backtesting |
| Online store | SQLite | Latest feature values keyed by entity + feature + version |
| Registry | SQLite + YAML/JSON | Definitions, versions, owners, tests, lineage, approvals |
| Materializer | Orchestrator/event listener | Computes and writes snapshots/online values |
| Parity checker | Pytest + scheduled job | Compares offline vs online values for same entity/as-of |
| Monitor | Drift/freshness jobs | Detects stale, missing or drifting features |

### 2.2 Entity keys

| Entity | Key | Feature examples |
|---|---|---|
| Employee | `employee_id` | Tenure, role level, capacity |
| Role | `role_id` + `jd_version` | Required competencies, stack |
| Employee × Role | `employee_id` + `role_id` + `as_of` | Fitment gap, readiness |
| Employee × Assignment | `employee_id` + `assignment_id` | Stack delta, ramp urgency |
| Employee × Week | `employee_id` + `week_start` | Available hours, high-load flag |
| Plan × Module | `plan_id` + `module_id` + `plan_version` | Prerequisite depth, gap coverage |

### 2.3 Time semantics

- All features carry `event_timestamp` (business time) and `computed_at` (processing time).
- Offline joins use **as-of** semantics: latest record with `event_timestamp <= as_of` and `ingested_at <= as_of`.
- Online values are the latest approved values with a freshness/TTL check.
- Late-arriving data triggers a backfill and a parity check; it does not silently rewrite past plans.
- Timezone: store UTC; display Asia/Kolkata; scheduling uses the employee/team calendar.

---

## 3. Shared transformation logic

The same feature definitions are used across tracks. Track-specific behaviour is controlled by configuration, not duplicated code.

| Transformation | Onboarding | Promotion | PoC | Shared? |
|---|---|---|---|---|
| Skill/competency match | JD + resume | Target JD + matrix + evidence | Target stack + current skills | Yes |
| Gap weighting | JD weights | Matrix weights | Stack criticality | Yes |
| Evidence strength | Interview | Appraisal + 360 + projects | Project history + prior PoC | Yes |
| Improvement severity | Interview gaps | Appraisal development areas | Stack delta | Yes |
| Responsibility delta | Week-1 notes vs JD | Target JD vs current JD | Brief vs current assignment | Yes |
| Readiness/urgency | Time to productivity | Promotion cycle | Deadline proximity | Configurable |
| Capacity | Weekly hours | Weekly hours | Weekly hours | Yes |
| Prerequisite order | Catalogue DAG | Catalogue DAG | Catalogue DAG | Yes |

**Rule:** if a transformation is needed in more than one track, it belongs in the shared library and registry. Track-specific thresholds are policy configuration.

---

## 4. Feature catalogue

### 4.1 Employee context features

| Feature | Entity | Type | Source | Formula / logic | Tracks | Fairness note |
|---|---|---|---|---|---|---|
| `emp_tenure_months` | Employee | int | HRMS | Months from joining to as-of | All | Not a performance signal |
| `emp_job_level_ordinal` | Employee | int | HRMS/role | Ordered level mapping | All | Used for target role, not ranking people |
| `emp_job_family` | Employee | category | HRMS | Controlled taxonomy | All | Filter only; not a score |
| `emp_employment_type` | Employee | category | HRMS | Full-time/contract/etc. | All | Not used to reduce plan quality |
| `emp_location_tier` | Employee | category | HRMS | Location classification | All | Not used for capability scoring |
| `emp_shift_type` | Employee | category | HRMS | Shift pattern category | All | **Fairness context only**; excluded from scoring |
| `emp_leave_days_next_30` | Employee | int | HRMS | Approved leave days in next 30 | All | **Capacity only**; never capability |
| `emp_prior_module_count` | Employee | int | LMS | Completed modules count | All | Experience context |

### 4.2 Fitment and gap features

| Feature | Entity | Type | Source | Formula / logic | Tracks |
|---|---|---|---|---|---|
| `jd_required_skill_count` | Role | int | JD/matrix | Count of required competencies | All |
| `resume_skill_match_ratio` | Employee × Role | float 0–1 | Resume/JD | Matched required skills / required skills | Onboarding, PoC |
| `weighted_skill_gap` | Employee × Role | float ≥0 | Resume/JD/matrix | Σ `weight × max(0, required_level − inferred_level)` | All |
| `experience_gap_years` | Employee × Role | float ≥0 | Resume/JD | `max(0, required_min_years − candidate_years)` | Onboarding, Promotion |
| `interview_strength_score` | Employee | float 0–1 | Interview | Weighted normalized positive ratings | Onboarding |
| `interview_improvement_severity` | Employee | float 0–1 | Interview | Weighted severity of improvement areas | Onboarding |
| `week1_responsibility_delta_count` | Employee | int ≥0 | Week-1 notes/JD | Count of `extends` claims not in JD | Onboarding |
| `week1_conflict_count` | Employee | int ≥0 | Week-1 notes/JD | Count of `conflicts` requiring review | Onboarding |
| `appraisal_strength_score` | Employee | float 0–1 | Appraisal | Normalized latest rating | Promotion |
| `appraisal_trend` | Employee | float −1…1 | Appraisal | Slope/Δ across cycles | Promotion |
| `feedback_360_strength_score` | Employee | float 0–1 | 360 | Weighted normalized ratings | Promotion |
| `feedback_360_development_severity` | Employee | float 0–1 | 360 | Weighted development themes | Promotion |
| `feedback_consistency` | Employee | float 0–1 | 360/interview | Agreement across reviewers/sources | All |
| `competency_gap_weighted` | Employee × Role | float ≥0 | Matrix/evidence | Σ `weight × max(0, target − current)` | Promotion, Onboarding |
| `promotion_readiness_gap` | Employee × Role | float 0–1 | Target JD/matrix/evidence | `competency_gap_weighted / total_weight` | Promotion |
| `project_delivery_success_rate` | Employee | float 0–1 | Project history | Successful deliveries / total | Promotion, PoC |
| `evidence_recency_days` | Employee | int | All evidence | Days since most recent relevant evidence | All |
| `evidence_coverage_ratio` | Employee × Role | float 0–1 | All evidence | Required competencies with evidence / required | All |
| `stack_overlap_ratio` | Employee × Assignment | float 0–1 | Current/target stack | `size(current ∩ target) / size(target)` | PoC |
| `stack_delta_count` | Employee × Assignment | int ≥0 | Current/target stack | `size(target − current)` | PoC |
| `stack_delta_critical_count` | Employee × Assignment | int ≥0 | Brief/stack | Critical target technologies missing | PoC |
| `ramp_urgency_score` | Employee × Assignment | float 0–1 | Brief/milestones | Normalized function of days-to-deadline, criticality, delta | PoC |
| `poc_scope_complexity` | Assignment | float 0–1 | Brief | Normalized scope/dependency score | PoC |

### 4.3 Schedule and capacity features

| Feature | Entity | Type | Source | Formula / logic | Tracks |
|---|---|---|---|---|---|
| `weekly_available_learning_hours` | Employee × Week | float 0–40 | HRMS/calendar | Approved availability for week | All |
| `capacity_confidence` | Employee × Week | float 0–1 | Freshness/completeness | Based on feed recency and missing fields | All |
| `high_load_weeks_next_4` | Employee × Week | int 0–4 | Sprint/release/PMO | Weeks with `impact_factor ≥ threshold` | All |
| `next_high_load_window_days` | Employee | int | Calendar/PMO | Days to next high-load window | All |
| `leave_days_next_30` | Employee | int | HRMS | Approved leave days | All |
| `shift_volatility_30d` | Employee | float 0–1 | HRMS shift | Normalized shift changes in 30 days | All |
| `schedule_freshness_hours` | Employee | float ≥0 | Feed metadata | Hours since last schedule update | All |
| `study_capacity_index` | Employee × Week | float 0–1 | Availability | `weekly_hours / reference_hours`, capped at 1 | All |
| `prerequisite_depth` | Module × Plan | int ≥0 | Catalogue DAG | Longest prerequisite path to module | All |
| `plan_slippage_history` | Employee | float | Past plans | `(actual_end − planned_end) / planned_duration` | All |

### 4.4 Learning and outcome features

| Feature | Entity | Type | Source | Formula / logic | Use |
|---|---|---|---|---|---|
| `module_duration_hours` | Module | float | LMS | Catalogue value | Scheduling |
| `module_level` | Module | category | LMS | Beginner/intermediate/advanced | Filtering |
| `module_competency_coverage` | Module × Competency | float 0–1 | LMS | Coverage weight | Selection |
| `prior_completion_rate` | Employee | float 0–1 | LMS | Completed / assigned (past) | Planning context |
| `prior_assessment_avg` | Employee | float 0–1 | LMS (past only) | Average past assessment score | Planning context |
| `post_training_score` | Employee × Module | float | Evaluation | **Label only; never an inference feature** | Evaluation/backtest |
| `promotion_outcome` | Employee | binary | HR | **Label only; never an inference feature** | Backtest only |
| `poc_success` | Employee × Assignment | binary | PMO | **Label only; never an inference feature** | Backtest only |

**Outcome features are physically separated** into a label store and blocked by the feature registry from inference use.

### 4.5 Feature metadata (registry fields)

| Field | Required | Description |
|---|---|---|
| `feature_name` | Yes | Stable snake_case name |
| `feature_version` | Yes | Semantic version |
| `entity` | Yes | Employee/role/assignment/week |
| `dtype` | Yes | int/float/bool/category/string |
| `description` | Yes | Plain-language meaning |
| `source_tables` | Yes | Upstream Silver tables |
| `formula` | Yes | Deterministic definition |
| `as_of_policy` | Yes | Point-in-time rule |
| `freshness_sla` | Yes | Max age |
| `tracks` | Yes | Onboarding/promotion/PoC |
| `owner` | Yes | Accountable person/team |
| `leakage_risk` | Yes | none/low/medium/high + rationale |
| `fairness_sensitivity` | Yes | none/context/excluded |
| `used_in_inference` | Yes | true/false |
| `tests` | Yes | Unit/parity/leakage test IDs |
| `status` | Yes | draft/active/deprecated |
| `approval` | Yes | Approver + date |

---

## 5. Offline/online consistency (anti-skew)

### 5.1 Design

```mermaid
sequenceDiagram
    autonumber
    participant B as "Batch materializer"
    participant L as "Shared transformation library"
    participant O as "Offline store"
    participant ON as "Online store"
    participant P as "Parity checker"
    participant API as "Serving API"
    B->>L: "Compute features as-of T"
    L-->>B: "Feature values + version"
    B->>O: "Write snapshot (entity, as_of, version)"
    API->>L: "Compute online features for entity"
    L-->>API: "Same logic, latest values"
    API->>ON: "Write/read online values"
    P->>O: "Read offline values for sample"
    P->>ON: "Read online values for same entity"
    P->>P: "Compare with tolerance; fail on mismatch"
```

### 5.2 Anti-skew controls

| Control | Implementation |
|---|---|
| Single code path | Offline and online call the same transformation functions |
| Schema contracts | Pydantic/Pandera schemas for inputs/outputs |
| Feature version pinning | Plans record feature versions; serving uses the same version |
| Point-in-time joins | Offline uses as-of joins; online uses latest approved values |
| Parity tests | Deterministic test entities compared offline vs online |
| Feature logging | Online values logged with request ID for later reconciliation |
| Shadow mode | New feature versions run alongside old before activation |
| Freshness checks | Stale online values are rejected or flagged |
| Backfill procedure | Late data triggers recompute + parity check + version note |
| Environment parity | Same Python/Pandas versions; pinned dependencies |
| No ad-hoc SQL in serving | Serving uses registry-approved queries only |

### 5.3 Tolerance policy

- Numeric features: exact match for deterministic values; small tolerance (e.g., 1e-9) for floating-point.
- Categorical/boolean: exact match.
- Time-derived features: compare using the same `as_of` and timezone.
- Any mismatch is a **test failure**, not a warning.

### 5.4 Freshness/TTL

| Feature group | Proposed TTL | On expiry |
|---|---|---|
| Employee context | 30 days | Recompute or flag |
| Fitment/gap | 7 days or on new evidence | Recompute |
| Schedule/capacity | 24 hours or on event | Recompute; fallback if stale |
| Learning catalogue | 7 days or on catalogue event | Refresh |
| Outcome labels | N/A (offline only) | Not served |

---

## 6. Leakage prevention

### 6.1 Leakage risks and controls

| Leakage type | Example | Control |
|---|---|---|
| Future outcome leakage | Using promotion outcome to plan a promotion | Outcome store separated; `used_in_inference=false`; as-of joins |
| Post-training leakage | Using post-training score to select modules | Scores available only after evaluation; blocked at feature layer |
| Temporal leakage | Using a JD version effective after the decision date | Effective-date filters + as-of joins |
| Label leakage | Target-derived feature included | Feature review + leakage canaries |
| Train/test contamination | Same employee in train and test | Group/time-based splits by employee/period |
| Feedback hindsight | 360 collected after promotion used as pre-nomination feature | Event timestamps + cutoff |
| Catalogue hindsight | Module created after plan date used in backtest | `effective_from <= as_of` |
| Schedule hindsight | Future leave used to plan past weeks | As-of schedule snapshots |
| Evaluation leakage | Reviewer score visible to plan generator before evaluation | API/table permission separation |
| Aggregate leakage | Global averages computed with future data | Point-in-time aggregates only |

### 6.2 Temporal split policy (for any future model)

- **Training:** features as-of decision time; labels from a later, known window.
- **Validation:** later period than training; no overlap.
- **Test:** most recent period; held out.
- **Grouping:** by employee to avoid the same person appearing across splits.
- **Backtesting:** replay plans using only data available at that time; compare to outcomes.
- **No random splits** for temporal data unless explicitly justified.

### 6.3 Leakage canaries

| Canary | Expected result |
|---|---|
| Insert a future-dated promotion outcome | Past feature values unchanged |
| Insert a future JD version | Past plan uses prior version |
| Add post-training score for an active plan | Plan generation output unchanged |
| Query features with `as_of` before an evidence date | Evidence excluded |
| Remove all outcome tables | Plan generation still works |
| Replay a plan from its version manifest | Identical modules/dates |
| Move an evaluation date later | No effect on pre-evaluation features |

### 6.4 Feature availability matrix

| Feature | Available before plan? | Available after evaluation? | Inference use |
|---|---|---|---|
| Resume/JD gaps | Yes | Yes | Yes |
| Interview/appraisal/360 | Yes (if collected) | Yes | Yes, with as-of |
| Week-1 notes | Yes (after Week 1) | Yes | Yes, with reconciliation |
| Schedule/capacity | Yes | Yes | Yes |
| Post-training score | No | Yes | **No** |
| Promotion outcome | No | Yes | **No** |
| PoC success | No | Yes | **No** |

---

## 7. Fairness

### 7.1 Fairness framing

The system makes **learning opportunity** recommendations, not employment decisions. Fairness means:

1. Employees with similar gaps receive similar plan quality and coverage, regardless of shift, leave, location, gender, age or other protected attributes.
2. Approved leave and rotational shifts reduce **available hours**, never **capability scores** or **plan quality**.
3. Evaluation rubrics are structured and reviewer-scored, reducing subjective bias.
4. Any model used for prioritisation is evaluated for disparate impact and calibrated across groups.

### 7.2 Protected attributes and proxies

| Attribute | Use | Control |
|---|---|---|
| Gender, age, caste, religion, marital status, disability, pregnancy | **Excluded** from features/scoring | Not collected for modelling; restricted if present in HR data |
| Name, address, email | PII; potential proxy | Redacted/masked before scoring/embedding |
| College/institution prestige | Potential proxy | Not used as a feature |
| Shift type, leave | Capacity context | Used only in availability features; excluded from capability scores |
| Employment type | Context | Not used to reduce plan quality |
| Location | Logistics | Used for scheduling/language, not capability |

### 7.3 Fairness metrics (proposed)

| Metric | Definition | Proposed threshold |
|---|---|---|
| Plan coverage parity | Max−min weighted gap coverage across groups | ≤0.10 |
| Plan quality parity | Max−min SME acceptance/relevance rating across groups | ≤0.10 |
| Schedule feasibility parity | Max−min % of modules schedulable within window | ≤0.10 |
| Evaluation pass-rate parity | Max−min pass rate across groups | ≤0.10 (review if exceeded) |
| Calibration (if model) | Predicted vs observed success by group | Within ±0.05 |
| Selection rate ratio (if ranking) | Min/max selection rate (80% rule analogue) | ≥0.80 |

**Groups:** shift type (day/rotational/night), approved leave in window (yes/no), location tier, employment type, and optionally gender/age **only if legally permitted and necessary for fairness testing**. Small samples require confidence intervals and cautious interpretation.

### 7.4 Bias sources and mitigations

| Source | Risk | Mitigation |
|---|---|---|
| Resume parsing | Name/gender/institution proxies | Redact PII before scoring; skills-only extraction |
| Interview notes | Subjective language, interviewer bias | Structured fields; multiple interviewers; conflict detection |
| Appraisals | Manager bias, recency | Multi-cycle trend; 360 corroboration; human review |
| 360 feedback | Popularity/relationship bias | Structured rubrics; anonymity; consistency checks |
| Shift/leave | Penalising availability | Capacity-only use; fairness parity tests |
| Tech-stack prestige | Over-weighting trendy tools | Competency-based mapping; criticality from brief |
| Catalogue bias | Under-representation of certain roles | Coverage audit; SME review |
| Historical outcomes | Reinforcing past disadvantage | Outcome features excluded; no auto-promotion |

### 7.5 Fairness workflow

1. Define groups and metrics (with HR/legal).
2. Compute baseline fairness report on synthetic data.
3. Review disparities with L&D/HR.
4. Apply mitigation (reweighting, threshold adjustment, human review) if needed.
5. Document decisions and residual risk.
6. Monitor on each catalogue/policy change and quarterly.
7. Provide appeal path for employees.

### 7.6 Fairness report schema

| Field | Description |
|---|---|
| `report_id`, `generated_at` | Identity/time |
| `feature_versions`, `plan_versions` | Reproducibility |
| `groups` | Group definitions and counts |
| `metrics` | Metric, value, threshold, status |
| `disparities` | Group-by-group breakdown |
| `mitigations` | Applied actions |
| `reviewer`, `decision` | Human sign-off |
| `limitations` | Small sample, synthetic data caveat |

---

## 8. Feature lifecycle and governance

```mermaid
flowchart LR
    A["Propose feature"] --> B["Define metadata + formula"]
    B --> C["Unit + leakage tests"]
    C --> D["Offline/online parity"]
    D --> E["Fairness + privacy review"]
    E --> F{"Approve?"}
    F -->|"yes"| G["Activate version"]
    F -->|"no"| H["Revise / reject"]
    G --> I["Materialize + monitor"]
    I --> J{"Drift or issue?"}
    J -->|"yes"| K["Review / deprecate / backfill"]
    J -->|"no"| I
    K --> G
```

### 8.1 Change management

- New feature or formula change = new version.
- Backward-incompatible changes require a migration plan and plan-version impact analysis.
- Deprecated features remain readable for old plans but are not used in new plans.
- Feature owners approve changes; fairness-sensitive features require L&D/HR review.
- Every plan records the feature versions used.

### 8.2 Testing strategy

| Test | Purpose |
|---|---|
| Unit tests | Formula correctness on known inputs |
| Schema tests | Types, ranges, null handling |
| Point-in-time tests | As-of correctness, late data |
| Leakage canaries | Future/outcome data exclusion |
| Parity tests | Offline vs online equality |
| Freshness tests | TTL/staleness behaviour |
| Fairness tests | Group parity within threshold |
| Privacy tests | No PII in features/logs |
| Regression tests | Golden feature snapshots |

---

## 9. Acceptance criteria

- [ ] Feature catalogue covers fitment/gap, schedule/capacity and shared logic for all tracks.
- [ ] Every feature has metadata, formula, source, as-of policy and owner.
- [ ] Offline and online paths use one transformation implementation.
- [ ] Parity tests fail on any mismatch.
- [ ] Outcome features are separated and blocked from inference.
- [ ] As-of joins and temporal splits are specified.
- [ ] Leakage canaries are defined.
- [ ] Fairness groups, metrics and thresholds are proposed and reviewable.
- [ ] Leave/shift affect capacity only.
- [ ] Feature versions are recorded in plans.

---

## 10. Related documents

- Plan generation consumes these features: `07-plan-evaluation-schedule-engine.md`
- Versioning/registry: `08-versioning-orchestration-observability.md`
- Quality/PII: `05-data-quality-privacy-governance.md`
- Schema sources: `11-synthetic-dataset-schema.md`
- Open fairness decisions: `14-ambiguities-and-open-questions.md` (AMB-07)
