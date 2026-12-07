# 01 — CONOPS, Personas, Human-in-the-Loop Controls & Metrics

**Assignment task:** 1 — Concept of Operations (CONOPS) & Problem Framing
**Requirements covered:** T1-01 … T1-10, BR-01 … BR-12
**Status:** Architecture baseline; proposed metrics and targets require stakeholder confirmation.

---

## 1. Purpose and scope

### 1.1 Purpose

Define how the L&D Competency, Onboarding & Career Progression System operates across its three employee journeys, who uses it, where humans must approve or intervene, which execution modes it supports, what it must never do, and how success is measured.

### 1.2 In scope

- New-hire onboarding plan generation, including Week-1 undocumented expectations.
- Internal promotion/role-growth development plans.
- Temporary assignment, secondment, short-project and PoC ramp-up plans.
- Post-training evaluation criteria and reviewer sign-off.
- Event-driven timeline recalculation and versioned diffs.
- Data ingestion, quality gates, feature store, versioning, orchestration and governance that support the above.

### 1.3 Out of scope (explicit)

- Final promotion, probation, termination, compensation or disciplinary decisions.
- Replacing HR case management, payroll, LMS authoring or performance-management systems.
- Real-time collaboration, chat or video assessment.
- Production identity federation, procurement, or enterprise-scale deployment.
- Legal interpretation of the DPDP Act; controls are proposed for HR/legal review.

These exclusions follow from the assignment's "never auto-approve" boundary and from the prototype's 10-mark scope. They are **design scoping decisions**, not requirements added to the assignment.

---

## 2. Operating concept

### 2.1 One pipeline, three journeys, four cases

The system uses **shared pipeline stages** and **track-specific configuration**:

```
Sources → Ingestion → Quality Gates → Bronze/Silver → Features
        → Plan & Evaluation Generation → HITL Approval
        → OLTP Active Plan → Event-Driven Timeline Recalculation
        → Evaluation & Sign-off → Audit/Drift Monitoring
```

| Track | Trigger | Primary evidence | Target model | Output |
|---|---|---|---|---|
| Onboarding | Pre-joining batch; Week-1 check-in | Resume, interview feedback, JD, Week-1 notes | JD competencies + local expectations | Onboarding plan, evaluation checkpoints |
| Promotion | Nomination or periodic sweep | Target JD, competency matrix, appraisals, project history, 360/mentor feedback | Target role competency profile | Development plan; readiness evidence for human committee |
| PoC / temporary assignment | Assignment tagging or PoC brief | Current stack, target stack, brief, delivery milestones | Target stack/role delta | Time-boxed ramp-up plan aligned to milestones |
| Malformed (case 4) | Any ingestion | Intentionally defective record | N/A | Quarantine with reason codes; no plan corruption |

### 2.2 Operating principles

1. **Human authority:** AI recommends and drafts; accountable humans approve.
2. **Evidence over assertion:** every gap, module and timeline decision cites its source.
3. **No silent failure:** invalid data is quarantined; plans that depend on it are blocked or explicitly provisional.
4. **Capacity is not capability:** leave, shifts and travel affect available hours, not perceived skill or commitment.
5. **Point-in-time correctness:** plans use information available at decision time; future outcomes never leak into features.
6. **Reproducibility:** every plan and timeline can be reconstructed from versioned inputs.
7. **Minimum necessary data:** collect and expose only what the decision requires.
8. **Explainability:** plans show rationale, confidence, sources and alternatives.

---

## 3. Personas

### 3.1 Persona catalogue

