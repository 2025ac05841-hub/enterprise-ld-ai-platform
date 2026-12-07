from __future__ import annotations

import time
import traceback
from datetime import date
from typing import Any, Callable

from ld_platform.audit import AuditService
from ld_platform.db import Database
from ld_platform.features.store import FeatureStore
from ld_platform.ingestion.documents import DocumentIndexer
from ld_platform.ingestion.seed import SyntheticSeeder
from ld_platform.models import ScheduleChangedEvent
from ld_platform.observability.drift import DriftService
from ld_platform.planning.engine import PlanService
from ld_platform.quality.service import QualityService
from ld_platform.schedule.engine import ScheduleService
from ld_platform.settings import Settings
from ld_platform.storage.olap import OlapStore
from ld_platform.utils import new_id, utcnow_iso
from ld_platform.versioning.registry import VersionRegistry

CASES = [
    {
        "employee_id": "EMP-1001",
        "progress": {"MOD-ONB-JAVA": 10.0, "MOD-ONB-SPRING": 10.0},
        "event": {
            "effective_from": date(2026, 12, 14),
            "weekly_learning_hours": 1.5,
            "reason": "reduced_learning_capacity",
            "hard_deadline": None,
        },
    },
    {
        "employee_id": "EMP-2045",
        "progress": {
            "MOD-PRM-ARCH": 12.0,
            "MOD-PRM-COMM": 6.0,
            "MOD-PRM-DELIVERY": 10.0,
            "MOD-PRM-LEAD": 8.0,
            "MOD-PRM-FIN": 2.0,
            "MOD-PRM-MENTOR": 6.0,
        },
        "event": None,
    },
    {
        "employee_id": "EMP-3077",
        "progress": {
            "MOD-POC-AZURE": 6.0,
            "MOD-POC-ADF": 10.0,
            "MOD-POC-DBRICKS": 8.0,
            "MOD-POC-SYNAPSE": 4.0,
        },
        "event": {
            "effective_from": date(2026, 12, 7),
            "weekly_learning_hours": 1.5,
            "reason": "client_deadline",
            "hard_deadline": date(2026, 12, 28),
        },
    },
]


