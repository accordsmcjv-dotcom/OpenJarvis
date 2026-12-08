"""Private, user-controlled Digital Twin profile store.

Only facts explicitly saved by the user are included. Nothing is inferred from
chat history, and records remain in the local OpenJarvis data directory.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_MAX_FIELD = 4000
_MAX_TITLE = 180


def _clean(
    value: str,
    field: str,
    *,
    required: bool = False,
    limit: int = _MAX_FIELD,
) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text")
    value = value.strip()
    if required and not value:
        raise ValueError(f"{field} is required")
    if len(value) > limit:
        raise ValueError(f"{field} exceeds {limit} characters")
    return value


class DigitalTwinStore:
    """SQLite-backed profile facts explicitly provided or approved by the user."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "digital_twin.db")
        Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(
            str(Path(db_path).expanduser()), check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS twin_facts (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            """CREATE INDEX IF NOT EXISTS idx_twin_category
                ON twin_facts(category, updated_at)"""
        )
        self._conn.commit()

    def save(
        self,
        category: str,
        title: str,
        content: str,
        fact_id: str = "",
    ) -> dict[str, Any]:
        category = _clean(category, "category", required=True, limit=80).lower()
        title = _clean(title, "title", required=True, limit=_MAX_TITLE)
        content = _clean(content, "content", required=True)
        now = datetime.now(timezone.utc).isoformat()
        if fact_id:
            cursor = self._conn.execute(
                """UPDATE twin_facts
                   SET category=?, title=?, content=?, updated_at=? WHERE id=?""",
                (category, title, content, now, fact_id),
            )
            if cursor.rowcount != 1:
                raise KeyError("Digital Twin fact not found")
            row = self._conn.execute(
                "SELECT * FROM twin_facts WHERE id=?", (fact_id,)
            ).fetchone()
        else:
            fact_id = uuid.uuid4().hex
            self._conn.execute(
                "INSERT INTO twin_facts VALUES (?, ?, ?, ?, ?, ?)",
                (fact_id, category, title, content, now, now),
            )
            row = self._conn.execute(
                "SELECT * FROM twin_facts WHERE id=?", (fact_id,)
            ).fetchone()
        self._conn.commit()
        return dict(row)

    def list_facts(self, category: str = "", limit: int = 100) -> list[dict[str, Any]]:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        if category:
            rows = self._conn.execute(
                """SELECT * FROM twin_facts
                   WHERE category=? ORDER BY updated_at DESC LIMIT ?""",
                (category.strip().lower(), limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM twin_facts ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def delete(self, fact_id: str) -> bool:
        cursor = self._conn.execute("DELETE FROM twin_facts WHERE id=?", (fact_id,))
        self._conn.commit()
        return cursor.rowcount == 1

    def summary(self) -> dict[str, Any]:
        facts = self.list_facts(limit=200)
        categories: dict[str, int] = {}
        for fact in facts:
            categories[fact["category"]] = categories.get(fact["category"], 0) + 1
        return {"fact_count": len(facts), "categories": categories, "facts": facts}

    def close(self) -> None:
        self._conn.close()


_default_store: DigitalTwinStore | None = None


def get_digital_twin_store() -> DigitalTwinStore:
    global _default_store
    if _default_store is None:
        _default_store = DigitalTwinStore()
    return _default_store


__all__ = ["DigitalTwinStore", "get_digital_twin_store"]
