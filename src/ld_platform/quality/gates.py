from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

import networkx as nx

from ld_platform.db import Database
from ld_platform.utils import json_loads, parse_date, scan_pii


@dataclass
class GateFailure:
    gate_id: str
    reason_code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


def _failure(gate_id: str, reason_code: str, message: str, **details: Any) -> GateFailure:
    return GateFailure(gate_id=gate_id, reason_code=reason_code, message=message, details=details)


class QualityGates:
    """Deterministic quality gates G1-G10 from docs/05."""

    def __init__(self, db: Database, rules: dict[str, Any], as_of: date):
        self.db = db
        self.rules = rules
        self.as_of = as_of

    def required_fields(self, entity_type: str) -> list[str]:
        return list((self.rules.get("required_fields", {}) or {}).get(entity_type, []))

    def check_required(self, entity_type: str, data: dict[str, Any]) -> list[GateFailure]:
        failures: list[GateFailure] = []
        missing = [
            field_name
            for field_name in self.required_fields(entity_type)
            if data.get(field_name) in (None, "", [], {})
        ]
        if missing:
            failures.append(
                _failure("G2_MANDATORY", "MISSING_REQUIRED_FIELD", "Required fields are missing", fields=missing)
            )
        return failures

    def check_pii(self, entity_type: str, data: dict[str, Any]) -> list[GateFailure]:
        free_text_fields = list((self.rules.get("pii", {}) or {}).get("free_text_fields", []))
        if entity_type == "document":
            doc_type = str(data.get("doc_type", ""))
            if doc_type == "resume":
                return []
        if entity_type == "resume":
            return []
        found: dict[str, int] = {}
        for field_name in free_text_fields:
            value = data.get(field_name)
            if isinstance(value, str):
                hits = scan_pii(value)
                for label, count in hits.items():
                    found[label] = found.get(label, 0) + count
        if found:
            return [
                _failure(
                    "G6_PII",
                    "PII_EXPOSED",
                    "PII was found in free text and must be quarantined",
                    patterns=found,
                )
            ]
        return []

    def check_referential(self, entity_type: str, data: dict[str, Any]) -> list[GateFailure]:
        failures: list[GateFailure] = []
        employee_id = data.get("employee_id")
        if entity_type == "employee":
            role_id = data.get("current_role_id")
            if role_id and not self.db.query_one("SELECT role_id FROM roles WHERE role_id=?", (role_id,)):
                failures.append(_failure("G3_REFERENTIAL", "MISSING_ROLE", "Role does not exist", role_id=role_id))
            manager_id = data.get("manager_id")
            if manager_id and manager_id != "BOARD" and not self.db.query_one(
                "SELECT employee_id FROM employees WHERE employee_id=?", (manager_id,)
            ):
                failures.append(
                    _failure("G3_REFERENTIAL", "MISSING_MANAGER", "Manager does not exist", manager_id=manager_id)
                )
        elif entity_type in {
            "resume",
            "interview_feedback",
            "week1_note",
            "appraisal",
            "feedback_360",
            "project_history",
            "assignment",
            "schedule_signal",
        }:
            if employee_id and not self.db.query_one(
                "SELECT employee_id FROM employees WHERE employee_id=?", (employee_id,)
            ):
                failures.append(
                    _failure("G3_REFERENTIAL", "MISSING_EMPLOYEE", "Employee does not exist", employee_id=employee_id)
                )
        if entity_type == "job_description":
            role_id = data.get("role_id")
            if role_id and not self.db.query_one("SELECT role_id FROM roles WHERE role_id=?", (role_id,)):
                failures.append(_failure("G3_REFERENTIAL", "MISSING_ROLE", "Role does not exist", role_id=role_id))
        if entity_type == "competency_requirement":
            if not self.db.query_one("SELECT role_id FROM roles WHERE role_id=?", (data.get("role_id"),)):
                failures.append(_failure("G3_REFERENTIAL", "MISSING_ROLE", "Role does not exist"))
            if not self.db.query_one(
                "SELECT competency_id FROM competencies WHERE competency_id=?", (data.get("competency_id"),)
            ):
                failures.append(_failure("G3_REFERENTIAL", "MISSING_COMPETENCY", "Competency does not exist"))
        if entity_type == "employee_skill":
            if not self.db.query_one(
                "SELECT employee_id FROM employees WHERE employee_id=?", (data.get("employee_id"),)
            ):
                failures.append(_failure("G3_REFERENTIAL", "MISSING_EMPLOYEE", "Employee does not exist"))
            if not self.db.query_one(
                "SELECT competency_id FROM competencies WHERE competency_id=?", (data.get("competency_id"),)
            ):
                failures.append(_failure("G3_REFERENTIAL", "MISSING_COMPETENCY", "Competency does not exist"))
        if entity_type == "resume":
            document_id = data.get("document_id")
            if document_id and not self.db.query_one("SELECT doc_id FROM documents WHERE doc_id=?", (document_id,)):
                failures.append(
                    _failure("G3_REFERENTIAL", "MISSING_DOCUMENT", "Resume document does not exist", document_id=document_id)
                )
        if entity_type == "week1_note":
            jd_id = data.get("linked_jd_id")
            if jd_id and not self.db.query_one("SELECT jd_id FROM job_descriptions WHERE jd_id=?", (jd_id,)):
                failures.append(_failure("G3_REFERENTIAL", "MISSING_JD", "Linked JD does not exist", jd_id=jd_id))
        if entity_type == "assignment":
            manager_id = data.get("manager_id")
            if manager_id and manager_id != "BOARD" and not self.db.query_one(
                "SELECT employee_id FROM employees WHERE employee_id=?", (manager_id,)
            ):
                failures.append(
                    _failure("G3_REFERENTIAL", "MISSING_MANAGER", "Manager does not exist", manager_id=manager_id)
                )
            target_jd_id = data.get("target_jd_id")
            if target_jd_id:
                jd = self.db.query_one("SELECT * FROM job_descriptions WHERE jd_id=?", (target_jd_id,))
                if not jd:
                    failures.append(
                        _failure("G3_REFERENTIAL", "MISSING_JD", "Target JD does not exist", jd_id=target_jd_id)
                    )
                elif jd.get("status") != "active":
                    failures.append(
                        _failure(
                            "G3_VERSION",
                            "OUTDATED_VERSION",
                            "Target JD is not active",
                            jd_id=target_jd_id,
                            status=jd.get("status"),
                        )
                    )
                else:
                    effective = parse_date(jd.get("effective_from"))
                    if effective and effective > self.as_of:
                        failures.append(
                            _failure(
                                "G3_VERSION",
                                "JD_NOT_EFFECTIVE",
                                "Target JD is not effective at the planning date",
                                effective_from=str(effective),
                            )
                        )
        if entity_type == "assignment_milestone":
            assignment_id = data.get("assignment_id")
            if assignment_id and not self.db.query_one(
                "SELECT assignment_id FROM assignments WHERE assignment_id=?", (assignment_id,)
            ):
                failures.append(
                    _failure("G3_REFERENTIAL", "MISSING_ASSIGNMENT", "Assignment does not exist", assignment_id=assignment_id)
                )
        if entity_type == "learning_module":
            for competency_id in data.get("competencies_covered") or []:
                if not self.db.query_one(
                    "SELECT competency_id FROM competencies WHERE competency_id=?", (competency_id,)
                ):
                    failures.append(
                        _failure(
                            "G3_REFERENTIAL",
                            "MISSING_COMPETENCY",
                            "Competency does not exist",
                            competency_id=competency_id,
                        )
                    )
        if entity_type == "module_prerequisite":
            for module_id in (data.get("module_id"), data.get("prerequisite_module_id")):
                if module_id and not self.db.query_one(
                    "SELECT module_id FROM learning_modules WHERE module_id=?", (module_id,)
                ):
                    failures.append(
                        _failure("G3_REFERENTIAL", "MISSING_MODULE", "Module does not exist", module_id=module_id)
                    )
        if entity_type == "rubric_template":
            module_id = data.get("module_id")
            if module_id and not self.db.query_one(
                "SELECT module_id FROM learning_modules WHERE module_id=?", (module_id,)
            ):
                failures.append(
                    _failure("G3_REFERENTIAL", "MISSING_MODULE", "Module does not exist", module_id=module_id)
                )
        if entity_type == "document":
            if employee_id and not self.db.query_one(
                "SELECT employee_id FROM employees WHERE employee_id=?", (employee_id,)
            ):
                failures.append(
                    _failure("G3_REFERENTIAL", "MISSING_EMPLOYEE", "Employee does not exist", employee_id=employee_id)
                )
        return failures

    def check_business_rules(self, entity_type: str, data: dict[str, Any]) -> list[GateFailure]:
        failures: list[GateFailure] = []
        if entity_type == "resume":
            confidence = float(data.get("extraction_confidence") or 0)
            if confidence < 0.50:
                failures.append(
                    _failure(
                        "G9_BUSINESS_RULE",
                        "LOW_EXTRACTION_CONFIDENCE",
                        "Resume extraction confidence is below the threshold",
                        confidence=confidence,
                    )
                )
        if entity_type == "interview_feedback":
            comments = (data.get("comments") or "").lower()
            recommendation = (data.get("overall_recommendation") or "").lower()
            positive = any(phrase in comments for phrase in ("strong hire", "recommend hire", "hire"))
            negative = any(phrase in comments for phrase in ("do not hire", "strong no hire", "reject"))
            if positive and negative:
                failures.append(
                    _failure(
                        "G5_CONFLICT",
                        "FEEDBACK_CONFLICT",
                        "Interview comments contain contradictory hiring signals",
                        recommendation=recommendation,
                    )
                )
        if entity_type == "appraisal":
            ratings = data.get("ratings") or {}
            summary = (data.get("summary") or "").lower()
            high = any(float(value) >= 4.0 for value in ratings.values()) if ratings else False
            low_phrase = any(
                phrase in summary for phrase in ("below expectations", "does not meet", "needs improvement")
            )
            if high and low_phrase:
                failures.append(
                    _failure(
                        "G5_CONFLICT",
                        "FEEDBACK_CONFLICT",
                        "Appraisal ratings and summary disagree",
                    )
                )
            for value in ratings.values():
                if not (1.0 <= float(value) <= 5.0):
                    failures.append(
                        _failure("G9_BUSINESS_RULE", "RATING_OUT_OF_RANGE", "Appraisal rating is outside 1-5")
                    )
                    break
        if entity_type == "week1_note":
            if (data.get("reconciliation_status") or "").lower() == "conflicts":
                failures.append(
                    _failure(
                        "G5_CONFLICT",
                        "FEEDBACK_CONFLICT",
                        "Week-one note is marked as conflicting",
                    )
                )
        if entity_type == "assignment":
            start = parse_date(data.get("start_date"))
            end = parse_date(data.get("end_date"))
            if start and end and end < start:
                failures.append(
                    _failure("G9_BUSINESS_RULE", "INVALID_DATE_RANGE", "Assignment end date precedes start date")
                )
        if entity_type == "project_history":
            start = parse_date(data.get("start_date"))
            end = parse_date(data.get("end_date"))
            if start and end and end < start:
                failures.append(
                    _failure("G9_BUSINESS_RULE", "INVALID_DATE_RANGE", "Project end date precedes start date")
                )
        if entity_type == "schedule_signal":
            start = parse_date(data.get("start_datetime"))
            end = parse_date(data.get("end_datetime"))
            if start and end and end < start:
                failures.append(
                    _failure("G9_BUSINESS_RULE", "INVALID_DATE_RANGE", "Schedule signal end precedes start")
                )
            hours = data.get("weekly_hours_override")
            if hours is not None and not (0 <= float(hours) <= 40):
                failures.append(
                    _failure("G9_BUSINESS_RULE", "INVALID_WEEKLY_HOURS", "Weekly hours outside 0-40")
                )
        if entity_type == "rubric_template":
            criteria = data.get("criteria") or []
            if not criteria:
                failures.append(_failure("G2_MANDATORY", "MISSING_CRITERIA", "Rubric has no criteria"))
            else:
                total = sum(float(criterion.get("weight", 0)) for criterion in criteria)
                if abs(total - 1.0) > 0.01:
                    failures.append(
                        _failure(
                            "G9_BUSINESS_RULE",
                            "RUBRIC_WEIGHTS_INVALID",
                            "Rubric criteria weights must sum to 1.0",
                            total=round(total, 4),
                        )
                    )
        if entity_type == "module_prerequisite":
            edges = [
                (row["module_id"], row["prerequisite_module_id"])
                for row in self.db.query("SELECT module_id, prerequisite_module_id FROM module_prerequisites")
            ]
            edges.append((data.get("module_id"), data.get("prerequisite_module_id")))
            graph = nx.DiGraph()
            graph.add_edges_from(edges)
            if not nx.is_directed_acyclic_graph(graph):
                failures.append(
                    _failure(
                        "G9_BUSINESS_RULE",
                        "PREREQUISITE_CYCLE",
                        "Module prerequisite graph contains a cycle",
                    )
                )
        return failures

    def evaluate(self, entity_type: str, data: dict[str, Any]) -> list[GateFailure]:
        failures: list[GateFailure] = []
        failures.extend(self.check_required(entity_type, data))
        failures.extend(self.check_pii(entity_type, data))
        failures.extend(self.check_referential(entity_type, data))
        failures.extend(self.check_business_rules(entity_type, data))
        return failures
