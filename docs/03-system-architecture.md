# 03 — System Architecture

**Covers:** Tasks 1–6, BR-08/10/11, NFR-01…NFR-14
**Style:** C4-inspired context and container views, plus data-flow and sequence views.
**Status:** Architecture baseline. No code implemented.

---

## 1. Architecture goals and principles

| Goal | Principle |
|---|---|
| Fit a 10-mark, local prototype | Modular monolith with service-ready boundaries; embedded storage |
| Demonstrate a real data platform | Separate Bronze, Silver, OLAP, Vector and OLTP responsibilities |
| Work without paid APIs | Deterministic core; optional local embeddings/LLM behind interfaces |
| Prevent skew/leakage | One transformation path; point-in-time joins; versioned feature definitions |
| Keep humans accountable | Approval gates for plans, promotions, probation and hard deadlines |
| Be auditable and reproducible | Immutable versions, lineage, correlation IDs, append-only audit |
| Protect sensitive HR data | RBAC, field-level masking, purpose limitation, DPDP-aligned controls |
| Support all execution modes | Batch orchestrator, on-demand API, event outbox/listener |
| Demo in ≤5 minutes | Pre-seeded fixtures, one-click event trigger, deterministic outputs |

---

## 2. System context (C4 Level 1)

```mermaid
flowchart LR
    EMP["Employee"]
    MGR["Manager / Hiring / PoC Manager"]
    LND["L&D Partner"]
    SME["SME Assessor"]
    HR["HR / People Ops"]
    COM["Promotion Committee"]
    AUD["Compliance Auditor"]
    SYS["L&D Competency Platform"]
    HRMS["HRMS / ATS / LMS / Project Systems"]
    DOCS["Documents: Resumes, JDs, Notes, Briefs"]
    CAL["Calendar / Leave / Shift / Milestone Feeds"]

    EMP -->|"View plan, submit evidence, request change"| SYS
    MGR -->|"Nominate, approve, confirm capacity"| SYS
    LND -->|"Curate catalogue, approve plans, govern"| SYS
    SME -->|"Score rubrics, sign off"| SYS
    HR -->|"Master data, promotion process, policy"| SYS
    COM -->|"Review advisory dossier, decide"| SYS
    AUD -->|"Read audit and DPDP evidence"| SYS
    HRMS -->|"Structured feeds and APIs"| SYS
    DOCS -->|"Unstructured and semi-structured inputs"| SYS
    CAL -->|"Schedule and workload events"| SYS
    SYS -->|"Draft plans, timelines, diffs, alerts"| EMP
    SYS -->|"Approvals, dashboards, evidence"| MGR
    SYS -->|"Quality, drift and audit reports"| LND
    SYS -->|"Evaluation queue and rubric"| SME
    SYS -->|"Audit trail and control evidence"| AUD
```

**Boundary:** The platform is an advisory and workflow system. HR systems remain systems of record for employment, compensation and promotion decisions.

---

## 3. Container and component view (C4 Level 2)

```mermaid
flowchart TB
    subgraph SRC["Sources"]
        S1["HRMS / ATS / LMS / Project APIs and files"]
        S2["Document uploads and exports"]
        S3["Calendar, leave, shift and milestone events"]
    end

    subgraph ING["Ingestion"]
        I1["Batch connectors"]
        I2["On-demand document API"]
        I3["Event webhook / poller"]
        I4["Document parser and chunker"]
    end

    subgraph DP["Data Platform"]
        B["Bronze raw landing"]
        QE["Quality and privacy gates"]
        QZ["Quarantine store"]
        SV["Silver conformed tables"]
        OLAP["OLAP star schema - DuckDB"]
        VEC["Vector store - ChromaDB"]
        OLTP["OLTP - SQLite"]
        FS["Feature store - offline and online"]
        REG["Metadata, lineage and version registry"]
    end

    subgraph INT["Intelligence"]
        PG["Plan generator"]
        EE["Evaluation engine"]
        SE["Schedule engine"]
        DM["Drift monitor"]
    end

    subgraph EXP["Experience and Control"]
        API["FastAPI"]
        UI["Streamlit UI"]
        APPR["Approval and RBAC service"]
        ORCH["Orchestrator and event listener"]
    end

    S1 --> I1
    S2 --> I2
    S3 --> I3
    I1 --> B
    I2 --> I4
    I3 --> B
    I4 --> B
    B --> QE
    QE -->|"pass"| SV
    QE -->|"fail"| QZ
    SV --> OLAP
    SV --> VEC
    SV --> FS
    FS --> PG
    FS --> EE
    FS --> SE
    PG --> OLTP
    EE --> OLTP
    SE --> OLTP
    OLTP --> API
    OLAP --> API
    VEC --> PG
    REG --- SV
    REG --- FS
    REG --- OLTP
    API --> APPR
    APPR --> UI
    UI --> API
    ORCH --> I1
    ORCH --> QE
    ORCH --> FS
    ORCH --> PG
    ORCH --> SE
    DM --> REG
    DM --> API
```

