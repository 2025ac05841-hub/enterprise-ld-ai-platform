# 07 — Customised Plan, Evaluation Criteria & Dynamic Schedule Engine

**Assignment task:** 5 — Customised Plan, Evaluation Criteria & Dynamic Schedule Engine
**Requirements covered:** T5-01 … T5-09, BR-05/06/07/09
**Status:** Architecture baseline with illustrative sample outputs. No code implemented; sample plans are expected outputs, not generated artefacts.

---

## 1. Purpose

Define the decision and generation logic that produces:

1. An **ordered, prerequisite-aware** training plan for onboarding, promotion and PoC/assignment shifts.
2. **Post-training evaluation criteria** attached to each module: task/demo, rubric threshold, reviewer.
3. An **event-driven schedule recalculation** flow that preserves prerequisites and records a **versioned timeline diff**, including the mandatory 6→1.5 hours/week scenario.

---

## 2. Engine overview

```mermaid
flowchart TD
    A["Validated case + quality status"] --> B["Target competency/stack profile"]
    B --> C["Current proficiency with confidence"]
    C --> D["Weighted gap scores"]
    D --> E["Candidate module retrieval"]
    E --> F["Prerequisite closure + filters"]
    F --> G["Module selection under constraints"]
    G --> H["Topological ordering"]
    H --> I["Capacity-aware scheduling"]
    I --> J["Rubric + reviewer attachment"]
    J --> K["Draft plan + rationale + confidence"]
    K --> L{"Human approval"}
    L -->|"approved"| M["Versioned active plan in OLTP"]
    L -->|"rejected"| N["Revise / escalate"]
    M --> O["Event-driven recalculation"]
    O --> P["Versioned timeline diff"]
```

### 2.1 Inputs

| Input | Source | Required? |
|---|---|---|
| Employee profile and role | Silver/OLTP | Yes |
| Target JD/competency matrix or PoC brief | Silver/Vector | Yes |
| Evidence (resume, interview, appraisal, 360, projects, Week-1 notes) | Silver | Track-dependent |
| Learning catalogue + prerequisites | Silver/Vector | Yes |
| Rubric catalogue | Silver/Vector | Yes |
| Capacity/schedule signals | Feature store | Yes (or approved fallback) |
| Policies (weights, thresholds, buffers) | Config registry | Yes |
| Quality status | Quarantine/gates | Yes |

### 2.2 Outputs

| Output | Description |
|---|---|
| Plan header | Track, employee, target, status, version, based-on manifest |
| Ordered modules | Sequence, hours, prerequisite links, gap coverage |
| Schedule | Start/end per module and checkpoint |
| Rubric mapping | Rubric ID/version, task/demo, threshold, reviewer |
| Rationale | Why each module was selected, sources, confidence |
| Timeline version | Initial version; later versions after events |
| Diff | Changes vs prior version with reason |

---

## 3. Decision logic

### 3.1 Target profile resolution

| Track | Target source | Weighting |
|---|---|---|
| Onboarding | JD competencies + Week-1 local expectations | JD mandatory first; local expectations as additional context |
| Promotion | Target JD + competency matrix | Matrix weights; target level per competency |
| PoC | Assignment brief + target stack | Criticality from brief/milestones; time-to-deadline |

### 3.2 Current proficiency

- Combine evidence by competency with **recency** and **confidence** weights.
- Evidence types: resume claims, interview ratings, appraisal ratings, 360 themes, project outcomes, prior module assessments.
- Conflicts are not averaged silently: flagged, and the lowest-confidence competency is marked for human review.
- Missing evidence lowers confidence and may trigger an assessment module before advanced modules.

**Illustrative confidence rule (configurable):**

| Evidence situation | Confidence |
|---|---|
| Multiple structured sources agree | High (0.8–1.0) |
| One structured source | Medium (0.5–0.8) |
| Only unstructured/low-recency evidence | Low (0.2–0.5) |
| Conflict or missing | Very low (<0.2); human review |

### 3.3 Gap scoring

For each required competency `c`:

```
gap_c = max(0, required_level_c − current_level_c)
weighted_gap_c = gap_c × weight_c
total_weighted_gap = Σ weighted_gap_c
```

