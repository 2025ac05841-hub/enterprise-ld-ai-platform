# 11 — Synthetic Dataset Schema (Cases 1–4)

**Purpose:** Define a realistic, internally consistent synthetic dataset covering onboarding, promotion, PoC/assignment and malformed records, with schemas for ingestion, storage, features and outputs.
**Status:** Schema design only; no data files generated yet. All names, IDs and identifiers are fictitious.

---

## 1. Design principles

1. **Fictitious but realistic:** Indian enterprise context, plausible roles, stacks, modules and dates.
2. **Four cases:** onboarding, promotion, PoC, malformed.
3. **Internal consistency:** IDs, dates, versions, prerequisites and scores align across records.
4. **Edge-case coverage:** missing versions, PII, conflicts, stale feeds, cycles, duplicates.
5. **Small enough for demo:** tens of records, not thousands.
6. **Deterministic generation:** fixed seeds so outputs are reproducible.
7. **No real PII:** `example.com` emails, reserved-style phone numbers, clearly fake identifiers.
8. **Versioned:** every JD, rubric, module and plan has a version/effective date.

---

## 2. Case narratives

| Case | Employee | Track | Scenario | Key evidence | Expected output |
|---|---|---|---|---|---|
| 1 | `EMP-1001` Aarav Sharma | Onboarding | New hire, Associate Software Engineer, Payments, joins 2026-11-02 | Resume (Python/Flask/SQL), interview (strong problem solving; Java/Spring/Kafka gaps), JD v3, Week-1 notes (legacy gateway handoff, release freeze, stakeholder sync) | 8-module onboarding plan, 70 h, 12 weeks at 6 h/week; recalculation to 1.5 h/week |
| 2 | `EMP-2045` Meera Iyer | Promotion | Senior Engineer → Technical Lead | Target JD v4, competency matrix, 2024/2025 appraisals, 3 projects, 360/mentor feedback | 7-module development plan, 62 h, ~11 weeks; no auto-promotion |
| 3 | `EMP-3077` Rohan Verma | PoC / temporary assignment | Data Engineer on 8-week Azure Databricks PoC | Current GCP/Python/Airflow stack; target ADF/Databricks/Synapse/Power BI; brief with demo 2026-12-28 | 6-module core plan, 48 h, 8 weeks; infeasible after capacity drop → escalation |
| 4 | `EMP-4099` Malformed Demo | Malformed | Intentionally defective records to prove quality gates | Missing JD version, exposed PII, contradictory appraisal/interview, missing schedule feed, outdated rubric, prerequisite cycle, invalid dates, duplicate identity | Quarantine/fallback outcomes per gate |

---

## 3. Entity-relationship overview

```mermaid
erDiagram
    EMPLOYEE ||--o{ RESUME : has
    EMPLOYEE ||--o{ INTERVIEW_FEEDBACK : receives
    EMPLOYEE ||--o{ WEEK1_NOTE : generates
    EMPLOYEE ||--o{ APPRAISAL : receives
    EMPLOYEE ||--o{ FEEDBACK_360 : receives
    EMPLOYEE ||--o{ PROJECT_HISTORY : delivers
    EMPLOYEE ||--o{ PLAN : assigned
    EMPLOYEE }o--|| ROLE : holds
    ROLE ||--o{ JOB_DESCRIPTION : described_by
    ROLE ||--o{ COMPETENCY_REQUIREMENT : requires
    COMPETENCY ||--o{ COMPETENCY_REQUIREMENT : used_in
    JOB_DESCRIPTION ||--o{ COMPETENCY_REQUIREMENT : specifies
    PLAN ||--o{ PLAN_MODULE : contains
    PLAN ||--o{ TIMELINE_VERSION : versioned_as
    PLAN ||--o{ EVALUATION : evaluated_by
    LEARNING_MODULE ||--o{ PLAN_MODULE : included_in
    LEARNING_MODULE ||--o{ MODULE_PREREQUISITE : requires
    LEARNING_MODULE ||--o{ RUBRIC_TEMPLATE : assessed_by
    RUBRIC_TEMPLATE ||--o{ RUBRIC_CRITERION : has
    ASSIGNMENT ||--o{ ASSIGNMENT_MILESTONE : has
    ASSIGNMENT ||--o{ PLAN : triggers
    EMPLOYEE ||--o{ ASSIGNMENT : assigned_to
    EMPLOYEE ||--o{ SCHEDULE_SIGNAL : affected_by
    TIMELINE_VERSION ||--o{ SCHEDULE_SIGNAL : recalculated_by
    PLAN ||--o{ APPROVAL : requires
    EMPLOYEE ||--o{ QUARANTINE_RECORD : may_refer
    EMPLOYEE ||--o{ AUDIT_EVENT : actor
```

