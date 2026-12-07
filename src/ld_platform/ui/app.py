from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
import streamlit as st

from ld_platform.planning.rubrics import rubric_with_criteria
from ld_platform.services import ServiceContainer
from ld_platform.settings import get_settings
from ld_platform.utils import json_loads


st.set_page_config(
    page_title="L&D Competency Platform",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_container() -> ServiceContainer:
    container = ServiceContainer(get_settings())
    container.ensure_bootstrapped()
    return container


container = get_container()
rbac = container.rbac

ROLE_OPTIONS = [
    "employee",
    "manager",
    "lnd_partner",
    "sme",
    "hr",
    "auditor",
    "data_steward",
    "administrator",
]
ACTOR_OPTIONS = {
    "employee": "EMP-1001",
    "manager": "EMP-2001",
    "lnd_partner": "EMP-7001",
    "sme": "EMP-5001",
    "hr": "EMP-6001",
    "auditor": "EMP-8001",
    "data_steward": "EMP-7001",
    "administrator": "EMP-7001",
}

st.sidebar.title("L&D Platform")
role = st.sidebar.selectbox("Acting role", ROLE_OPTIONS, index=2)
actor_id = st.sidebar.text_input("Actor ID", value=ACTOR_OPTIONS.get(role, "EMP-7001"))
st.sidebar.caption(f"Demo as-of: {container.settings.demo_as_of}")
st.sidebar.caption("Synthetic data only. No real employee records.")


def can(permission: str) -> bool:
    return rbac.can(role, permission)


def visible_employee_ids() -> list[str]:
    if role in {"hr", "lnd_partner", "auditor", "administrator"}:
        rows = container.db.query("SELECT employee_id FROM employees ORDER BY employee_id")
        return [row["employee_id"] for row in rows]
    if role == "manager":
        rows = container.db.query(
            "SELECT employee_id FROM employees WHERE manager_id=? OR employee_id=? ORDER BY employee_id",
            (actor_id, actor_id),
        )
        return [row["employee_id"] for row in rows]
    return [actor_id]


def plan_options() -> list[dict]:
    plans = container.plans.list_plans()
    return [plan for plan in plans if rbac.can_view_plan(role, actor_id, plan)]


def page_overview() -> None:
    st.title("L&D Competency and Learning Plan Platform")
    st.caption(
        "Assessment, gap analysis, approved learning plans, rubric-based evaluation and event-driven rescheduling on synthetic data."
    )
    dashboard = container.metrics.dashboard()
    counts = dashboard["counts"]
    columns = st.columns(5)
    columns[0].metric("Employees", counts["employees"])
    columns[1].metric("Plans", counts["plans"])
    columns[2].metric("Quarantine open", counts["quarantine_open"])
    columns[3].metric("Documents", counts["documents"])
    columns[4].metric("Audit events", counts["audit_events"])

    quality = dashboard["quality"]
    parity = dashboard["feature_parity"]
    left, middle, right = st.columns(3)
    left.metric("Quality pass rate", f"{quality['pass_rate']:.1%}")
    middle.metric("Feature parity failures", parity["failures"])
    right.metric("Pending timeline approvals", dashboard["timelines"].get("PENDING", 0))

    st.subheader("Three demo cases")
    rows = []
    for plan in plan_options():
        detail = container.plans.get_plan(plan["plan_id"])
        rows.append(
            {
                "employee": f"{detail['full_name']} ({detail['employee_id']})",
                "track": detail["track"],
                "status": detail["status"],
                "total_hours": detail["total_hours"],
                "completed_hours": detail["completed_hours"],
                "remaining_hours": detail["remaining_hours"],
                "start": detail["start_date"],
                "end": detail["end_date"],
                "feasible": detail["feasible"],
                "pending_timelines": sum(
                    1 for timeline in detail["timeline_versions"] if timeline["approval_status"] == "PENDING"
                ),
            }
        )
    if rows:
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    st.subheader("Mandatory schedule-change example")
    onboarding = container.plans.get_plan("PLAN-EMP-1001-ONBOARDING-v1")
    if onboarding and onboarding["timeline_versions"]:
        timeline = onboarding["timeline_versions"][0]
        diff = timeline["diff"]
        st.write(
            f"Onboarding plan: {onboarding['completed_hours']:.1f}h completed, "
            f"{onboarding['remaining_hours']:.1f}h remaining. At "
            f"{diff.get('weekly_learning_hours', 1.5)}h/week the end moves from "
            f"{diff.get('old_end_date')} to {diff.get('new_end_date')} "
            f"({diff.get('feasibility', {}).get('status')})."
        )
    st.info(
        "Use the sidebar to switch role. L&D can see all plans; a manager sees the team; an employee sees only their own plan. "
        "Approval and timeline decisions are role-gated and audited."
    )


def page_assessment() -> None:
    st.title("Employee Assessment")
    employee_ids = visible_employee_ids()
    if not employee_ids:
        st.warning("No employees are visible to this actor.")
        return
    employee_id = st.selectbox("Employee", employee_ids)
    try:
        employee = rbac.employee_view(employee_id, role, actor_id)
    except PermissionError as exc:
        st.error(str(exc))
        return
    left, right = st.columns([2, 1])
    with left:
        st.subheader(employee.get("full_name") or employee_id)
        st.write(
            {
                "department": employee.get("department"),
                "job_family": employee.get("job_family"),
                "job_level": employee.get("job_level"),
                "location": employee.get("location"),
                "manager_id": employee.get("manager_id"),
                "shift_pattern_id": employee.get("shift_pattern_id"),
            }
        )
    with right:
        st.write("Visible fields are masked according to the acting role.")
        st.write({"role": role, "actor_id": actor_id})

    online = container.features.get_online(employee_id)
    features = online["features"]
    st.subheader("Point-in-time features")
    feature_rows = [{"feature": name, "value": value} for name, value in sorted(features.items())]
    st.dataframe(pd.DataFrame(feature_rows), width="stretch", hide_index=True)

    parity = container.features.parity_report(employee_id)
    st.caption(
        f"Offline/online parity: {parity['status']} across {parity['compared_features']} features; "
        f"{len(parity['mismatches'])} mismatches."
    )

    st.subheader("Competency gaps")
    context = container.feature_engine.planning_context(employee_id)
    gaps = context.get("gaps", [])
    if gaps:
        st.dataframe(pd.DataFrame(gaps), width="stretch", hide_index=True)
    else:
        st.success("No unmet competency gaps for the current target role or assignment.")

    st.subheader("Plans")
    plans = [
        plan
        for plan in container.plans.list_plans(employee_id)
        if rbac.can_view_plan(role, actor_id, plan)
    ]
    if plans:
        st.dataframe(pd.DataFrame(plans), width="stretch", hide_index=True)
    else:
        st.info("No plan is visible for this employee.")

    st.subheader("Evidence search")
    query = st.text_input("Search job descriptions, rubrics and knowledge documents", key="assessment_query")
    if query:
        document_role = {"lnd_partner": "l_and_d", "administrator": "admin"}.get(role, role)
        results = container.documents.search(query, role=document_role, employee_id=employee_id, n_results=5)
        if not results:
            st.warning("No matching documents are visible to this role.")
        for result in results:
            with st.expander(f"{result['metadata'].get('title')} - score {result['score']:.2f}"):
                st.caption(
                    f"Type: {result['metadata'].get('doc_type')} | Access: {result['metadata'].get('access_class')} | "
                    f"Version: {result['metadata'].get('version')}"
                )
                st.write(result["text"])


def page_plans() -> None:
    st.title("Learning Plans")
    options = plan_options()
    if not options:
        st.warning("No plans are visible to this actor.")
        return
    labels = {
        f"{option['employee_id']} | {option['track']} | {option['status']}": option["plan_id"]
        for option in options
    }
    selected = st.selectbox("Plan", list(labels.keys()))
    plan = container.plans.get_plan(labels[selected])
    if not plan:
        st.error("Plan not found.")
        return
    columns = st.columns(5)
    columns[0].metric("Status", plan["status"])
    columns[1].metric("Total hours", f"{plan['total_hours']:.1f}")
    columns[2].metric("Completed", f"{plan['completed_hours']:.1f}")
    columns[3].metric("Remaining", f"{plan['remaining_hours']:.1f}")
    columns[4].metric("Feasible", str(plan["feasible"]))

    if plan["status"] == "pending_approval" and can("can_approve_plan"):
        if st.button("Approve plan"):
            container.plans.approve_plan(plan["plan_id"], actor_id, role, "Approved from Streamlit")
            st.rerun()

    st.subheader("Modules and checkpoints")
    modules = pd.DataFrame(plan["modules"])
    if not modules.empty:
        visible = [
            "sequence_no",
            "module_id",
            "title",
            "planned_start",
            "planned_end",
            "planned_hours",
            "completed_hours",
            "status",
            "rubric_id",
            "reviewer_role",
        ]
        st.dataframe(modules[visible], width="stretch", hide_index=True)

    st.subheader("Record progress")
    module_ids = [module["module_id"] for module in plan["modules"]]
    if module_ids and role in {"sme", "manager", "lnd_partner", "hr"}:
        with st.form("progress_form"):
            module_id = st.selectbox("Module", module_ids)
            completed_hours = st.number_input("Completed hours", min_value=0.0, step=1.0)
            submitted = st.form_submit_button("Save progress")
            if submitted:
                container.plans.mark_progress(
                    plan["plan_id"], module_id, completed_hours, actor_id=actor_id, actor_role=role
                )
                st.rerun()

    st.subheader("Rubric evaluation")
    evaluable = [module for module in plan["modules"] if module.get("rubric_id")]
    if evaluable and role in {"sme", "manager", "lnd_partner", "hr"}:
        module_lookup = {f"{module['module_id']} | {module['title']}": module for module in evaluable}
        selected_module = st.selectbox("Evaluation module", list(module_lookup.keys()), key="eval_module")
        module = module_lookup[selected_module]
        rubric = rubric_with_criteria(container.db, module["rubric_id"])
        if rubric:
            st.caption(
                f"Rubric {rubric['rubric_id']} v{rubric['version']} | pass threshold {rubric['pass_threshold']:.2f} | "
                f"reviewer role {rubric['reviewer_role']}"
            )
            with st.form("evaluation_form"):
                scores = {}
                for criterion in rubric["criteria"]:
                    scores[criterion["criterion_id"]] = st.slider(
                        f"{criterion['criterion_id']} - {criterion.get('description', '')} (weight {criterion['weight']})",
                        min_value=1.0,
                        max_value=5.0,
                        value=4.0,
                        step=1.0,
                        key=f"score_{criterion['criterion_id']}",
                    )
                comments = st.text_input("Reviewer comments")
                submitted = st.form_submit_button("Submit evaluation")
                if submitted:
                    container.plans.evaluate(
                        plan["plan_id"],
                        module["module_id"],
                        scores,
                        reviewer_id=actor_id,
                        reviewer_role=role,
                        comments=comments,
                    )
                    st.rerun()
        else:
            st.info("No rubric found for the selected module.")

    st.subheader("Evaluations")
    evaluations = pd.DataFrame(plan["evaluations"])
    if not evaluations.empty:
        st.dataframe(
            evaluations[["evaluation_id", "module_id", "rubric_id", "total_score", "passed", "status"]],
            width="stretch",
            hide_index=True,
        )

    st.subheader("Timeline versions")
    if plan["timeline_versions"]:
        for timeline in plan["timeline_versions"]:
            diff = timeline["diff"]
            st.write(
                f"{timeline['timeline_id']} | {timeline['approval_status']} | "
                f"{diff.get('old_end_date')} -> {diff.get('new_end_date')} | "
                f"{diff.get('feasibility', {}).get('status')}"
            )
    else:
        st.info("No schedule change has been proposed for this plan.")

    st.subheader("Plan versions")
    versions = container.db.query(
        "SELECT version, created_at, reason FROM plan_versions WHERE plan_id=? ORDER BY version",
        (plan["plan_id"],),
    )
    st.dataframe(pd.DataFrame(versions), width="stretch", hide_index=True)
    if can("can_approve_plan") and len(versions) > 1:
        labels = {f"v{row['version']} | {row['reason']}": row["version"] for row in versions}
        selected = st.selectbox("Rollback target", list(labels.keys()), key=f"rollback_{plan['plan_id']}")
        if st.button("Rollback plan", key=f"rollback_button_{plan['plan_id']}"):
            container.plans.rollback_plan(
                plan["plan_id"],
                labels[selected],
                actor_id=actor_id,
                actor_role=role,
                comments="Rollback from Streamlit",
            )
            st.rerun()


def page_scheduling() -> None:
    st.title("Scheduling and Feasibility")
    st.subheader("Emit schedule change")
    options = [plan for plan in plan_options() if plan["status"] in {"approved", "change_pending_approval"}]
    if options and can("can_approve_plan"):
        labels = {f"{plan['employee_id']} | {plan['track']}": plan["plan_id"] for plan in options}
        selected = st.selectbox("Plan for event", list(labels.keys()))
        with st.form("event_form"):
            effective_from = st.date_input("Effective from")
            weekly_hours = st.number_input("Weekly learning hours", min_value=0.5, max_value=40.0, value=1.5, step=0.5)
            reason = st.selectbox(
                "Reason",
                ["reduced_learning_capacity", "client_deadline", "leave_approved", "deadline_moved", "other"],
            )
            use_deadline = st.checkbox("Use a hard deadline")
            hard_deadline = st.date_input("Hard deadline") if use_deadline else None
            submitted = st.form_submit_button("Emit ScheduleChanged event")
            if submitted:
                from ld_platform.models import ScheduleChangedEvent

                event = ScheduleChangedEvent(
                    employee_id=selected.split(" | ")[0],
                    plan_id=labels[selected],
                    effective_from=effective_from,
                    weekly_learning_hours=weekly_hours,
                    reason=reason,
                    hard_deadline=hard_deadline,
                )
                container.schedules.emit(event, actor_id=actor_id, actor_role=role)
                st.rerun()
    else:
        st.info("Only a manager, L&D partner or HR can emit schedule changes.")

    st.subheader("Pending approvals")
    pending = []
    for timeline in container.db.query(
        "SELECT timeline_id FROM timeline_versions WHERE approval_status='PENDING' ORDER BY created_at DESC"
    ):
        detail = container.schedules.get_timeline(timeline["timeline_id"])
        plan = container.plans.get_plan(detail["plan_id"])
        if plan and rbac.can_view_plan(role, actor_id, plan):
            pending.append(detail)
    if not pending:
        st.success("No pending timeline approvals.")
        return
    labels = {
        f"{timeline['timeline_id']} | {timeline['plan_id']} | {timeline['diff']['feasibility']['status']}": timeline
        for timeline in pending
    }
    selected = st.selectbox("Timeline", list(labels.keys()))
    timeline = labels[selected]
    diff = timeline["diff"]
    feasibility = diff["feasibility"]
    columns = st.columns(4)
    columns[0].metric("Old end", diff["old_end_date"])
    columns[1].metric("New end", diff["new_end_date"])
    columns[2].metric("End shift (days)", diff["end_shift_days"])
    columns[3].metric("Feasibility", feasibility["status"])
    if feasibility.get("hard_deadline"):
        st.write(
            f"Hard deadline: {feasibility['hard_deadline']} | Remaining hours: {feasibility['remaining_hours']} | "
            f"Required weekly hours: {feasibility.get('required_weekly_hours')}"
        )
    st.write("Invariants", diff.get("invariants"))
    if diff.get("module_changes"):
        st.dataframe(pd.DataFrame(diff["module_changes"]), width="stretch", hide_index=True)
    if diff.get("completed_preserved"):
        st.caption(f"Completed modules preserved: {len(diff['completed_preserved'])}")
    if feasibility.get("options"):
        st.write("Options")
        for option in feasibility["options"]:
            st.write(f"- {option}")
    if diff.get("warnings"):
        for warning in diff["warnings"]:
            st.warning(warning)
    if can("can_approve_plan"):
        left, right = st.columns(2)
        if left.button("Approve timeline"):
            container.schedules.approve_timeline(timeline["timeline_id"], actor_id, role, "Approved from Streamlit")
            st.rerun()
        if right.button("Reject timeline"):
            container.schedules.reject_timeline(timeline["timeline_id"], actor_id, role, "Rejected from Streamlit")
            st.rerun()


def page_rubrics() -> None:
    st.title("Rubrics and Evaluation")
    rows = container.db.query("SELECT rubric_id FROM rubric_templates WHERE status='active' ORDER BY rubric_id")
    if not rows:
        st.info("No active rubrics.")
        return
    rubric_ids = [row["rubric_id"] for row in rows]
    rubric_id = st.selectbox("Rubric", rubric_ids)
    rubric = rubric_with_criteria(container.db, rubric_id)
    if not rubric:
        st.error("Rubric not found.")
        return
    st.write(
        {
            "module_id": rubric["module_id"],
            "version": rubric["version"],
            "task_type": rubric["task_type"],
            "pass_threshold": rubric["pass_threshold"],
            "reviewer_role": rubric["reviewer_role"],
            "status": rubric["status"],
        }
    )
    st.write(rubric.get("task_description"))
    st.dataframe(pd.DataFrame(rubric["criteria"]), width="stretch", hide_index=True)
    st.caption(f"Required evidence: {rubric.get('evidence_required')}")

    st.subheader("Score calculator")
    scores = {}
    for criterion in rubric["criteria"]:
        scores[criterion["criterion_id"]] = st.slider(
            f"{criterion['criterion_id']} (weight {criterion['weight']})",
            min_value=1.0,
            max_value=5.0,
            value=4.0,
            step=1.0,
            key=f"calc_{criterion['criterion_id']}",
        )
    total = sum(
        float(criterion["weight"]) * (scores[criterion["criterion_id"]] / 5.0)
        for criterion in rubric["criteria"]
    )
    st.metric("Weighted score", f"{total:.3f}")
    st.write("Pass" if total >= float(rubric["pass_threshold"]) else "Rework required")


def page_quality() -> None:
    st.title("Data Quality and Quarantine")
    summary = container.quality.quality_summary()
    totals = summary["totals"]
    columns = st.columns(3)
    columns[0].metric("PASS", totals.get("PASS", 0))
    columns[1].metric("QUARANTINE", totals.get("QUARANTINE", 0))
    total = max(1, sum(totals.values()))
    columns[2].metric("Pass rate", f"{totals.get('PASS', 0) / total:.1%}")

    st.subheader("Results by entity")
    if summary["by_entity"]:
        st.dataframe(pd.DataFrame(summary["by_entity"]), width="stretch", hide_index=True)
    st.subheader("Quarantine reasons")
    for reason in summary["quarantine_reasons"]:
        st.write(f"{reason['count']} x {', '.join(reason['reason_codes'])}")

    st.subheader("Quarantine records")
    if not can("can_view_quarantine"):
        st.info("This role cannot view quarantine records.")
        return
    rows = container.db.query("SELECT * FROM quarantine_records ORDER BY detected_at DESC")
    display = []
    for row in rows:
        view = rbac.quarantine_view(
            {
                **row,
                "failed_gate_ids": json_loads(row.get("failed_gate_ids_json"), []),
                "reason_codes": json_loads(row.get("reason_codes_json"), []),
            },
            role,
        )
        display.append(
            {
                "quarantine_id": view["quarantine_id"],
                "entity_type": view["entity_type"],
                "source_record_id": view["source_record_id"],
                "severity": view["severity"],
                "reason_codes": ", ".join(view["reason_codes"]),
                "status": view["status"],
                "detected_at": view["detected_at"],
            }
        )
    st.dataframe(pd.DataFrame(display), width="stretch", hide_index=True)


def page_governance() -> None:
    st.title("Governance, Fairness and Audit")
    if can("can_view_all_plans"):
        st.subheader("Fairness report")
        report = container.fairness.report()
        st.write(
            {
                "status": report["status"],
                "threshold": report["threshold"],
                "small_cell_suppression": report["small_cell_suppression"],
                "gaps": report["gaps"],
            }
        )
        st.dataframe(pd.DataFrame(report["groups"]), width="stretch", hide_index=True)
        st.caption(report["note"])
    else:
        st.info("Fairness reporting is restricted to L&D, HR, auditors and administrators.")

    st.subheader("RBAC matrix")
    if can("can_view_audit"):
        matrix = []
        for role_name, permissions in rbac.roles.items():
            matrix.append({"role": role_name, **permissions})
        st.dataframe(pd.DataFrame(matrix), width="stretch", hide_index=True)
    else:
        st.info("The RBAC matrix requires audit visibility.")

    st.subheader("Audit trail")
    if can("can_view_audit"):
        events = [rbac.audit_view(event, role) for event in container.audit.list_events(50)]
        if events:
            st.dataframe(pd.DataFrame(events), width="stretch", hide_index=True)
    else:
        st.info("Audit visibility is restricted.")

    st.subheader("Version manifest")
    if can("can_view_audit"):
        manifest = container.versions.manifest()
        st.write(
            {
                "dataset_version": manifest["dataset"]["version"] if manifest["dataset"] else None,
                "schema_hash": manifest["dataset"]["schema_hash"] if manifest["dataset"] else None,
                "feature_definitions": len(manifest["feature_definitions"]),
                "rule_versions": len(manifest["rule_versions"]),
                "plans": len(manifest["plans"]),
                "timelines": len(manifest["timelines"]),
            }
        )
        st.dataframe(pd.DataFrame(manifest["rule_versions"]), width="stretch", hide_index=True)
    else:
        st.info("Version manifests require audit visibility.")
    st.caption(
        "DPDP-oriented defaults: synthetic data, purpose-limited audit events, masked PII, no raw resume text in the vector index."
    )


def page_observability() -> None:
    st.title("Observability and Drift")
    dashboard = container.metrics.dashboard()
    columns = st.columns(4)
    columns[0].metric("Online features", container.db.count("feature_online"))
    columns[1].metric("Offline features", len(container.olap.offline_features("EMP-1001", container.settings.demo_as_of.isoformat())))
    columns[2].metric("Audit events", dashboard["counts"]["audit_events"])
    columns[3].metric("Vector chunks", container.vector.count() if container.vector else 0)

    st.subheader("Run log")
    runs = container.db.query("SELECT * FROM run_logs ORDER BY started_at DESC LIMIT 30")
    if runs:
        st.dataframe(pd.DataFrame(runs), width="stretch", hide_index=True)

    st.subheader("OLAP tables")
    st.write(container.olap.summary())

    st.subheader("Feature parity")
    parity_rows = []
    for employee in container.db.query("SELECT employee_id FROM employees ORDER BY employee_id"):
        report = container.features.parity_report(employee["employee_id"])
        parity_rows.append(
            {
                "employee_id": report["employee_id"],
                "status": report["status"],
                "compared_features": report["compared_features"],
                "mismatches": len(report["mismatches"]),
            }
        )
    st.dataframe(pd.DataFrame(parity_rows), width="stretch", hide_index=True)

    st.subheader("Drift")
    if can("can_view_all_plans"):
        metrics = container.drift.latest()
        if metrics:
            st.dataframe(pd.DataFrame(metrics), width="stretch", hide_index=True)
        else:
            st.info("No drift metrics yet.")
    else:
        st.info("Drift details are restricted to L&D, HR, auditors and administrators.")


def page_documents() -> None:
    st.title("Knowledge and Evidence Search")
    st.caption("Local ChromaDB index with deterministic hashing embeddings. Access classes are enforced after retrieval.")
    query = st.text_input("Query", value="Spring Boot microservice")
    employee_id = st.text_input("Employee context", value=actor_id)
    n_results = st.slider("Results", min_value=1, max_value=10, value=5)
    if st.button("Search") or query:
        document_role = {"lnd_partner": "l_and_d", "administrator": "admin"}.get(role, role)
        results = container.documents.search(query, role=document_role, employee_id=employee_id, n_results=n_results)
        if not results:
            st.warning("No visible documents matched the query.")
        for result in results:
            with st.expander(f"{result['metadata'].get('title')} - score {result['score']:.3f}"):
                st.caption(
                    f"doc_type={result['metadata'].get('doc_type')} | access={result['metadata'].get('access_class')} | "
                    f"version={result['metadata'].get('version')} | employee={result['metadata'].get('employee_id') or 'shared'}"
                )
                st.write(result["text"])


PAGES = {
    "Overview": page_overview,
    "Employee Assessment": page_assessment,
    "Learning Plans": page_plans,
    "Scheduling": page_scheduling,
    "Rubrics": page_rubrics,
    "Data Quality": page_quality,
    "Governance": page_governance,
    "Observability": page_observability,
    "Documents": page_documents,
}

page = st.sidebar.radio("Page", list(PAGES.keys()))
PAGES[page]()