| Persona | Goals | Responsibilities | Pain points | System interactions | Data visibility |
|---|---|---|---|---|---|
| **Employee (learner)** | Understand what to learn, why, and when; balance work and learning | Provide context, complete modules, submit evidence, request schedule changes | Generic training; unclear priorities; plans that ignore workload | View own plan/timeline, accept/decline modules, submit evidence, request changes, view own evaluation results | Own plan, own evaluations, own availability; **not** confidential interview notes, 360 raw comments, promotion committee inputs |
| **Reporting manager** | Ensure team capability and delivery; support development | Validate role context, nominate for promotion, approve onboarding/PoC plans, confirm capacity, review outcomes | Lack of visibility into readiness; plans that conflict with delivery | Review draft plans, approve/reject, provide context, confirm fallback capacity, view team dashboards | Team plans and aggregate readiness; restricted access to confidential notes |
| **Hiring manager** | Ensure new hire ramps up to role expectations | Share JD context, interview feedback, Week-1 expectations | Mismatch between hiring intent and actual onboarding | Review onboarding draft; confirm Week-1 expectations | New-hire case data within hiring scope |
| **PoC / assignment manager** | Deliver PoC/project on time | Define brief, target stack, milestones, success criteria; confirm urgency | Ramp-up delays; unclear current skills | Create assignment tag, review PoC plan, approve scope/time changes | Assignment brief, plan, relevant employee skills; not HR-confidential data |
| **L&D partner** | Curate catalogue, ensure plan quality and governance | Maintain modules/prerequisites/rubrics; review plans; approve policy exceptions; monitor metrics | Catalogue drift; inconsistent plan quality; manual coordination | Approve plans, manage catalogue, resolve quality escalations, view analytics | All learning data, plan analytics; PII minimized |
| **SME assessor** | Objectively assess post-training competence | Review evidence, score rubrics, sign off, provide feedback | Unclear criteria; inconsistent scoring | View assigned evaluations/evidence, score rubric, sign off, request rework | Technical evidence for assigned modules; masked PII |
| **HR / People Ops** | Run fair promotion and onboarding processes | Maintain HRMS data, manage promotion cycles, ensure policy compliance | Data quality; audit burden; inconsistent decisions | Manage nominations, view process status, audit decisions | HR master data, promotion process; restricted committee inputs |
| **Promotion committee** | Make defensible promotion decisions | Review evidence and recommendations; decide | Information overload; inconsistent evidence | View promotion dossier and AI recommendation (advisory only); record decision outside or via approved workflow | Promotion-relevant evidence; no raw PII beyond need |
| **Compliance / auditor** | Verify DPDP, RBAC and auditability | Review access, consent, retention, decision logs | Missing evidence; untraceable changes | Read-only audit dashboards, export audit evidence | Audit logs and metadata; PII minimized |
| **Data steward** | Keep data fit for purpose | Resolve quarantine, correct source data, approve reprocessing | Unclear ownership; repeated bad records | Quarantine queue, remediation, reprocess, quality dashboards | Quarantined records within stewardship scope |
| **Platform administrator** | Keep the system running | Deploy, monitor, back up, manage access | Operational complexity; security risk | Operations console, logs, health checks | Technical metadata; business data only as authorized |

### 3.2 Persona boundaries

- **Managers do not see** raw 360 comments or promotion committee deliberations unless explicitly authorized by HR policy.
- **SMEs do not see** compensation, appraisal history or promotion outcomes; they see only the evidence needed for the assigned rubric.
- **Employees do not see** other employees' plans, ratings or feedback.
- **Auditors do not see** raw PII; they see access/decision evidence and masked samples.
- **Administrators do not make business decisions** and should not have standing access to confidential HR content.

These boundaries implement the assignment's requirement to restrict interview notes, promotion committee inputs and calendar details by role.

---

## 4. Journey CONOPS

### 4.1 Journey A — New-hire onboarding

**Trigger:** Pre-joining batch (nightly) and Week-1 check-in (on-demand).

**Inputs:**
- Resume (structured extraction: skills, experience, education, certifications).
- Interview feedback (strengths, improvement areas, ratings, recommendation).
- Official JD (versioned, effective-dated).
- Week-1 unsaid expectations (handoffs, legacy tool quirks, informal stakeholder expectations).
- Learning catalogue and prerequisites.
- Manager-confirmed availability.

**Flow:**
1. Ingest and validate all records; quarantine malformed inputs.
2. Resolve employee, role and JD versions.
3. Extract and reconcile Week-1 expectations against the formal JD:
   - **Aligned** — reinforces JD.
   - **Extends** — adds local context not in JD.
   - **Conflicts** — contradicts JD; flag for manager/L&D review.
4. Compute gap features (skill match, interview improvement severity, local responsibility delta).
5. Retrieve candidate modules; enforce prerequisites; schedule within confirmed capacity.
6. Attach evaluation rubric and reviewer for each module.
7. Present draft plan to manager and L&D partner; employee can comment.
8. On approval, publish plan to OLTP; schedule checkpoints.
9. Recalculate on leave/shift/release events; record versioned diff.
10. Evaluate modules; SME/manager sign-off; update skill-lift metrics.

