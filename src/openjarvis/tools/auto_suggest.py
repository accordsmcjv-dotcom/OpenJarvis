"""Standalone, explainable Auto-suggest feature with its own SQLite store."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir


class AutoSuggestStore:
    """Store suggestion inputs and lifecycle independently of other features."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "auto_suggest.db")
        path = Path(db_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS suggestions (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, details TEXT NOT NULL,
                due_at TEXT, priority INTEGER NOT NULL, status TEXT NOT NULL,
                created_at TEXT NOT NULL, dismissed_at TEXT
            )"""
        )
        self._conn.commit()

    def add(
        self, title: str, details: str = "", due_at: str = "", priority: int = 50
    ) -> dict[str, Any]:
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 180:
            raise ValueError("title is required and must be at most 180 characters")
        if not isinstance(details, str) or len(details) > 3000:
            raise ValueError("details must be text up to 3000 characters")
        if not isinstance(due_at, str) or len(due_at) > 40:
            raise ValueError("due_at must be an ISO date/time string")
        if (
            isinstance(priority, bool)
            or not isinstance(priority, int)
            or not 0 <= priority <= 100
        ):
            raise ValueError("priority must be between 0 and 100")
        if due_at:
            try:
                datetime.fromisoformat(due_at.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError("due_at must be an ISO date/time string") from exc
        item = {
            "id": uuid.uuid4().hex[:12],
            "title": title.strip(),
            "details": details.strip(),
            "due_at": due_at.strip(),
            "priority": priority,
            "status": "active",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "dismissed_at": None,
        }
        self._conn.execute(
            """INSERT INTO suggestions
            VALUES (
                :id, :title, :details, :due_at, :priority, :status,
                :created_at, :dismissed_at
            )""",
            item,
        )
        self._conn.commit()
        return item

    def list(
        self, include_dismissed: bool = False, limit: int = 50
    ) -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        sql = "SELECT * FROM suggestions"
        if not include_dismissed:
            sql += " WHERE status='active'"
        sql += " ORDER BY created_at DESC LIMIT ?"
        return [dict(row) for row in self._conn.execute(sql, (limit,)).fetchall()]

    def dismiss(self, suggestion_id: str) -> bool:
        cursor = self._conn.execute(
            "UPDATE suggestions SET status='dismissed', dismissed_at=? "
            "WHERE id=? AND status='active'",
            (datetime.now(timezone.utc).isoformat(), suggestion_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def complete(self, suggestion_id: str) -> bool:
        cursor = self._conn.execute(
            "UPDATE suggestions SET status='completed' WHERE id=? AND status='active'",
            (suggestion_id,),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def close(self) -> None:
        self._conn.close()


_default_store: AutoSuggestStore | None = None


def get_auto_suggest_store() -> AutoSuggestStore:
    global _default_store
    if _default_store is None:
        _default_store = AutoSuggestStore()
    return _default_store


def rank_suggestions(
    items: list[dict[str, Any]], *, now: datetime | None = None
) -> list[dict[str, Any]]:
    """Rank active suggestions by explicit priority and due-date urgency."""
    now = now or datetime.now(timezone.utc)
    ranked = []
    for source in items:
        if source.get("status") != "active":
            continue
        item = dict(source)
        score = int(item.get("priority", 50))
        reason = "नोंदवलेल्या प्राधान्यानुसार हे काम सुचवले आहे."
        due_at = item.get("due_at")
        if due_at:
            due = datetime.fromisoformat(due_at.replace("Z", "+00:00"))
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            hours = (due - now).total_seconds() / 3600
            if hours < 0:
                score = min(100, score + 40)
                reason = "या कामाची मुदत संपली आहे."
            elif hours <= 24:
                score = min(100, score + 30)
                reason = "या कामाची मुदत पुढील २४ तासांत आहे."
            elif hours <= 72:
                score = min(100, score + 15)
                reason = "या कामाची मुदत पुढील ३ दिवसांत आहे."
        item["score"] = score
        item["reason"] = reason
        item["suggested_action"] = (
            item.get("details") or "हे काम सुरू करा किंवा त्याची स्थिती तपासा."
        )
        ranked.append(item)
    return sorted(
        ranked,
        key=lambda item: (-item["score"], item["created_at"], item["title"]),
    )[:50]