### 3.1 Component responsibilities

| Component | Responsibilities | Key inputs | Key outputs |
|---|---|---|---|
| Batch connectors | Pull/push snapshots; checksum; land raw; record source metadata | HRMS/LMS/ATS files/APIs | Bronze records + manifests |
| On-demand document API | Accept uploads, validate file type/size, enqueue parsing | Resume/JD/brief/notes | Bronze document + parse job |
| Event webhook/poller | Receive/emit business events; idempotency | Leave/shift/release/milestone events | Event outbox records |
| Document parser/chunker | Text extraction, section detection, PII pre-redaction, chunking | Raw documents | Parsed text, chunks, metadata |
| Quality & privacy gates | Schema, completeness, version, conflict, PII, policy checks | Bronze/Silver candidates | Pass/warn/quarantine decisions |
| Quarantine store | Isolate failures with reason codes; remediation workflow | Failed records | Quarantine records, alerts |
| Silver transformer | Normalize, deduplicate, resolve entities, conform dimensions | Validated raw | Canonical tables |
| OLAP builder | Build star schema and aggregates | Silver tables | DuckDB facts/dims |
| Vector indexer | Embed redacted chunks; metadata filters | Documents/JDs/rubrics | ChromaDB collections |
| Feature store | Compute/materialize offline and online features; serve | Silver/OLAP | Feature snapshots/values |
| Feature registry | Store definitions, versions, owners, tests, lineage | Feature definitions | Registry metadata |
| Plan generator | Gap scoring, retrieval, prerequisite closure, selection, scheduling, rubric attachment | Features, catalogue, policies | Draft plan + rationale |
| Evaluation engine | Attach rubrics, assign reviewers, record scores/sign-off | Plan, rubric catalogue | Evaluation records |
| Schedule engine | Recalculate remaining plan on events; produce diff; check hard deadlines | Active plan, capacity features, event | New timeline version + diff |
| Approval & RBAC | Enforce roles/fields; capture approvals; prevent auto-approval | Requests, policies | Decisions, audit events |
| Orchestrator | Run batch DAG, retries, dead-letter, stage logs | Schedules/manual triggers | Run manifests/logs |
| Event listener | Consume outbox; dispatch handlers; deduplicate | Events | Plan/timeline updates |
| Drift monitor | Compute data/concept/catalogue/schedule drift | Feature/plan/outcome history | Drift alerts/reports |
| FastAPI | Typed API, validation, OpenAPI, auth hooks | Requests | JSON responses |
| Streamlit UI | Role-based screens, demo controls, diff viewer | API | Human interactions |
| Version registry | Store dataset/feature/rule/plan/timeline versions and lineage | All stages | Reproducibility/rollback |

---

## 4. Logical layers and storage responsibilities