**HITL:** Manager and L&D partner approve the plan. Probation decisions remain entirely human and are outside the system.

**Run mode:** Batch (pre-joining draft) + on-demand (Week-1 revision) + event-driven (schedule changes).

**Output:** Versioned onboarding plan, timeline, evaluation checkpoints, rationale and source citations.

### 4.2 Journey B — Internal promotion / role growth

**Trigger:** Promotion nomination or periodic promotion sweep (batch), or on-demand nomination.

**Inputs:**
- Current and target JD (versioned).
- Competency matrix for target role.
- Past appraisals.
- Project delivery history.
- 360/mentor feedback.
- Learning catalogue, prerequisites and capacity.

**Flow:**
1. Validate nomination and target role; check target JD/matrix currency.
2. Compute current proficiency from multiple evidence sources with confidence.
3. Compute readiness gaps against target competency levels.
4. Retrieve modules and build a development plan; explicitly distinguish **development needs** from **promotion eligibility**.
5. Attach rubrics and reviewers; include evidence expectations suitable for a promotion dossier.
6. Route draft to employee, manager and L&D partner; promotion committee sees an advisory summary only after human review.
7. Publish approved development plan; recalculate on schedule events.
8. Evaluation results inform future development, **not** automatic promotion.

**HITL:** Employee, manager, L&D partner review; promotion committee decides. The system never auto-approves or auto-rejects a promotion.

**Run mode:** Batch sweep + on-demand nomination + event-driven recalculation.

**Output:** Development plan, evidence summary, readiness gaps, evaluation checkpoints, advisory recommendation with rationale.

### 4.3 Journey C — Temporary assignment / PoC shift

**Trigger:** Assignment tagging, PoC brief ingestion, or manager request (on-demand); milestone/deadline events (event-driven).

**Inputs:**
- Current stack and demonstrated skills.
- Target stack/platform/framework.
- PoC/assignment brief, success criteria and delivery milestones.
- Tight delivery window.
- Employee availability and high-load windows.

**Flow:**
1. Validate assignment brief and target stack; identify current-versus-target delta.
2. Compute ramp-up urgency from deadline proximity and criticality.
3. Select the minimum viable module set that covers critical gaps; prioritize just-in-time learning.
4. Align modules and checkpoints to milestones; flag infeasible plans early.
5. Attach demo-based rubrics and PoC manager/SME reviewers.
6. Approve with PoC manager; publish.
7. Recalculate on deadline shifts, release crunches, travel or leave; escalate if the hard deadline is at risk.
8. Evaluate via demo/artefact; record outcome and lessons learned.

**HITL:** PoC manager approves scope and any hard-deadline change; SME signs off technical evaluation.

**Run mode:** On-demand (assignment creation) + event-driven (milestone/schedule changes) + batch (catalogue refresh).

**Output:** Time-boxed ramp-up plan, milestone-aligned timeline, demo rubrics, risk flags.

### 4.4 Cross-journey comparison

| Dimension | Onboarding | Promotion | PoC / temporary assignment |
|---|---|---|---|
| Primary decision | What does this new hire need to become productive? | What development closes the target-role gap? | What is the minimum ramp-up to deliver on time? |
| Evidence emphasis | Resume + interview + JD + Week-1 notes | Target JD + matrix + appraisals + projects + 360 | Current stack + target stack + brief + milestones |
| Time horizon | Weeks 1–12 (typical; configurable) | Weeks–months | Days–weeks, deadline-bound |
| Hard deadline | Probation/onboarding milestone (human-owned) | Promotion cycle (human-owned) | PoC/delivery milestone (often hard) |
| Key risk | Generic plan ignores local expectations | Bias or leakage in readiness scoring | Infeasible plan after capacity drop |
| Human approver | Manager + L&D | Manager + L&D + committee | PoC manager + SME |

The time horizons are **illustrative defaults**, not assignment requirements.

---

## 5. Human-in-the-loop (HITL) controls

### 5.1 Interaction posture

