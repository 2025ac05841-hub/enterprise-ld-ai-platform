from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ValidationError

from ld_platform.audit import AuditService
from ld_platform.db import Database
from ld_platform.models import IngestionBatch, model_payload
from ld_platform.quality.gates import GateFailure, QualityGates
from ld_platform.settings import Settings
from ld_platform.storage.bronze import BronzeStore
from ld_platform.storage.silver import ENTITY_MODELS, SilverWriter
from ld_platform.utils import (
    json_dumps,
    json_loads,
    mask_email,
    mask_phone,
    mask_pii,
    new_id,
    utcnow_iso,
)

ID_FIELDS = {
    "employee": "employee_id",
    "role": "role_id",
    "competency": "competency_id",
    "competency_requirement": "role_id",
    "employee_skill": "employee_id",
    "job_description": "jd_id",
    "resume": "resume_id",
    "interview_feedback": "feedback_id",
    "week1_note": "note_id",
    "appraisal": "appraisal_id",
    "feedback_360": "feedback_id",
    "project_history": "project_id",
    "assignment": "assignment_id",
    "assignment_milestone": "milestone_id",
    "learning_module": "module_id",
    "module_prerequisite": "module_id",
    "rubric_template": "rubric_id",
    "schedule_signal": "signal_id",
    "document": "doc_id",
}

BATCH_ATTRS = {
    "role": "roles",
    "competency": "competencies",
    "competency_requirement": "competency_requirements",
    "employee": "employees",
    "employee_skill": "employee_skills",
    "document": "documents",
    "job_description": "job_descriptions",
    "resume": "resumes",
    "interview_feedback": "interview_feedback",
    "week1_note": "week1_notes",
    "appraisal": "appraisals",
    "feedback_360": "feedback_360",
    "project_history": "project_history",
    "assignment": "assignments",
    "assignment_milestone": "assignment_milestones",
    "learning_module": "learning_modules",
    "module_prerequisite": "module_prerequisites",
    "rubric_template": "rubric_templates",
    "schedule_signal": "schedule_signals",
}

ENTITY_ORDER = list(BATCH_ATTRS.keys())


