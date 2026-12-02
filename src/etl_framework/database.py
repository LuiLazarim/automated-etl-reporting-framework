"""Database client, SQL query loader, and execution audit table writer."""

from __future__ import annotations

import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = PROJECT_ROOT / "sql"


class WarehouseClient:
    """SQLite-backed analytical warehouse client with SQL loader and audit logging."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        raw_path = db_path or os.getenv("WAREHOUSE_DB_PATH") or (PROJECT_ROOT / "data" / "warehouse.db")
        resolved = Path(raw_path)
        self.db_path = resolved if resolved.is_absolute() else (PROJECT_ROOT / resolved)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            yield conn

    def load_sql(self, sql_filename: str) -> str:
        sql_path = SQL_DIR / sql_filename
        if not sql_path.is_file():
            raise FileNotFoundError(f"SQL file not found: {sql_path}")
        return sql_path.read_text(encoding="utf-8")

    def query_file(self, sql_filename: str) -> pd.DataFrame:
        sql_text = self.load_sql(sql_filename)
        with self.connect() as conn:
            return pd.read_sql_query(sql_text, conn)

    def ensure_audit_table(self) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_execution_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pipeline_code TEXT NOT NULL,
                    status TEXT NOT NULL,
                    rows_processed INTEGER NOT NULL DEFAULT 0,
                    quality_issues INTEGER NOT NULL DEFAULT 0,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    duration_seconds REAL NOT NULL,
                    error_message TEXT
                )
                """
            )
            conn.commit()

    def record_execution(
        self,
        *,
        pipeline_code: str,
        status: str,
        rows_processed: int,
        quality_issues: int,
        started_at: datetime,
        finished_at: datetime,
        error_message: str | None = None,
    ) -> None:
        self.ensure_audit_table()
        duration = round((finished_at - started_at).total_seconds(), 3)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO etl_execution_logs (
                    pipeline_code, status, rows_processed, quality_issues,
                    started_at, finished_at, duration_seconds, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pipeline_code,
                    status,
                    int(rows_processed),
                    int(quality_issues),
                    started_at.isoformat(timespec="seconds"),
                    finished_at.isoformat(timespec="seconds"),
                    duration,
                    error_message,
                ),
            )
            conn.commit()