| Level | Posture | Examples |
|---|---|---|
| L0 — Inform | System displays facts and sources | Skill gap dashboard, timeline diff |
| L1 — Recommend | System ranks/selects with rationale | Module recommendations, readiness gaps |
| L2 — Draft | System creates an editable artefact | Draft plan, draft rubric mapping, draft schedule |
| L3 — Require approval | Human must approve before effect | Plan activation, promotion recommendation, hard-deadline change |
| L4 — Human-only | System must not decide | Promotion decision, probation outcome, termination, compensation |

The system operates at **L1–L3**; **L4 decisions are explicitly excluded**.

### 5.2 Mandatory control points

| Control point | Approver(s) | System behaviour | Evidence |
|---|---|---|---|
| Plan activation (all tracks) | Manager + L&D partner (onboarding/promotion); PoC manager (PoC) | Cannot activate without approval; records approver, timestamp, version | Approval record |
| Promotion recommendation | Manager + L&D; committee decides | Advisory only; no auto-decision; shows gaps and uncertainty | Dossier + approval |
| Probation outcome | Manager + HR | System provides learning evidence only; never fails/passes probation | HR decision record |
| Hard-deadline change | PoC manager + L&D | Proposes options; requires explicit choice | Timeline version + approval |
| Rubric change | L&D partner + SME | Versioned; cannot silently alter active evaluations | Rubric version |
| Quarantine override | Data steward + data owner | Requires justification; audit logged | Quarantine resolution |
| Drift response | L&D partner + platform owner | Human reviews alerts and approves retraining/rule changes | Drift review record |
| Access exception | Data owner + compliance | Time-bound, purpose-bound; audit logged | Access grant |

### 5.3 Human factors

- **Explainability:** every recommendation shows contributing evidence, formula/feature names, confidence and source links.
- **Uncertainty:** low-confidence or conflicting evidence is surfaced, not hidden.
- **Editability:** humans can edit plans; edits are versioned and become training/feedback signals only with consent.
- **No automation bias:** UI must not preselect "approve"; high-impact actions require explicit confirmation.
- **Appeals:** employees can dispute data, recommendations and evaluation scores; disputes are audited.
- **Workload:** approvals batched where safe; SLA targets defined (proposed: plan review ≤2 business days).

---

## 6. Run modes

| Mode | Trigger | Latency expectation | Example workloads | Processing |
|---|---|---|---|---|
| **Batch** | Schedule (nightly/weekly/quarterly) | Minutes–hours | Pre-joining prep, promotion sweeps, catalogue sync, OLAP refresh, drift jobs | Full/incremental snapshots; idempotent runs |
| **On-demand** | User/API request | Seconds–minutes | Week-1 plan creation, promotion nomination, PoC tagging, plan regeneration | Synchronous API with async long-running jobs where needed |
| **Event-driven** | Business event/webhook/poll | Seconds | Leave approval, shift change, release crunch, PoC deadline shift, evaluation completion | Outbox + listener; idempotent handler; versioned recalculation |

### 6.1 Mode selection rules

- Use **batch** when the trigger is periodic or the dataset is large and freshness can tolerate delay.
- Use **on-demand** when a human is waiting for a specific artefact.
- Use **event-driven** when an external change invalidates an active plan or timeline.
- All modes share the **same validation, feature and planning logic** to prevent skew.

---

## 7. Operational constraints

| Constraint | Implication | Source |
|---|---|---|
| Synthetic data only | No real employee data; fixtures must be clearly fictitious | User UC-01 |
| No paid APIs | Deterministic core; local embeddings/LLM optional; no external inference | User UC-02 |
| Local/offline runtime | Embedded stores; cached models; no mandatory cloud | Design decision |
| ≤8 MB submission or Drive link | Exclude model weights and large raw files; use manifests/fixtures | Assignment |
| ≤5 min demo | Pre-seeded data; one-click event trigger; scripted flow | Assignment |
| Batch + on-demand + event | Three execution paths must be demonstrated | Assignment |
| DPDP/RBAC | Consent, purpose limitation, masking, access control, audit | Assignment |
| Human approval | No autonomous promotion/probation decisions | Assignment |
| Explainability/audit | Every plan/timeline change traceable | Assignment |
| India context | Asia/Kolkata timezone; English; DPDP Act | Assignment |
| Single enterprise | No multi-tenant isolation required for prototype | Assumption |
| Prototype scale | Small synthetic dataset; design for growth | Assumption |

