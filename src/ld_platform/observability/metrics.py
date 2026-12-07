from __future__ import annotations

from typing import Any

from ld_platform.db import Database
from ld_platform.features.store import FeatureStore
from ld_platform.observability.drift import DriftService
from ld_platform.planning.engine import PlanService
from ld_platform.settings import Settings


class MetricsService:
    def __init__(
        self,
        db: Database,
        settings: Settings,
        features: FeatureStore,
        plans: PlanService,
        drift: DriftService,
    ):
        self.db = db
        self.settings = settings
        self.features = features
        self.plans = plans
        self.drift = drift

    def dashboard(self) -> dict[str, Any]:
        quality_rows = self.db.query(
            "SELECT status, COUNT(*) AS count FROM quality_results GROUP BY status"
        )
        quality = {row["status"]: int(row["count"]) for row in quality_rows}
        total_quality = sum(quality.values()) or 1
        plan_rows = self.db.query("SELECT status, COUNT(*) AS count FROM plans GROUP BY status")
        plans = {row["status"]: int(row["count"]) for row in plan_rows}
        timelines = self.db.query(
            "SELECT approval_status, COUNT(*) AS count FROM timeline_versions GROUP BY approval_status"
        )
        parity = []
        for employee in self.db.query("SELECT employee_id FROM employees ORDER BY employee_id"):
            report = self.features.parity_report(employee["employee_id"])
            parity.append(report)
        drift = self.drift.latest()
        run_rows = self.db.query("SELECT * FROM run_logs ORDER BY started_at DESC LIMIT 30")
        return {
            "as_of": self.settings.demo_as_of.isoformat(),
            "counts": {
                "employees": self.db.count("employees"),
                "plans": self.db.count("plans"),
                "quarantine_open": self.db.count("quarantine_records", "status='OPEN'"),
                "documents": self.db.count("documents"),
                "vector_chunks": None,
                "audit_events": self.db.count("audit_events"),
            },
            "quality": {
                "pass": quality.get("PASS", 0),
                "quarantine": quality.get("QUARANTINE", 0),
                "pass_rate": round(quality.get("PASS", 0) / total_quality, 4),
            },
            "plans": plans,
            "timelines": {row["approval_status"]: int(row["count"]) for row in timelines},
            "feature_parity": {
                "checked": len(parity),
                "failures": sum(1 for report in parity if report["status"] != "PASS"),
            },
            "drift": drift,
            "runs": run_rows,
        }
