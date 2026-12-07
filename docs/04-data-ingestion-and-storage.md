# 04 — Data Ingestion & Multi-Layer Storage Architecture

**Assignment task:** 2 — Data Ingestion & Multi-Layer Storage Architecture
**Requirements covered:** T2-01 … T2-09, DR-01 … DR-03, NFR-07/09
**Status:** Architecture baseline; schemas are proposals pending data-owner confirmation.

---

## 1. Purpose

Define how structured, semi-structured and unstructured L&D data is acquired, validated, landed, conformed, indexed, served and traced across five storage layers:

1. **Bronze** — raw, immutable landing.
2. **Silver** — cleansed, conformed, canonical entities.
3. **OLAP** — analytical warehouse for reporting and aggregates.
4. **Vector/Document** — semantic retrieval over approved documents.
5. **OLTP** — low-latency operational state for active plans and timelines.

The design also explains how Week-1 undocumented expectations, PoC briefs and adhoc documents are parsed, reconciled against formal JDs/current assignments, and stored with provenance.

---

## 2. Ingestion architecture

```mermaid
flowchart LR
    subgraph SOURCES["Source categories"]
        C1["Employee and role profiles"]
        C2["Learning and rubric catalogues"]
        C3["Schedule and workload signals"]
        C4["Adhoc documents"]
    end

    subgraph ACQUIRE["Acquire"]
        A1["Batch file/API connector"]
        A2["On-demand upload API"]
        A3["Event webhook / poller"]
        A4["Document extractor"]
    end

    subgraph LAND["Land"]
        B["Bronze raw + manifest"]
    end

    subgraph VALIDATE["Validate and route"]
        Q["Quality and privacy gates"]
        QZ["Quarantine"]
    end

    subgraph CONFORM["Conform"]
        S["Silver canonical tables"]
    end

    subgraph SERVE["Serve"]
        O["OLAP star schema"]
        V["Vector collections"]
        F["Feature store"]
        T["OLTP active state"]
    end

    C1 --> A1
    C2 --> A1
    C3 --> A3
    C4 --> A2
    A2 --> A4
    A1 --> B
    A3 --> B
    A4 --> B
    B --> Q
    Q -->|"pass"| S
    Q -->|"fail"| QZ
    S --> O
    S --> V
    S --> F
    F --> T
```

### 2.1 Ingestion patterns

| Pattern | Use cases | Mechanism | Idempotency | Latency |
|---|---|---|---|---|
| Batch file/API pull | HRMS master, LMS catalogue, JDs, appraisals, project history | Scheduled connector reads snapshot/API, computes checksum, lands Bronze | `source + entity + batch_id + checksum` | Minutes–hours |
| On-demand upload/API | Resume, PoC brief, Week-1 note, adhoc document, plan request | FastAPI upload/register endpoint, async parse job | `document_id + checksum` | Seconds–minutes |
| Event webhook/poll | Leave, shift, release, milestone, assignment tag | Event API or source poller writes to outbox | `idempotency_key` | Seconds |
| Manual admin | Policy/config/catalogue corrections | Admin UI/API with approval | Version + actor | On demand |

### 2.2 Source-to-category mapping

| Category | Sources | Formats | Mode | Sensitivity | Primary targets |
|---|---|---|---|---|---|
| **1. Employee & role profiles** | HRMS, ATS, resume upload, JD repo, appraisal, 360, Week-1 notes, PoC briefs | JSON, CSV, PDF, DOCX, text | Batch + on-demand | PII / highly confidential | Bronze → Silver → OLTP/Vector |
| **2. Learning & rubric catalogues** | LMS/LXP, L&D catalogue, rubric templates | CSV, JSON, PDF, DOCX | Batch + on-demand | Internal | Bronze → Silver → OLAP/Vector |
| **3. Schedule & workload** | HRMS leave/shift, calendar, Jira/sprint, release calendar, PoC milestones | JSON, ICS, CSV, webhook | Event + batch | Confidential | Bronze → Silver → features/OLTP |
| **4. Adhoc documents** | Transcripts, KT docs, meeting notes, emails/exports | PDF, DOCX, VTT, text | On-demand | Confidential / PII | Bronze → Silver claims → Vector |

---

