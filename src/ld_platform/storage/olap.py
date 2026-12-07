from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import duckdb
import pandas as pd

from ld_platform.db import Database
from ld_platform.utils import json_dumps


class OlapStore:
    """DuckDB analytics store. Rebuilt from SQLite so the demo remains reproducible."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[duckdb.DuckDBPyConnection]:
        conn = duckdb.connect(str(self.path))
        try:
            yield conn
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS offline_features (
                    employee_id VARCHAR,
                    as_of VARCHAR,
                    feature_name VARCHAR,
                    feature_version VARCHAR,
                    value_json VARCHAR,
                    computed_at VARCHAR
                )
                """
            )

    def _replace(self, conn: duckdb.DuckDBPyConnection, table: str, frame: pd.DataFrame) -> None:
        conn.register("_frame", frame)
        conn.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM _frame")
        conn.unregister("_frame")

    def refresh(self, db: Database) -> dict[str, int]:
        frames = {
            "dim_employee": db.query_df(
                """
                SELECT employee_id, full_name, department, job_family, job_level, location,
                       current_role_id, manager_id, shift_pattern_id
                FROM employees
                """
            ),
            "dim_module": db.query_df(
                "SELECT module_id, title, provider, duration_hours, level, track, version, status FROM learning_modules"
            ),
            "dim_rubric": db.query_df(
                "SELECT rubric_id, module_id, version, task_type, pass_threshold, reviewer_role, status FROM rubric_templates"
            ),
            "fact_plan_module": db.query_df(
                """
                SELECT pm.plan_id, p.employee_id, p.track, p.plan_version, p.status AS plan_status,
                       pm.module_id, pm.sequence_no, pm.planned_start, pm.planned_end,
                       pm.planned_hours, pm.rubric_id, pm.reviewer_role, pm.status AS module_status
                FROM plan_modules pm JOIN plans p ON p.plan_id = pm.plan_id
                """
            ),
            "fact_evaluation": db.query_df(
                """
                SELECT evaluation_id, plan_id, module_id, rubric_id, reviewer_role, scheduled_at,
                       completed_at, total_score, passed, status
                FROM evaluations
                """
            ),
            "fact_quality_gate": db.query_df(
                "SELECT result_id, entity_type, source_record_id, status, failed_gate_ids_json, reason_codes_json, detected_at FROM quality_results"
            ),
            "fact_schedule_change": db.query_df(
                "SELECT timeline_id, plan_id, version, reason_code, effective_from, approval_status, created_at FROM timeline_versions"
            ),
        }
        counts: dict[str, int] = {}
        with self.connect() as conn:
            for table, frame in frames.items():
                self._replace(conn, table, frame)
                counts[table] = int(len(frame))
        return counts

    def replace_offline_features(self, rows: list[dict[str, Any]]) -> None:
        frame = pd.DataFrame(rows)
        with self.connect() as conn:
            conn.execute("DELETE FROM offline_features")
            if frame.empty:
                return
            conn.register("_features", frame)
            conn.execute(
                """
                INSERT INTO offline_features
                SELECT employee_id, as_of, feature_name, feature_version, value_json, computed_at
                FROM _features
                """
            )
            conn.unregister("_features")

    def export_offline_parquet(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute(f"COPY offline_features TO '{path.as_posix()}' (FORMAT PARQUET)")

    def offline_features(self, employee_id: str, as_of: str) -> dict[str, Any]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT feature_name, value_json
                FROM offline_features
                WHERE employee_id=? AND as_of=?
                ORDER BY feature_name
                """,
                [employee_id, as_of],
            ).fetchall()
        import json

        return {row[0]: json.loads(row[1]) for row in rows}

    def query_df(self, sql: str) -> pd.DataFrame:
        with self.connect() as conn:
            return conn.execute(sql).fetchdf()

    def summary(self) -> dict[str, int]:
        with self.connect() as conn:
            tables = ["dim_employee", "dim_module", "dim_rubric", "fact_plan_module", "fact_evaluation", "fact_quality_gate", "fact_schedule_change"]
            result: dict[str, int] = {}
            for table in tables:
                try:
                    result[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                except Exception:
                    result[table] = 0
            return result