---

## 4. Core source entity schemas

### 4.1 `employee`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `employee_id` | string | PK, `^EMP-[0-9]{4}$` | Business key |
| `full_name` | string | required | PII |
| `work_email` | string | required, `@example.com` | PII |
| `phone` | string | optional | PII; fake |
| `date_of_birth` | date | optional | PII; not used in features |
| `gender` | enum | optional | Sensitive; excluded from features |
| `location` | string | required | City |
| `timezone` | string | required | `Asia/Kolkata` |
| `department` | string | required | e.g., Engineering |
| `job_family` | string | required | e.g., Software Engineering |
| `job_level` | string | required | L1–L6 |
| `current_role_id` | string | FK role | Current role |
| `manager_id` | string | FK employee | Required for approval |
| `employment_type` | enum | full_time/contract/intern | Context |
| `joining_date` | date | required | |
| `status` | enum | active/on_leave/exited | |
| `shift_pattern_id` | string | optional | Fairness context only |
| `consent_flags` | JSON | required | Purpose-specific |
| `source_system` | string | required | HRMS |
| `source_record_id` | string | required | |
| `ingested_at` | timestamp | required | |
| `record_version` | int | ≥1 | |

### 4.2 `role` and `job_description`

| `role` field | Type | Constraints |
|---|---|---|
| `role_id` | string | PK, `ROLE-...` |
| `title` | string | required |
| `job_family` | string | required |
| `level` | string | L1–L6 |
| `status` | enum | active/archived |

| `job_description` field | Type | Constraints |
|---|---|---|
| `jd_id` | string | PK |
| `role_id` | string | FK role |
| `title` | string | required |
| `version` | string | semver; **required** |
| `effective_from` | date | required |
| `effective_to` | date | nullable; > from |
| `status` | enum | active/superseded/draft |
| `owner` | string | required |
| `document_uri` | string | required |
| `text` | text | required |
| `competencies` | JSON | required |
| `checksum` | string | required |

### 4.3 `competency` and `competency_requirement`

| Field | Type | Constraints |
|---|---|---|
| `competency_id` | string | PK |
| `name` | string | required |
| `category` | enum | technical/behavioural/domain |
| `level_descriptions` | JSON | levels 1–5 |

| Requirement field | Type | Constraints |
|---|---|---|
| `matrix_id` | string | PK part |
| `role_id` | string | FK role |
| `competency_id` | string | FK competency |
| `required_level` | int | 1–5 |
| `weight` | float | 0–1; matrix weights sum to 1 |
| `version` | string | semver |
| `effective_from` | date | required |

### 4.4 `resume`

| Field | Type | Constraints |
|---|---|---|
| `resume_id` | string | PK |
| `employee_id` | string | FK employee |
| `document_id` | string | FK document |
| `source_file` | string | PDF/DOCX |
| `parsed_text` | text | extracted |
| `parsed_json` | JSON | skills, experience, education, certifications |
| `years_experience` | float | ≥0 |
| `extraction_confidence` | float | 0–1 |
| `checksum` | string | required |
| `ingested_at` | timestamp | required |

### 4.5 `interview_feedback`

| Field | Type | Constraints |
|---|---|---|
| `feedback_id` | string | PK |
| `employee_id` | string | FK |
| `interview_id` | string | required |
| `round` | string | required |
| `interviewer_role` | string | required |
| `overall_recommendation` | enum | strong_hire/hire/no_hire/strong_no_hire |
| `strengths` | array | required |
| `improvement_areas` | array | required |
| `ratings` | JSON | technical/communication/problem_solving 1–5 |
| `comments` | text | restricted |
| `submitted_at` | timestamp | required |