## 3. Source specifications

### 3.1 Employee and role profiles

| Source | Required fields (proposed) | Optional fields | Validation focus |
|---|---|---|---|
| HRMS employee | `employee_id`, `full_name`, `work_email`, `department`, `job_family`, `job_level`, `current_role_id`, `manager_id`, `joining_date`, `employment_type`, `status` | location, timezone, shift pattern, cost center | Identity, referential integrity, date validity, PII |
| Resume | `employee_id`, `document_id`, `source_file`, `checksum` | parsed skills, experience, education, certifications | File type/size, extraction confidence, PII |
| JD | `jd_id`, `role_id`, `title`, `version`, `effective_from`, `status`, `owner`, `text` | competencies, location, level, preferred skills | Version currency, effective dates, mandatory sections |
| Interview feedback | `feedback_id`, `employee_id`, `interview_id`, `interviewer_role`, `round`, `submitted_at` | strengths, improvement areas, ratings, recommendation | Confidentiality class, rating scale consistency, conflicts |
| Week-1 note | `note_id`, `employee_id`, `author_role`, `observed_date`, `category`, `note_text` | linked JD, confidence, attachments | Category enum, date, reconciliation status |
| Appraisal | `appraisal_id`, `employee_id`, `cycle`, `reviewer_id`, `effective_date` | ratings, summary, promotion recommendation | Cycle validity, rating scale, restricted access |
| 360 feedback | `feedback_id`, `employee_id`, `reviewer_type`, `relationship`, `submitted_at` | ratings, strengths, development areas, comments | Anonymity/confidentiality, scale consistency |
| Competency matrix | `matrix_id`, `role_id`, `competency_id`, `required_level`, `weight`, `version`, `effective_from` | category, description | Level range, weights sum, version |
| Project history | `project_id`, `employee_id`, `project_name`, `role`, `start_date`, `end_date` | stack, delivery outcome, complexity, evidence | Date ranges, outcome enum |
| PoC/assignment brief | `assignment_id`, `employee_id`, `type`, `title`, `brief_text`, `current_stack`, `target_stack`, `start_date`, `end_date` | milestones, success criteria, manager, urgency | Dates, mandatory stack/brief, deadline |

### 3.2 Learning and rubric catalogues

| Source | Required fields (proposed) | Validation focus |
|---|---|---|
| Learning module | `module_id`, `title`, `duration_hours`, `level`, `version`, `status`, `competencies_covered` | Positive duration, valid competency IDs, active version |
| Prerequisite | `module_id`, `prerequisite_module_id`, `type` | No self-reference; DAG acyclicity; existing modules |
| Rubric template | `rubric_id`, `module_id`, `version`, `task_type`, `criteria`, `pass_threshold`, `reviewer_role`, `effective_from` | Weights sum to 1.0; threshold 0–100; reviewer role valid |
| Competency definition | `competency_id`, `name`, `category`, `level_descriptions` | Unique ID, complete level scale |

### 3.3 Schedule and workload signals

| Source | Required fields (proposed) | Validation focus |
|---|---|---|
| Leave | `signal_id`, `employee_id`, `start_datetime`, `end_datetime`, `approved`, `source_system` | Date order, overlap handling, approval status |
| Shift | `shift_pattern_id`, `employee_id`, `effective_from`, `pattern`, `weekly_hours` | Pattern validity, hours 0–168 |
| Calendar availability | `employee_id`, `week_start`, `available_learning_hours` | 0–40 hours/week; freshness |
| Sprint/release | `event_id`, `team_id`, `start_datetime`, `end_datetime`, `impact_factor` | Date order, impact 0–1 |
| PoC milestone | `assignment_id`, `milestone_id`, `due_datetime`, `type`, `hard_deadline` | Due date after start; hard/soft flag |

### 3.4 Adhoc documents

| Document type | Extraction targets | Access class | Indexing |
|---|---|---|---|
| Transcript | Topics, competencies, decisions, action items, participants | Confidential | Redacted chunks |
| KT document | Systems, processes, prerequisites, contacts, caveats | Internal | Redacted chunks |
| Meeting notes | Decisions, expectations, owners, dates, risks | Confidential | Redacted chunks |
| Email export | Stakeholder expectations, handoffs, commitments | Confidential | Redacted chunks; opt-in only |