| Layer | Purpose | Technology (prototype) | Key contents | Retention posture |
|---|---|---|---|---|
| **Bronze (Raw)** | Immutable landing of source records/documents | Filesystem + Parquet/JSON + sidecar metadata | Raw files, checksums, source IDs, ingestion timestamps | Shortest; restricted; PII-heavy |
| **Silver (Conformed)** | Validated, normalized, deduplicated canonical entities | DuckDB/Parquet tables | Employees, roles, JDs, evidence, modules, schedule signals | Medium; masked where possible |
| **OLAP** | Analytical star schema for reporting and aggregate features | DuckDB | Facts: plans, evaluations, schedule events; dims: employee, role, module, time | Medium; aggregated |
| **Vector/Document** | Semantic retrieval over approved documents | ChromaDB persistent collections | JD chunks, module/rubric text, PoC guides, redacted Week-1/KT notes | Medium; redacted; access-class metadata |
| **OLTP** | Low-latency operational state | SQLite (WAL) | Active plans, timeline versions, approvals, events, quarantine, audit | Operational + audit retention |
| **Feature store** | Consistent offline/online features | Parquet/DuckDB (offline) + SQLite (online) + registry | Feature snapshots, online values, definitions, lineage | Versioned snapshots |
| **Metadata/registry** | Versions, lineage, policies, run manifests | SQLite + JSON/YAML manifests | Dataset/feature/rule/plan versions, audit metadata | Longest; audit-critical |

> The five layers required by the assignment are Bronze, Silver, OLAP, Vector/Document and OLTP. The feature store and metadata registry are cross-cutting additions required by Tasks 4 and 6.

---

## 5. Execution modes

### 5.1 Batch

```mermaid
flowchart LR
    A["Scheduled trigger"] --> B["Acquire source snapshots"]
    B --> C["Land Bronze + manifest"]
    C --> D["Quality and privacy gates"]
    D -->|"pass"| E["Build Silver"]
    D -->|"fail"| Q["Quarantine + alert"]
    E --> F["Refresh OLAP"]
    E --> G["Refresh vector index"]
    E --> H["Materialize offline features"]
    H --> I["Generate draft plans / promotion sweep"]
    I --> J["Route for human approval"]
    J --> K["Publish approved plans to OLTP"]
```

**Typical jobs:** pre-joining onboarding drafts, quarterly promotion sweeps, catalogue sync, OLAP refresh, drift reports.

### 5.2 On-demand

```mermaid
sequenceDiagram
    autonumber
    participant U as "Employee / Manager / L&D"
    participant API as "FastAPI"
    participant Q as "Quality gates"
    participant FS as "Feature store"
    participant PG as "Plan generator"
    participant DB as "OLTP"
    participant AP as "Approval service"
    U->>API: "Request plan (track, employee, target)"
    API->>Q: "Validate request + case data status"
    Q-->>API: "Pass / warn / blocked"
    API->>FS: "Fetch point-in-time features"
    FS-->>API: "Feature vector + versions"
    API->>PG: "Generate draft plan"
    PG-->>API: "Plan + rationale + rubric mapping"
    API->>DB: "Persist draft + version manifest"
    API->>AP: "Create approval task"
    AP-->>U: "Review draft, edit, approve/reject"
    U->>API: "Approve with comments"
    API->>DB: "Activate plan + audit event"
```

**Typical jobs:** Week-1 onboarding plan, promotion nomination, PoC tagging, manual regeneration.

### 5.3 Event-driven

```mermaid
sequenceDiagram
    autonumber
    participant SRC as "HRMS / Calendar / PMO"
    participant API as "Event API"
    participant OUT as "Event outbox"
    participant LIS as "Event listener"
    participant SE as "Schedule engine"
    participant FS as "Feature store"
    participant DB as "OLTP"
    participant AP as "Approver"
    SRC->>API: "ScheduleChanged / LeaveApproved / MilestoneMoved"
    API->>OUT: "Persist event idempotently"
    OUT->>LIS: "Deliver event"
    LIS->>SE: "Handle event"
    SE->>FS: "Fetch capacity features as-of event time"
    FS-->>SE: "Weekly hours, high-load windows"
    SE->>DB: "Load active plan + current timeline"
    SE->>SE: "Recalculate remaining modules"
    SE->>DB: "Write new timeline version + diff"
    alt Hard deadline at risk
        SE->>AP: "Request decision with options"
        AP-->>SE: "Approve option / extend / reduce scope"
    end
    SE->>DB: "Activate timeline version + audit"
```

**Typical events:** leave approval, shift rotation, release crunch, PoC deadline shift, client travel, evaluation completion.

---

## 6. Interfaces and contracts

### 6.1 Planned API surface

