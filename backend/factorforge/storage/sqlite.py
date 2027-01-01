"""Tiny SQLite run registry for the local MVP."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class RunStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self._connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, status TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, result TEXT, error TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS final_evaluations (dataset_id TEXT PRIMARY KEY, run_id TEXT NOT NULL UNIQUE, config_sha256 TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
            )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=3)
        db.row_factory = sqlite3.Row
        return db

    def create(self, run_id: str) -> None:
        with self._connect() as db:
            db.execute("INSERT INTO runs(id,status) VALUES(?, 'running')", (run_id,))

    def complete(self, run_id: str, result: dict[str, Any]) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE runs SET status='completed', result=? WHERE id=?",
                (json.dumps(result), run_id),
            )

    def fail(self, run_id: str, message: str) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE runs SET status='failed', error=? WHERE id=?", (message[:500], run_id)
            )

    def get(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if row is None:
            return None
        out = dict(row)
        out["result"] = json.loads(out["result"]) if out["result"] else None
        return out

    def list(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT id,status,created_at,error FROM runs ORDER BY created_at DESC,id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def reserve_final(self, dataset_id: str, run_id: str, config_sha256: str) -> bool:
        try:
            with self._connect() as db:
                db.execute(
                    "INSERT INTO final_evaluations(dataset_id,run_id,config_sha256,status) VALUES(?,?,?,'running')",
                    (dataset_id, run_id, config_sha256),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    def final_for_dataset(self, dataset_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM final_evaluations WHERE dataset_id=?", (dataset_id,)
            ).fetchone()
        return dict(row) if row is not None else None

    def finish_final(self, dataset_id: str, status: str) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE final_evaluations SET status=? WHERE dataset_id=?", (status, dataset_id)
            )