Track adjustments (configuration, not hard-coded):

- **Onboarding:** add Week-1 responsibility delta as local competency requirements.
- **Promotion:** include behavioural/leadership competencies from the matrix; do not use promotion outcome.
- **PoC:** use target-stack criticality and deadline urgency; prioritize critical-path technologies.

### 3.4 Module retrieval

1. **Semantic retrieval:** query ChromaDB with target competencies/stack/brief; return top-k modules with source chunks.
2. **Structured filters:** active modules, level, language, duration, prerequisite availability, competency coverage.
3. **Deduplication:** one module version per module ID; prefer active approved version.
4. **Candidate set:** union of semantic and structured matches; no module outside the approved catalogue.

### 3.5 Module selection

Select a set that covers weighted gaps while respecting constraints.

**Illustrative priority score (configurable):**

```
priority(m) = (
    Σ_{c in m} gap_c × coverage_{m,c} × track_weight_c
    + mandatory_bonus_m
    + urgency_bonus_m
) / (duration_hours_m + overhead_hours_m)
```

**Constraints:**

- Prerequisite closure: if a module is selected, all hard prerequisites must be selected or already completed.
- Capacity: total planned hours ≤ available capacity over the planning horizon (or explicit deferral).
- Mandatory modules: compliance/security/role-critical modules are included regardless of gap score.
- Maximum plan duration per track (configurable).
- No duplicate competency coverage beyond a threshold unless required for depth.
- Fairness: selection cannot use protected attributes or reduce plan quality for shift/leave groups.

**Selection method:** greedy weighted coverage with prerequisite closure; optional exact optimization for small catalogues. The prototype uses deterministic greedy selection for explainability and speed.

### 3.6 Ordering

- Build a DAG of selected modules and hard prerequisites.
- Topologically sort; tie-break by priority score, then by prerequisite depth, then module ID.
- Validate: no cycles; every prerequisite appears earlier; completed modules remain completed.
- Soft prerequisites do not block ordering but are shown as recommendations.

### 3.7 Scheduling

See §5. The initial schedule allocates module hours across weeks using confirmed capacity, skips high-load/blackout windows, and places evaluation checkpoints after each module.

### 3.8 Rationale and confidence

Every plan includes:

- Gap → module mapping with source citations.
- Why alternatives were not selected (e.g., prerequisite not met, capacity).
- Confidence per gap and overall.
- Assumptions/fallbacks used.
- Human approval requirement.

---

## 4. Track-specific plan logic

| Aspect | Onboarding | Promotion | PoC / temporary assignment |
|---|---|---|---|
| Plan horizon | First 12 weeks (configurable) | Promotion cycle (configurable) | Assignment window |
| Mandatory modules | Security, domain/local handoff, core stack | Leadership, governance, target-role competencies | Security, target platform, PoC demo |
| Evidence weighting | Resume + interview + Week-1 | Appraisal + 360 + projects + matrix | Current stack + project history + brief |
| Urgency driver | Time-to-productivity | Promotion cycle date | PoC/delivery deadline |
| Evaluation emphasis | Practical onboarding tasks | Leadership/architecture artefacts | Working demo/PoC |
| Human approver | Manager + L&D | Manager + L&D (committee decides) | PoC manager + SME |
| Special guardrail | Probation decision is human-only | No auto-promotion | Hard deadline escalation |

---

## 5. Event-driven schedule recalculation

### 5.1 Trigger events

| Event | Example payload | Effect |
|---|---|---|
| `ScheduleChanged` | Weekly hours 6 → 1.5; effective date | Recompute remaining plan |
| `LeaveApproved` | Leave dates | Remove capacity; shift dates |
| `ShiftChanged` | New shift pattern | Adjust weekly capacity |
| `ReleaseCrunch` | 2-week high-load window | Reduce/zero capacity in window |
| `PoCDeadlineMoved` | New demo date | Re-check feasibility |
| `ClientTravel` | Travel dates | Reduce capacity |
| `ModuleRetired` | Catalogue change | Replace/flag module |
| `EvaluationCompleted` | Module passed/failed | Update remaining plan |