| Method | Path | Purpose | Roles |
|---|---|---|---|
| POST | `/v1/ingest/batch` | Trigger batch ingestion for a source | Platform admin, data steward |
| POST | `/v1/ingest/documents` | Upload/register a document | L&D, manager, HR (scoped) |
| POST | `/v1/events/schedule` | Submit schedule change event | HRMS integration, manager |
| POST | `/v1/events/assignment` | Submit PoC/assignment tag | PoC manager |
| POST | `/v1/plans/generate` | Generate draft plan | L&D, manager |
| GET | `/v1/plans/{plan_id}` | Retrieve plan + rationale | Authorized roles |
| POST | `/v1/plans/{plan_id}/approve` | Approve/reject plan | Manager/L&D |
| POST | `/v1/plans/{plan_id}/recalculate` | Manual recalculation | L&D/manager |
| GET | `/v1/timelines/{plan_id}/versions` | List timeline versions | Authorized roles |
| GET | `/v1/timelines/{plan_id}/diff` | View versioned diff | Authorized roles |
| GET | `/v1/quality/quarantine` | List quarantine records | Data steward, auditor |
| POST | `/v1/quality/quarantine/{id}/reprocess` | Remediate/reprocess | Data steward |
| GET | `/v1/features/{employee_id}` | Retrieve feature vector | Internal/service roles |
| GET | `/v1/audit/events` | Query audit trail | Auditor, compliance |
| GET | `/v1/monitoring/drift` | View drift status | L&D, platform admin |
| GET | `/health` | Liveness/readiness | Operations |

All endpoints enforce authentication, role checks, field-level masking and purpose binding. The prototype may use a local demo identity provider; production should use OIDC/SSO.

### 6.2 Event envelope

| Field | Type | Purpose |
|---|---|---|
| `event_id` | UUID | Unique event identity |
| `event_type` | enum | e.g., `ScheduleChanged` |
| `event_version` | semver | Payload schema version |
| `occurred_at` | ISO-8601 | Business time of the event |
| `produced_at` | ISO-8601 | System time of publication |
| `source` | string | Source system |
| `aggregate_id` | string | Employee/plan/assignment ID |
| `correlation_id` | UUID | End-to-end trace |
| `causation_id` | UUID | Prior event/command |
| `idempotency_key` | string | Deduplication key |
| `pii_class` | enum | Public/internal/confidential/restricted |
| `payload` | object | Event-specific data |

### 6.3 Core event types

| Event | Producer | Consumer | Effect |
|---|---|---|---|
| `EmployeeHired` | HRMS | Batch/on-demand | Create onboarding case |
| `Week1CheckInCompleted` | Manager/HR | Plan generator | Revise onboarding plan |
| `PromotionNominated` | HR/manager | Plan generator | Create promotion development case |
| `AssignmentTagged` | PoC manager | Plan generator | Create PoC ramp-up case |
| `ScheduleChanged` | HRMS/calendar/PMO | Schedule engine | Recalculate timeline |
| `LeaveApproved` | HRMS | Schedule engine | Reduce capacity |
| `PlanApproved` | Approval service | OLTP/notifier | Activate plan |
| `EvaluationCompleted` | Evaluation engine | Feature/outcome store | Record skill lift |
| `CatalogueUpdated` | LMS/L&D | Batch/vector/quality | Refresh modules/rubrics |
| `DriftAlertRaised` | Drift monitor | L&D/platform | Trigger review |

---

## 7. Deployment topology

### 7.1 Prototype (single machine)

```mermaid
flowchart TB
    subgraph HOST["Single workstation or laptop"]
        API["FastAPI process - Uvicorn"]
        UI["Streamlit process"]
        ORC["Orchestrator worker"]
        EVT["Event listener"]
        SQL["SQLite - OLTP, online features, audit"]
        DUCK["DuckDB files - Silver/OLAP/offline features"]
        CHROMA["ChromaDB persistent directory"]
        RAW["Bronze raw files + manifests"]
        ART["Artifacts: plans, timelines, reports, logs"]
    end
    UI --> API
    API --> SQL
    API --> DUCK
    API --> CHROMA
    ORC --> RAW
    ORC --> DUCK
    ORC --> SQL
    EVT --> SQL
    EVT --> DUCK
    API --> ART
```

