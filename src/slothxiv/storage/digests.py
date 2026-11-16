"""Digest snapshots, workflow status, and transactional presentation history."""

import json
import sqlite3
from typing import Literal, Protocol
from uuid import uuid4

from slothxiv.config import Profile
from slothxiv.digests import Digest, DigestDelivery, DigestRun
from slothxiv.models import RetrievalWindow
from slothxiv.storage import RetrievalStore
from slothxiv.storage.evaluations import EvaluationStore, now


class DigestStore(EvaluationStore, RetrievalStore, Protocol):
    def start_digest_run(self, profile_name: str, profile: Profile, window: RetrievalWindow,
                         identity: dict[str, str | int], options: dict[str, bool]) -> str: ...
    def set_digest_stage(self, digest_id: str, stage: Literal["retrieval", "evaluation"], run_id: str) -> None: ...
    def fail_digest_run(self, digest_id: str, error: str) -> None: ...
    def save_digest(self, digest: Digest) -> None: ...
    def get_digest(self, digest_id: str) -> Digest: ...
    def presented_paper_ids(self, profile_name: str) -> set[str]: ...
    def start_digest_delivery(self, digest_id: str, format: str, replay: bool) -> str: ...
    def complete_digest_delivery(self, delivery_id: str) -> None: ...
    def fail_digest_delivery(self, delivery_id: str, error: str) -> None: ...


