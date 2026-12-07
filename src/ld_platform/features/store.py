from __future__ import annotations

from datetime import date
from typing import Any

from ld_platform.db import Database
from ld_platform.features.compute import FeatureEngine
from ld_platform.features.definitions import FEATURE_DEFINITIONS, FEATURE_VERSION
from ld_platform.settings import Settings
from ld_platform.storage.olap import OlapStore
from ld_platform.utils import json_dumps, json_loads, parse_date, utcnow_iso


class FeatureStore:
    def __init__(self, db: Database, settings: Settings, olap: OlapStore, engine: FeatureEngine):
        self.db = db
        self.settings = settings
        self.olap = olap
        self.engine = engine
        self.register_definitions()

    def register_definitions(self) -> None:
        for definition in FEATURE_DEFINITIONS:
            self.db.insert("feature_definitions", definition)

    def refresh(self, as_of: date | str | None = None, employee_ids: list[str] | None = None) -> dict[str, Any]:
        self.register_definitions()
        as_of_date = parse_date(as_of, self.settings.demo_as_of) or self.settings.demo_as_of
        if employee_ids is None:
            employee_ids = [row["employee_id"] for row in self.db.query("SELECT employee_id FROM employees ORDER BY employee_id")]
        computed_at = utcnow_iso()
        offline_rows: list[dict[str, Any]] = []
        online_count = 0
        for employee_id in employee_ids:
            self.db.execute("DELETE FROM feature_online WHERE employee_id=?", (employee_id,))
            features = self.engine.compute(employee_id, as_of_date)
            for feature_name, value in features.items():
                self.db.insert(
                    "feature_online",
                    {
                        "employee_id": employee_id,
                        "feature_name": feature_name,
                        "feature_version": FEATURE_VERSION,
                        "value_json": json_dumps(value),
                        "computed_at": computed_at,
                        "as_of": as_of_date.isoformat(),
                    },
                )
                online_count += 1
                offline_rows.append(
                    {
                        "employee_id": employee_id,
                        "as_of": as_of_date.isoformat(),
                        "feature_name": feature_name,
                        "feature_version": FEATURE_VERSION,
                        "value_json": json_dumps(value),
                        "computed_at": computed_at,
                    }
                )
        self.olap.replace_offline_features(offline_rows)
        parquet_path = self.settings.data_dir / "exports" / "offline_features.parquet"
        self.olap.export_offline_parquet(parquet_path)
        return {
            "as_of": as_of_date.isoformat(),
            "employees": len(employee_ids),
            "online_rows": online_count,
            "offline_rows": len(offline_rows),
            "parquet": str(parquet_path),
        }

    def get_online(self, employee_id: str) -> dict[str, Any]:
        rows = self.db.query(
            """
            SELECT feature_name, value_json, computed_at, as_of
            FROM feature_online
            WHERE employee_id=?
            ORDER BY feature_name
            """,
            (employee_id,),
        )
        return {
            "employee_id": employee_id,
            "features": {row["feature_name"]: json_loads(row["value_json"]) for row in rows},
            "as_of": rows[0]["as_of"] if rows else None,
            "computed_at": rows[0]["computed_at"] if rows else None,
        }

    def get_offline(self, employee_id: str, as_of: date | str | None = None) -> dict[str, Any]:
        as_of_date = parse_date(as_of, self.settings.demo_as_of) or self.settings.demo_as_of
        return self.olap.offline_features(employee_id, as_of_date.isoformat())

    def parity_report(self, employee_id: str, as_of: date | str | None = None) -> dict[str, Any]:
        as_of_date = parse_date(as_of, self.settings.demo_as_of) or self.settings.demo_as_of
        online = self.get_online(employee_id)["features"]
        offline = self.get_offline(employee_id, as_of_date)
        keys = sorted(set(online) | set(offline))
        mismatches = [
            {"feature": key, "online": online.get(key), "offline": offline.get(key)}
            for key in keys
            if online.get(key) != offline.get(key)
        ]
        return {
            "employee_id": employee_id,
            "as_of": as_of_date.isoformat(),
            "status": "PASS" if not mismatches else "FAIL",
            "compared_features": len(keys),
            "mismatches": mismatches,
        }

    def catalog(self) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT * FROM feature_definitions ORDER BY feature_name")
        for row in rows:
            row["source_tables"] = json_loads(row.pop("source_tables_json"), [])
        return rows
