from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from ld_platform.db import Database
from ld_platform.settings import Settings
from ld_platform.storage.olap import OlapStore
from ld_platform.utils import json_dumps, json_loads, sha256_text, utcnow_iso


class VersionRegistry:
    def __init__(self, db: Database, settings: Settings, olap: OlapStore):
        self.db = db
        self.settings = settings
        self.olap = olap

    def register_rules(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for path in sorted(self.settings.config_dir.glob("*.yaml")):
            content = path.read_text(encoding="utf-8")
            version = sha256_text(content)[:12]
            self.db.insert(
                "rule_versions",
                {
                    "rule_name": path.stem,
                    "version": version,
                    "content_hash": sha256_text(content),
                    "created_at": utcnow_iso(),
                    "status": "active",
                },
            )
            rows.append({"rule_name": path.stem, "version": version})
        return rows

    def schema_hash(self) -> str:
        rows = self.db.query(
            "SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        return sha256_text(json_dumps(rows))

    def create_dataset_version(self, version: str = "v1", status: str = "READY") -> dict[str, Any]:
        rules = self.register_rules()
        row_counts = self.db.row_counts()
        payload = {
            "dataset_name": "ld_competency_synthetic",
            "version": version,
            "snapshot_uri": str(self.settings.synthetic_dir / "dataset.json"),
            "row_counts_json": json_dumps(row_counts),
            "schema_hash": self.schema_hash(),
            "code_git_sha": "no-git-repository",
            "upstream_versions_json": json_dumps(
                {
                    "feature_version": "1.0",
                    "rules": rules,
                    "synthetic_dataset": version,
                }
            ),
            "created_at": utcnow_iso(),
            "status": status,
        }
        self.db.insert("dataset_versions", payload)
        return {**payload, "row_counts": row_counts}

    def latest_dataset_version(self) -> dict[str, Any] | None:
        row = self.db.query_one(
            "SELECT * FROM dataset_versions ORDER BY created_at DESC LIMIT 1"
        )
        if not row:
            return None
        row["row_counts"] = json_loads(row.pop("row_counts_json"), {})
        row["upstream_versions"] = json_loads(row.pop("upstream_versions_json"), {})
        return row

    def manifest(self, dataset_version: str | None = None) -> dict[str, Any]:
        dataset = (
            self.db.query_one(
                "SELECT * FROM dataset_versions WHERE version=? ORDER BY created_at DESC LIMIT 1",
                (dataset_version,),
            )
            if dataset_version
            else self.db.query_one("SELECT * FROM dataset_versions ORDER BY created_at DESC LIMIT 1")
        )
        if dataset:
            dataset["row_counts"] = json_loads(dataset.pop("row_counts_json"), {})
            dataset["upstream_versions"] = json_loads(dataset.pop("upstream_versions_json"), {})
        return {
            "dataset": dataset,
            "feature_definitions": self.db.query(
                "SELECT feature_name, feature_version, status FROM feature_definitions ORDER BY feature_name"
            ),
            "rule_versions": self.db.query(
                "SELECT rule_name, version, content_hash, status FROM rule_versions ORDER BY rule_name"
            ),
            "plans": self.db.query(
                "SELECT plan_id, plan_version, status, created_at FROM plans ORDER BY created_at"
            ),
            "timelines": self.db.query(
                "SELECT timeline_id, plan_id, version, approval_status, created_at FROM timeline_versions ORDER BY created_at"
            ),
            "olap_tables": self.olap.summary(),
        }

    def plan_snapshot(self, plan_id: str, version: int | None = None) -> dict[str, Any] | None:
        if version is None:
            row = self.db.query_one(
                "SELECT * FROM plan_versions WHERE plan_id=? ORDER BY version DESC LIMIT 1",
                (plan_id,),
            )
        else:
            row = self.db.query_one(
                "SELECT * FROM plan_versions WHERE plan_id=? AND version=?",
                (plan_id, version),
            )
        if not row:
            return None
        row["snapshot"] = json_loads(row.pop("snapshot_json"), {})
        return row

    def snapshot_integrity(self, plan_id: str, version: int | None = None) -> dict[str, Any]:
        snapshot = self.plan_snapshot(plan_id, version)
        if not snapshot:
            return {"status": "MISSING", "plan_id": plan_id, "version": version}
        modules = snapshot["snapshot"].get("modules", [])
        total_hours = round(sum(float(module.get("planned_hours", 0)) for module in modules), 2)
        return {
            "status": "PASS" if modules and total_hours > 0 else "FAIL",
            "plan_id": plan_id,
            "version": snapshot["version"],
            "modules": len(modules),
            "total_hours": total_hours,
            "reason": snapshot.get("reason"),
        }