class PipelineService:
    def __init__(
        self,
        db: Database,
        settings: Settings,
        audit: AuditService,
        seeder: SyntheticSeeder,
        quality: QualityService,
        features: FeatureStore,
        plans: PlanService,
        schedules: ScheduleService,
        documents: DocumentIndexer,
        olap: OlapStore,
        versions: VersionRegistry,
        drift: DriftService,
    ):
        self.db = db
        self.settings = settings
        self.audit = audit
        self.seeder = seeder
        self.quality = quality
        self.features = features
        self.plans = plans
        self.schedules = schedules
        self.documents = documents
        self.olap = olap
        self.versions = versions
        self.drift = drift

    def run(
        self,
        *,
        force_seed: bool = False,
        as_of: date | str | None = None,
        include_events: bool = True,
    ) -> dict[str, Any]:
        run_id = new_id("RUN")
        correlation_id = new_id("CORR")
        summary: dict[str, Any] = {
            "run_id": run_id,
            "correlation_id": correlation_id,
            "started_at": utcnow_iso(),
            "stages": {},
        }

        summary["stages"]["seed"] = self._stage(
            run_id,
            correlation_id,
            "seed",
            lambda: self.seeder.seed(force=force_seed),
            rows_in=0,
        )
        summary["stages"]["quality"] = self._stage(
            run_id,
            correlation_id,
            "quality_summary",
            self.quality.quality_summary,
        )
        summary["stages"]["features"] = self._stage(
            run_id,
            correlation_id,
            "feature_refresh",
            lambda: self.features.refresh(as_of=as_of),
        )
        summary["stages"]["plans"] = self._stage(
            run_id,
            correlation_id,
            "plans_and_progress",
            lambda: self._seed_plans(include_events=include_events),
        )
        summary["stages"]["documents"] = self._stage(
            run_id,
            correlation_id,
            "document_index",
            lambda: self.documents.index_all(reset=force_seed),
        )
        summary["stages"]["olap"] = self._stage(
            run_id,
            correlation_id,
            "olap_refresh",
            lambda: {"tables": self.olap.refresh(self.db)},
        )
        summary["stages"]["versions"] = self._stage(
            run_id,
            correlation_id,
            "version_manifest",
            lambda: self.versions.create_dataset_version(version="v1"),
        )
        if force_seed:
            self.drift.reset_baseline()
        summary["stages"]["drift"] = self._stage(
            run_id,
            correlation_id,
            "drift_evaluation",
            lambda: {"metrics": self.drift.evaluate()},
        )
        summary["finished_at"] = utcnow_iso()
        summary["status"] = "SUCCESS"
        return summary

    def _stage(
        self,
        run_id: str,
        correlation_id: str,
        stage: str,
        fn: Callable[[], dict[str, Any]],
        rows_in: int = 0,
    ) -> dict[str, Any]:
        started = utcnow_iso()
        started_perf = time.perf_counter()
        try:
            result = fn() or {}
            status = "SUCCESS"
            error_code = None
            message = None
        except Exception as exc:
            result = {}
            status = "FAILED"
            error_code = type(exc).__name__
            message = f"{exc}\n{traceback.format_exc(limit=3)}"
        duration_ms = int((time.perf_counter() - started_perf) * 1000)
        rows_out = self._rows_out(result)
        self.db.insert(
            "run_logs",
            {
                "run_id": run_id,
                "stage": stage,
                "attempt": 1,
                "status": status,
                "started_at": started,
                "finished_at": utcnow_iso(),
                "duration_ms": duration_ms,
                "rows_in": rows_in,
                "rows_out": rows_out,
                "quarantine_count": int(result.get("quarantine", 0) or 0) if isinstance(result, dict) else 0,
                "error_code": error_code,
                "message": message,
                "correlation_id": correlation_id,
            },
        )
        if status == "FAILED":
            raise RuntimeError(f"Pipeline stage {stage} failed: {message}") from None
        return result

    def _rows_out(self, result: Any) -> int:
        if not isinstance(result, dict):
            return 0
        for key in ("rows_out", "employees", "documents_indexed", "chunks", "total"):
            if isinstance(result.get(key), int):
                return int(result[key])
        if isinstance(result.get("metrics"), list):
            return len(result["metrics"])
        return 0

    def _seed_plans(self, *, include_events: bool) -> dict[str, Any]:
        plans: list[dict[str, Any]] = []
        timelines: list[dict[str, Any]] = []
        for case in CASES:
            employee_id = case["employee_id"]
            existing = self.db.query_one(
                "SELECT plan_id FROM plans WHERE employee_id=? ORDER BY created_at LIMIT 1",
                (employee_id,),
            )
            if existing:
                plan_id = existing["plan_id"]
            else:
                plan_id = self.plans.generate(employee_id, self.settings.demo_as_of)["plan_id"]
            plan = self.plans.get_plan(plan_id) or {}
            if plan.get("status") == "pending_approval":
                plan = self.plans.approve_plan(
                    plan_id,
                    approver_id="EMP-7001",
                    role="lnd_partner",
                    comments="Seeded demo approval",
                )
            if plan.get("completed_hours", 0) == 0 and case["progress"]:
                plan = self.plans.seed_progress(plan_id, case["progress"])
            if include_events and case["event"] and not plan.get("timeline_versions"):
                event = ScheduleChangedEvent(
                    employee_id=employee_id,
                    plan_id=plan_id,
                    effective_from=case["event"]["effective_from"],
                    weekly_learning_hours=case["event"]["weekly_learning_hours"],
                    reason=case["event"]["reason"],
                    hard_deadline=case["event"]["hard_deadline"],
                )
                emitted = self.schedules.emit(event, actor_id="EMP-2001", actor_role="manager")
                if emitted.get("timeline"):
                    timelines.append(emitted["timeline"])
                plan = self.plans.get_plan(plan_id) or {}
            plans.append(
                {
                    "plan_id": plan_id,
                    "employee_id": employee_id,
                    "status": plan.get("status"),
                    "total_hours": plan.get("total_hours"),
                    "completed_hours": plan.get("completed_hours"),
                    "remaining_hours": plan.get("remaining_hours"),
                    "start_date": plan.get("start_date"),
                    "end_date": plan.get("end_date"),
                    "feasible": plan.get("feasible"),
                }
            )
        return {
            "plans": plans,
            "timelines": [
                {
                    "timeline_id": timeline.get("timeline_id"),
                    "plan_id": timeline.get("plan_id"),
                    "feasibility": timeline.get("diff", {}).get("feasibility", {}).get("status"),
                    "new_end_date": timeline.get("diff", {}).get("new_end_date"),
                    "approval_status": timeline.get("approval_status"),
                }
                for timeline in timelines
            ],
        }