### 5.2 Event schema (proposed)

| Field | Type | Description |
|---|---|---|
| `event_id` | UUID | Unique event |
| `event_type` | enum | `ScheduleChanged`, etc. |
| `event_version` | semver | Schema version |
| `employee_id` | string | Affected employee |
| `plan_id` | string | Active plan |
| `effective_from` | date | When change applies |
| `weekly_learning_hours` | float | New capacity (if applicable) |
| `blackout_windows` | array | High-load/leave windows |
| `hard_deadline` | date | PoC/delivery deadline (if applicable) |
| `reason_code` | string | Leave/release/travel/deadline |
| `source_system` | string | Origin |
| `occurred_at` | timestamp | Business time |
| `idempotency_key` | string | Deduplication |
| `pii_class` | enum | Sensitivity |

### 5.3 Recalculation algorithm

```mermaid
sequenceDiagram
    autonumber
    participant EV as "Schedule event"
    participant SE as "Schedule engine"
    participant FS as "Feature store"
    participant DB as "OLTP"
    participant VAL as "Plan validator"
    participant AP as "Human approver"
    EV->>SE: "ScheduleChanged effective D"
    SE->>DB: "Load active plan + timeline version"
    SE->>FS: "Get capacity as-of D"
    FS-->>SE: "Weekly hours, blackouts, hard deadlines"
    SE->>SE: "Freeze completed modules/checkpoints"
    SE->>SE: "Recompute remaining DAG"
    SE->>SE: "Allocate remaining hours from D"
    SE->>VAL: "Validate prerequisites + capacity + deadlines"
    VAL-->>SE: "Feasible or infeasible"
    alt Feasible
        SE->>DB: "Write new timeline version + diff"
        SE->>AP: "Request approval (if policy requires)"
    else Infeasible
        SE->>SE: "Generate options: extend, reduce scope, add capacity, defer"
        SE->>AP: "Escalate options + impact"
        AP-->>SE: "Choose option"
        SE->>DB: "Write version + diff"
    end
    AP-->>DB: "Approve and activate"
```

### 5.4 Invariants

1. **Prerequisites preserved:** a module cannot start before all hard prerequisites end.
2. **Completed work immutable:** completed modules/checkpoints are not moved or re-scored.
3. **Capacity respected:** planned hours per week ≤ available hours; blackout weeks are skipped.
4. **Evaluation follows module:** checkpoint date ≥ module end.
5. **No silent scope change:** adding/removing modules requires explicit approval and is recorded.
6. **Hard deadlines are not silently moved:** infeasibility escalates to a human with options.
7. **Every change is versioned:** new timeline version + diff + reason + actor.
8. **Idempotent:** replaying the same event does not create duplicate versions.

### 5.5 Timeline diff format (proposed)

```json
{
  "plan_id": "PLAN-1001-V1",
  "from_version": 1,
  "to_version": 2,
  "reason_code": "CAPACITY_REDUCED",
  "source_event_id": "EVT-...",
  "effective_from": "2026-12-07",
  "capacity": {"old_weekly_hours": 6.0, "new_weekly_hours": 1.5},
  "module_changes": [
    {
      "module_id": "MOD-KAFKA-210",
      "old_start": "2026-12-07",
      "new_start": "2026-12-07",
      "old_end": "2026-12-18",
      "new_end": "2027-01-15",
      "delta_days": 28,
      "status": "in_progress"
    }
  ],
  "checkpoint_changes": [
    {
      "module_id": "MOD-KAFKA-210",
      "old_checkpoint": "2026-12-18",
      "new_checkpoint": "2027-01-15",
      "delta_days": 28
    }
  ],
  "scope_changes": [],
  "invariant_checks": {
    "prerequisites_preserved": true,
    "capacity_respected": true,
    "hard_deadline_at_risk": true
  },
  "approval": {"required": true, "status": "pending"}
}
```

> This is an illustrative data shape, not a code implementation.

### 5.6 Mandatory example — 6 hours/week → 1.5 hours/week

**Case 1 (onboarding) initial plan**

