from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import networkx as nx

from ld_platform.db import Database
from ld_platform.settings import Settings
from ld_platform.utils import clamp, json_loads, mean, parse_date, parse_datetime, safe_div, utcnow_iso

STACK_TO_COMPETENCY = {
    "java": "C-JAVA",
    "spring boot": "C-SPRING",
    "spring": "C-SPRING",
    "kafka": "C-KAFKA",
    "aws": "C-AWS",
    "testing": "C-TESTING",
    "security": "C-SECURITY",
    "observability": "C-OBSERVABILITY",
    "payments domain": "C-DOMAIN",
    "solution architecture": "C-ARCH",
    "technical leadership": "C-LEAD",
    "executive communication": "C-COMM",
    "mentoring": "C-MENTOR",
    "engineering finance": "C-FIN",
    "delivery planning": "C-DELIVERY",
    "architecture governance": "C-GOV",
    "azure": "C-AZURE",
    "adf": "C-ADF",
    "databricks": "C-DBRICKS",
    "synapse": "C-SYNAPSE",
    "power bi": "C-PBI",
    "poc delivery": "C-POC",
}


class FeatureEngine:
    """Shared point-in-time feature computation used by both offline and online paths."""

    def __init__(self, db: Database, settings: Settings):
        self.db = db
        self.settings = settings

    def compute(self, employee_id: str, as_of: date | str | None = None) -> dict[str, Any]:
        as_of_date = parse_date(as_of, self.settings.demo_as_of) or self.settings.demo_as_of
        employee = self.db.query_one("SELECT * FROM employees WHERE employee_id=?", (employee_id,))
        if not employee:
            raise ValueError(f"Unknown employee: {employee_id}")

        assignment = self._assignment(employee_id, as_of_date)
        track = self._track(employee, assignment)
        target_jd = self._target_jd(assignment)
        target_role_id = target_jd["role_id"] if target_jd else employee["current_role_id"]
        requirements = self._target_requirements(target_jd, target_role_id, as_of_date)
        requirements = self._merge_assignment_stack(requirements, assignment)
        current_skills = self._current_skills(employee_id, as_of_date)

        target_map = {
            item["competency_id"]: {
                "required": float(item.get("required_level", 0) or 0),
                "weight": float(item.get("weight", 0) or 0),
            }
            for item in requirements
        }
        weight_sum = sum(item["weight"] for item in target_map.values()) or 1.0
        match_numerator = 0.0
        gap_numerator = 0.0
        missing_count = 0
        for competency_id, target in target_map.items():
            current = float(current_skills.get(competency_id, 0))
            required = max(target["required"], 1.0)
            match_numerator += target["weight"] * min(current / required, 1.0)
            if current < required:
                missing_count += 1
                gap_numerator += target["weight"] * (required - current) / required
        skill_match_ratio = clamp(match_numerator / weight_sum)
        weighted_gap = clamp(gap_numerator / weight_sum)

        interviews = self._interviews(employee_id, as_of_date)
        interview_ratings = [
            float(value)
            for interview in interviews
            for value in (json_loads(interview.get("ratings_json"), {}) or {}).values()
            if isinstance(value, (int, float))
        ]
        improvement_areas = sum(
            len(json_loads(interview.get("improvement_areas_json"), []) or []) for interview in interviews
        )
        interview_strength = clamp(mean(interview_ratings) / 5.0) if interview_ratings else 0.5
        improvement_severity = clamp(min(improvement_areas / 5.0, 1.0))

        appraisal = self._latest_appraisal(employee_id, as_of_date)
        appraisal_ratings = [
            float(value)
            for value in (json_loads(appraisal.get("ratings_json"), {}) or {}).values()
            if isinstance(value, (int, float))
        ] if appraisal else []
        appraisal_strength = clamp(mean(appraisal_ratings) / 5.0) if appraisal_ratings else 0.5

        feedback_rows = self._feedback_360(employee_id, as_of_date)
        feedback_ratings = [
            float(value)
            for row in feedback_rows
            for value in (json_loads(row.get("ratings_json"), {}) or {}).values()
            if isinstance(value, (int, float))
        ]
        feedback_strength = clamp(mean(feedback_ratings) / 5.0) if feedback_ratings else 0.5

        week1_rows = self._week1_notes(employee_id, as_of_date)
        week1_delta = sum(
            1 for row in week1_rows if (row.get("category") or "").lower() in {"responsibility", "scope", "scope_conflict"}
        )
        week1_conflict = int(any((row.get("reconciliation_status") or "").lower() == "conflicts" for row in week1_rows))

        projects = self._projects(employee_id, as_of_date)
        capacity = self._capacity(employee_id, as_of_date)
        overlap_ratio, stack_delta = self._stack_overlap(assignment, target_map, current_skills)
        hard_deadline_days = self._hard_deadline_days(employee_id, as_of_date)
        urgency = self._urgency(assignment, hard_deadline_days)
        prerequisite_depth = self._prerequisite_depth(track)
        evidence_coverage = self._evidence_coverage(
            employee_id, as_of_date, bool(interviews), bool(week1_rows), bool(appraisal), bool(feedback_rows), bool(projects)
        )

        promotion_readiness = clamp(
            0.5 * (1.0 - weighted_gap)
            + 0.2 * appraisal_strength
            + 0.2 * feedback_strength
            + 0.1 * interview_strength
        )
        poc_readiness = clamp(0.5 * (1.0 - weighted_gap) + 0.3 * overlap_ratio + 0.2 * urgency)
        onboarding_support = clamp(0.6 * weighted_gap + 0.2 * improvement_severity + 0.2 * min(week1_delta / 3.0, 1.0))

        return {
            "resume_skill_match_ratio": round(skill_match_ratio, 4),
            "weighted_skill_gap": round(weighted_gap, 4),
            "missing_competency_count": int(missing_count),
            "target_requirement_count": int(len(target_map)),
            "interview_strength_score": round(interview_strength, 4),
            "interview_improvement_severity": round(improvement_severity, 4),
            "appraisal_strength_score": round(appraisal_strength, 4),
            "feedback_360_strength_score": round(feedback_strength, 4),
            "week1_responsibility_delta_count": int(week1_delta),
            "week1_conflict_flag": int(week1_conflict),
            "stack_overlap_ratio": round(overlap_ratio, 4),
            "stack_delta_count": int(stack_delta),
            "ramp_urgency_score": round(urgency, 4),
            "hard_deadline_days": int(hard_deadline_days),
            "weekly_available_learning_hours": round(capacity["weekly_hours"], 4),
            "capacity_confidence": round(capacity["confidence"], 4),
            "leave_days_next_30": int(capacity["leave_days"]),
            "high_load_weeks_next_4": int(capacity["high_load_weeks"]),
            "study_capacity_index": round(clamp(capacity["weekly_hours"] / 6.0), 4),
            "prerequisite_depth": int(prerequisite_depth),
            "evidence_coverage_ratio": round(evidence_coverage, 4),
            "promotion_readiness_score": round(promotion_readiness, 4),
            "poc_readiness_score": round(poc_readiness, 4),
            "onboarding_support_need": round(onboarding_support, 4),
        }

    def planning_context(self, employee_id: str, as_of: date | str | None = None) -> dict[str, Any]:
        as_of_date = parse_date(as_of, self.settings.demo_as_of) or self.settings.demo_as_of
        employee = self.db.query_one("SELECT * FROM employees WHERE employee_id=?", (employee_id,))
        if not employee:
            raise ValueError(f"Unknown employee: {employee_id}")
        assignment = self._assignment(employee_id, as_of_date)
        track = self._track(employee, assignment)
        target_jd = self._target_jd(assignment)
        target_role_id = target_jd["role_id"] if target_jd else employee["current_role_id"]
        requirements = self._merge_assignment_stack(
            self._target_requirements(target_jd, target_role_id, as_of_date), assignment
        )
        current_skills = self._current_skills(employee_id, as_of_date)
        gaps: list[dict[str, Any]] = []
        for item in requirements:
            competency_id = item["competency_id"]
            current = float(current_skills.get(competency_id, 0))
            required = float(item.get("required_level", 0) or 0)
            gap = max(0.0, required - current)
            if gap > 0:
                gaps.append(
                    {
                        "competency_id": competency_id,
                        "current_level": current,
                        "required_level": required,
                        "gap": gap,
                        "weight": float(item.get("weight", 0) or 0),
                    }
                )
        return {
            "employee": employee,
            "assignment": assignment,
            "assignment_id": assignment["assignment_id"] if assignment else None,
            "track": track,
            "target_jd": target_jd,
            "target_jd_id": target_jd["jd_id"] if target_jd else None,
            "target_role_id": target_role_id,
            "requirements": requirements,
            "current_skills": current_skills,
            "gaps": gaps,
            "as_of": as_of_date.isoformat(),
        }

    def context(self, employee_id: str, as_of: date | str | None = None) -> dict[str, Any]:
        as_of_date = parse_date(as_of, self.settings.demo_as_of) or self.settings.demo_as_of
        employee = self.db.query_one("SELECT * FROM employees WHERE employee_id=?", (employee_id,))
        if not employee:
            raise ValueError(f"Unknown employee: {employee_id}")
        assignment = self._assignment(employee_id, as_of_date)
        target_jd = self._target_jd(assignment)
        return {
            "employee_id": employee_id,
            "as_of": as_of_date.isoformat(),
            "track": self._track(employee, assignment),
            "target_role_id": target_jd["role_id"] if target_jd else employee["current_role_id"],
            "target_jd_id": target_jd["jd_id"] if target_jd else None,
            "assignment_id": assignment["assignment_id"] if assignment else None,
        }

    def _assignment(self, employee_id: str, as_of: date) -> dict[str, Any] | None:
        horizon = (as_of + timedelta(days=90)).isoformat()
        return self.db.query_one(
            """
            SELECT * FROM assignments
            WHERE employee_id=? AND status='active' AND start_date<=?
            ORDER BY start_date DESC LIMIT 1
            """,
            (employee_id, horizon),
        )

    def _track(self, employee: dict[str, Any], assignment: dict[str, Any] | None) -> str:
        if assignment:
            return assignment.get("type") or "onboarding"
        if employee.get("status") == "onboarding":
            return "onboarding"
        return "promotion"

    def _target_jd(self, assignment: dict[str, Any] | None) -> dict[str, Any] | None:
        if assignment and assignment.get("target_jd_id"):
            return self.db.query_one("SELECT * FROM job_descriptions WHERE jd_id=?", (assignment["target_jd_id"],))
        return None

    def _target_requirements(
        self, target_jd: dict[str, Any] | None, role_id: str, as_of: date
    ) -> list[dict[str, Any]]:
        if target_jd:
            competencies = json_loads(target_jd.get("competencies_json"), []) or []
            if competencies:
                return competencies
        rows = self.db.query(
            """
            SELECT * FROM competency_requirements
            WHERE role_id=? AND effective_from<=?
            ORDER BY effective_from
            """,
            (role_id, as_of.isoformat()),
        )
        if not rows:
            return []
        latest = max(parse_date(row["effective_from"]) or as_of for row in rows)
        latest_version = None
        for row in rows:
            if (parse_date(row["effective_from"]) or as_of) == latest:
                latest_version = row["version"]
        return [
            {
                "competency_id": row["competency_id"],
                "required_level": row["required_level"],
                "weight": row["weight"],
            }
            for row in rows
            if row["version"] == latest_version
        ]

    def _merge_assignment_stack(
        self, requirements: list[dict[str, Any]], assignment: dict[str, Any] | None
    ) -> list[dict[str, Any]]:
        if not assignment:
            return requirements
        merged = [dict(item) for item in requirements]
        existing = {item["competency_id"] for item in merged}
        target_stack = json_loads(assignment.get("target_stack_json"), []) or []
        for label in target_stack:
            competency_id = STACK_TO_COMPETENCY.get(str(label).strip().lower())
            if competency_id and competency_id not in existing:
                merged.append({"competency_id": competency_id, "required_level": 3, "weight": 0.05})
                existing.add(competency_id)
        return merged

    def _current_skills(self, employee_id: str, as_of: date) -> dict[str, int]:
        rows = self.db.query(
            """
            SELECT competency_id, current_level, as_of, confidence
            FROM employee_skills
            WHERE employee_id=? AND as_of<=?
            ORDER BY as_of, confidence
            """,
            (employee_id, as_of.isoformat()),
        )
        skills: dict[str, int] = {}
        for row in rows:
            skills[row["competency_id"]] = int(row["current_level"])
        return skills

    def _interviews(self, employee_id: str, as_of: date) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM interview_feedback WHERE employee_id=? AND submitted_at<=?",
            (employee_id, as_of.isoformat()),
        )

    def _latest_appraisal(self, employee_id: str, as_of: date) -> dict[str, Any] | None:
        return self.db.query_one(
            "SELECT * FROM appraisals WHERE employee_id=? AND effective_date<=? ORDER BY effective_date DESC LIMIT 1",
            (employee_id, as_of.isoformat()),
        )

    def _feedback_360(self, employee_id: str, as_of: date) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM feedback_360 WHERE employee_id=? AND submitted_at<=?",
            (employee_id, as_of.isoformat()),
        )

    def _week1_notes(self, employee_id: str, as_of: date) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM week1_notes WHERE employee_id=? AND observed_date<=?",
            (employee_id, as_of.isoformat()),
        )

    def _projects(self, employee_id: str, as_of: date) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM project_history WHERE employee_id=? AND start_date<=?",
            (employee_id, as_of.isoformat()),
        )

    def _capacity(self, employee_id: str, as_of: date) -> dict[str, Any]:
        window_end = as_of + timedelta(days=30)
        signals = self.db.query(
            """
            SELECT * FROM schedule_signals
            WHERE employee_id=? AND approved=1 AND start_datetime<=? AND end_datetime>=?
            ORDER BY start_datetime
            """,
            (employee_id, (window_end + timedelta(days=1)).isoformat(), as_of.isoformat()),
        )
        shift_signals = [signal for signal in signals if signal["signal_type"] == "shift"]
        base = 6.0
        has_shift = False
        for signal in shift_signals:
            if signal.get("weekly_hours_override") is not None:
                base = float(signal["weekly_hours_override"])
                has_shift = True
        daily: list[float] = []
        leave_days = 0
        high_load_weeks: set[tuple[int, int]] = set()
        daily_base = base / 7.0
        for offset in range(30):
            day = as_of + timedelta(days=offset)
            capacity = daily_base
            day_has_leave = False
            for signal in signals:
                start = parse_date(signal.get("start_datetime"))
                end = parse_date(signal.get("end_datetime"))
                if not start or not end or not (start <= day <= end):
                    continue
                signal_type = signal.get("signal_type")
                if signal_type == "leave":
                    day_has_leave = True
                elif signal_type == "high_load":
                    impact = signal.get("impact_factor")
                    capacity *= float(impact if impact is not None else 0.5)
                    if offset < 28:
                        iso = day.isocalendar()
                        high_load_weeks.add((iso.year, iso.week))
                elif signal_type == "shift" and signal.get("weekly_hours_override") is not None:
                    capacity = float(signal["weekly_hours_override"]) / 7.0
            if day_has_leave:
                capacity = 0.0
                leave_days += 1
            daily.append(max(capacity, 0.0))
        weekly_hours = (sum(daily) / 30.0) * 7.0
        if not signals:
            weekly_hours = 4.0
            confidence = 0.30
        elif not has_shift:
            weekly_hours = min(weekly_hours, 4.0) if weekly_hours > 0 else 4.0
            confidence = 0.80
        else:
            confidence = 0.95 if not leave_days and not high_load_weeks else 0.85
        return {
            "weekly_hours": weekly_hours,
            "confidence": confidence,
            "leave_days": leave_days,
            "high_load_weeks": len(high_load_weeks),
        }

    def _stack_overlap(
        self,
        assignment: dict[str, Any] | None,
        target_map: dict[str, dict[str, float]],
        current_skills: dict[str, int],
    ) -> tuple[float, int]:
        if assignment and assignment.get("type") == "poc":
            current_stack = {
                str(item).strip().lower()
                for item in (json_loads(assignment.get("current_stack_json"), []) or [])
            }
            target_stack = {
                str(item).strip().lower()
                for item in (json_loads(assignment.get("target_stack_json"), []) or [])
            }
            if target_stack:
                overlap = len(current_stack & target_stack)
                return overlap / len(target_stack), len(target_stack - current_stack)
        if not target_map:
            return 0.0, 0
        demonstrated = sum(
            1
            for competency_id, target in target_map.items()
            if current_skills.get(competency_id, 0) >= target["required"]
        )
        return demonstrated / len(target_map), len(target_map) - demonstrated

    def _hard_deadline_days(self, employee_id: str, as_of: date) -> int:
        row = self.db.query_one(
            """
            SELECT MIN(m.due_datetime) AS due
            FROM assignment_milestones m
            JOIN assignments a ON a.assignment_id = m.assignment_id
            WHERE a.employee_id=? AND m.hard_deadline=1 AND m.due_datetime>=?
            """,
            (employee_id, as_of.isoformat()),
        )
        if not row or not row.get("due"):
            return 999
        due = parse_datetime(row["due"])
        if not due:
            return 999
        return max(0, (due.date() - as_of).days)

    def _urgency(self, assignment: dict[str, Any] | None, hard_deadline_days: int) -> float:
        urgency = 0.5
        if assignment:
            urgency = {"high": 1.0, "normal": 0.5, "low": 0.2}.get(str(assignment.get("urgency")).lower(), 0.5)
        if hard_deadline_days <= 60:
            urgency = min(1.0, urgency + 0.2)
        return urgency

    def _prerequisite_depth(self, track: str) -> int:
        modules = {
            row["module_id"]
            for row in self.db.query(
                "SELECT module_id FROM learning_modules WHERE track=? AND status='active'", (track,)
            )
        }
        if not modules:
            return 0
        graph = nx.DiGraph()
        graph.add_nodes_from(modules)
        for row in self.db.query("SELECT module_id, prerequisite_module_id FROM module_prerequisites"):
            if row["module_id"] in modules and row["prerequisite_module_id"] in modules:
                graph.add_edge(row["prerequisite_module_id"], row["module_id"])
        if not nx.is_directed_acyclic_graph(graph):
            return 0
        return int(nx.dag_longest_path_length(graph)) + 1

    def _evidence_coverage(
        self,
        employee_id: str,
        as_of: date,
        has_interview: bool,
        has_week1: bool,
        has_appraisal: bool,
        has_360: bool,
        has_projects: bool,
    ) -> float:
        has_resume = bool(
            self.db.query_one(
                "SELECT resume_id FROM resumes WHERE employee_id=? AND submitted_at<=?",
                (employee_id, as_of.isoformat()),
            )
        )
        has_schedule = bool(
            self.db.query_one(
                "SELECT signal_id FROM schedule_signals WHERE employee_id=? AND approved=1 AND start_datetime<=? AND end_datetime>=?",
                (employee_id, as_of.isoformat(), as_of.isoformat()),
            )
        )
        present = sum(
            [has_resume, has_interview, has_week1, has_appraisal, has_360, has_projects, has_schedule]
        )
        return present / 7.0