### 4.6 `week1_note`

| Field | Type | Constraints |
|---|---|---|
| `note_id` | string | PK |
| `employee_id` | string | FK |
| `author_role` | string | manager/peer/onboarding_buddy |
| `observed_date` | date | within first 4 weeks |
| `category` | enum | handoff/tool_quirk/stakeholder/process/access/environment |
| `note_text` | text | restricted |
| `linked_jd_id` | string | FK JD (optional) |
| `reconciliation_status` | enum | aligned/extends/conflicts/unreviewed |
| `confidence` | float | 0–1 |
| `provenance` | string | source |

### 4.7 `appraisal` and `feedback_360`

| `appraisal` field | Type | Constraints |
|---|---|---|
| `appraisal_id` | string | PK |
| `employee_id` | string | FK |
| `cycle` | string | e.g., FY2025 |
| `reviewer_id` | string | FK employee |
| `ratings` | JSON | dimensions 1–5 |
| `summary` | text | restricted |
| `promotion_recommendation` | enum | yes/no/not_applicable |
| `effective_date` | date | required |

| `feedback_360` field | Type | Constraints |
|---|---|---|
| `feedback_id` | string | PK |
| `employee_id` | string | FK |
| `reviewer_type` | enum | peer/manager/subordinate/mentor |
| `relationship` | string | required |
| `ratings` | JSON | dimensions 1–5 |
| `strengths` | array | |
| `development_areas` | array | |
| `comments` | text | restricted |
| `submitted_at` | timestamp | required |
| `confidentiality_class` | enum | restricted |

### 4.8 `project_history`

| Field | Type | Constraints |
|---|---|---|
| `project_id` | string | PK |
| `employee_id` | string | FK |
| `project_name` | string | required |
| `role` | string | required |
| `start_date` | date | required |
| `end_date` | date | nullable; ≥ start |
| `tech_stack` | array | required |
| `delivery_outcome` | enum | delivered/delayed/partial/failed |
| `complexity` | enum | low/medium/high |
| `evidence_uri` | string | optional |

### 4.9 `assignment` and `assignment_milestone`

| `assignment` field | Type | Constraints |
|---|---|---|
| `assignment_id` | string | PK |
| `employee_id` | string | FK |
| `type` | enum | poc/secondment/short_project |
| `title` | string | required |
| `brief_text` | text | required |
| `current_stack` | array | required |
| `target_stack` | array | required |
| `start_date` | date | required |
| `end_date` | date | > start |
| `manager_id` | string | FK employee |
| `urgency` | enum | low/medium/high/critical |
| `status` | enum | planned/active/completed/cancelled |

| `assignment_milestone` field | Type | Constraints |
|---|---|---|
| `milestone_id` | string | PK |
| `assignment_id` | string | FK |
| `name` | string | required |
| `due_datetime` | timestamp | required |
| `type` | enum | design/build/demo/review |
| `hard_deadline` | bool | required |

### 4.10 `learning_module`, `module_prerequisite`, `rubric_template`, `rubric_criterion`

| `learning_module` field | Type | Constraints |
|---|---|---|
| `module_id` | string | PK |
| `title` | string | required |
| `description` | text | required |
| `provider` | string | internal/external |
| `duration_hours` | float | >0 |
| `level` | enum | beginner/intermediate/advanced |
| `competencies_covered` | JSON | competency + coverage weight |
| `delivery_mode` | enum | self_paced/instructor/lab/demo |
| `language` | string | en |
| `version` | string | semver |
| `status` | enum | active/retired |
| `effective_from` | date | required |

| `module_prerequisite` field | Type | Constraints |
|---|---|---|
| `module_id` | string | FK module |
| `prerequisite_module_id` | string | FK module; ≠ module_id |
| `type` | enum | hard/soft |