### 7.1 Proposed non-functional targets

These targets are **proposed for confirmation**; the assignment does not specify numbers.

| NFR | Proposed target | Measurement |
|---|---|---|
| Schedule update latency (API) | p95 ≤ 5 seconds | Timed event-to-diff API call |
| Schedule update latency (end-to-end) | p95 ≤ 60 seconds | Event ingestion → approved diff available |
| Plan generation latency | p95 ≤ 10 seconds for one employee | API timing |
| Availability (demo/prototype) | 99.5% during evaluation window | Health checks |
| Data quality pass rate | ≥98% of valid synthetic records | Gate metrics |
| Quarantine false-positive rate | ≤2% | Steward review |
| Offline/online feature parity | 100% match on test entities | Parity tests |
| Prerequisite violations | 0 in generated plans | Plan validation |
| Audit coverage | 100% of approvals/changes | Audit log completeness |
| PII exposure in logs/UI | 0 unmasked instances | Log/UI scans |
| Fairness parity gap | ≤0.10 (proposed metric) | Fairness report |
| Plan reproducibility | 100% reconstructable | Version replay test |

---

## 8. Must-not-do boundaries

These are **hard guardrails**. Violations are defects, not configuration choices.

1. **Never auto-approve a promotion.** The system may recommend and draft; a human committee decides.
2. **Never auto-fail or auto-pass probation.** The system supplies learning evidence only.
3. **Never make termination, compensation, disciplinary or hiring decisions.**
4. **Never use protected attributes** (gender, age, caste, religion, marital status, disability, pregnancy, sexual orientation) or proxies in scoring, ranking or plan intensity.
5. **Never penalise approved leave or rotational shifts.** These may reduce available hours, not capability or commitment scores.
6. **Never use future outcomes** (promotion results, PoC success, post-training scores) as features for plan generation or backtesting.
7. **Never let quarantined data reach features, plans or metrics.** No silent bypass.
8. **Never expose raw PII, interview notes, 360 comments, promotion committee inputs or calendar details** beyond authorized roles and purposes.
9. **Never send data to paid/external AI APIs** in the core path; no unapproved third-party sharing.
10. **Never invent modules, prerequisites or rubric criteria** that do not exist in the approved catalogue.
11. **Never activate an unapproved plan** or silently move a hard delivery deadline.
12. **Never overwrite raw/Bronze data** or delete audit evidence.
13. **Never hide uncertainty or conflicting evidence**; surface it for human review.
14. **Never use leave/shift data for performance evaluation**; use it only for capacity planning.
15. **Never train or fine-tune on employee data without consent and an approved purpose.**

---

## 9. Data source map

### 9.1 Structured sources

| Source | Data | Owner | Frequency | Sensitivity | Target layer |
|---|---|---|---|---|---|
| HRMS employee master | ID, role, department, manager, joining date, employment type, status | HR | Daily/batch | PII, confidential | Bronze → Silver → OLTP |
| HRMS leave/shift | Leave, shift pattern, availability | HR | Event/daily | Confidential | Bronze → Silver → features |
| ATS | Interview feedback, ratings, recommendation | Hiring/HR | On-demand/batch | Highly confidential | Bronze → Silver (restricted) |
| JD repository | Role JDs, versions, effective dates | HR/L&D | On change | Internal | Bronze → Silver → Vector |
| Competency matrix | Role competencies and required levels | L&D/HR | On change | Internal | Bronze → Silver |
| Appraisal system | Ratings, summaries, promotion recommendations | HR | Cycle-based | Highly confidential | Bronze → Silver (restricted) |
| 360/mentor feedback | Ratings, comments, relationships | HR | Cycle-based | Highly confidential | Bronze → Silver (restricted) |
| Project/PoC systems | Project history, stack, milestones, outcomes | Delivery/PoC office | Event/daily | Internal/confidential | Bronze → Silver → features |
| LMS/LXP catalogue | Modules, prerequisites, duration, rubrics | L&D | Daily/weekly | Internal | Bronze → Silver → OLAP/Vector |
| Calendar/sprint/release | Availability, high-load windows, milestones | Delivery/PMO | Event/daily | Confidential | Bronze → Silver → features |

### 9.2 Unstructured / semi-structured sources

