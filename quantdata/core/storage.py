"""SQLite storage for tabular datasets.

Generic on purpose: the repository moves frames in and out of SQLite and runs
parameterized queries. It knows nothing about prices, macro, or text — callers
wrap what they load into the right Dataset subclass.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


class SQLiteRepository:
    """Load raw tables, persist cleaned ones, run parameterized queries."""

    def __init__(self, db_path: Path | str, must_exist: bool = True):
        self.db_path = Path(db_path)
        if must_exist and not self.db_path.exists():
            raise FileNotFoundError(f"Database not found: {self.db_path.resolve()}")

    def connect(self) -> sqlite3.Connection:
        """Open a sqlite connection (caller responsible for closing)."""
        return sqlite3.connect(str(self.db_path))

    def table_exists(self, table: str) -> bool:
        q = "SELECT name FROM sqlite_master WHERE type='table' AND name=?"
        with self.connect() as conn:
            cur = conn.execute(q, (table,))
            return cur.fetchone() is not None

    def load(self, table: str) -> pd.DataFrame:
        """Load a full table into a DataFrame."""
        with self.connect() as conn:
            return pd.read_sql_query(f"SELECT * FROM {table}", conn)

    def save(self, df: pd.DataFrame, table: str) -> int:
        """Write a frame to SQLite (replacing the table) and return the rowcount."""
        with self.connect() as conn:
            df.to_sql(table, conn, if_exists="replace", index=False)
            n = pd.read_sql_query(f"SELECT COUNT(*) as n FROM {table}", conn)["n"].iloc[0]
        return int(n)

    def query(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        """Run a parameterized query and return the result frame."""
        with self.connect() as conn:
            return pd.read_sql_query(sql, conn, params=params)