- Python 3.10+ virtual environment.
- SQLite in WAL mode for concurrent reads/writes.
- DuckDB single-writer discipline; batch/orchestrator owns writes, API uses read connections or a queue.
- ChromaDB persistent client with a local embedding model; deterministic fallback if model unavailable.
- All processes run locally; no network required after setup.
- Optional Docker Compose for reproducibility, but not required by the assignment.

### 7.2 Production evolution (not implemented)

| Prototype | Production option | Trigger to evolve |
|---|---|---|
| SQLite OLTP | PostgreSQL/Cloud SQL | Concurrency, HA, multi-instance |
| DuckDB OLAP | Snowflake/BigQuery/Databricks | Data volume, concurrency, governance |
| ChromaDB | Managed vector DB | Scale, HA, access control |
| Outbox poller | Kafka/SQS/PubSub | Throughput, fan-out, durability |
| Local orchestrator | Airflow/Prefect/Dagster | Complex DAGs, scheduling, observability |
| Demo auth | OIDC/SSO + policy engine | Enterprise identity |
| Local files | Object storage + lakehouse | Scale, retention, lineage |

---

## 8. Security architecture

| Control | Design |
|---|---|
| Authentication | Demo token/session for prototype; OIDC/SSO in production |
| Authorization | Role-based + attribute/field-level checks at API and repository layers |
| Purpose binding | Each request carries a declared purpose; policies restrict data use |
| Data minimization | Only required fields are exposed; vector chunks are redacted |
| Encryption | TLS in production; OS-level encryption/restricted permissions for prototype; document limitation |
| Secrets | Environment variables; no secrets in code or fixtures |
| Logging | Structured logs with correlation IDs; PII redaction; no raw notes |
| Audit | Append-only audit events for access, approvals, changes, exports |
| Retention | Per-class retention/deletion jobs; legal hold support |
| Backups | Versioned snapshots; restore tested |
| Tenant isolation | Single enterprise for prototype; multi-tenant would require row-level isolation |

Detailed RBAC and DPDP mapping: `05-data-quality-privacy-governance.md` §5–6.

---

## 9. Failure modes and mitigations

| Failure | Impact | Detection | Mitigation |
|---|---|---|---|
| Source system unavailable | Stale data | Freshness check | Retry with backoff; use last approved snapshot with freshness flag; alert |
| Malformed batch/file | Bad records | Schema gate | Quarantine batch/records; partial success; dead-letter |
| Schema drift at source | Ingestion failures | Contract tests | Versioned schemas; quarantine; adapter update |
| Duplicate event | Double recalculation | Idempotency key | Deduplicate in outbox/handler |
| Out-of-order event | Wrong timeline | Event-time ordering | Apply by `occurred_at`; reject stale; recompute |
| Embedding model unavailable | Retrieval degraded | Health check | Deterministic TF-IDF/hash fallback; flag low confidence |
| Vector index corruption | Retrieval failure | Query errors | Rebuild from Silver; versioned index |
| SQLite lock contention | API errors | Timeouts | WAL, short transactions, retry, queue writes |
| DuckDB writer conflict | Batch failure | Lock error | Single-writer orchestrator; retry; read replicas |
| Plan generation timeout | No draft | Timing metrics | Bounded search; fallback greedy; async job |
| Missing approval | Plan not active | Workflow SLA | Reminder/escalation; never auto-approve |
| Hard deadline infeasible | Delivery risk | Feasibility check | Escalate options; human decision; versioned diff |
| Clock/timezone error | Wrong dates | Date validation | Asia/Kolkata canonical; ISO-8601; tests |
| Storage full | Pipeline stop | Disk metrics | Retention/cleanup; alerts; artifact rotation |
| PII leak in logs | Compliance breach | Log scans | Redaction filters; tests; audit |

---

## 10. Cross-cutting concerns

| Concern | Design |
|---|---|
| Configuration | YAML/JSON policy files (roles, gates, fairness, schedule, drift) + environment variables |
| IDs | Stable business IDs (`EMP-…`, `JD-…`, `MOD-…`) + UUIDs for events/runs |
| Time | ISO-8601 UTC in storage; Asia/Kolkata for display/scheduling; explicit timezone field |
| Errors | Typed error codes; user-safe messages; detailed internal logs without PII |
| Idempotency | Ingestion keys, event keys, plan version IDs |
| Testing | Unit, contract, integration, E2E, leakage, fairness, parity, failure injection |
| Documentation | ADRs, schemas, API contracts, runbooks, traceability |
| Accessibility | Streamlit defaults; clear labels; no color-only status |
| Localization | English for prototype; text fields support UTF-8 |

