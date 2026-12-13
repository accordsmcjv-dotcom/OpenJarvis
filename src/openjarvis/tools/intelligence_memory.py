"""Local persistence for Group 3 memory search, adaptive feedback, and knowledge base."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class IntelligenceMemoryStore:
    """User-controlled local memory features; no implicit chat ingestion."""

    def __init__(self, db_path: str = "") -> None:
        default_path = get_config_dir() / "intelligence_memory.db"
        path = Path(db_path or default_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(
            str(path), timeout=10, check_same_thread=False
        )
        self._db.row_factory = sqlite3.Row
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS knowledge_items (
              id TEXT PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL,
              category TEXT NOT NULL, tags TEXT NOT NULL, created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_knowledge_updated
              ON knowledge_items(updated_at);
            CREATE TABLE IF NOT EXISTS learning_feedback (
              id TEXT PRIMARY KEY, skill TEXT NOT NULL, outcome TEXT NOT NULL,
              rating INTEGER NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_feedback_skill
              ON learning_feedback(skill, created_at);
            """
        )
        self._db.commit()

    def search(self, query: str, limit: int = 50) -> list[dict[str, Any]]:
        query = query.strip().casefold()
        if not query or len(query) > 300:
            raise ValueError("query must contain 1–300 characters")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        terms = [term for term in query.split() if len(term) > 1]
        rows = self._db.execute(
            "SELECT * FROM knowledge_items ORDER BY updated_at DESC LIMIT 500"
        ).fetchall()
        matches = []
        for row in rows:
            haystack = " ".join(
                (row["title"], row["content"], row["category"], row["tags"])
            ).casefold()
            score = sum(haystack.count(term) for term in terms)
            if score:
                item = dict(row)
                item["tags"] = json.loads(item["tags"])
                item["score"] = score
                item["kind"] = "knowledge"
                matches.append(item)
        matches.sort(
            key=lambda item: (item["score"], item["updated_at"]),
            reverse=True,
        )
        return matches[:limit]

    def save_knowledge(
        self,
        title: str,
        content: str,
        category: str = "general",
        tags: list[str] | None = None,
        item_id: str = "",
    ) -> dict[str, Any]:
        title = title.strip()
        content = content.strip()
        category = category.strip().lower()
        if not title or len(title) > 180:
            raise ValueError("title must be 1–180 characters")
        if not content or len(content) > 30000:
            raise ValueError("content must be 1–30000 characters")
        if not category or len(category) > 80:
            raise ValueError("category must be 1–80 characters")
        tags = tags or []
        if not isinstance(tags, list) or len(tags) > 30:
            raise ValueError("tags must contain at most 30 items")
        clean_tags = list(
            dict.fromkeys(
                str(tag).strip().lower()
                for tag in tags
                if str(tag).strip()
            )
        )
        if any(len(tag) > 50 for tag in clean_tags):
            raise ValueError("each tag must be at most 50 characters")
        now = _now()
        serialized_tags = json.dumps(clean_tags, ensure_ascii=False)
        if item_id:
            cursor = self._db.execute(
                """
                UPDATE knowledge_items
                SET title=?, content=?, category=?, tags=?, updated_at=?
                WHERE id=?
                """,
                (title, content, category, serialized_tags, now, item_id),
            )
            if cursor.rowcount != 1:
                raise KeyError("Knowledge item not found")
        else:
            item_id = uuid.uuid4().hex
            self._db.execute(
                "INSERT INTO knowledge_items VALUES (?,?,?,?,?,?,?)",
                (
                    item_id,
                    title,
                    content,
                    category,
                    serialized_tags,
                    now,
                    now,
                ),
            )
        self._db.commit()
        row = self._db.execute(
            "SELECT * FROM knowledge_items WHERE id=?", (item_id,)
        ).fetchone()
        result = dict(row)
        result["tags"] = json.loads(result["tags"])
        return result

    def list_knowledge(self, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        result = []
        rows = self._db.execute(
            "SELECT * FROM knowledge_items ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        )
        for row in rows:
            item = dict(row)
            item["tags"] = json.loads(item["tags"])
            result.append(item)
        return result

    def delete_knowledge(self, item_id: str) -> bool:
        cursor = self._db.execute(
            "DELETE FROM knowledge_items WHERE id=?", (item_id,)
        )
        self._db.commit()
        return cursor.rowcount == 1

    def record_feedback(
        self, skill: str, outcome: str, rating: int, note: str = ""
    ) -> dict[str, Any]:
        skill = skill.strip()
        outcome = outcome.strip().lower()
        note = note.strip()
        if not skill or len(skill) > 120:
            raise ValueError("skill must be 1–120 characters")
        if outcome not in {"success", "failure", "partial"}:
            raise ValueError("outcome must be success, failure, or partial")
        if (
            not isinstance(rating, int)
            or isinstance(rating, bool)
            or not 1 <= rating <= 5
        ):
            raise ValueError("rating must be between 1 and 5")
        if len(note) > 2000:
            raise ValueError("note must be at most 2000 characters")
        item = {
            "id": uuid.uuid4().hex,
            "skill": skill,
            "outcome": outcome,
            "rating": rating,
            "note": note,
            "created_at": _now(),
        }
        self._db.execute(
            "INSERT INTO learning_feedback VALUES (?,?,?,?,?,?)",
            (
                item["id"],
                skill,
                outcome,
                rating,
                note,
                item["created_at"],
            ),
        )
        self._db.commit()
        return item

    def learning_summary(self) -> list[dict[str, Any]]:
        rows = self._db.execute(
            """
            SELECT skill, COUNT(*) AS total, AVG(rating) AS average_rating,
            SUM(CASE WHEN outcome='success' THEN 1 ELSE 0 END) AS successes,
            SUM(CASE WHEN outcome='failure' THEN 1 ELSE 0 END) AS failures
            FROM learning_feedback
            GROUP BY skill
            ORDER BY total DESC, skill
            """
        )
        return [dict(row) for row in rows]

    def close(self) -> None:
        self._db.close()


_store: IntelligenceMemoryStore | None = None


def get_intelligence_memory_store() -> IntelligenceMemoryStore:
    global _store
    if _store is None:
        _store = IntelligenceMemoryStore()
    return _store
