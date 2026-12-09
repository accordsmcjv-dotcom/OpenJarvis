"""User-curated Personal Knowledge Base with a dedicated local SQLite store."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_MAX_TITLE = 200
_MAX_CONTENT = 20000


def _clean_text(value: str, field: str, maximum: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text")
    value = value.strip()
    if not value:
        raise ValueError(f"{field} is required")
    if len(value) > maximum:
        raise ValueError(f"{field} exceeds {maximum} characters")
    return value


class PersonalKnowledgeBaseStore:
    """Persist only knowledge items explicitly added by the user."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "personal_knowledge_base.db")
        path = Path(db_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), timeout=10, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS knowledge_items (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                tags TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_personal_kb_updated "
            "ON knowledge_items(updated_at)"
        )
        self._conn.commit()

    @staticmethod
    def _item(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["tags"] = json.loads(item["tags"])
        return item

    def save(
        self,
        *,
        title: str,
        content: str,
        source: str = "",
        tags: list[str] | None = None,
        item_id: str = "",
    ) -> dict[str, Any]:
        title = _clean_text(title, "title", _MAX_TITLE)
        content = _clean_text(content, "content", _MAX_CONTENT)
        if not isinstance(source, str) or len(source.strip()) > 500:
            raise ValueError("source must be text up to 500 characters")
        source = source.strip()
        if tags is None:
            tags = []
        if not isinstance(tags, list) or len(tags) > 30:
            raise ValueError("tags must be a list of at most 30 items")
        clean_tags = []
        for tag in tags:
            clean_tags.append(_clean_text(tag, "tag", 60).lower())
        clean_tags = list(dict.fromkeys(clean_tags))
        now = datetime.now(timezone.utc).isoformat()
        if item_id:
            cursor = self._conn.execute(
                """UPDATE knowledge_items SET title=?, content=?, source=?,
                   tags=?, updated_at=? WHERE id=?""",
                (
                    title,
                    content,
                    source,
                    json.dumps(clean_tags, ensure_ascii=False),
                    now,
                    item_id,
                ),
            )
            if cursor.rowcount != 1:
                raise KeyError("Knowledge item not found")
        else:
            item_id = uuid.uuid4().hex
            self._conn.execute(
                """INSERT INTO knowledge_items
                   (id, title, content, source, tags, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    item_id,
                    title,
                    content,
                    source,
                    json.dumps(clean_tags, ensure_ascii=False),
                    now,
                    now,
                ),
            )
        self._conn.commit()
        row = self._conn.execute(
            "SELECT * FROM knowledge_items WHERE id=?", (item_id,)
        ).fetchone()
        return self._item(row)

    def list_items(self, limit: int = 100) -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        rows = self._conn.execute(
            "SELECT * FROM knowledge_items ORDER BY updated_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [self._item(row) for row in rows]

    def search(self, query: str, limit: int = 50) -> list[dict[str, Any]]:
        query = _clean_text(query, "query", 300).casefold()
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        terms = [term for term in query.split() if term]
        rows = self._conn.execute(
            "SELECT * FROM knowledge_items ORDER BY updated_at DESC LIMIT 500"
        ).fetchall()
        ranked = []
        for row in rows:
            item = self._item(row)
            haystack = " ".join(
                [item["title"], item["content"], item["source"], *item["tags"]]
            ).casefold()
            score = sum(haystack.count(term) for term in terms)
            if score:
                ranked.append((score, item))
        ranked.sort(key=lambda pair: (pair[0], pair[1]["updated_at"]), reverse=True)
        return [{**item, "score": score} for score, item in ranked[:limit]]

    def delete(self, item_id: str) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM knowledge_items WHERE id=?", (item_id,)
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def close(self) -> None:
        self._conn.close()


_default_store: PersonalKnowledgeBaseStore | None = None


def get_personal_knowledge_base_store() -> PersonalKnowledgeBaseStore:
    global _default_store
    if _default_store is None:
        _default_store = PersonalKnowledgeBaseStore()
    return _default_store


__all__ = ["PersonalKnowledgeBaseStore", "get_personal_knowledge_base_store"]