Adhoc documents are **supporting evidence**, not authoritative role definitions. They can add local context but cannot silently override an approved JD.

---

## 4. Multi-layer storage layout

```mermaid
flowchart TB
    subgraph BRONZE["Bronze - immutable raw"]
        B1["Files/JSON/Parquet + manifest"]
    end
    subgraph SILVER["Silver - conformed"]
        S1["Employee, role, JD, evidence"]
        S2["Catalogue, prerequisites, rubrics"]
        S3["Schedule signals, assignments"]
    end
    subgraph OLAP["OLAP - DuckDB"]
        O1["Facts and dimensions"]
        O2["Aggregates and quality metrics"]
    end
    subgraph VECTOR["Vector - ChromaDB"]
        V1["JD and rubric chunks"]
        V2["PoC/KT/Week-1 chunks"]
    end
    subgraph OLTP["OLTP - SQLite"]
        T1["Active plans and timelines"]
        T2["Approvals, events, quarantine, audit"]
    end
    B1 --> S1
    B1 --> S2
    B1 --> S3
    S1 --> O1
    S2 --> O1
    S3 --> O1
    S1 --> V1
    S2 --> V1
    S3 --> V2
    O1 --> T1
    S1 --> T1
```

### 4.1 Bronze (raw landing)

**Purpose:** preserve exactly what arrived, for replay, audit and reprocessing. Bronze is append-only; corrections create new records, never overwrite.

**Physical layout (proposed):**

```
data/bronze/source=<source>/entity=<entity>/ingest_date=<YYYY-MM-DD>/batch_id=<batch_id>/
  payload.jsonl | payload.parquet | original files
  manifest.json
  checksums.sha256
```

**Manifest fields:**

| Field | Description |
|---|---|
| `batch_id` | Unique ingestion batch |
| `source_system` | HRMS/ATS/LMS/etc. |
| `entity` | Logical entity |
| `extracted_at` | Source extraction time |
| `ingested_at` | Platform receipt time |
| `record_count` | Number of records |
| `checksum` | Content hash |
| `schema_version` | Source contract version |
| `connector_version` | Adapter version |
| `pii_class` | Highest sensitivity in batch |
| `status` | Received/validated/quarantined |
| `correlation_id` | Trace ID |

**Rules:**
- No transformations in Bronze beyond envelope/metadata.
- Raw PII remains only in Bronze with restricted access.
- Checksums detect duplicates and tampering.
- Failed batches remain in Bronze with a quarantine reference.

### 4.2 Silver (conformed)

**Purpose:** validated, normalized, deduplicated, canonical entities used by features, vector indexing and OLAP.

**Core tables (proposed):**

| Domain | Tables | Key |
|---|---|---|
| Identity | `employee`, `employee_role_history`, `manager_relationship` | `employee_id` |
| Role | `role`, `job_description`, `competency`, `competency_requirement` | `role_id`, `jd_id`, `competency_id` |
| Evidence | `resume`, `resume_skill`, `interview_feedback`, `week1_note`, `appraisal`, `feedback_360`, `project_history` | `*_id`, `employee_id` |
| Learning | `learning_module`, `module_prerequisite`, `rubric_template`, `rubric_criterion` | `module_id`, `rubric_id` |
| Assignment | `assignment`, `assignment_milestone`, `assignment_stack` | `assignment_id` |
| Schedule | `schedule_signal`, `availability_window`, `high_load_window` | `signal_id` |
| Reference | `skill_taxonomy`, `source_registry`, `policy_reference` | `*_id` |

**Conformance rules:**
- Standardize IDs, dates (ISO-8601), enums, units (hours), and currencies (if any).
- Normalize skills to a controlled taxonomy; preserve original text.
- Resolve employees by `employee_id`; do not merge on name/email alone.
- Keep source provenance on every row.
- Maintain effective-dated versions for JDs, matrices, modules and rubrics.
- Mask/tokenize PII in Silver where full values are not needed.

### 4.3 OLAP (analytical warehouse)

**Purpose:** reporting, aggregate features, quality metrics and drift analysis.

**Star schema (proposed):**

