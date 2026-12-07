# 14 — Ambiguities, Assumptions & Open Questions

**Purpose:** Record everything the assignment does not specify, separate it from actual requirements, and propose safe defaults without silently inventing requirements.
**Rule:** A proposed default is a **design assumption**, not an assignment requirement. It must be confirmed by the stakeholder/professor before being treated as binding.

---

## 1. How to read this register

| Column | Meaning |
|---|---|
| **ID** | Stable ambiguity ID (AMB-xx) |
| **Ambiguity** | What is unclear/contradictory |
| **Source** | Assignment/user text or absence thereof |
| **Impact** | What design area is affected |
| **Proposed default** | Safe design assumption used in this package |
| **Owner** | Who should confirm |
| **Blocking?** | Whether implementation should pause |

Assumptions that are not ambiguities but necessary for design are listed separately as `ASM-xx` in §5.

---

## 2. Scope and business ambiguities

| ID | Ambiguity | Source | Impact | Proposed default | Owner | Blocking? |
|---|---|---|---|---|---|---|
| AMB-01 | Prompt says `Assignment 1(1).docx`; workspace has `Downloads\Assignment 1.docx` | User prompt vs filesystem | Risk of wrong source | Reviewed the only matching file; record assumption | User | No |
| AMB-02 | "Weightage: EC1 - 10" vs rubric weights summing to 100% | Assignment header + rubric | Marks allocation/reporting | Treat EC1 as 10 marks; component marks = weight × 10 | Professor | No |
| AMB-03 | "At least three distinct data categories" then four listed | Task 2 | Ingestion scope | Treat all four (incl. adhoc documents) as required | Professor | No |
| AMB-04 | User says "10-mark evaluation rubric"; document has five weighted components | User prompt + rubric | Mapping | Provide both percentage and marks/10 in `13` | Professor | No |
| AMB-05 | "Real-time schedule recalculation" has no latency target | Task 5 / Solution Scenario | NFR, architecture | Propose p95 ≤5 s API, ≤60 s E2E; label proposed | L&D/platform | No |
| AMB-06 | "Plan relevance" and "rubric clarity" have no formulas | Task 1 | KPIs | Propose approval rate/relevance rating; inter-rater agreement/review time | L&D | No |
| AMB-07 | "Fairness parity" has no definition, groups or threshold | Task 1/Task 4 | Feature fairness, evaluation | Propose parity of plan coverage/quality across shift/leave groups; gap ≤0.10; require confirmation | HR/legal/L&D | **Yes** |
| AMB-08 | DPDP consent, retention, data-principal rights and cross-border specifics are not defined | Task 3 | Governance/storage | Propose purpose-specific consent, per-class retention, rights workflow; require HR/legal sign-off | HR/legal/DPO | **Yes** |
| AMB-09 | "Sharp conflicts in feedback" has no threshold | Task 3 | Quality gates | Propose configurable rules: opposing recommendations, rating-summary polarity mismatch, score gap ≥2 points | L&D/HR | No |
| AMB-10 | Mandatory fields and source schemas are not provided | Task 2/Task 3 | Ingestion, quality | Propose contracts in `11`; confirm with data owners | HR/L&D/IT | **Yes** (for final implementation) |
| AMB-11 | Approval SLAs, committee composition/quorum not specified | Task 1/Task 5 | HITL workflow | Propose manager+L&D approval; committee decides promotion; SLA 2 business days | HR/L&D | No |
| AMB-12 | No policy for hard deadlines when capacity drops | Task 5 | Schedule engine | Propose escalation with options (extend, reduce scope, add capacity, defer); never silently move hard deadline | PoC/L&D | **Yes** |
| AMB-13 | Precedence between JD, Week-1 notes and PoC brief is not stated | Task 2 | Reconciliation | Propose JD authoritative; brief authoritative for temporary scope; notes add context; conflicts flagged | L&D/HR | No |
| AMB-14 | "Outdated JD/rubric version" has no definition | Task 3 | Quality gates | Propose: no version, superseded status, effective window ended, or newer approved version exists | L&D | No |
| AMB-15 | Whether generative AI/LLM is expected, and which embedding model | Assignment allows rules/embeddings; no LLM requirement | Stack/design | Deterministic core; optional local LLM/embeddings; no paid API | Professor/user | No |
| AMB-16 | Reviewer assignment (SME vs manager) and SME availability | Task 5 | Evaluation workflow | Propose module-type rules; fallback reviewer; conflict-of-interest reassignment | L&D | No |
| AMB-17 | Scale/volumes/concurrency not specified | Assignment | NFR/storage | Propose small synthetic scale (16 employees, 40 modules, 50 docs); design for growth | Professor | No |
| AMB-18 | Authentication/SSO requirements not specified | Task 3 | Security architecture | Propose demo auth; production OIDC/SSO; RBAC enforced | IT/security | No |
| AMB-19 | Working week, holidays, timezone and leave calendar not specified | Task 5 | Scheduling | Propose Mon–Fri, Asia/Kolkata, configurable holidays; UTC storage | HR | No |
| AMB-20 | Event transport/webhook standard not specified | Task 5/Task 6 | Event architecture | Propose SQLite outbox + poller; upgrade path to Kafka/SQS | Platform | No |
| AMB-21 | Catalogue/module/competency formats and taxonomy not provided | Task 2/Task 4 | Ingestion/features | Propose schemas in `11`; controlled skill taxonomy | L&D | Yes (for final implementation) |
| AMB-22 | "Automatic adjustment" autonomy boundary is unclear | Task 5 | HITL/schedule | Propose automatic recalculation + human approval when hard deadlines/scope change | L&D | No |
| AMB-23 | Skill-lift measurement method not specified | Task 1 | Metrics/evaluation | Propose pre/post rubric score delta and pass rate; require L&D confirmation | L&D | No |
| AMB-24 | Plan horizon/time-box defaults not specified | Task 5 | Plan engine | Propose onboarding 12 weeks, promotion cycle, PoC assignment window; configurable | L&D | No |
| AMB-25 | Multi-tenancy/multi-enterprise not specified | Assignment | Architecture | Assume single enterprise for prototype | Professor | No |
| AMB-26 | Data residency/cross-border transfer posture not specified | DPDP | Governance | Assume local-only processing; no external APIs; legal review | Legal/DPO | Yes |
| AMB-27 | Audit retention and tamper-evidence requirements not specified | Task 3/Task 6 | Audit design | Propose append-only hash chain, 7-year retention (configurable) | Compliance | No |
| AMB-28 | Availability of promotion/PoC outcome labels for backtesting not specified | Task 4 | Leakage/backtesting | Propose synthetic labels only; no outcome features at inference; temporal splits | L&D/data | No |
| AMB-29 | Demo format (video vs live) and environment not fixed | Submission Format | Demo plan | Prepare both; video ≤5 min + live fallback | User | No |
| AMB-30 | "Adhoc documents" scope is open-ended | Task 2 | Ingestion/vector | Propose transcripts, KT docs, meeting notes, email exports; opt-in for email | L&D | No |