---

## 11. Architecture decision records (summary)

| ID | Decision | Alternatives considered | Rationale | Consequences |
|---|---|---|---|---|
| DD-01 | Modular monolith | Microservices | Fits scope, local runtime, 8 MB bundle; clear module boundaries | Single deployable; scale by extraction later |
| DD-02 | Embedded SQLite/DuckDB/ChromaDB | Postgres/warehouse/managed vector DB | Zero-ops, free, offline, reproducible | Concurrency/scale limits; documented evolution path |
| DD-03 | Deterministic rules/scoring core | LLM-first generation | Explainable, testable, no paid API | Less natural-language flexibility; templates required |
| DD-04 | Optional local AI behind interfaces | Mandatory local LLM | Avoids heavy dependencies; graceful fallback | Retrieval quality depends on embeddings; fallback lower quality |
| DD-05 | Event outbox + poller | Kafka/SQS | Event-driven behaviour with SQLite only | Polling latency; upgrade path documented |
| DD-06 | HITL approval gates | Fully automated plans | Assignment requires human authority | Adds workflow latency; improves accountability |
| DD-07 | Point-in-time feature joins | Latest-value joins | Prevents leakage and skew | More complex queries; requires event timestamps |
| DD-08 | Immutable versioned artifacts | Mutable current-state only | Reproducibility, rollback, audit | Storage overhead; version discipline |
| DD-09 | Field-level RBAC + redaction | Role-only coarse access | DPDP minimization and confidentiality | More policy complexity; tests required |
| DD-10 | Capacity-aware scheduling with prerequisite DAG | Simple linear timeline | Mandatory 6→1.5 h/week scenario; no prerequisite breakage | Algorithmic complexity; infeasibility handling |
| DD-11 | Idempotent ingestion/events | Best-effort writes | Retries and duplicates are inevitable | Requires keys/state; slightly more storage |
| DD-12 | Single transformation code path for offline/online | Separate batch and serving code | Prevents training-serving skew | Shared library discipline; performance trade-offs |
| DD-13 | Human-readable policy files | Hard-coded thresholds | Transparency, auditability, easy demo changes | Policy versioning required |
| DD-14 | Local demo auth | Full OIDC in prototype | Fits scope and offline constraint | Not production-grade; documented |
| DD-15 | No external paid APIs in core | Cloud AI services | User constraint; privacy; reproducibility | Local model/embedding limitations |

Full decision rationale and trade-offs: `09-technology-stack.md`.

---

## 12. Architecture acceptance criteria

- [ ] Context and container diagrams show all personas and source systems.
- [ ] Five storage layers have distinct responsibilities and technologies.
- [ ] Batch, on-demand and event-driven paths are shown end-to-end.
- [ ] Every stage has an owner, input, output and failure path.
- [ ] Feature store is shared by all three tracks and both offline/online retrieval.
- [ ] Plan and timeline artifacts are versioned and approval-gated.
- [ ] RBAC and PII controls are enforced at API and repository boundaries.
- [ ] Event handling is idempotent and supports out-of-order/stale events.
- [ ] Hard-deadline infeasibility escalates to a human with options.
- [ ] Production evolution path is documented without over-engineering the prototype.

---

## 13. Related documents

- Personas, journeys and metrics: `01-conops-personas-and-metrics.md`
- Ingestion and storage detail: `04-data-ingestion-and-storage.md`
- Quality, privacy and governance: `05-data-quality-privacy-governance.md`
- Feature store and safeguards: `06-feature-store-skew-leakage-fairness.md`
- Plan/evaluation/schedule: `07-plan-evaluation-schedule-engine.md`
- Versioning/orchestration/drift: `08-versioning-orchestration-observability.md`
- Stack choices: `09-technology-stack.md`
- Directory layout: `10-project-directory-structure.md`