| Table | Type | Grain | Key measures |
|---|---|---|---|
| `dim_employee` | Dimension | Employee (SCD2 for role/level) | tenure, department, shift type |
| `dim_role` | Dimension | Role/level | job family, level |
| `dim_module` | Dimension | Module/version | duration, level, provider |
| `dim_date` | Dimension | Day/week | working day, week, quarter |
| `dim_track` | Dimension | Track | onboarding/promotion/PoC |
| `fact_plan_module` | Fact | Plan × module × version | planned hours, gap coverage, status |
| `fact_evaluation` | Fact | Evaluation | score, pass, reviewer, duration |
| `fact_schedule_change` | Fact | Event × plan | capacity delta, days shifted, slippage |
| `fact_quality_gate` | Fact | Record × gate | pass/fail, reason code, latency |
| `fact_plan_outcome` | Fact | Plan | approval, completion, skill lift |

**Rules:**
- OLAP is derived; it is never the source of truth for active plans.
- Aggregates must be reproducible from Silver snapshots.
- PII is minimized; analytics use pseudonymous IDs.
- Small-cell suppression for confidential groups (proposed).

### 4.4 Vector/document store

**Purpose:** semantic retrieval for JDs, modules, rubrics, PoC guides and redacted notes; supports plan generation and rubric mapping.

**Collections (proposed):**

| Collection | Contents | Metadata filters | Access class |
|---|---|---|---|
| `jd_chunks` | JD sections by role/version | role_id, jd_id, version, effective_date | Internal |
| `module_chunks` | Module descriptions/outcomes | module_id, competency_ids, level, status | Internal |
| `rubric_chunks` | Rubric criteria/tasks | rubric_id, module_id, version | Internal |
| `poc_chunks` | PoC briefs/guides | assignment_id, target_stack, access_scope | Confidential |
| `week1_chunks` | Redacted Week-1 notes | employee_id, category, reconciliation_status | Confidential |
| `kt_chunks` | KT documents | system, owner, access_scope | Internal/confidential |
| `meeting_chunks` | Redacted meeting notes | employee_id, date, topic | Confidential |
| `transcript_chunks` | Redacted transcripts | employee_id, interview_id | Highly confidential |

**Rules:**
- PII is redacted **before** chunking/embedding.
- Only approved/active document versions are indexed for plan generation.
- Superseded versions remain queryable for audit but are filtered out by default.
- Chunk metadata includes source URI, checksum, version, effective date and access class.
- Embedding model ID/version is stored with each collection.
- Retrieval results must cite source chunks; no unsourced generation.

### 4.5 OLTP (operational store)

**Purpose:** low-latency state for active plans, timelines, approvals, events, quarantine and audit.

**Core tables (proposed):**

| Table | Purpose |
|---|---|
| `plan` | Plan header, track, status, version, based-on manifest |
| `plan_module` | Ordered modules, dates, hours, rubric, reviewer, status |
| `timeline_version` | Immutable timeline versions with diff and reason |
| `approval` | Approval tasks, decisions, actors, timestamps |
| `evaluation` | Scheduled/completed evaluations, scores, sign-off |
| `event_outbox` | Events pending processing with idempotency keys |
| `event_dead_letter` | Failed events after retries |
| `quarantine_record` | Failed records, rules, severity, status |
| `audit_event` | Append-only audit trail |
| `feature_online` | Latest online feature values with TTL/version |
| `job_run` | Orchestration runs, stages, status, errors |
| `access_grant` | Time-bound purpose-bound exceptions |

**Rules:**
- SQLite WAL mode; short transactions; single-writer discipline for batch jobs.
- Plans are immutable once approved; edits create a new version.
- Audit table is append-only; no updates/deletes through application roles.
- Online features are keyed by entity + feature + version with `computed_at`/TTL.

### 4.6 Feature store and metadata registry

Detailed in `06` and `08`. Storage summary:

| Store | Technology | Contents |
|---|---|---|
| Offline features | Parquet + DuckDB | Point-in-time snapshots for training/backtesting/analytics |
| Online features | SQLite | Latest values for plan generation/scoring |
| Registry | SQLite + JSON/YAML | Definitions, versions, owners, lineage, tests, approvals |

---

## 5. Entity resolution and identity