| `rubric_template` field | Type | Constraints |
|---|---|---|
| `rubric_id` | string | PK |
| `module_id` | string | FK module |
| `version` | string | semver |
| `task_type` | enum | hands_on/demo/code_review/quiz/artefact |
| `task_description` | text | required |
| `pass_threshold` | float | 0–100 |
| `reviewer_role` | enum | sme/manager/poc_manager/panel |
| `evidence_required` | array | required |
| `effective_from` | date | required |

| `rubric_criterion` field | Type | Constraints |
|---|---|---|
| `rubric_id` | string | FK rubric |
| `criterion_id` | string | PK part |
| `name` | string | required |
| `weight` | float | 0–1; criteria sum to 1 |
| `level_descriptors` | JSON | levels 1–4 |

### 4.11 `schedule_signal`

| Field | Type | Constraints |
|---|---|---|
| `signal_id` | string | PK |
| `employee_id` | string | FK |
| `signal_type` | enum | leave/shift/release/travel/poc_milestone/training_availability |
| `start_datetime` | timestamp | required |
| `end_datetime` | timestamp | > start |
| `weekly_hours_override` | float | 0–40; optional |
| `impact_factor` | float | 0–1; optional |
| `source_system` | string | required |
| `approved` | bool | required |
| `version` | string | required |

---

## 5. Operational/output entity schemas

### 5.1 `plan` and `plan_module`

| `plan` field | Type | Constraints |
|---|---|---|
| `plan_id` | string | PK |
| `employee_id` | string | FK |
| `track` | enum | onboarding/promotion/poc |
| `plan_version` | int | ≥1 |
| `status` | enum | draft/pending_approval/approved/active/completed/rejected/superseded |
| `target_role_id` | string | FK role (nullable for PoC) |
| `target_jd_id` | string | FK JD (nullable for PoC) |
| `assignment_id` | string | FK assignment (PoC only) |
| `created_at` | timestamp | required |
| `created_by` | string | actor/service |
| `based_on_manifest` | JSON | version manifest |
| `approval_id` | string | FK approval (nullable until approved) |

| `plan_module` field | Type | Constraints |
|---|---|---|
| `plan_id` | string | FK plan |
| `module_id` | string | FK module |
| `sequence_no` | int | ≥1 |
| `planned_start` | date | required |
| `planned_end` | date | ≥ start |
| `planned_hours` | float | >0 |
| `rubric_id` | string | FK rubric |
| `reviewer_id` | string | FK employee/SME |
| `status` | enum | planned/in_progress/completed/deferred/cancelled |
| `gap_coverage` | JSON | competency → coverage |

### 5.2 `timeline_version`

| Field | Type | Constraints |
|---|---|---|
| `timeline_id` | string | PK |
| `plan_id` | string | FK |
| `version` | int | ≥1 |
| `reason_code` | enum | initial/capacity_reduced/leave/release/travel/deadline_moved/scope_change |
| `source_event_id` | string | FK event (nullable for initial) |
| `effective_from` | date | required |
| `diff_json` | JSON | required for v>1 |
| `approval_status` | enum | pending/approved/rejected |
| `created_at` | timestamp | required |

### 5.3 `evaluation`, `approval`

| `evaluation` field | Type | Constraints |
|---|---|---|
| `evaluation_id` | string | PK |
| `plan_id` | string | FK |
| `module_id` | string | FK |
| `rubric_id` | string | FK |
| `reviewer_id` | string | FK |
| `scheduled_at` | timestamp | required |
| `completed_at` | timestamp | nullable |
| `scores` | JSON | criterion → score |
| `total_score` | float | 0–100 |
| `pass` | bool | nullable until complete |
| `evidence_uri` | string | required |
| `sign_off` | JSON | reviewer decision/comments |
| `status` | enum | scheduled/submitted/scored/signed_off/rework |

| `approval` field | Type | Constraints |
|---|---|---|
| `approval_id` | string | PK |
| `entity_type` | enum | plan/timeline/promotion/probation/quarantine_override |
| `entity_id` | string | required |
| `approver_id` | string | FK employee |
| `role` | string | required |
| `decision` | enum | approved/rejected/changes_requested |
| `comments` | text | required for reject/changes |
| `decided_at` | timestamp | required |
| `version` | int | required |

