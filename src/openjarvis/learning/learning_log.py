"""Append-only local log of learning cycles."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir


class LearningLogStore:
    """Persist concise learning-cycle outcomes without storing training payloads."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "learning_log.db")
        Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(
            str(Path(db_path).expanduser()), check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS learning_runs (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                summary TEXT NOT NULL,
                details TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            """CREATE INDEX IF NOT EXISTS idx_learning_runs_date
               ON learning_runs(created_at)"""
        )
        self._conn.commit()

    def record(self, result: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(result, dict):
            raise ValueError("learning result must be an object")
        status = str(result.get("status", "unknown"))[:40]
        safe_details = {
            key: value for key, value in result.items()
            if key not in {"training_data", "examples", "raw_traces", "messages"}
        }
        summary = (
            f"{safe_details.get('sft_pairs', 0)} SFT pairs; "
            f"{safe_details.get('routing_classes', 0)} routing classes; "
            f"{safe_details.get('agent_classes', 0)} agent classes"
        )
        item = {
            "id": uuid.uuid4().hex,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": status,
            "summary": summary,
            "details": safe_details,
        }
        self._conn.execute(
            "INSERT INTO learning_runs VALUES (?, ?, ?, ?, ?)",
            (
                item["id"],
                item["created_at"],
                status,
                summary,
                json.dumps(safe_details, default=str),
            ),
        )
        self._conn.commit()
        return item

    def list_runs(self, limit: int = 50) -> list[dict[str, Any]]:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        rows = self._conn.execute(
            "SELECT * FROM learning_runs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [
            {**dict(row), "details": json.loads(row["details"])}
            for row in rows
        ]

    def close(self) -> None:
        self._conn.close()


_default_store: LearningLogStore | None = None


def get_learning_log_store() -> LearningLogStore:
    global _default_store
    if _default_store is None:
        _default_store = LearningLogStore()
    return _default_store


__all__ = ["LearningLogStore", "get_learning_log_store"]