---

## 3. Direct contradictions / wording risks

| ID | Finding | Treatment |
|---|---|---|
| C-01 | "At least three" vs four listed categories | Treat four as required; note the wording |
| C-02 | EC1 10 marks vs 100% rubric | Provide both mappings |
| C-03 | "Never auto-approve promotions or fail probation" vs "automatic adjustment" | Automatic recalculation is allowed; high-impact decisions remain human |
| C-04 | "AI-enabled" vs no LLM requirement | Rules/scoring/embeddings/retrieval are explicitly allowed; LLM optional |
| C-05 | "Real-time" vs local prototype | Treat as event-driven with proposed latency targets, not sub-second guarantee |
| C-06 | "Fairness" vs no definition | Propose a definition and flag for confirmation |
| C-07 | "Synthetic data" vs "realistic" | Use realistic but clearly fictitious data; no real PII |
| C-08 | "Single archive ≤8 MB" vs model/data size | Exclude models/large data; use Drive link if needed |

---

## 4. Questions to the professor/stakeholder (prioritized)

### P0 — answer before implementation

1. **Fairness (AMB-07):** Which groups and parity metric should be used? Is a max-min gap ≤0.10 acceptable, or is a specific statistical test required?
2. **DPDP (AMB-08, AMB-26):** What consent basis, retention periods, data-principal workflow and cross-border posture should the prototype assume? Is local-only acceptable?
3. **Hard deadlines (AMB-12):** When a capacity drop makes a PoC deadline infeasible, should the system extend the deadline, reduce scope, add capacity, or only escalate? Who approves?
4. **Data contracts (AMB-10, AMB-21):** Are the proposed mandatory fields and catalogue schemas acceptable, or will sample source formats be provided?
5. **Scale (AMB-17):** What volumes/concurrency should the prototype demonstrate?

### P1 — answer before final report

6. **Metrics (AMB-05, AMB-06, AMB-23):** Are the proposed KPI definitions/targets acceptable?
7. **Approvals (AMB-11):** Who approves plans, timeline changes and promotion dossiers? What SLA?
8. **LLM/embeddings (AMB-15):** Is a deterministic core acceptable, or is a local LLM expected? May an embedding model be downloaded?
9. **Reviewers (AMB-16):** How are SMEs assigned, and what is the fallback?
10. **Calendar (AMB-19):** What working week/holiday calendar should scheduling use?

### P2 — nice to confirm

11. **Audit (AMB-27):** Retention and tamper-evidence expectations.
12. **Demo (AMB-29):** Video vs live preference.
13. **Adhoc scope (AMB-30):** Which document types are in scope.

---