### 5.4 `quarantine_record`, `audit_event`, `dataset_version`

| `quarantine_record` field | Type | Constraints |
|---|---|---|
| `quarantine_id` | string | PK |
| `source_system` | string | required |
| `source_record_id` | string | required |
| `raw_record_uri` | string | required |
| `record_hash` | string | required |
| `entity_type` | string | required |
| `failed_gate_ids` | array | G0–G10 |
| `reason_codes` | array | stable codes |
| `severity` | enum | block/warn |
| `detected_at` | timestamp | required |
| `status` | enum | quarantined/triaged/remediating/reprocessed/closed |
| `assigned_to` | string | nullable |
| `resolution_notes` | text | nullable |
| `resolved_at` | timestamp | nullable |

| `audit_event` field | Type | Constraints |
|---|---|---|
| `event_id` | string | PK |
| `timestamp` | timestamp | required |
| `correlation_id` | string | required |
| `actor_id` | string | required |
| `actor_role` | string | required |
| `action` | string | required |
| `entity_type` | string | required |
| `entity_id` | string | required |
| `purpose` | string | required |
| `before_hash` | string | nullable |
| `after_hash` | string | nullable |
| `outcome` | enum | success/denied/failure |
| `details` | JSON | redacted |

| `dataset_version` field | Type | Constraints |
|---|---|---|
| `dataset_name` | string | PK part |
| `version` | string | PK part |
| `snapshot_uri` | string | required |
| `row_counts` | JSON | required |
| `schema_hash` | string | required |
| `code_git_sha` | string | required |
| `upstream_versions` | JSON | required |
| `created_at` | timestamp | required |
| `status` | enum | active/superseded |

### 5.5 `feature_definition`, `event_outbox`, `drift_metric`, `document_index`

| `feature_definition` field | Type | Constraints |
|---|---|---|
| `feature_name` | string | PK part |
| `feature_version` | string | PK part |
| `entity` | string | required |
| `dtype` | string | required |
| `description` | text | required |
| `source_tables` | array | required |
| `formula` | text | required |
| `as_of_policy` | string | required |
| `freshness_sla` | string | required |
| `owner` | string | required |
| `leakage_risk` | enum | none/low/medium/high |
| `fairness_sensitivity` | enum | none/context/excluded |
| `used_in_inference` | bool | required |
| `status` | enum | draft/active/deprecated |

| `event_outbox` field | Type | Constraints |
|---|---|---|
| `event_id` | string | PK |
| `event_type` | string | required |
| `event_version` | string | semver |
| `aggregate_id` | string | required |
| `payload` | JSON | required |
| `occurred_at` | timestamp | required |
| `idempotency_key` | string | unique |
| `status` | enum | pending/processing/processed/failed |
| `retry_count` | int | ≥0 |
| `processed_at` | timestamp | nullable |

| `drift_metric` field | Type | Constraints |
|---|---|---|
| `metric_id` | string | PK |
| `feature_name` | string | required |
| `window_start` | date | required |
| `window_end` | date | required |
| `statistic` | string | PSI/KS/chi2/centroid |
| `value` | float | required |
| `threshold` | float | required |
| `status` | enum | stable/monitor/alert |
| `detected_at` | timestamp | required |

| `document_index` field | Type | Constraints |
|---|---|---|
| `doc_id` | string | PK |
| `doc_type` | enum | jd/rubric/poc_brief/week1_note/kt/transcript/meeting_note |
| `source_uri` | string | required |
| `version` | string | required |
| `effective_date` | date | nullable |
| `access_class` | enum | internal/confidential/restricted |
| `employee_id` | string | nullable |
| `chunk_count` | int | ≥0 |
| `embedding_model` | string | required |
| `checksum` | string | required |

---

## 6. Case bundles

### 6.1 Case 1 — Onboarding (`EMP-1001`)

