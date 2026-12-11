"""Standalone local store for Decision Memory.

This feature owns its SQLite database and lifecycle independently from
workspace reflection and proactive suggestions.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_MAX = {
    "title": 180,
    "decision": 5000,
    "context": 5000,
    "rationale": 5000,
    "next_step": 2000,
}


class DecisionMemoryStore:
    """Persist only explicitly submitted decisions in a dedicated database."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "decision_memory.db")
        path = Path(db_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS decisions (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, context TEXT NOT NULL,
                decision TEXT NOT NULL, rationale TEXT NOT NULL,
                next_step TEXT NOT NULL, created_at TEXT NOT NULL,
                completed_at TEXT
            )"""
        )
        self._conn.commit()

    def save(
        self,
        title: str,
        decision: str,
        *,
        context: str = "",
        rationale: str = "",
        next_step: str = "",
    ) -> dict[str, Any]:
        values = locals()
        clean: dict[str, str] = {}
        for key, maximum in _MAX.items():
            value = values[key]
            if not isinstance(value, str):
                raise ValueError(f"{key} must be text")
            value = value.strip()
            if key in ("title", "decision") and not value:
                raise ValueError(f"{key} is required")
            if len(value) > maximum:
                raise ValueError(f"{key} must be at most {maximum} characters")
            clean[key] = value
        item = {
            "id": uuid.uuid4().hex[:12],
            **clean,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "completed_at": None,
        }
        self._conn.execute(
            """INSERT INTO decisions
            VALUES (:id,:title,:context,:decision,:rationale,:next_step,
                    :created_at,:completed_at)""",
            item,
        )
        self._conn.commit()
        return item

    def list(
        self, limit: int = 50, *, include_completed: bool = True
    ) -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        query = "SELECT * FROM decisions"
        if not include_completed:
            query += " WHERE completed_at IS NULL"
        query += " ORDER BY created_at DESC LIMIT ?"
        return [dict(row) for row in self._conn.execute(query, (limit,)).fetchall()]

    def complete(self, decision_id: str) -> bool:
        cursor = self._conn.execute(
            "UPDATE decisions SET completed_at=? WHERE id=? AND completed_at IS NULL",
            (datetime.now(timezone.utc).isoformat(), decision_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def close(self) -> None:
        self._conn.close()


_default_store: DecisionMemoryStore | None = None


def get_decision_memory_store() -> DecisionMemoryStore:
    global _default_store
    if _default_store is None:
        _default_store = DecisionMemoryStore()
    return _default_store