## 5. Assumptions register (design assumptions, not requirements)

| ID | Assumption | Rationale | Risk if wrong |
|---|---|---|---|
| ASM-01 | Single enterprise, single tenant | Prototype scope | Multi-tenant redesign |
| ASM-02 | English content; India/Asia-Kolkata context | Assignment context | Localization work |
| ASM-03 | 16 employees, 40 modules, 50 documents for demo | Fits laptop/8 MB | Scale issues |
| ASM-04 | Nightly batch; quarterly promotion sweep | Common enterprise cadence | Schedule changes |
| ASM-05 | Weekly learning hours are declared/HRMS-derived, not auto-tracked | No time-tracking source specified | Capacity accuracy |
| ASM-06 | Module durations are linear hours; no complex calendar constraints | Simplicity | Scheduling realism |
| ASM-07 | Hard prerequisites block; soft prerequisites advise | Standard catalogue semantics | Plan ordering |
| ASM-08 | Hard deadlines are PoC/delivery milestones; learning deadlines are soft | Assignment language | Escalation policy |
| ASM-09 | Promotion/PoC outcomes are labels only, never inference features | Leakage prevention | Model design |
| ASM-10 | Protected attributes are excluded from features | Fairness/privacy | Legal review |
| ASM-11 | Leave/shift affect capacity only | Fairness requirement | Bias risk |
| ASM-12 | Local embeddings with deterministic fallback | Offline constraint | Retrieval quality |
| ASM-13 | No paid APIs in core | User constraint | Architecture change |
| ASM-14 | Demo auth is local; production uses OIDC | Scope | Security gap |
| ASM-15 | SQLite/DuckDB/ChromaDB are sufficient at demo scale | Stack recommendation | Performance |
| ASM-16 | Audit retention 7 years (configurable) | Common practice | Legal mismatch |
| ASM-17 | Plan horizon defaults: onboarding 12 weeks, promotion cycle, PoC window | Practical defaults | Policy mismatch |
| ASM-18 | Buffer of ~10% in schedules | Risk management | Timeline accuracy |
| ASM-19 | Reviewer SLA 2 business days | Workflow realism | Approval delays |
| ASM-20 | Synthetic data is clearly fictitious and safe to share | Privacy | None |

---

## 6. Decisions already made in this package (for transparency)

These are **design decisions**, not assignment requirements. They are documented so reviewers can challenge them.

| Decision | Where | Why |
|---|---|---|
| Modular monolith | `03` DD-01 | Scope/local runtime |
| Embedded stores | `03` DD-02 | Zero-ops/offline |
| Deterministic core | `03` DD-03 | Explainability/no paid API |
| Optional local AI | `03` DD-04 | Flexibility/offline |
| Event outbox | `03` DD-05 | Event-driven with SQLite |
| HITL gates | `03` DD-06 | Assignment guardrail |
| Point-in-time joins | `03` DD-07 | Leakage/skew |
| Immutable versions | `03` DD-08 | Reproducibility |
| Field-level RBAC | `03` DD-09 | DPDP/confidentiality |
| Capacity-aware scheduling | `03` DD-10 | 6→1.5 h/week |
| JD precedence over notes | `04` §6.4 | Authoritative source |
| Fallback for missing schedule | `05` §3.2 | Keep plans moving, visibly |
| Proposed fairness threshold 0.10 | `06` §7.3 | Concrete, reviewable |
| Proposed latency targets | `01` §7.1 | Measurable NFRs |

---

## 7. What we will not decide without confirmation

1. Legal basis/consent language under DPDP.
2. Retention periods and deletion obligations.
3. Fairness groups/thresholds that could affect real employees.
4. Hard-deadline trade-offs (scope vs schedule vs cost).
5. Promotion committee composition and visibility.
6. Production identity/SSO and security standards.
7. Whether an LLM is required and which model may be used.
8. Real source-system contracts and mandatory fields.

---

## 8. Impact if ambiguities remain unresolved

| Area | Impact |
|---|---|
| Fairness | Feature/evaluation design may not satisfy evaluator's definition |
| DPDP | Governance claims may be challenged; retention/consent gaps |
| Hard deadlines | Schedule engine may choose an unacceptable policy |
| Data contracts | Ingestion/quality gates may not match real sources |
| Metrics | KPIs may be judged unmeasurable or arbitrary |
| Scale | Storage/performance choices may be questioned |
| LLM | Tool justification may miss an expected capability |
| Demo | Format/time constraints may cause avoidable mark loss |

---

## 9. Resolution log (to be updated)

| ID | Decision | Decided by | Date | Impact |
|---|---|---|---|---|
| — | Pending | — | — | — |

---

## 10. Related documents

- Five-pass review: `00-assignment-review.md`
- Traceability: `02-requirements-traceability-matrix.md`
- Rubric mapping: `13-evaluation-rubric-mapping.md`