| Record | Key values |
|---|---|
| Employee | Aarav Sharma, Associate Software Engineer, Payments, L2, manager `EMP-2001`, joining 2026-11-02, Bengaluru, day shift |
| Target JD | `JD-045` v3, effective 2026-10-01, role `ROLE-SE-PAY` |
| Required competencies | Java 4/5, Spring Boot 4/5, Kafka 3/5, AWS 3/5, SQL 3/5, Secure Coding 3/5 |
| Resume | 2 years experience; Python/Flask, SQL, React; basic Java; AWS Cloud Practitioner |
| Interview | Strengths: problem solving, SQL; gaps: Java concurrency, Spring, Kafka, production debugging; recommendation: hire |
| Week-1 notes | Legacy payment gateway handoff undocumented; release-freeze process; daily 15-min stakeholder sync; internal CLI quirk |
| Reconciliation | Handoff → extends; release freeze → extends; stakeholder sync → extends; CLI quirk → extends; no conflicts |
| Plan | 8 modules, 70 h, 6 h/week, 2026-11-09 → 2027-01-29 |
| Disruption | 6 → 1.5 h/week effective 2026-12-07 (release crunch + approved leave); v2 end ≈ 2027-08-06; escalation |

### 6.2 Case 2 — Promotion (`EMP-2045`)

| Record | Key values |
|---|---|
| Employee | Meera Iyer, Senior Software Engineer, Platform, L4, manager `EMP-2010` |
| Current JD | `JD-112` v2, `ROLE-SSE-PLAT` |
| Target JD | `JD-118` v4, `ROLE-TL-PLAT`, effective 2026-09-01 |
| Competency matrix | `CM-LEAD-05`: leadership, architecture, communication, mentoring, financial awareness, governance |
| Appraisals | FY2024: strong delivery; FY2025: strong delivery, developing delegation/architecture |
| Projects | 3 projects; led 1 platform migration; delivered; high complexity |
| 360/mentor | Strengths: collaboration, ownership; development: conflict resolution, financial awareness, delegation |
| Plan | 7 modules, 62 h, 6 h/week, 2026-11-16 → 2027-01-29 |
| Disruption | 6 → 1.5 h/week effective 2027-01-04; 44 h completed; remaining 18 h; v2 end ≈ 2027-03-29 |
| Guardrail | Advisory only; committee decides; no auto-promotion |

### 6.3 Case 3 — PoC (`EMP-3077`)

| Record | Key values |
|---|---|
| Employee | Rohan Verma, Data Engineer, Data, L3, manager `EMP-3020` |
| Assignment | `ASG-3007`, 8-week Azure Databricks PoC, start 2026-11-02, demo 2026-12-28 |
| Current stack | Python, SQL, Airflow, GCP BigQuery, dbt |
| Target stack | Azure Data Factory, Databricks, Synapse, Power BI, Azure security |
| Brief | Build a governed ingestion + analytics PoC; demo to client; success = working pipeline + dashboard |
| Plan | 6 modules, 48 h core, 6 h/week, 8 weeks |
| Disruption | 6 → 1.5 h/week effective 2026-11-30; 28 h completed; remaining 20 h; learning end ≈ 2027-03-08; demo 2026-12-28 infeasible |
| Options | Extend demo, reduce scope, buddy/on-the-job, defer non-critical modules; human decision |

### 6.4 Case 4 — Malformed (`EMP-4099`)

| Variant | Record | Defect | Gate | Expected |
|---|---|---|---|---|
| M1 | JD reference | `version` missing | G3 | Quarantine `VERSION_MISSING` |
| M2 | PoC brief | Exposed phone/email/Aadhaar-like value | G6 | Redact/quarantine `PII_EXPOSED` |
| M3 | Appraisal | Overall 5, summary "below expectations" | G5 | Quarantine/flag `CONFLICT` |
| M4 | Interview | "strong hire" and "do not hire" in one record | G5 | Quarantine/flag `CONFLICT` |
| M5 | Schedule | Missing availability feed | G4/G8 | Provisional fallback; manager confirmation |
| M6 | Rubric | Outdated version | G3 | Latest approved or quarantine |
| M7 | Prerequisites | A→B→A cycle | G9 | Reject catalogue batch |
| M8 | Assignment | End date before start | G1/G5 | Quarantine `DATE_INVALID` |
| M9 | Employee | Duplicate ID with conflicting department | G2/G10 | Quarantine `DUPLICATE_IDENTITY` |
| M10 | Employee | Missing manager | G4 | Plan pending; cannot activate |