| Seq | Module | Hours | Prerequisite | Planned window | Checkpoint | Rubric / reviewer |
|---:|---|---:|---|---|---|---|
| 1 | Java Fundamentals | 8 | — | 2026-11-09 → 2026-11-20 | 2026-11-20 | RUB-JAVA-01 / SME |
| 2 | Spring Boot APIs | 12 | Java | 2026-11-16 → 2026-12-04 | 2026-12-04 | RUB-SPRING-01 / SME |
| 3 | Kafka Event Streaming | 10 | Spring | 2026-12-07 → 2026-12-18 | 2026-12-18 | RUB-KAFKA-01 / SME |
| 4 | AWS Core for Developers | 12 | — | 2026-12-21 → 2027-01-08 | 2027-01-08 | RUB-AWS-01 / SME |
| 5 | Automated Testing | 8 | Spring | 2026-12-28 → 2027-01-15 | 2027-01-15 | RUB-TEST-01 / Manager |
| 6 | Secure Coding | 6 | Java | 2027-01-04 → 2027-01-15 | 2027-01-15 | RUB-SEC-01 / SME |
| 7 | Observability & Support Handoff | 6 | Spring, Kafka | 2027-01-18 → 2027-01-22 | 2027-01-22 | RUB-OBS-01 / Manager |
| 8 | Payments Domain & Legacy Handoff | 8 | — | 2027-01-18 → 2027-01-29 | 2027-01-29 | RUB-DOM-01 / Manager |

**Initial totals:** 70 hours over 12 weeks at 6 h/week (72 h capacity). Start 2026-11-09; planned end 2027-01-29.

> Module windows can overlap because weekly capacity is shared; the scheduler allocates hours, not full-time weeks. The table is illustrative and the prototype will compute exact allocations.

**Disruption:** `ScheduleChanged` effective 2026-12-07: weekly learning hours drop from 6.0 to 1.5 due to release crunch + approved leave.

**State at event:** Java (8 h) and Spring (12 h) completed = 20 h. Kafka not started. Remaining = 50 h.

**Recalculation:**
- 50 h ÷ 1.5 h/week = 33.3 → 34 weeks.
- New planned end ≈ 2027-08-06 (illustrative calendar).
- Prerequisite order unchanged: Java → Spring → Kafka → Testing/Observability; AWS/Security/Domain interleaved within capacity.
- 6 modules remain (Kafka, AWS, Testing, Security, Observability, Domain); 2 completed (Java, Spring); 0 removed; 0 added; 6 remaining checkpoints shifted.
- **Hard-deadline check:** onboarding target of 12 weeks is now ~37 weeks; flagged at risk. Manager/L&D must choose: extend onboarding timeline, add study support/capacity, or reduce scope (not recommended for mandatory modules).

**Diff summary (v1 → v2):**

| Item | Before | After | Delta |
|---|---|---|---|
| Weekly capacity | 6.0 h | 1.5 h | −4.5 h |
| Remaining hours | 50 h | 50 h | 0 |
| Remaining weeks | 9 | 34 | +25 |
| Planned end | 2027-01-29 | 2027-08-06 | +189 days |
| Modules | 8 | 8 | 0 |
| Checkpoints | 8 | 6 remaining shifted; 2 completed unchanged | +189 days max (remaining) |
| Prerequisite violations | 0 | 0 | 0 |
| Hard deadline | On track | **At risk** | Escalation |

**Version record:** timeline v1 (initial, approved) → v2 (capacity change, pending approval). Both versions retain module order, rubrics and reviewers. The diff is immutable and linked to `EVENT-...` and the approver.

> The exact end date depends on the working calendar and how partial weeks are handled. The prototype will compute it deterministically and show the assumption.

---

## 6. Post-training evaluation criteria

### 6.1 Rubric template

| Field | Description |
|---|---|
| `rubric_id`, `version` | Stable identity |
| `module_id` | Module assessed |
| `task_type` | Hands-on task, demo, code review, quiz, artefact |
| `deliverable` | What the employee submits |
| `criteria` | List of criterion, weight, level descriptors |
| `pass_threshold` | 0–100; proposed default 70 (75 for PoC demos) |
| `reviewer_role` | SME, manager, PoC manager, panel |
| `evidence_required` | Repo, demo, document, test report |
| `sign_off` | Reviewer decision + comments + date |
| `appeal_path` | How to dispute a score |