| Source | Format | Parsing approach | Sensitivity | Storage |
|---|---|---|---|---|
| Resumes | PDF/DOCX | Text extraction, section parsing, skill/experience extraction | PII | Bronze raw (restricted); Silver structured; redacted chunks in Vector |
| Interview feedback | Text/forms | Structured field extraction; sentiment/competency tagging | Highly confidential | Bronze; Silver restricted; **not** indexed for broad retrieval |
| Week-1 unsaid expectations | Notes/email/chat exports | Category extraction, claim extraction, JD reconciliation | Confidential | Bronze; Silver claims; redacted Vector chunks |
| Appraisal/360 notes | Text/forms | Structured ratings + comment themes | Highly confidential | Bronze; Silver restricted |
| PoC/assignment briefs | DOCX/PDF/text | Section extraction, milestone/stack extraction | Confidential | Bronze; Silver; Vector |
| Transcripts | Text/VTT | Speaker turns, topic/competency extraction | Confidential | Bronze; Vector (redacted) |
| KT documents | PDF/DOCX/wiki | Chunking, topic extraction, prerequisite hints | Internal | Bronze; Vector |
| Meeting notes | DOCX/text | Action/decision/expectation extraction | Confidential | Bronze; Vector (redacted) |

### 9.3 Source-to-journey mapping

| Source | Onboarding | Promotion | PoC |
|---|:---:|:---:|:---:|
| Resume | ● | ○ | ○ |
| Interview feedback | ● | | |
| Official JD | ● | ● (target) | ○ |
| Week-1 notes | ● | | |
| Competency matrix | ○ | ● | ○ |
| Appraisals | | ● | |
| Project history | ○ | ● | ○ |
| 360/mentor feedback | | ● | |
| Current/target stack | ○ | ○ | ● |
| PoC/assignment brief | | | ● |
| Schedule/leave/shift | ● | ● | ● |
| Learning catalogue/rubrics | ● | ● | ● |
| Transcripts/KT/meeting notes | ○ | ○ | ○ |

● = primary; ○ = supporting/optional.

---

## 10. Success metrics

All targets are **proposed**. The assignment names the metric categories but does not define formulas or thresholds.

### 10.1 Business metrics

| ID | Metric | Definition / formula | Proposed target | Data source |
|---|---|---|---|---|
| BM-01 | Plan relevance | % of plans approved without material change; employee relevance rating ≥4/5 | ≥80% approval; ≥4.0/5 | Approvals, survey |
| BM-02 | Time-to-productivity | Days from start to first independent task vs baseline | 20% reduction | Manager confirmation |
| BM-03 | Promotion readiness turnaround | Days from nomination to reviewed development plan | ≤10 business days | Workflow timestamps |
| BM-04 | PoC ramp-up | Days to first PoC contribution vs deadline | Within planned ramp window | PoC milestones |
| BM-05 | Training completion | Completed modules / planned modules | ≥85% | LMS/plan status |
| BM-06 | Skill lift | Pre/post rubric score delta; % meeting pass threshold | ≥15-point lift; ≥80% pass | Evaluations |
| BM-07 | Schedule adherence | Modules completed by planned date / total | ≥80% | Timeline vs actuals |
| BM-08 | Manager/SME satisfaction | Post-plan/evaluation rating | ≥4/5 | Survey |

### 10.2 ML/AI metrics

| ID | Metric | Definition / formula | Proposed target | Data source |
|---|---|---|---|---|
| MM-01 | Retrieval precision@k | Relevant modules in top-k / k, judged against labelled synthetic pairs | ≥0.75 @ k=5 | Offline evaluation |
| MM-02 | Gap coverage | Weighted gap covered by selected modules / total weighted gap | ≥0.85 | Plan output |
| MM-03 | Prerequisite validity | Plans with zero prerequisite violations / total plans | 100% | Plan validator |
| MM-04 | Rubric alignment | Modules with a valid rubric and reviewer / planned modules | 100% | Plan output |
| MM-05 | Plan acceptance | Approved without material edit / generated | ≥80% | HITL log |
| MM-06 | Recommendation explainability | Plans with source citations for every module/gap | 100% | Plan output |
| MM-07 | Offline/online parity | Matching feature values / tested values | 100% | Parity tests |
| MM-08 | Leakage canary pass | Canary tests passed / total | 100% | Test suite |
| MM-09 | Fairness parity gap | Max-min plan quality/coverage across shift/leave groups | ≤0.10 (proposed) | Fairness report |