**Synthetic PII examples (clearly fake):** `test.user@example.com`, `+91-9000000000`, `0000-0000-0000`, `AAAAA0000A`. These exist only to prove detection/redaction.

---

## 7. Illustrative Case 1 bundle (JSON)

> Data shape only; not an implementation.

```json
{
  "employee": {
    "employee_id": "EMP-1001",
    "full_name": "Aarav Sharma",
    "work_email": "aarav.sharma@example.com",
    "department": "Engineering",
    "job_family": "Software Engineering",
    "job_level": "L2",
    "current_role_id": "ROLE-SE-PAY",
    "manager_id": "EMP-2001",
    "joining_date": "2026-11-02",
    "location": "Bengaluru",
    "timezone": "Asia/Kolkata",
    "employment_type": "full_time",
    "status": "active",
    "shift_pattern_id": "SHIFT-DAY",
    "consent_flags": {
      "onboarding_plan": true,
      "appraisal_use": false,
      "vector_indexing": true,
      "analytics": true
    }
  },
  "target_jd": {
    "jd_id": "JD-045",
    "role_id": "ROLE-SE-PAY",
    "version": "3.0.0",
    "effective_from": "2026-10-01",
    "status": "active",
    "required_competencies": [
      {"competency_id": "CMP-JAVA", "required_level": 4, "weight": 0.25},
      {"competency_id": "CMP-SPRING", "required_level": 4, "weight": 0.20},
      {"competency_id": "CMP-KAFKA", "required_level": 3, "weight": 0.15},
      {"competency_id": "CMP-AWS", "required_level": 3, "weight": 0.15},
      {"competency_id": "CMP-SQL", "required_level": 3, "weight": 0.15},
      {"competency_id": "CMP-SEC", "required_level": 3, "weight": 0.10}
    ]
  },
  "interview_feedback": {
    "feedback_id": "INT-1001-01",
    "employee_id": "EMP-1001",
    "overall_recommendation": "hire",
    "strengths": ["problem solving", "SQL"],
    "improvement_areas": ["Java concurrency", "Spring Boot", "Kafka", "production debugging"],
    "ratings": {"technical": 3, "communication": 4, "problem_solving": 4}
  },
  "week1_note": {
    "note_id": "W1-1001-01",
    "employee_id": "EMP-1001",
    "category": "handoff",
    "observed_date": "2026-11-05",
    "note_text": "Legacy payment gateway handoff is undocumented; release freeze starts 2026-12-01.",
    "linked_jd_id": "JD-045",
    "reconciliation_status": "extends",
    "confidence": 0.9
  },
  "plan_preview": {
    "plan_id": "PLAN-1001",
    "track": "onboarding",
    "plan_version": 1,
    "status": "pending_approval",
    "weekly_hours": 6.0,
    "planned_start": "2026-11-09",
    "planned_end": "2027-01-29",
    "modules": [
      {"module_id": "MOD-JAVA-101", "sequence_no": 1, "hours": 8, "rubric_id": "RUB-JAVA-01"},
      {"module_id": "MOD-SPRING-201", "sequence_no": 2, "hours": 12, "rubric_id": "RUB-SPRING-01"},
      {"module_id": "MOD-KAFKA-210", "sequence_no": 3, "hours": 10, "rubric_id": "RUB-KAFKA-01"},
      {"module_id": "MOD-AWS-220", "sequence_no": 4, "hours": 12, "rubric_id": "RUB-AWS-01"},
      {"module_id": "MOD-TEST-230", "sequence_no": 5, "hours": 8, "rubric_id": "RUB-TEST-01"},
      {"module_id": "MOD-SEC-250", "sequence_no": 6, "hours": 6, "rubric_id": "RUB-SEC-01"},
      {"module_id": "MOD-OBS-240", "sequence_no": 7, "hours": 6, "rubric_id": "RUB-OBS-01"},
      {"module_id": "MOD-DOM-260", "sequence_no": 8, "hours": 8, "rubric_id": "RUB-DOM-01"}
    ]
  }
}
```