### 6.2 Example rubric — Spring Boot APIs

| Criterion | Weight | Level 1 (0–49) | Level 2 (50–69) | Level 3 (70–84) | Level 4 (85–100) |
|---|---:|---|---|---|---|
| Functional correctness | 35% | Does not run | Partial endpoints | Core endpoints work | Robust, edge cases handled |
| API design | 20% | Poor structure | Basic REST | Clean REST + validation | Versioned, documented, idiomatic |
| Testing | 20% | No tests | Few unit tests | Unit + integration | Automated, meaningful coverage |
| Security | 15% | Vulnerable | Basic auth | Input validation, authz | Secure defaults, threat-aware |
| Communication | 10% | Unclear | Basic explanation | Clear demo | Convincing stakeholder demo |

**Pass:** weighted score ≥70, with no criterion below 50. **Reviewer:** SME. **Evidence:** repository + 10-minute demo + test report. **Sign-off:** reviewer records score, comments and decision; employee can appeal.

### 6.3 Example rubric — PoC demo

| Criterion | Weight | Pass expectation |
|---|---:|---|
| Functional PoC demo | 40% | End-to-end scenario works |
| Data/engineering quality | 25% | Reliable, documented pipeline |
| Documentation | 15% | Setup, architecture, limitations |
| Demo storytelling | 10% | Clear value and trade-offs |
| Deadline adherence | 10% | Delivered by agreed milestone |

**Pass:** ≥75, no criterion below 50. **Reviewer:** PoC manager + SME. **Evidence:** working demo, repo, runbook.

### 6.4 Reviewer assignment rules (proposed)

| Module type | Primary reviewer | Fallback |
|---|---|---|
| Technical module | SME assessor | Senior engineer nominated by L&D |
| Leadership/behavioural | Manager | L&D partner + HR |
| PoC/demo | PoC manager | SME assessor |
| Compliance/security | Security SME | L&D partner |
| Conflict of interest | Reassign | HR/L&D |

### 6.5 Evaluation workflow

1. Module completes → evaluation task created.
2. Employee submits evidence.
3. Reviewer scores rubric; system checks weights/threshold.
4. Reviewer signs off or requests rework (bounded attempts).
5. Result recorded; plan updated; skill-lift metric computed.
6. Appeals go to L&D/HR; no automatic failure.

**Guardrail:** the system never fails probation or rejects a promotion based on rubric scores; those remain human decisions.

---

## 7. Sample outputs — all three cases before/after disruption

> Illustrative expected outputs for the synthetic cases. Dates are indicative and will be generated deterministically by the prototype.

### 7.1 Case 1 — Onboarding (Aarav Sharma)

| Item | Before disruption | After 6 → 1.5 h/week | Change |
|---|---|---|---|
| Plan | 8 modules, 70 h | 8 modules, 70 h | No scope change |
| Capacity | 6 h/week | 1.5 h/week | −75% |
| Start | 2026-11-09 | 2026-11-09 | — |
| Planned end | 2027-01-29 | 2027-08-06 | +189 days |
| Checkpoints | 8 | 6 remaining shifted; 2 completed unchanged | Prerequisites intact |
| Status | Approved v1 | Pending approval v2 | Escalation: onboarding target at risk |

### 7.2 Case 2 — Promotion (Meera Iyer)

| Item | Before disruption | After 6 → 1.5 h/week | Change |
|---|---|---|---|
| Plan | 7 modules, 62 h | 7 modules, 62 h | No scope change |
| Capacity | 6 h/week | 1.5 h/week | −75% |
| Start | 2026-11-16 | 2026-11-16 | — |
| Planned end | 2027-01-29 | 2027-03-29 | +59 days |
| Checkpoints | 7 | 7 shifted | Prerequisites intact |
| Status | Approved v1 | Pending approval v2 | Promotion cycle date must be checked; no auto-decision |

