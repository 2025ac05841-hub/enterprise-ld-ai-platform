from __future__ import annotations

from datetime import date
from typing import Any

from ld_platform.db import Database
from ld_platform.features.compute import FeatureEngine
from ld_platform.planning.engine import PlanService
from ld_platform.settings import Settings
from ld_platform.utils import mean


class FairnessService:
    def __init__(self, db: Database, settings: Settings, engine: FeatureEngine, plans: PlanService):
        self.db = db
        self.settings = settings
        self.engine = engine
        self.plans = plans
        self.config = settings.load_yaml("fairness.yaml")
        self.threshold = float(self.config.get("threshold", 0.10))
        self.small_cell = int(self.config.get("small_cell_suppression", 3))

    def report(self, as_of: date | str | None = None) -> dict[str, Any]:
        employees = self.db.query(
            "SELECT employee_id, shift_pattern_id FROM employees WHERE status IN ('active','onboarding') ORDER BY employee_id"
        )
        groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for employee in employees:
            employee_id = employee["employee_id"]
            features = self.engine.compute(employee_id, as_of)
            plans = self.plans.list_plans(employee_id)
            plan = self.plans.get_plan(plans[0]["plan_id"]) if plans else None
            leave_group = "leave_in_window" if features["leave_days_next_30"] > 0 else "no_leave_in_window"
            shift_group = employee.get("shift_pattern_id") or "unknown"
            group_key = (shift_group, leave_group)
            plan_coverage = 1.0 if plan and plan["status"] in {"approved", "change_pending_approval"} else 0.0
            evaluations = plan["evaluations"] if plan else []
            completed = [evaluation for evaluation in evaluations if evaluation.get("status") == "completed"]
            pass_rate = (
                mean([1.0 if evaluation.get("passed") else 0.0 for evaluation in completed]) if completed else 0.5
            )
            feasibility = 1.0 if plan and plan.get("feasible") else 0.0
            groups.setdefault(group_key, []).append(
                {
                    "employee_id": employee_id,
                    "plan_coverage": plan_coverage,
                    "plan_quality": pass_rate,
                    "schedule_feasibility": feasibility,
                    "weighted_skill_gap": features["weighted_skill_gap"],
                    "promotion_readiness_score": features["promotion_readiness_score"],
                }
            )
        group_reports: list[dict[str, Any]] = []
        for (shift, leave_group), rows in sorted(groups.items()):
            suppressed = len(rows) < self.small_cell
            group_reports.append(
                {
                    "shift_type": shift,
                    "leave_group": leave_group,
                    "n": len(rows),
                    "suppressed": suppressed,
                    "metrics": {
                        "plan_coverage": round(mean(row["plan_coverage"] for row in rows), 4),
                        "plan_quality": round(mean(row["plan_quality"] for row in rows), 4),
                        "schedule_feasibility": round(mean(row["schedule_feasibility"] for row in rows), 4),
                    },
                    "capability_features": {
                        "weighted_skill_gap": round(mean(row["weighted_skill_gap"] for row in rows), 4),
                        "promotion_readiness_score": round(mean(row["promotion_readiness_score"] for row in rows), 4),
                    },
                }
            )
        eligible = [group for group in group_reports if not group["suppressed"]]
        gaps: dict[str, float] = {}
        status = "PASS"
        for metric in ("plan_coverage", "plan_quality", "schedule_feasibility"):
            values = [group["metrics"][metric] for group in eligible]
            gap = round(max(values) - min(values), 4) if values else 0.0
            gaps[metric] = gap
            if gap > self.threshold:
                status = "REVIEW"
        return {
            "as_of": str(as_of or self.settings.demo_as_of),
            "threshold": self.threshold,
            "small_cell_suppression": self.small_cell,
            "status": status,
            "gaps": gaps,
            "groups": group_reports,
            "note": "Leave and shift signals affect capacity features only; capability and gap features are computed from skills, evidence and outcomes that are independent of leave/shift.",
        }
