from __future__ import annotations

from typing import Any

from ld_platform.db import Database
from ld_platform.settings import Settings
from ld_platform.utils import mask_phone

ROLE_ALIASES = {
    "l_and_d": "lnd_partner",
    "lnd": "lnd_partner",
    "lnd_partner": "lnd_partner",
    "admin": "administrator",
    "administrator": "administrator",
    "data_steward": "data_steward",
    "auditor": "auditor",
    "hr": "hr",
    "sme": "sme",
    "manager": "manager",
    "employee": "employee",
}


def mask_email(value: str | None) -> str | None:
    if not value or "@" not in value:
        return value
    local, domain = value.split("@", 1)
    return f"{local[:1]}***@{domain}"


class RBACService:
    def __init__(self, db: Database, settings: Settings):
        self.db = db
        self.settings = settings
        self.roles = settings.load_yaml("roles.yaml").get("roles", {})

    def normalize_role(self, role: str) -> str:
        return ROLE_ALIASES.get((role or "").lower(), (role or "").lower())

    def permissions(self, role: str) -> dict[str, Any]:
        return self.roles.get(self.normalize_role(role), {})

    def can(self, role: str, permission: str) -> bool:
        return bool(self.permissions(role).get(permission, False))

    def is_masked(self, role: str, permission: str) -> bool:
        return self.permissions(role).get(permission) == "masked"

    def authorize(self, role: str, permission: str) -> None:
        if not self.can(role, permission):
            raise PermissionError(f"Role {role} cannot perform {permission}")

    def _employee_row(self, employee_id: str) -> dict[str, Any] | None:
        return self.db.query_one("SELECT * FROM employees WHERE employee_id=?", (employee_id,))

    def can_view_employee(self, role: str, requester_id: str, employee_id: str) -> bool:
        normalized = self.normalize_role(role)
        if normalized in {"hr", "lnd_partner", "auditor", "administrator"}:
            return True
        if normalized == "manager":
            if requester_id == employee_id:
                return True
            employee = self._employee_row(employee_id)
            return bool(employee and employee.get("manager_id") == requester_id)
        return requester_id == employee_id and self.can(normalized, "can_view_own")

    def employee_view(self, employee_id: str, role: str, requester_id: str) -> dict[str, Any]:
        if not self.can_view_employee(role, requester_id, employee_id):
            raise PermissionError(f"Role {role} cannot view employee {employee_id}")
        employee = self._employee_row(employee_id)
        if not employee:
            raise ValueError(f"Unknown employee: {employee_id}")
        normalized = self.normalize_role(role)
        if not self.can(normalized, "can_view_raw_pii") and requester_id != employee_id:
            for field in ("work_email", "email"):
                if field in employee:
                    employee[field] = mask_email(employee[field])
            for field in ("phone", "date_of_birth"):
                if field in employee:
                    employee[field] = mask_phone(employee[field]) if field == "phone" else "***"
        return employee

    def can_view_plan(self, role: str, requester_id: str, plan: dict[str, Any]) -> bool:
        normalized = self.normalize_role(role)
        if normalized in {"hr", "lnd_partner", "auditor", "administrator"}:
            return True
        employee_id = plan.get("employee_id")
        if normalized == "manager":
            if requester_id == employee_id:
                return True
            employee = self._employee_row(employee_id)
            return bool(employee and employee.get("manager_id") == requester_id)
        return requester_id == employee_id

    def plan_view(self, plan: dict[str, Any], role: str, requester_id: str) -> dict[str, Any]:
        if not self.can_view_plan(role, requester_id, plan):
            raise PermissionError(f"Role {role} cannot view plan {plan.get('plan_id')}")
        normalized = self.normalize_role(role)
        view = dict(plan)
        if self.is_masked(normalized, "can_view_interview_notes"):
            for key in ("interview_notes", "promotion_committee_notes"):
                if key in view:
                    view[key] = "[masked]"
        return view

    def quarantine_view(self, record: dict[str, Any], role: str) -> dict[str, Any]:
        self.authorize(role, "can_view_quarantine")
        normalized = self.normalize_role(role)
        view = dict(record)
        if not self.can(normalized, "can_view_raw_pii"):
            view.pop("raw_payload_json", None)
            view["raw_payload"] = "[masked: raw PII withheld]"
        return view

    def audit_view(self, event: dict[str, Any], role: str) -> dict[str, Any]:
        self.authorize(role, "can_view_audit")
        normalized = self.normalize_role(role)
        view = dict(event)
        if self.is_masked(normalized, "can_view_audit"):
            for key in ("details_json", "before_json", "after_json"):
                if key in view:
                    view[key] = "[masked]"
        return view
