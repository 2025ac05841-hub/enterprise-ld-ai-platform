from __future__ import annotations

from typing import Any

from ld_platform.db import Database
from ld_platform.utils import json_loads


class OltpStore:
    """Thin domain query layer over the SQLite operational store."""

    def __init__(self, db: Database):
        self.db = db

    def employee(self, employee_id: str) -> dict[str, Any] | None:
        return self.db.query_one("SELECT * FROM employees WHERE employee_id=?", (employee_id,))

    def employees(self) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM employees ORDER BY employee_id")

    def plan(self, plan_id: str) -> dict[str, Any] | None:
        return self.db.query_one("SELECT * FROM plans WHERE plan_id=?", (plan_id,))

    def plans_for_employee(self, employee_id: str) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM plans WHERE employee_id=? ORDER BY created_at DESC",
            (employee_id,),
        )

    def plan_modules(self, plan_id: str) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM plan_modules WHERE plan_id=? ORDER BY sequence_no",
            (plan_id,),
        )

    def modules(self) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM learning_modules ORDER BY module_id")

    def module(self, module_id: str) -> dict[str, Any] | None:
        return self.db.query_one("SELECT * FROM learning_modules WHERE module_id=?", (module_id,))

    def rubric(self, rubric_id: str) -> dict[str, Any] | None:
        return self.db.query_one("SELECT * FROM rubric_templates WHERE rubric_id=?", (rubric_id,))

    def rubric_criteria(self, rubric_id: str) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM rubric_criteria WHERE rubric_id=? ORDER BY criterion_id",
            (rubric_id,),
        )

    def evaluations_for_plan(self, plan_id: str) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM evaluations WHERE plan_id=? ORDER BY scheduled_at",
            (plan_id,),
        )

    def schedule_signals(self, employee_id: str) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM schedule_signals WHERE employee_id=? ORDER BY start_datetime",
            (employee_id,),
        )

    def documents_for(self, employee_id: str | None = None) -> list[dict[str, Any]]:
        if employee_id:
            return self.db.query(
                "SELECT * FROM documents WHERE employee_id=? OR employee_id IS NULL ORDER BY doc_type, title",
                (employee_id,),
            )
        return self.db.query("SELECT * FROM documents ORDER BY doc_type, title")

    def quarantine(self, status: str | None = "OPEN") -> list[dict[str, Any]]:
        if status:
            return self.db.query(
                "SELECT * FROM quarantine_records WHERE status=? ORDER BY detected_at DESC",
                (status,),
            )
        return self.db.query("SELECT * FROM quarantine_records ORDER BY detected_at DESC")

    def audit(self, limit: int = 100) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM audit_events ORDER BY timestamp DESC LIMIT ?", (limit,))

    def approvals_for(self, entity_id: str) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM approvals WHERE entity_id=? ORDER BY decided_at DESC",
            (entity_id,),
        )

    def feature_online(self, employee_id: str) -> dict[str, Any]:
        rows = self.db.query(
            "SELECT feature_name, value_json, computed_at, as_of FROM feature_online WHERE employee_id=?",
            (employee_id,),
        )
        return {
            row["feature_name"]: json_loads(row["value_json"])
            for row in rows
        }
