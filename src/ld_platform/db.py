from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

from ld_platform.schema import SCHEMA_STATEMENTS
from ld_platform.utils import json_dumps, json_loads


def to_db_value(value: Any) -> Any:
    if isinstance(value, (dict, list, tuple)):
        return json_dumps(value)
    if isinstance(value, bool):
        return int(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def from_db_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


class Database:
    """Small SQLite wrapper. A connection is opened per operation for thread safety."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=OFF")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            for statement in SCHEMA_STATEMENTS:
                conn.execute(statement)

    def execute(self, sql: str, params: tuple | list | dict = ()) -> None:
        with self.connect() as conn:
            conn.execute(sql, params)

    def executemany(self, sql: str, rows: list[tuple] | list[dict]) -> None:
        with self.connect() as conn:
            conn.executemany(sql, rows)

    def insert(self, table: str, row: dict[str, Any], replace: bool = True) -> None:
        columns = list(row.keys())
        placeholders = ", ".join("?" for _ in columns)
        verb = "INSERT OR REPLACE" if replace else "INSERT"
        sql = f"{verb} INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
        values = [to_db_value(row[column]) for column in columns]
        self.execute(sql, values)

    def upsert(self, table: str, row: dict[str, Any], keys: list[str]) -> None:
        columns = list(row.keys())
        placeholders = ", ".join("?" for _ in columns)
        updates = ", ".join(f"{column}=excluded.{column}" for column in columns if column not in keys)
        conflict = ", ".join(keys)
        sql = (
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders}) "
            f"ON CONFLICT({conflict}) DO UPDATE SET {updates}"
        )
        values = [to_db_value(row[column]) for column in columns]
        self.execute(sql, values)

    def query(self, sql: str, params: tuple | list | dict = ()) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def query_one(self, sql: str, params: tuple | list | dict = ()) -> dict[str, Any] | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def query_df(self, sql: str, params: tuple | list | dict = ()) -> pd.DataFrame:
        with self.connect() as conn:
            return pd.read_sql_query(sql, conn, params=params)

    def count(self, table: str, where: str = "", params: tuple | list = ()) -> int:
        sql = f"SELECT COUNT(*) AS count FROM {table}"
        if where:
            sql += f" WHERE {where}"
        row = self.query_one(sql, params)
        return int(row["count"]) if row else 0

    def get_json(self, table: str, id_column: str, record_id: str, json_column: str, default: Any = None) -> Any:
        row = self.query_one(f"SELECT {json_column} FROM {table} WHERE {id_column}=?", (record_id,))
        if not row:
            return default
        return json_loads(row[json_column], default)

    def table_names(self) -> list[str]:
        rows = self.query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        return [row["name"] for row in rows]

    def row_counts(self) -> dict[str, int]:
        return {table: self.count(table) for table in self.table_names()}

    def clear_all(self) -> None:
        with self.connect() as conn:
            for table in self.table_names():
                if table.startswith("sqlite_"):
                    continue
                conn.execute(f"DELETE FROM {table}")