---

## 8. Data generation and volumes

| Dataset | Proposed count | Notes |
|---|---:|---|
| Employees | 16 | 4 primary cases + 12 supporting |
| Roles | 8 | Engineering, data, platform, leadership |
| JDs | 10 | Versioned, including superseded |
| Competencies | 30 | Technical, behavioural, domain |
| Competency requirements | 60 | Role × competency |
| Resumes | 8 | Case 1 + supporting |
| Interview feedback | 12 | Includes conflicts |
| Week-1 notes | 10 | Aligned/extends/conflicts |
| Appraisals | 12 | 2 cycles for promotion |
| 360 feedback | 15 | Peer/manager/mentor |
| Projects | 15 | Outcomes and stacks |
| Assignments | 4 | PoC/secondment |
| Milestones | 12 | Hard/soft deadlines |
| Modules | 40 | Prerequisites DAG |
| Rubrics | 20 | 4-level criteria |
| Schedule signals | 60 | Leave/shift/release/travel |
| Plans | 4 | Cases 1–3 + malformed attempt |
| Timeline versions | 6 | Initial + disruptions |
| Evaluations | 20 | Pass/rework examples |
| Quarantine records | 10 | Case 4 variants |
| Documents | 50 | Resumes/JDs/briefs/KT/notes |

**Generation rules:**
- Fixed seed; deterministic IDs/dates.
- All dates relative to a fixed "today" (2026-11-01) for reproducibility.
- Foreign keys resolved before writing.
- Case 4 defects are isolated so other records remain valid.
- No real names/emails/phones/IDs.

---

## 9. Referential integrity rules

| Rule | Enforcement |
|---|---|
| `employee.manager_id` must exist and not self | G2 |
| `plan.employee_id` must exist | G2 |
| `plan.target_jd_id` must exist and be active | G2/G3 |
| `plan_module.module_id` must exist and be active | G2/G3 |
| `plan_module.rubric_id` must match module | G2 |
| Prerequisite graph must be acyclic | G9 |
| `assignment.end_date > start_date` | G1/G5 |
| `appraisal.cycle` valid and unique per employee | G1/G10 |
| `timeline.version` monotonic per plan | G9 |
| `evaluation.plan_id`/`module_id` must exist | G2 |
| Quarantine records reference a source record | G2 |
| Audit actor must exist or be a service | G2 |

---

## 10. Data classification

| Data | Class | Storage | Access |
|---|---|---|---|
| Names/emails/phones/DOB | Restricted PII | Bronze restricted; Silver masked | HR/self/authorized |
| Interview notes, appraisals, 360 comments | Restricted | Bronze/Silver restricted | HR/manager/committee (scoped) |
| Promotion committee inputs | Restricted | Restricted | HR/committee |
| Calendar/leave details | Confidential | Silver/features | Manager/HR/L&D |
| Plans/evaluations | Confidential | OLTP | Employee/manager/L&D/SME |
| Catalogue/JDs | Internal | Silver/Vector | Authenticated |
| Audit logs | Restricted | OLTP audit | Auditor/compliance |
| Quarantine | Confidential | OLTP | Data steward/auditor |

---

## 11. Acceptance criteria

- [ ] All four cases have consistent narratives and records.
- [ ] Every source entity has a schema with keys, types and constraints.
- [ ] Operational entities (plans, timelines, evaluations, quarantine, audit) are defined.
- [ ] Case 4 covers at least the assignment's examples (missing JD version, exposed PII, contradictory fields).
- [ ] Malformed variants map to specific gates and expected outcomes.
- [ ] Referential integrity and version rules are explicit.
- [ ] Volumes are small enough for an 8 MB bundle and a 5-minute demo.
- [ ] No real PII is used.

---

## 12. Related documents

- Quality gates: `05-data-quality-privacy-governance.md`
- Feature definitions: `06-feature-store-skew-leakage-fairness.md`
- Plan outputs: `07-plan-evaluation-schedule-engine.md`
- Directory layout: `10-project-directory-structure.md`