### 10.3 Non-functional metrics (NFRs)

| ID | Metric | Definition / formula | Proposed target | Data source |
|---|---|---|---|---|
| NFR-01 | Schedule-update latency | p95 event-to-diff time | ≤5 s API; ≤60 s E2E | Timing logs |
| NFR-02 | Plan-generation latency | p95 one-employee plan time | ≤10 s | API metrics |
| NFR-03 | Auditability | Decisions/changes with complete audit record | 100% | Audit log |
| NFR-04 | Privacy | Unmasked PII in logs/UI/non-privileged views | 0 | Scans/audit |
| NFR-05 | RBAC enforcement | Endpoints/fields enforcing role policy | 100% | Access tests |
| NFR-06 | Reproducibility | Plans reconstructable from versions | 100% | Replay tests |
| NFR-07 | Data quality | Valid records passing gates | ≥98% | Gate metrics |
| NFR-08 | Quarantine handling | Failed records isolated with reason codes | 100% | Quarantine log |
| NFR-09 | Failure recovery | Pipeline stages with retry/dead-letter | 100% | Orchestration logs |
| NFR-10 | Drift detection | Monitored features/catalogues with thresholds | 100% of critical features | Drift report |
| NFR-11 | Offline operation | Core flows work without network/paid APIs | 100% | Offline test |
| NFR-12 | Usability | Demo tasks completed without training | ≤5 min demo | Walkthrough |
| NFR-13 | Portability | Runs on Windows/Linux with documented setup | Both | Setup test |
| NFR-14 | Explainability | Recommendations with rationale and confidence | 100% | UI/API output |

### 10.4 Metric governance

- **Owners:** business metrics owned by L&D; ML metrics by the platform/data science owner; NFRs by platform engineering.
- **Cadence:** operational daily; business monthly; fairness/drift quarterly or on catalogue change.
- **Baselines:** established from the synthetic baseline run; targets recalibrated after pilot.
- **Small-sample caution:** synthetic fairness metrics are illustrative, not statistically conclusive.
- **No metric gaming:** plan relevance must not be improved by reducing plan scope; skill lift must use validated rubrics.

---

## 11. Stakeholder flows (RACI summary)

| Activity | Employee | Manager | L&D | SME | HR | Committee | Auditor |
|---|---|---|---|---|---|---|---|
| Provide profile/evidence | R | C | I | | C | | |
| Define target role/JD | C | C | C | | R | | |
| Generate draft plan | I | I | A | C | I | | |
| Approve plan | C | R | A | | I | | |
| Deliver training | R | C | C | | | | |
| Evaluate/sign off | C | C | C | R/A | I | | |
| Promotion decision | I | C | C | | C | R/A | I |
| Schedule change | R | C | A | | C | | I |
| Quarantine resolution | | C | C | | C | | I |
| Audit/DPDP evidence | | | C | | C | | R/A |

R = responsible, A = accountable, C = consulted, I = informed.

---

## 12. CONOPS acceptance criteria

- [ ] All three journeys have explicit trigger, inputs, flow, outputs, run modes and HITL approvers.
- [ ] All four named personas plus supporting roles are defined with data visibility boundaries.
- [ ] HITL posture distinguishes recommend/draft/approve/human-only.
- [ ] Batch, on-demand and event-driven modes are defined with examples.
- [ ] Must-not-do boundaries include no auto-promotion, no auto-probation, no protected attributes, no future-outcome leakage.
- [ ] Data source map covers structured and unstructured sources, including adhoc documents.
- [ ] Metrics cover business, ML/AI and NFR categories named in the assignment.
- [ ] Every metric has a formula, proposed target, source and owner.
- [ ] System boundaries (in/out of scope) are explicit.
- [ ] Proposed assumptions are separated from assignment requirements.

---

## 13. Open questions

See `14-ambiguities-and-open-questions.md` for the full register. CONOPS-critical items:

- AMB-07: fairness definition and groups.
- AMB-08: DPDP consent/retention specifics.
- AMB-11: approval SLAs and committee composition.
- AMB-12: hard-deadline policy.
- AMB-15: whether generative AI is expected.
- AMB-19: working calendar/timezone assumptions.
