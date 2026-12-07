from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Any

import networkx as nx

from ld_platform.audit import AuditService
from ld_platform.db import Database
from ld_platform.features.compute import FeatureEngine
from ld_platform.planning.rubrics import active_rubric, score_evaluation
from ld_platform.planning.scheduler import Scheduler
from ld_platform.settings import Settings
from ld_platform.utils import json_dumps, json_loads, new_id, parse_date, utcnow_iso


class PlanService:
    def __init__(
        self,
        db: Database,
        settings: Settings,
        feature_engine: FeatureEngine,
        scheduler: Scheduler,
        audit: AuditService,
    ):
        self.db = db
        self.settings = settings
        self.feature_engine = feature_engine
        self.scheduler = scheduler
        self.audit = audit
        self.policy = settings.load_yaml("schedule_policies.yaml")

    def generate(
        self,
        employee_id: str,
        as_of: date | str | None = None,
        created_by: str = "EMP-7001",
    ) -> dict[str, Any]:
        context = self.feature_engine.planning_context(employee_id, as_of)
        modules, warnings = self._select_modules(context)
        if not modules:
            raise ValueError("No active learning modules cover the identified gaps")
        assignment = context["assignment"]
        start_date = self._start_date(context)
        weekly_hours = float(self.policy.get("default_weekly_hours", 6.0))
        schedule, schedule_summary = self.scheduler.schedule(
            [{"module_id": module["module_id"], "duration_hours": module["duration_hours"]} for module in modules],
            start_date,
            weekly_hours,
        )
        schedule, schedule_summary = self.scheduler.normalize(schedule, start_date, weekly_hours)
        schedule_by_module = {row["module_id"]: row for row in schedule}
        hard_deadline = self._hard_deadline(employee_id)
        end_date = parse_date(schedule_summary.get("end_date"))
        feasible = True if not hard_deadline or not end_date else end_date <= hard_deadline
        if not feasible:
            warnings.append(
                f"Plan ends {end_date} after the hard deadline {hard_deadline}"
            )
        max_weeks = int((self.policy.get("max_plan_weeks", {}) or {}).get(context["track"], 999))
        if schedule_summary["weeks_used"] > max_weeks:
            warnings.append(
                f"Plan uses {schedule_summary['weeks_used']} weeks, above the {max_weeks}-week guidance for {context['track']}"
            )

        existing = self.db.count("plans", "employee_id=?", (employee_id,))
        version = existing + 1
        plan_id = f"PLAN-{employee_id}-{context['track'].upper()}-v{version}"
        features = self.feature_engine.compute(employee_id, as_of)
        based_on = {
            "as_of": context["as_of"],
            "track": context["track"],
            "assignment_id": context["assignment_id"],
            "target_jd_id": context["target_jd_id"],
            "target_role_id": context["target_role_id"],
            "requirements": context["requirements"],
            "gaps": context["gaps"],
            "features": features,
            "selected_modules": [module["module_id"] for module in modules],
            "schedule": schedule_summary,
            "hard_deadline": hard_deadline.isoformat() if hard_deadline else None,
            "feasible": feasible,
            "warnings": warnings,
            "weekly_hours": weekly_hours,
            "module_selection": [
                {
                    "module_id": module["module_id"],
                    "title": module["title"],
                    "duration_hours": module["duration_hours"],
                    "covered_gaps": module["covered_gaps"],
                }
                for module in modules
            ],
        }
        self.db.insert(
            "plans",
            {
                "plan_id": plan_id,
                "employee_id": employee_id,
                "track": context["track"],
                "plan_version": 1,
                "status": "pending_approval",
                "target_role_id": context["target_role_id"],
                "target_jd_id": context["target_jd_id"],
                "assignment_id": context["assignment_id"],
                "created_at": utcnow_iso(),
                "created_by": created_by,
                "based_on_json": json_dumps(based_on),
                "approval_id": None,
            },
        )
        for sequence_no, module in enumerate(modules, start=1):
            scheduled = schedule_by_module[module["module_id"]]
            rubric = active_rubric(self.db, module["module_id"])
            rubric_id = rubric["rubric_id"] if rubric else None
            reviewer_role = rubric["reviewer_role"] if rubric else "SME"
            if not rubric:
                warnings.append(f"No active rubric for {module['module_id']}")
            self.db.insert(
                "plan_modules",
                {
                    "plan_id": plan_id,
                    "module_id": module["module_id"],
                    "sequence_no": sequence_no,
                    "planned_start": scheduled["planned_start"],
                    "planned_end": scheduled["planned_end"],
                    "planned_hours": module["duration_hours"],
                    "rubric_id": rubric_id,
                    "reviewer_role": reviewer_role,
                    "status": "planned",
                    "completed_hours": 0.0,
                    "gap_coverage_json": json_dumps(module["covered_gaps"]),
                },
            )
            self.db.insert(
                "evaluations",
                {
                    "evaluation_id": f"EVAL-{plan_id}-{module['module_id']}",
                    "plan_id": plan_id,
                    "module_id": module["module_id"],
                    "rubric_id": rubric_id,
                    "reviewer_role": reviewer_role,
                    "scheduled_at": f"{scheduled['planned_end']}T17:00:00+00:00",
                    "completed_at": None,
                    "scores_json": "{}",
                    "total_score": None,
                    "passed": None,
                    "evidence_uri": None,
                    "sign_off_json": None,
                    "status": "planned",
                },
            )
        snapshot = self.get_plan(plan_id)
        self.db.insert(
            "plan_versions",
            {
                "plan_id": plan_id,
                "version": 1,
                "snapshot_json": json_dumps(snapshot),
                "created_at": utcnow_iso(),
                "reason": "initial_generation",
            },
        )
        self.audit.record(
            actor_id=created_by,
            actor_role="lnd_partner",
            action="PLAN_GENERATED",
            entity_type="plan",
            entity_id=plan_id,
            purpose="learning_planning",
            details={"track": context["track"], "modules": len(modules), "warnings": warnings},
            after=snapshot,
        )
        return snapshot

    def _select_modules(self, context: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
        track = context["track"]
        modules = self.db.query(
            "SELECT * FROM learning_modules WHERE track=? AND status='active' ORDER BY module_id",
            (track,),
        )
        warnings: list[str] = []
        if not modules:
            return [], [f"No active modules found for track {track}"]
        module_map = {module["module_id"]: module for module in modules}
        graph = nx.DiGraph()
        graph.add_nodes_from(module_map)
        for row in self.db.query("SELECT module_id, prerequisite_module_id FROM module_prerequisites"):
            if row["module_id"] in module_map and row["prerequisite_module_id"] in module_map:
                graph.add_edge(row["prerequisite_module_id"], row["module_id"])
        gap_ids = {gap["competency_id"] for gap in context["gaps"]}
        gap_weights = {gap["competency_id"]: gap["weight"] for gap in context["gaps"]}
        if not gap_ids:
            return [], ["No competency gaps were identified"]
        candidates = []
        covered_anywhere: set[str] = set()
        for module in modules:
            covered = set(json_loads(module["competencies_covered"], []) or [])
            covered_anywhere |= covered
            if covered & gap_ids:
                candidates.append(module)
        uncovered = sorted(gap_ids - covered_anywhere)
        if uncovered:
            warnings.append(f"No active module covers gaps: {', '.join(uncovered)}")
        if not candidates:
            return [], ["No active module covers the identified gaps"]
        selected = {module["module_id"] for module in candidates}
        for module in candidates:
            if module["module_id"] in graph:
                selected |= nx.ancestors(graph, module["module_id"])
        selected &= set(module_map)
        subgraph = graph.subgraph(selected)
        if not nx.is_directed_acyclic_graph(subgraph):
            raise ValueError("Selected module prerequisites contain a cycle")
        ordered_ids = list(nx.topological_sort(subgraph))
        ordered = [module_map[module_id] for module_id in ordered_ids]
        for module in ordered:
            covered = [
                competency_id
                for competency_id in (json_loads(module["competencies_covered"], []) or [])
                if competency_id in gap_ids
            ]
            module["covered_gaps"] = covered
            module["coverage_weight"] = sum(gap_weights.get(competency_id, 0) for competency_id in covered)
        return ordered, warnings

    def _start_date(self, context: dict[str, Any]) -> date:
        assignment = context["assignment"]
        if assignment and assignment.get("start_date"):
            parsed = parse_date(assignment["start_date"])
            if parsed:
                return parsed
        configured = (self.policy.get("plan_start_dates", {}) or {}).get(context["track"])
        return parse_date(configured, parse_date(context["as_of"])) or parse_date(context["as_of"]) or date.today()

    def _hard_deadline(self, employee_id: str) -> date | None:
        row = self.db.query_one(
            """
            SELECT MIN(m.due_datetime) AS due
            FROM assignment_milestones m
            JOIN assignments a ON a.assignment_id = m.assignment_id
            WHERE a.employee_id=? AND m.hard_deadline=1
            """,
            (employee_id,),
        )
        if not row or not row.get("due"):
            return None
        parsed = parse_date(row["due"])
        return parsed

    def get_plan(self, plan_id: str) -> dict[str, Any] | None:
        plan = self.db.query_one(
            """
            SELECT p.*, e.full_name, e.department, e.job_level
            FROM plans p JOIN employees e ON e.employee_id = p.employee_id
            WHERE p.plan_id=?
            """,
            (plan_id,),
        )
        if not plan:
            return None
        plan["based_on"] = json_loads(plan.pop("based_on_json"), {})
        modules = self.db.query(
            """
            SELECT pm.*, lm.title, lm.provider, lm.duration_hours, lm.track,
                   rt.task_type, rt.task_description, rt.pass_threshold,
                   rt.evidence_required_json
            FROM plan_modules pm
            JOIN learning_modules lm ON lm.module_id = pm.module_id
            LEFT JOIN rubric_templates rt ON rt.rubric_id = pm.rubric_id
            WHERE pm.plan_id=?
            ORDER BY pm.sequence_no
            """,
            (plan_id,),
        )
        for module in modules:
            module["gap_coverage"] = json_loads(module.pop("gap_coverage_json"), [])
            module["evidence_required"] = json_loads(module.pop("evidence_required_json"), [])
        plan["modules"] = modules
        plan["evaluations"] = self.db.query(
            "SELECT * FROM evaluations WHERE plan_id=? ORDER BY scheduled_at",
            (plan_id,),
        )
        for evaluation in plan["evaluations"]:
            evaluation["scores"] = json_loads(evaluation.pop("scores_json"), {})
            evaluation["sign_off"] = json_loads(evaluation.pop("sign_off_json"), {})
        plan["approvals"] = self.db.query(
            "SELECT * FROM approvals WHERE entity_id=? ORDER BY decided_at DESC",
            (plan_id,),
        )
        plan["timeline_versions"] = self.db.query(
            "SELECT * FROM timeline_versions WHERE plan_id=? ORDER BY version DESC",
            (plan_id,),
        )
        for timeline in plan["timeline_versions"]:
            timeline["diff"] = json_loads(timeline.pop("diff_json"), {})
            timeline.pop("snapshot_json", None)
        plan["total_hours"] = round(sum(float(module["planned_hours"]) for module in modules), 2)
        plan["completed_hours"] = round(sum(float(module.get("completed_hours") or 0) for module in modules), 2)
        plan["remaining_hours"] = round(plan["total_hours"] - plan["completed_hours"], 2)
        plan["start_date"] = modules[0]["planned_start"] if modules else None
        plan["end_date"] = modules[-1]["planned_end"] if modules else None
        hard_deadline = plan["based_on"].get("hard_deadline")
        plan["hard_deadline"] = hard_deadline
        plan["feasible"] = (
            True
            if not hard_deadline or not plan["end_date"]
            else parse_date(plan["end_date"]) <= parse_date(hard_deadline)
        )
        return plan

    def list_plans(self, employee_id: str | None = None) -> list[dict[str, Any]]:
        if employee_id:
            rows = self.db.query(
                """
                SELECT p.plan_id, p.employee_id, e.full_name, p.track, p.plan_version, p.status,
                       p.created_at, p.target_jd_id, p.assignment_id
                FROM plans p JOIN employees e ON e.employee_id = p.employee_id
                WHERE p.employee_id=? ORDER BY p.created_at DESC
                """,
                (employee_id,),
            )
        else:
            rows = self.db.query(
                """
                SELECT p.plan_id, p.employee_id, e.full_name, p.track, p.plan_version, p.status,
                       p.created_at, p.target_jd_id, p.assignment_id
                FROM plans p JOIN employees e ON e.employee_id = p.employee_id
                ORDER BY p.created_at DESC
                """
            )
        return rows

    def approve_plan(
        self,
        plan_id: str,
        approver_id: str,
        role: str = "manager",
        comments: str = "",
    ) -> dict[str, Any]:
        plan = self.db.query_one("SELECT * FROM plans WHERE plan_id=?", (plan_id,))
        if not plan:
            raise ValueError(f"Unknown plan: {plan_id}")
        if plan["status"] == "approved":
            return self.get_plan(plan_id) or {}
        approval_id = new_id("APR")
        self.db.insert(
            "approvals",
            {
                "approval_id": approval_id,
                "entity_type": "plan",
                "entity_id": plan_id,
                "approver_id": approver_id,
                "role": role,
                "decision": "approved",
                "comments": comments,
                "decided_at": utcnow_iso(),
                "version": int(plan["plan_version"]),
            },
        )
        self.db.execute(
            "UPDATE plans SET status='approved', approval_id=? WHERE plan_id=?",
            (approval_id, plan_id),
        )
        self.audit.record(
            actor_id=approver_id,
            actor_role=role,
            action="PLAN_APPROVED",
            entity_type="plan",
            entity_id=plan_id,
            purpose="learning_planning",
            details={"approval_id": approval_id, "comments": comments},
            before=plan,
        )
        return self.get_plan(plan_id) or {}

    def mark_progress(
        self,
        plan_id: str,
        module_id: str,
        completed_hours: float,
        *,
        actor_id: str = "EMP-5001",
        actor_role: str = "SME",
    ) -> dict[str, Any]:
        module = self.db.query_one(
            "SELECT * FROM plan_modules WHERE plan_id=? AND module_id=?",
            (plan_id, module_id),
        )
        if not module:
            raise ValueError(f"Unknown plan module: {plan_id}/{module_id}")
        planned = float(module["planned_hours"])
        completed = max(0.0, min(float(completed_hours), planned))
        status = "completed" if completed >= planned else ("in_progress" if completed > 0 else "planned")
        self.db.execute(
            "UPDATE plan_modules SET completed_hours=?, status=? WHERE plan_id=? AND module_id=?",
            (completed, status, plan_id, module_id),
        )
        if status == "completed":
            self._complete_evaluation(plan_id, module_id, actor_id=actor_id, actor_role=actor_role)
        self.audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="PROGRESS_RECORDED",
            entity_type="plan_module",
            entity_id=f"{plan_id}/{module_id}",
            purpose="learning_planning",
            details={"completed_hours": completed, "status": status},
        )
        return self.get_plan(plan_id) or {}

    def evaluate(
        self,
        plan_id: str,
        module_id: str,
        scores: dict[str, float],
        *,
        reviewer_id: str,
        reviewer_role: str = "SME",
        evidence_uri: str | None = None,
        comments: str = "",
    ) -> dict[str, Any]:
        evaluation = self.db.query_one(
            "SELECT * FROM evaluations WHERE plan_id=? AND module_id=?",
            (plan_id, module_id),
        )
        if not evaluation:
            raise ValueError(f"Unknown evaluation: {plan_id}/{module_id}")
        rubric_id = evaluation.get("rubric_id")
        if not rubric_id:
            raise ValueError(f"Evaluation {evaluation['evaluation_id']} has no rubric")
        result = score_evaluation(self.db, rubric_id, scores)
        rubric = self.db.query_one("SELECT * FROM rubric_templates WHERE rubric_id=?", (rubric_id,))
        sign_off = {
            "reviewer_id": reviewer_id,
            "role": reviewer_role,
            "decision": "pass" if result["passed"] else "rework",
            "rubric_version": rubric["version"] if rubric else None,
            "comments": comments,
        }
        self.db.execute(
            """
            UPDATE evaluations SET completed_at=?, scores_json=?, total_score=?, passed=?,
                   evidence_uri=?, sign_off_json=?, status='completed'
            WHERE evaluation_id=?
            """,
            (
                utcnow_iso(),
                json_dumps(scores),
                result["total_score"],
                int(result["passed"]),
                evidence_uri or f"synthetic://evaluations/{evaluation['evaluation_id']}",
                json_dumps(sign_off),
                evaluation["evaluation_id"],
            ),
        )
        self.audit.record(
            actor_id=reviewer_id,
            actor_role=reviewer_role,
            action="EVALUATION_COMPLETED",
            entity_type="evaluation",
            entity_id=evaluation["evaluation_id"],
            purpose="learning_assessment",
            details={"total_score": result["total_score"], "passed": result["passed"], "comments": comments},
            before=evaluation,
            after={**evaluation, "total_score": result["total_score"], "passed": result["passed"], "sign_off": sign_off},
        )
        plan = self.get_plan(plan_id) or {}
        return next(
            item for item in plan.get("evaluations", []) if item["evaluation_id"] == evaluation["evaluation_id"]
        )

    def _complete_evaluation(self, plan_id: str, module_id: str, *, actor_id: str, actor_role: str) -> None:
        evaluation = self.db.query_one(
            "SELECT * FROM evaluations WHERE plan_id=? AND module_id=?",
            (plan_id, module_id),
        )
        if not evaluation:
            return
        rubric_id = evaluation.get("rubric_id")
        if not rubric_id:
            return
        criteria = self.db.query("SELECT * FROM rubric_criteria WHERE rubric_id=?", (rubric_id,))
        scores = {criterion["criterion_id"]: 4.0 for criterion in criteria}
        self.evaluate(
            plan_id,
            module_id,
            scores,
            reviewer_id=actor_id,
            reviewer_role=actor_role,
            comments="Completed through seeded progress",
        )

    def seed_progress(self, plan_id: str, progress: dict[str, float]) -> dict[str, Any]:
        for module_id, completed_hours in progress.items():
            self.mark_progress(plan_id, module_id, completed_hours)
        return self.get_plan(plan_id) or {}

    def rollback_plan(
        self,
        plan_id: str,
        target_version: int,
        *,
        actor_id: str,
        actor_role: str = "lnd_partner",
        comments: str = "",
    ) -> dict[str, Any]:
        plan = self.db.query_one("SELECT * FROM plans WHERE plan_id=?", (plan_id,))
        if not plan:
            raise ValueError(f"Unknown plan: {plan_id}")
        row = self.db.query_one(
            "SELECT * FROM plan_versions WHERE plan_id=? AND version=?",
            (plan_id, target_version),
        )
        if not row:
            raise ValueError(f"Unknown plan version: {plan_id}/v{target_version}")
        snapshot = json_loads(row["snapshot_json"], {})
        for module in snapshot.get("modules", []):
            self.db.execute(
                """
                UPDATE plan_modules SET planned_start=?, planned_end=?, planned_hours=?, completed_hours=?, status=?
                WHERE plan_id=? AND module_id=?
                """,
                (
                    module.get("planned_start"),
                    module.get("planned_end"),
                    module.get("planned_hours"),
                    module.get("completed_hours") or 0,
                    module.get("status") or "planned",
                    plan_id,
                    module["module_id"],
                ),
            )
        for evaluation in snapshot.get("evaluations", []):
            self.db.execute(
                """
                UPDATE evaluations SET scheduled_at=?, completed_at=?, scores_json=?, total_score=?, passed=?,
                       evidence_uri=?, sign_off_json=?, status=?
                WHERE evaluation_id=?
                """,
                (
                    evaluation.get("scheduled_at"),
                    evaluation.get("completed_at"),
                    json_dumps(evaluation.get("scores") or {}),
                    evaluation.get("total_score"),
                    evaluation.get("passed"),
                    evaluation.get("evidence_uri"),
                    json_dumps(evaluation.get("sign_off") or {}),
                    evaluation.get("status") or "planned",
                    evaluation["evaluation_id"],
                ),
            )
        new_version = int(plan["plan_version"]) + 1
        self.db.execute(
            "UPDATE plans SET plan_version=?, status='approved' WHERE plan_id=?",
            (new_version, plan_id),
        )
        restored = self.get_plan(plan_id) or {}
        self.db.insert(
            "plan_versions",
            {
                "plan_id": plan_id,
                "version": new_version,
                "snapshot_json": json_dumps(restored),
                "created_at": utcnow_iso(),
                "reason": f"rollback_to_v{target_version}",
            },
        )
        self.audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="PLAN_ROLLED_BACK",
            entity_type="plan",
            entity_id=plan_id,
            purpose="version_rollback",
            details={"target_version": target_version, "new_version": new_version, "comments": comments},
            before=plan,
            after=restored,
        )
        return restored