class SQLiteDigests:
    _connection: sqlite3.Connection

    def start_digest_run(self, profile_name: str, profile: Profile, window: RetrievalWindow,
                         identity: dict[str, str | int], options: dict[str, bool]) -> str:
        digest_id = str(uuid4())
        with self._connection:
            self._connection.execute(
                """INSERT INTO digest_runs (digest_id, profile_name, profile_json, agent_json,
                options_json, window_start, window_end, started_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'running')""",
                (digest_id, profile_name, profile.model_dump_json(), json.dumps(identity),
                 json.dumps(options), window.start.isoformat(), window.end.isoformat(), window.end.isoformat()),
            )
        return digest_id

    def set_digest_stage(self, digest_id: str, stage: Literal["retrieval", "evaluation"], run_id: str) -> None:
        column = {"retrieval": "retrieval_run_id", "evaluation": "evaluation_run_id"}[stage]
        with self._connection:
            cursor = self._connection.execute(
                f"UPDATE digest_runs SET {column}=? WHERE digest_id=? AND status='running'",
                (run_id, digest_id),
            )
            if cursor.rowcount != 1:
                raise ValueError("digest run missing or no longer running")

    def fail_digest_run(self, digest_id: str, error: str) -> None:
        with self._connection:
            cursor = self._connection.execute(
                "UPDATE digest_runs SET status='failed', finished_at=?, error=? "
                "WHERE digest_id=? AND status IN ('running','prepared')", (now(), error, digest_id),
            )
            if cursor.rowcount != 1:
                raise ValueError("digest run missing or already finished")

    def save_digest(self, digest: Digest) -> None:
        with self._connection:
            self._connection.execute("BEGIN IMMEDIATE")
            row = self._connection.execute(
                "SELECT * FROM digest_runs WHERE digest_id=? AND status='running'", (digest.digest_id,),
            ).fetchone()
            if row is None or row["profile_name"] != digest.profile_name:
                raise ValueError("snapshot requires a matching running digest")
            self._connection.execute("INSERT INTO digests VALUES (?, ?)",
                                     (digest.digest_id, digest.model_dump_json()))
            self._connection.executemany("INSERT INTO digest_entries VALUES (?, ?, ?)", [
                (digest.digest_id, record.paper.paper_id, record.evaluation_id) for record in digest.entries
            ])
            self._connection.execute("UPDATE digest_runs SET status='prepared' WHERE digest_id=?",
                                     (digest.digest_id,))

    def get_digest(self, digest_id: str) -> Digest:
        row = self._connection.execute("SELECT snapshot_json FROM digests WHERE digest_id=?", (digest_id,)).fetchone()
        if row is None:
            raise ValueError(f"no saved digest {digest_id!r}")
        return Digest.model_validate_json(row[0])

    def get_digest_run(self, digest_id: str) -> DigestRun:
        row = self._connection.execute("SELECT * FROM digest_runs WHERE digest_id=?", (digest_id,)).fetchone()
        if row is None:
            raise KeyError(digest_id)
        return DigestRun.model_validate({key: row[key] for key in DigestRun.model_fields})

    def list_digest_runs(self, profile_name: str | None = None) -> list[DigestRun]:
        return [self.get_digest_run(row[0]) for row in self._connection.execute(
            "SELECT digest_id FROM digest_runs WHERE (? IS NULL OR profile_name=?) ORDER BY started_at, digest_id",
            (profile_name, profile_name),
        ).fetchall()]

    def presented_paper_ids(self, profile_name: str) -> set[str]:
        return {f"{row[0]}:{row[1]}" for row in self._connection.execute(
            "SELECT source, source_id FROM presented_papers WHERE profile_name=?", (profile_name,),
        )}

    def start_digest_delivery(self, digest_id: str, format: str, replay: bool) -> str:
        delivery_id = str(uuid4())
        with self._connection:
            self._connection.execute("BEGIN IMMEDIATE")
            row = self._connection.execute(
                "SELECT status FROM digest_runs JOIN digests USING(digest_id) WHERE digest_id=?", (digest_id,),
            ).fetchone()
            if row is None or (not replay and row[0] != "prepared"):
                raise ValueError("original delivery requires a prepared digest; use saved rendering for replay")
            if not replay and self._connection.execute(
                "SELECT 1 FROM digest_deliveries WHERE digest_id=? AND replay=0 AND status='running'", (digest_id,),
            ).fetchone():
                raise ValueError("digest delivery is already running")
            self._connection.execute(
                "INSERT INTO digest_deliveries VALUES (?, ?, ?, ?, ?, NULL, 'running', NULL)",
                (delivery_id, digest_id, format, int(replay), now()),
            )
        return delivery_id

    def complete_digest_delivery(self, delivery_id: str) -> None:
        with self._connection:
            self._connection.execute("BEGIN IMMEDIATE")
            row = self._connection.execute(
                "SELECT * FROM digest_deliveries WHERE delivery_id=? AND status='running'", (delivery_id,),
            ).fetchone()
            if row is None:
                raise ValueError("digest delivery missing or already finished")
            finished = now()
            if not row["replay"]:
                digest = self.get_digest(row["digest_id"])
                self._connection.executemany("INSERT OR IGNORE INTO presented_papers VALUES (?, ?, ?, ?, ?)", [
                    (digest.profile_name, record.paper.source, record.paper.source_id, digest.digest_id, finished)
                    for record in digest.entries
                ])
                cursor = self._connection.execute(
                    "UPDATE digest_runs SET status='completed', finished_at=? WHERE digest_id=? AND status='prepared'",
                    (finished, digest.digest_id),
                )
                if cursor.rowcount != 1:
                    raise ValueError("digest is no longer prepared")
            self._connection.execute(
                "UPDATE digest_deliveries SET status='completed', finished_at=? WHERE delivery_id=?",
                (finished, delivery_id),
            )

    def fail_digest_delivery(self, delivery_id: str, error: str) -> None:
        with self._connection:
            self._connection.execute("BEGIN IMMEDIATE")
            row = self._connection.execute(
                "SELECT * FROM digest_deliveries WHERE delivery_id=? AND status='running'", (delivery_id,),
            ).fetchone()
            if row is None:
                raise ValueError("digest delivery missing or already finished")
            finished = now()
            self._connection.execute("UPDATE digest_deliveries SET status='failed', finished_at=?, error=? "
                                     "WHERE delivery_id=?", (finished, error, delivery_id))
            if not row["replay"]:
                self._connection.execute("UPDATE digest_runs SET status='failed', finished_at=?, error=? "
                                         "WHERE digest_id=? AND status='prepared'", (finished, error, row["digest_id"]))

    def list_digest_deliveries(self, digest_id: str) -> list[DigestDelivery]:
        return [DigestDelivery.model_validate(dict(row)) for row in self._connection.execute(
            "SELECT * FROM digest_deliveries WHERE digest_id=? ORDER BY started_at, delivery_id", (digest_id,),
        )]