| Rule | Design |
|---|---|
| Primary key | `employee_id` from HRMS; immutable |
| Candidate matching | Email/name/phone may suggest matches but never auto-merge |
| Duplicate detection | Exact source ID + checksum; fuzzy match for documents |
| Document linkage | Explicit `employee_id` on upload or resolved via case context; low-confidence links quarantined |
| Role linkage | `current_role_id` + effective-dated history |
| JD linkage | Explicit `jd_id` + version; never infer silently |
| Assignment linkage | `assignment_id` + employee ID + manager |
| Merge policy | Manual steward approval; audit before/after; reversible |
| Orphan records | Quarantine with `ORPHAN_EMPLOYEE` reason |

---

## 6. Provenance and lineage

### 6.1 Provenance fields (every Silver row)

| Field | Purpose |
|---|---|
| `source_system` | Origin system |
| `source_record_id` | Source key |
| `source_uri` | File/API location |
| `source_version` | Source document/record version |
| `checksum` | Content hash |
| `ingested_at` | Bronze receipt time |
| `batch_id` | Ingestion batch |
| `extractor_version` | Parser/connector version |
| `transform_run_id` | Silver transformation run |
| `silver_record_id` | Canonical ID |
| `lineage_parent_ids` | Upstream record IDs |
| `pii_class` | Sensitivity classification |
| `quality_status` | pass/warn/fallback |
| `effective_from` / `effective_to` | Validity window |

### 6.2 Lineage graph

```mermaid
flowchart LR
    A["Source record/document"] --> B["Bronze raw + checksum"]
    B --> C["Validation decision"]
    C -->|"pass"| D["Silver canonical record"]
    C -->|"fail"| Q["Quarantine record"]
    D --> E["Feature snapshot"]
    D --> F["Vector chunk"]
    D --> G["OLAP fact/dimension"]
    E --> H["Plan version"]
    H --> I["Timeline version"]
    I --> J["Evaluation"]
    Q --> K["Remediation + reprocess"]
    K --> B
```

### 6.3 Unstructured document parsing and reconciliation

```mermaid
flowchart TD
    A["Document received"] --> B["File type/size/checksum"]
    B --> C["Text extraction"]
    C --> D["Language and section detection"]
    D --> E["PII detection and pre-redaction"]
    E --> F["Entity/claim extraction"]
    F --> G{"Document type"}
    G -->|"JD"| H["JD sections + competencies"]
    G -->|"Week-1 note"| I["Category + claim + confidence"]
    G -->|"PoC brief"| J["Scope + stack + milestones"]
    G -->|"Transcript/KT/meeting"| K["Topics + decisions + actions"]
    H --> L["Silver + vector"]
    I --> M["Reconcile against JD"]
    J --> N["Reconcile against assignment/current stack"]
    K --> O["Silver claims + vector"]
    M --> P{"Aligned / extends / conflicts"}
    N --> P
    P -->|"aligned/extends"| L
    P -->|"conflicts"| Q["Flag for manager/L&D review"]
    Q --> R["Human decision + audit"]
```

### 6.4 Reconciliation rules

| Situation | Rule | Output |
|---|---|---|
| Week-1 note restates JD requirement | Treat as **aligned**; link evidence | No plan change; confidence boost |
| Week-1 note adds local expectation not in JD | Treat as **extends**; add local competency/context | Plan may include local module/checkpoint; labelled local |
| Week-1 note contradicts JD | Treat as **conflict**; do not silently choose | Flag to manager/L&D; plan provisional until resolved |
| PoC brief conflicts with HR role/JD | Assignment context takes precedence for the temporary period, but conflict is logged | Time-bound PoC plan; HR notified |
| Adhoc document contradicts approved JD | Adhoc is supporting evidence only | Flag; JD remains authoritative |
| Low extraction confidence | Do not use for automated gap scoring | Human review; mark evidence low confidence |
| Missing JD version | Quarantine; block plan | No plan until version resolved |
| Duplicate document | Keep latest approved version; retain prior for audit | Deduplicate; provenance preserved |

