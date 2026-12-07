# 5-Minute Demo Walkthrough

**Goal:** Show a complete, governed L&D loop: ingest, assess, plan, evaluate, reschedule and audit, with evidence for quality, feature parity, leakage, fairness and versioning.

**Before the demo**

```powershell
cd enterprise-ld-ai-platform
python scripts\seed_synthetic_data.py --force
streamlit run src\ld_platform\ui\app.py
```

Keep the API running in a second terminal if you want to show Swagger:

```powershell
python -m uvicorn ld_platform.api.app:app --reload --port 8000
```

Open `http://localhost:8501`. The sidebar defaults to the `lnd_partner` role and actor `EMP-7001`.

---

## Minute 0-1: Overview and quality

1. Open **Overview**.
2. Point out:
   - 11 employees, 3 plans, 12 open quarantines, 42 Silver documents.
   - Quality pass rate 95.5%.
   - Feature parity failures 0.
   - Pending timeline approvals 2.
3. Show the three case rows: onboarding 70h, promotion 62h, PoC 48h.
4. Say: "The malformed case is not allowed to corrupt Silver; it is quarantined with a masked preview and raw Bronze provenance."

**Evidence to mention:** 256 PASS / 12 QUARANTINE; reasons include PII, feedback conflict, schema, version, extraction confidence and prerequisite cycle.

---

## Minute 1-2: Employee assessment and features

1. Open **Employee Assessment**.
2. Select `EMP-1001`.
3. Show:
   - Masked employee profile.
   - Point-in-time features: weighted skill gap 0.5758, weekly capacity 5.0, study capacity index 0.8333, prerequisite depth 4.
   - Competency gap table.
   - Offline/online parity PASS.
4. Search for "Spring Boot" and show the retrieved JD/rubric evidence with access class.
5. Say: "Features are computed by the same code for online and offline paths. Plan outcomes and post-as-of evaluations are not used, which the leakage test verifies."

**Optional role check:** switch to `employee` and try to open another employee; the UI/API restricts visibility.

---

## Minute 2-3: Plan, rubric and evaluation

1. Open **Learning Plans**.
2. Select `PLAN-EMP-1001-ONBOARDING-v1`.
3. Show:
   - 70h total, 20h completed, 50h remaining.
   - 8 modules with prerequisite order, planned dates, rubric IDs and reviewer roles.
4. Show the rubric evaluation form. Score a module (for example all criteria 4) and submit.
5. Say: "Every module has an active rubric, a pass threshold, required evidence and a reviewer sign-off. The plan is human-approved; the system drafts and recommends."

**Expected result:** evaluation is completed with a weighted score and pass/fail decision, and an audit event is written.

---

## Minute 3-4: Event-driven schedule change

1. Open **Scheduling**.
2. Select the onboarding timeline.
3. Show:
   - Old end 2027-01-29 -> new end 2027-08-06.
   - 1.5h/week effective 2026-12-14.
   - Two completed modules preserved.
   - Invariants: completed preserved, prerequisites intact, capacity positive, hard deadline met.
   - Status FEASIBLE.
4. Approve the timeline.
5. Say: "The timeline is a versioned proposal. Approval applies the dates, bumps the plan version and keeps completed modules fixed."

6. Select the PoC timeline.
7. Show:
   - New end 2027-03-12 against a 2026-12-28 hard deadline.
   - Status INFEASIBLE.
   - Required weekly hours 6.67.
   - Options: increase capacity, move the deadline, descope/split, or escalate the capacity gap.
8. Say: "The system does not silently move a hard deadline. It escalates with explicit options for a human decision."

---

## Minute 4-5: Governance, versioning and observability

1. Open **Data Quality**.
   - Show quarantine reasons and the masked quarantine table.
2. Open **Governance**.
   - Show fairness status, gaps, RBAC matrix, masked audit trail and version manifest.
   - Say: "Auditors can see the manifest and audit trail; L&D sees masked details; employees cannot see quarantine or audit records."
3. Open **Observability**.
   - Show run logs, OLAP table counts, feature parity for all employees and the stable PSI drift baseline.
4. Close with: "The same flow is available through FastAPI, and `pytest` verifies quality, leakage, parity, RBAC, scheduling and the API."

---

## Backup evidence (if asked)

| Claim | Evidence |
|---|---|
| Five storage layers | `src/ld_platform/storage/`, `data/runtime/` |
| Quality quarantine | `GET /quality/summary`, `GET /quality/quarantine` |
| Feature parity | `GET /employees/{id}/features`, `tests/unit/test_features.py` |
| Leakage guard | `tests/unit/test_features.py::test_plan_outcomes_do_not_leak_into_features` |
| Capacity-only leave | `tests/unit/test_features.py::test_leave_changes_capacity_not_capability` |
| Mandatory schedule example | `tests/unit/test_scheduler.py::test_mandatory_onboarding_schedule_example` |
| PoC infeasibility | `tests/unit/test_scheduler.py::test_case3_infeasible_escalation` |
| RBAC | `tests/unit/test_rbac.py`, `tests/integration/test_api.py` |
| Versioning, rollback and drift | `tests/unit/test_versioning_drift.py`, `tests/unit/test_scheduler.py::test_plan_rollback_restores_prior_snapshot` |
| Full API flow | `tests/integration/test_api.py` |

## FastAPI demo alternative

Open `http://localhost:8000/docs` and use the actor headers:

```text
X-Actor-Id: EMP-7001
X-Actor-Role: lnd_partner
```

Suggested sequence:

1. `GET /dashboard`
2. `GET /demo/cases`
3. `POST /timelines/{timeline_id}/approve`
4. `POST /plans/{plan_id}/evaluate`
5. `GET /quality/quarantine`
6. `GET /versions/manifest`
7. `GET /observability/drift`
