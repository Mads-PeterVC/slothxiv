"""Explicit read status, global to a stable source-qualified paper identity."""

import sqlite3
from typing import Protocol

from slothxiv.browsing import ReadStatus
from slothxiv.storage.evaluations import now


class ReadingStore(Protocol):
    def read_paper_ids(self) -> set[str]: ...
    def set_read_status(self, source: str, source_id: str, is_read: bool) -> ReadStatus: ...


class SQLiteReading:
    _connection: sqlite3.Connection

    def read_paper_ids(self) -> set[str]:
        return {f"{row[0]}:{row[1]}" for row in self._connection.execute(
            "SELECT source, source_id FROM paper_read_status WHERE is_read=1",
        )}

    def get_read_status(self, source: str, source_id: str) -> ReadStatus:
        row = self._connection.execute(
            "SELECT is_read, updated_at FROM paper_read_status WHERE source=? AND source_id=?", (source, source_id),
        ).fetchone()
        return ReadStatus(source=source, source_id=source_id,
                          is_read=bool(row[0]) if row else False, updated_at=row[1] if row else None)

    def set_read_status(self, source: str, source_id: str, is_read: bool) -> ReadStatus:
        status = ReadStatus(source=source, source_id=source_id, is_read=is_read, updated_at=now())
        with self._connection:
            self._connection.execute("BEGIN IMMEDIATE")
            if not self._connection.execute(
                "SELECT 1 FROM papers WHERE source=? AND source_id=?", (source, source_id),
            ).fetchone():
                raise ValueError(f"unknown paper {source}:{source_id}")
            self._connection.execute(
                """INSERT INTO paper_read_status VALUES (?, ?, ?, ?)
                ON CONFLICT(source, source_id) DO UPDATE SET
                is_read=excluded.is_read, updated_at=excluded.updated_at""",
                (status.source, status.source_id, int(status.is_read), status.updated_at.isoformat()),
            )
        return status