**Precedence (proposed):**
1. Approved, effective-dated JD and competency matrix (authoritative for role requirements).
2. Approved assignment brief (authoritative for temporary scope, time-bound).
3. Structured HR records (appraisal, 360, project outcomes).
4. Week-1 notes and adhoc documents (contextual evidence; conflicts flagged).
5. Inferred/unstructured claims (lowest confidence; human review).

This precedence is a **design decision**; it must be confirmed by L&D/HR (see `14`, AMB-13).

---

## 7. Error handling, retries and audit logs

### 7.1 Error taxonomy

| Class | Examples | Retry? | Route |
|---|---|---|---|
| Transient source/network | Timeout, 5xx, rate limit | Yes, exponential backoff | Retry queue |
| Permanent source error | 4xx auth, missing endpoint | No | Alert + dead-letter |
| Schema violation | Missing field, wrong type | No (until fixed) | Quarantine |
| Referential error | Unknown employee/module | No | Quarantine |
| Version error | Outdated JD/rubric | No | Quarantine or latest-approved fallback |
| PII policy violation | Unmasked sensitive field | No | Mask/quarantine |
| Conflict | Contradictory feedback | No | Flag + human review |
| Duplicate | Same checksum/idempotency key | No | Deduplicate (success) |
| Partial batch | Some records fail | Per-record | Partial success + quarantine |

### 7.2 Retry policy (proposed)

| Parameter | Value |
|---|---|
| Max attempts | 3 |
| Backoff | 1 s, 5 s, 30 s (exponential with jitter) |
| Dead-letter after | 3 failures |
| Idempotency window | 7 days |
| Alert threshold | Any dead-letter or quarantine spike >5% |

### 7.3 Structured audit log schema

| Field | Description |
|---|---|
| `event_id` | Unique log event |
| `timestamp` | ISO-8601 UTC |
| `correlation_id` | End-to-end trace |
| `run_id` / `batch_id` | Pipeline run |
| `stage` | ingest/validate/conform/index/feature/plan/schedule |
| `action` | create/update/quarantine/approve/reprocess |
| `actor_type` / `actor_id` | user/service |
| `entity_type` / `entity_id` | Affected object |
| `source_system` / `source_record_id` | Origin |
| `outcome` | success/failure/warn |
| `reason_code` | Stable code |
| `before_hash` / `after_hash` | Change evidence |
| `pii_class` | Sensitivity |
| `details` | Redacted structured context |

**Rules:** no raw PII/notes in logs; log references/hashes; immutable append-only storage; retention aligned to audit policy.

---

## 8. Storage sizing and retention assumptions

| Layer | Proposed prototype volume | Retention (proposed) |
|---|---|---|
| Bronze | <100 MB synthetic files | 90 days after successful Silver build |
| Silver | <50 MB Parquet/DuckDB | 1 year |
| OLAP | <50 MB DuckDB | 1 year |
| Vector | <100 MB Chroma persistence | Life of document version + 1 year |
| OLTP | <50 MB SQLite | Active plan + 3 years |
| Audit | <20 MB | 7 years or policy |
| Feature snapshots | <100 MB | 1 year / model lifecycle |

These are **assumptions** for a laptop prototype, not assignment requirements. Retention requires HR/legal approval (AMB-08).

---

## 9. Ingestion acceptance criteria

- [ ] All four source categories have an ingestion path and owner.
- [ ] Bronze is append-only with checksums and manifests.
- [ ] Silver is canonical, deduplicated and provenance-rich.
- [ ] OLAP is derived and reproducible.
- [ ] Vector collections are redacted, versioned and access-classified.
- [ ] OLTP holds active plans/timelines/approvals/events/audit.
- [ ] Week-1 notes and PoC briefs are reconciled with explicit status.
- [ ] Conflicts are flagged, not silently resolved.
- [ ] Transient errors retry; permanent errors dead-letter/quarantine.
- [ ] Audit logs are structured, correlated and PII-safe.
- [ ] Every record can be traced from source to plan.

---

## 10. Related documents

- Quality gates and quarantine: `05-data-quality-privacy-governance.md`
- Feature store: `06-feature-store-skew-leakage-fairness.md`
- Versioning and orchestration: `08-versioning-orchestration-observability.md`
- Dataset schemas: `11-synthetic-dataset-schema.md`
- Ambiguities: `14-ambiguities-and-open-questions.md`