class QualityService:
    def __init__(
        self,
        db: Database,
        settings: Settings,
        bronze: BronzeStore,
        silver: SilverWriter,
        audit: AuditService,
    ):
        self.db = db
        self.settings = settings
        self.bronze = bronze
        self.silver = silver
        self.audit = audit
        self.rules = settings.load_yaml("quality_rules.yaml")
        self.gates = QualityGates(db, self.rules, settings.demo_as_of)

    def ingest_batch(
        self,
        batch: IngestionBatch,
        *,
        source_system: str = "synthetic",
        actor_id: str = "EMP-7001",
        actor_role: str = "lnd_partner",
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        counts = {"pass": 0, "quarantine": 0, "by_entity": {}}
        for entity_type in ENTITY_ORDER:
            items = getattr(batch, BATCH_ATTRS[entity_type], [])
            entity_counts = {"pass": 0, "quarantine": 0}
            for item in items:
                result = self.ingest_entity(
                    entity_type,
                    item,
                    source_system=source_system,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    correlation_id=correlation_id,
                )
                if result["status"] == "PASS":
                    counts["pass"] += 1
                    entity_counts["pass"] += 1
                else:
                    counts["quarantine"] += 1
                    entity_counts["quarantine"] += 1
            counts["by_entity"][entity_type] = entity_counts
        return counts

    def ingest_raw(
        self,
        entity_type: str,
        payload: dict[str, Any],
        *,
        source_system: str = "synthetic_malformed",
        actor_id: str = "EMP-7001",
        actor_role: str = "lnd_partner",
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        return self.ingest_entity(
            entity_type,
            payload,
            source_system=source_system,
            actor_id=actor_id,
            actor_role=actor_role,
            correlation_id=correlation_id,
        )

    def ingest_entity(
        self,
        entity_type: str,
        item: BaseModel | dict[str, Any],
        *,
        source_system: str,
        actor_id: str,
        actor_role: str,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        if isinstance(item, BaseModel):
            payload = model_payload(item)
        else:
            payload = dict(item)
        source_record_id = self._source_record_id(entity_type, payload)
        raw_uri, record_hash = self.bronze.write(
            entity_type,
            payload,
            source_system=source_system,
            source_record_id=source_record_id,
            correlation_id=correlation_id,
        )

        model_cls = ENTITY_MODELS[entity_type]
        model: BaseModel | None = None
        failures: list[GateFailure] = []
        try:
            model = item if isinstance(item, BaseModel) else model_cls(**payload)
            validated = model_payload(model)
            failures.extend(self.gates.check_required(entity_type, validated))
            failures.extend(self.gates.check_pii(entity_type, validated))
            failures.extend(self.gates.check_referential(entity_type, validated))
            failures.extend(self.gates.check_business_rules(entity_type, validated))
        except ValidationError as exc:
            failures.append(
                GateFailure(
                    gate_id="G1_SCHEMA",
                    reason_code="SCHEMA_INVALID",
                    message="Record does not match the canonical schema",
                    details={"errors": exc.errors(include_url=False)},
                )
            )

        if failures:
            return self._quarantine(
                entity_type=entity_type,
                payload=payload,
                source_record_id=source_record_id,
                source_system=source_system,
                raw_uri=raw_uri,
                record_hash=record_hash,
                failures=failures,
                actor_id=actor_id,
                actor_role=actor_role,
                correlation_id=correlation_id,
            )

        assert model is not None
        masked_model = self._mask_model(entity_type, model)
        self.silver.write(entity_type, masked_model)
        self._record_quality_result(
            entity_type,
            source_record_id,
            "PASS",
            [],
            [],
            {"source_system": source_system},
        )
        self.audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="INGEST_PASS",
            entity_type=entity_type,
            entity_id=source_record_id,
            purpose="learning_planning",
            details={"source_system": source_system, "raw_uri": raw_uri},
            after=masked_model,
            correlation_id=correlation_id,
        )
        return {
            "status": "PASS",
            "entity_type": entity_type,
            "record_id": source_record_id,
            "raw_uri": raw_uri,
        }

    def _source_record_id(self, entity_type: str, payload: dict[str, Any]) -> str:
        if entity_type == "competency_requirement":
            return f"{payload.get('role_id')}:{payload.get('competency_id')}:{payload.get('version')}"
        if entity_type == "employee_skill":
            return f"{payload.get('employee_id')}:{payload.get('competency_id')}:{payload.get('as_of')}"
        if entity_type == "module_prerequisite":
            return f"{payload.get('module_id')}->{payload.get('prerequisite_module_id')}"
        id_field = ID_FIELDS[entity_type]
        return str(payload.get(id_field) or new_id("SRC"))

    def _mask_model(self, entity_type: str, model: BaseModel) -> BaseModel:
        if entity_type == "employee":
            return model.model_copy(
                update={
                    "work_email": mask_email(getattr(model, "work_email", None)),
                    "phone": mask_phone(getattr(model, "phone", None)),
                    "date_of_birth": None,
                }
            )
        if entity_type == "resume":
            return model.model_copy(update={"parsed_text": mask_pii(getattr(model, "parsed_text", ""))})
        if entity_type == "document" and getattr(model, "doc_type", "") == "resume":
            return model.model_copy(update={"text": mask_pii(getattr(model, "text", ""))})
        return model

    def _record_quality_result(
        self,
        entity_type: str,
        source_record_id: str,
        status: str,
        failed_gate_ids: list[str],
        reason_codes: list[str],
        details: dict[str, Any],
    ) -> None:
        self.db.insert(
            "quality_results",
            {
                "result_id": new_id("QR"),
                "entity_type": entity_type,
                "source_record_id": source_record_id,
                "status": status,
                "failed_gate_ids_json": json_dumps(failed_gate_ids),
                "reason_codes_json": json_dumps(reason_codes),
                "details_json": json_dumps(details),
                "detected_at": utcnow_iso(),
            },
        )

    def _quarantine(
        self,
        *,
        entity_type: str,
        payload: dict[str, Any],
        source_record_id: str,
        source_system: str,
        raw_uri: str,
        record_hash: str,
        failures: list[GateFailure],
        actor_id: str,
        actor_role: str,
        correlation_id: str | None,
    ) -> dict[str, Any]:
        failed_gate_ids = sorted({failure.gate_id for failure in failures})
        reason_codes = sorted({failure.reason_code for failure in failures})
        details = {
            "failures": [
                {
                    "gate_id": failure.gate_id,
                    "reason_code": failure.reason_code,
                    "message": failure.message,
                    "details": failure.details,
                }
                for failure in failures
            ],
            "masked_preview": self._masked_preview(entity_type, payload),
        }
        quarantine_id = new_id("Q")
        self.db.insert(
            "quarantine_records",
            {
                "quarantine_id": quarantine_id,
                "source_system": source_system,
                "source_record_id": source_record_id,
                "raw_record_uri": raw_uri,
                "record_hash": record_hash,
                "entity_type": entity_type,
                "failed_gate_ids_json": json_dumps(failed_gate_ids),
                "reason_codes_json": json_dumps(reason_codes),
                "severity": "HIGH" if "PII_EXPOSED" in reason_codes else "MEDIUM",
                "detected_at": utcnow_iso(),
                "status": "OPEN",
                "assigned_to": "data_steward",
                "resolution_notes": None,
                "resolved_at": None,
            },
        )
        self._record_quality_result(
            entity_type,
            source_record_id,
            "QUARANTINE",
            failed_gate_ids,
            reason_codes,
            details,
        )
        self.audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="QUALITY_QUARANTINE",
            entity_type=entity_type,
            entity_id=source_record_id,
            purpose="data_quality",
            outcome="quarantined",
            details={"quarantine_id": quarantine_id, "reasons": reason_codes, "raw_uri": raw_uri},
            after={"payload_hash": record_hash},
            correlation_id=correlation_id,
        )
        return {
            "status": "QUARANTINE",
            "entity_type": entity_type,
            "record_id": source_record_id,
            "quarantine_id": quarantine_id,
            "reason_codes": reason_codes,
        }

    def _masked_preview(self, entity_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        preview = dict(payload)
        if entity_type == "employee":
            preview["work_email"] = mask_email(preview.get("work_email"))
            preview["phone"] = mask_phone(preview.get("phone"))
            preview["date_of_birth"] = None
        for field_name in ("brief_text", "note_text", "comments", "summary", "parsed_text", "text"):
            if isinstance(preview.get(field_name), str):
                preview[field_name] = mask_pii(preview[field_name])
        return preview

    def quality_summary(self) -> dict[str, Any]:
        rows = self.db.query(
            "SELECT status, COUNT(*) AS count FROM quality_results GROUP BY status ORDER BY status"
        )
        by_entity = self.db.query(
            "SELECT entity_type, status, COUNT(*) AS count FROM quality_results GROUP BY entity_type, status ORDER BY entity_type"
        )
        quarantine = self.db.query(
            "SELECT reason_codes_json, COUNT(*) AS count FROM quarantine_records GROUP BY reason_codes_json ORDER BY count DESC"
        )
        return {
            "totals": {row["status"]: int(row["count"]) for row in rows},
            "by_entity": by_entity,
            "quarantine_reasons": [
                {"reason_codes": json_loads(row["reason_codes_json"], []), "count": int(row["count"])}
                for row in quarantine
            ],
        }