### 7.3 Case 3 — PoC (Rohan Verma)

| Item | Before disruption | After 6 → 1.5 h/week | Change |
|---|---|---|---|
| Plan | 6 modules, 48 h core | 6 modules, 48 h | Scope at risk |
| Capacity | 6 h/week | 1.5 h/week | −75% |
| Start | 2026-11-02 | 2026-11-02 | — |
| PoC demo | 2026-12-28 | 2026-12-28 | **Hard deadline** |
| Planned learning end | 2026-12-25 | 2027-03-08 | +73 days |
| Feasibility | Feasible | **Infeasible** | Escalate options |
| Options | — | Extend demo, reduce scope, add buddy/on-the-job hours, defer non-critical modules | Human decision required |

**Case 3 option analysis (illustrative):**

| Option | Impact | Prerequisite check |
|---|---|---|
| Extend PoC demo by 10 weeks | Delivery delay | All modules feasible |
| Reduce scope to critical path (DBX + PoC demo) | Non-critical Synapse/PBI deferred | Preserved for included modules |
| Add 4 h/week buddy/on-the-job support | Effective capacity rises; timeline shortens | Preserved |
| Defer PoC start | Delivery risk | Preserved |

No option is auto-selected. The PoC manager and L&D partner decide; the versioned diff records the choice.

---

## 8. Edge cases and policy

| Edge case | Behaviour |
|---|---|
| Capacity = 0 for a period | Skip weeks; shift remaining; flag if hard deadline at risk |
| Multiple events in one day | Apply in `occurred_at` order; coalesce into one version where safe |
| Late-arriving event (older effective date) | Reject as stale or recompute from event date with audit; never silently overwrite |
| Module completed during recalculation | Freeze completion; do not move/re-score |
| Module retired mid-plan | Flag; propose approved replacement; require approval |
| Prerequisite cycle in catalogue | Reject catalogue batch; block affected modules |
| Evaluation failed | Re-plan remediation module; human approves; no auto-fail probation |
| Leave overlaps evaluation | Move checkpoint; notify reviewer |
| Hard deadline infeasible | Escalate with options; no silent deadline change |
| Employee changes role | Re-plan against new target; version and approval |
| Plan approved but not started | Event recalculates from start date; approval policy applies |
| Clock/timezone mismatch | Normalize to Asia/Kolkata scheduling; UTC storage |

---

## 9. KPIs for the engine

| KPI | Definition | Proposed target |
|---|---|---|
| Prerequisite violation rate | Plans with violation / plans | 0 |
| Plan generation latency | p95 per employee | ≤10 s |
| Schedule recalculation latency | p95 event → diff | ≤5 s API; ≤60 s E2E |
| Plan acceptance rate | Approved without material edit / generated | ≥80% |
| Gap coverage | Weighted gap covered / total | ≥0.85 |
| Rubric coverage | Modules with rubric + reviewer / modules | 100% |
| Checkpoint adherence | Checkpoints met / scheduled | ≥80% |
| Infeasibility detection | Hard-deadline risks flagged before breach | 100% |
| Diff completeness | Timeline changes with diff + reason + actor | 100% |

---

## 10. Acceptance criteria

- [ ] Plan generation is deterministic, explainable and prerequisite-aware.
- [ ] All three tracks produce ordered plans from shared logic.
- [ ] Every module has a rubric, pass threshold and reviewer.
- [ ] Schedule recalculation preserves prerequisites and completed work.
- [ ] Hard-deadline infeasibility escalates with options.
- [ ] Every recalculation creates an immutable version + diff.
- [ ] The 6→1.5 h/week example is documented with before/after evidence.
- [ ] Sample outputs exist for all three cases.
- [ ] No auto-promotion/probation decision is possible.

---

## 11. Related documents

- Features consumed: `06-feature-store-skew-leakage-fairness.md`
- Versioning of plans/timelines: `08-versioning-orchestration-observability.md`
- Synthetic cases: `11-synthetic-dataset-schema.md`
- Open policy questions: `14-ambiguities-and-open-questions.md` (AMB-12, AMB-16)
