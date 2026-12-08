"""Durable, user-controlled long-term memory stored in local SQLite."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_MAX_TITLE = 180
_MAX_CONTENT = 10000


def _text(value: str, field: str, limit: int, *, required: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text")
    cleaned = value.strip()
    if required and not cleaned:
        raise ValueError(f"{field} is required")
    if len(cleaned) > limit:
        raise ValueError(f"{field} exceeds {limit} characters")
    return cleaned


class LongTermMemoryStore:
    """Persistent memories explicitly saved or approved by the user."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "long_term_memory.db")
        path = Path(db_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), timeout=10, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS long_term_memories (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT NOT NULL,
                importance INTEGER NOT NULL,
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_long_term_updated "
            "ON long_term_memories(pinned, updated_at)"
        )
        self._conn.commit()

    @staticmethod
    def _item(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["tags"] = json.loads(item["tags"])
        item["pinned"] = bool(item["pinned"])
        return item

    def save(
        self,
        title: str,
        content: str,
        category: str = "general",
        tags: list[str] | None = None,
        importance: int = 3,
        pinned: bool = False,
        memory_id: str = "",
    ) -> dict[str, Any]:
        title = _text(title, "title", _MAX_TITLE, required=True)
        content = _text(content, "content", _MAX_CONTENT, required=True)
        category = _text(category, "category", 80, required=True).lower()
        if (
            not isinstance(importance, int)
            or isinstance(importance, bool)
            or not 1 <= importance <= 5
        ):
            raise ValueError("importance must be between 1 and 5")
        if not isinstance(pinned, bool):
            raise ValueError("pinned must be a boolean")
        if tags is None:
            tags = []
        if not isinstance(tags, list) or len(tags) > 20:
            raise ValueError("tags must be a list of at most 20 items")
        clean_tags = list(
            dict.fromkeys(
                _text(tag, "tag", 40, required=True).lower() for tag in tags
            )
        )
        now = datetime.now(timezone.utc).isoformat()
        encoded_tags = json.dumps(clean_tags, ensure_ascii=False)
        if memory_id:
            cursor = self._conn.execute(
                """UPDATE long_term_memories SET category=?, title=?, content=?,
                   tags=?, importance=?, pinned=?, updated_at=? WHERE id=?""",
                (
                    category,
                    title,
                    content,
                    encoded_tags,
                    importance,
                    int(pinned),
                    now,
                    memory_id,
                ),
            )
            if cursor.rowcount != 1:
                raise KeyError("Long-term memory not found")
        else:
            memory_id = uuid.uuid4().hex
            self._conn.execute(
                """INSERT INTO long_term_memories
                   (
                       id, category, title, content, tags, importance, pinned,
                       created_at, updated_at
                   )
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    memory_id,
                    category,
                    title,
                    content,
                    encoded_tags,
                    importance,
                    int(pinned),
                    now,
                    now,
                ),
            )
        self._conn.commit()
        row = self._conn.execute(
            "SELECT * FROM long_term_memories WHERE id=?", (memory_id,)
        ).fetchone()
        return self._item(row)

    def list_memories(
        self, category: str = "", limit: int = 100
    ) -> list[dict[str, Any]]:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        if category:
            rows = self._conn.execute(
                """SELECT * FROM long_term_memories WHERE category=?
                   ORDER BY pinned DESC, importance DESC, updated_at DESC LIMIT ?""",
                (category.strip().lower(), limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """SELECT * FROM long_term_memories
                   ORDER BY pinned DESC, importance DESC, updated_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [self._item(row) for row in rows]

    def delete(self, memory_id: str) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM long_term_memories WHERE id=?", (memory_id,)
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def close(self) -> None:
        self._conn.close()


_default_store: LongTermMemoryStore | None = None


def get_long_term_memory_store() -> LongTermMemoryStore:
    global _default_store
    if _default_store is None:
        _default_store = LongTermMemoryStore()
    return _default_store


__all__ = ["LongTermMemoryStore", "get_long_term_memory_store"]
