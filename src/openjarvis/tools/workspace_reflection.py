"""Night review, smart recall, and proactive workspace suggestions."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir


class WorkspaceReflectionStore:
    """Persist user-authored nightly reviews in a private local SQLite database."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "workspace_reflection.db")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS night_reviews (
                id TEXT PRIMARY KEY, review_date TEXT NOT NULL,
                wins TEXT NOT NULL, pending TEXT NOT NULL,
                tomorrow TEXT NOT NULL, created_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS decisions (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, context TEXT NOT NULL,
                decision TEXT NOT NULL, rationale TEXT NOT NULL,
                next_step TEXT NOT NULL, created_at TEXT NOT NULL,
                completed_at TEXT
            )"""
        )
        self._conn.commit()

    def save_decision(
        self,
        title: str,
        decision: str,
        *,
        context: str = "",
        rationale: str = "",
        next_step: str = "",
    ) -> dict[str, Any]:
        fields = {
            "title": (title, 180, True),
            "decision": (decision, 5000, True),
            "context": (context, 5000, False),
            "rationale": (rationale, 5000, False),
            "next_step": (next_step, 2000, False),
        }
        clean: dict[str, str] = {}
        for name, (value, maximum, required) in fields.items():
            if not isinstance(value, str):
                raise ValueError(f"{name} must be text")
            value = value.strip()
            if required and not value:
                raise ValueError(f"{name} is required")
            if len(value) > maximum:
                raise ValueError(f"{name} must be at most {maximum} characters")
            clean[name] = value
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

    def list_decisions(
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
        rows = self._conn.execute(query, (limit,)).fetchall()
        return [dict(row) for row in rows]

    def complete_decision(self, decision_id: str) -> bool:
        cursor = self._conn.execute(
            "UPDATE decisions SET completed_at=? WHERE id=? AND completed_at IS NULL",
            (datetime.now(timezone.utc).isoformat(), decision_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def save_review(
        self, review_date: str, wins: str, pending: str, tomorrow: str
    ) -> dict[str, Any]:
        try:
            parsed = datetime.fromisoformat(review_date)
        except (TypeError, ValueError) as exc:
            raise ValueError("review_date must be an ISO date") from exc
        if parsed.date().isoformat() != review_date:
            raise ValueError("review_date must be YYYY-MM-DD")
        values = {"wins": wins, "pending": pending, "tomorrow": tomorrow}
        for field, value in values.items():
            if not isinstance(value, str) or len(value) > 10000:
                raise ValueError(f"{field} must be text up to 10000 characters")
        item = {
            "id": uuid.uuid4().hex[:12],
            "review_date": review_date,
            **{key: value.strip() for key, value in values.items()},
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._conn.execute(
            """INSERT INTO night_reviews
            VALUES (:id,:review_date,:wins,:pending,:tomorrow,:created_at)""",
            item,
        )
        self._conn.commit()
        return item

    def list_reviews(self, limit: int = 30) -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        rows = self._conn.execute(
            """SELECT * FROM night_reviews
            ORDER BY review_date DESC, created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self._conn.close()


_default_store: WorkspaceReflectionStore | None = None


def get_workspace_reflection_store() -> WorkspaceReflectionStore:
    global _default_store
    if _default_store is None:
        _default_store = WorkspaceReflectionStore()
    return _default_store


def search_workspace_records(query: str, limit: int = 30) -> list[dict[str, Any]]:
    """Search metadata and notes without returning drawing image payloads."""
    from openjarvis.tools.workspace_memory import get_workspace_memory_store

    query = query.strip().casefold()
    if not query or len(query) > 200:
        raise ValueError("query must contain 1 to 200 characters")
    store = get_workspace_memory_store()
    records: list[dict[str, Any]] = []
    for item in store.list_drawings(limit=100):
        haystack = " ".join(str(item.get(k, "")) for k in ("title", "description"))
        if query in haystack.casefold():
            records.append(
                {
                    "kind": "drawing",
                    "title": item["title"],
                    "date": item["created_at"],
                    "summary": item.get("description", ""),
                    "id": item["id"],
                }
            )
    for item in store.list_site_visits(limit=100):
        fields = ("site_name", "contact", "phone", "address", "notes", "next_action")
        haystack = " ".join(str(item.get(key, "")) for key in fields)
        if query in haystack.casefold():
            records.append(
                {
                    "kind": "site_visit",
                    "title": item["site_name"],
                    "date": item["visited_at"],
                    "summary": item.get("notes", "") or item.get("next_action", ""),
                    "id": item["id"],
                }
            )
    for item in store.list_priorities(status="all", limit=100):
        haystack = " ".join(
            str(item.get(key, "")) for key in ("title", "details", "status")
        )
        if query in haystack.casefold():
            records.append(
                {
                    "kind": "priority",
                    "title": item["title"],
                    "date": item["created_at"],
                    "summary": item.get("details", ""),
                    "id": item["id"],
                }
            )
    records.sort(key=lambda item: item["date"], reverse=True)
    return records[:limit]


def build_proactive_suggestions() -> list[dict[str, Any]]:
    """Create explainable suggestions from existing user-entered workspace records."""
    from openjarvis.tools.workspace_memory import get_workspace_memory_store

    store = get_workspace_memory_store()
    now = datetime.now(timezone.utc)
    suggestions: list[dict[str, Any]] = []
    for item in store.list_priorities(status="active", limit=100):
        due = item.get("due_at")
        reason = "हे काम प्राधान्य यादीत अपूर्ण आहे."
        if due:
            parsed = datetime.fromisoformat(due.replace("Z", "+00:00"))
            hours = (parsed - now).total_seconds() / 3600
            if hours < 0:
                reason = "या कामाची मुदत संपली आहे."
            elif hours <= 24:
                reason = "या कामाची मुदत पुढील २४ तासांत आहे."
        suggestions.append(
            {
                "id": f"priority:{item['id']}",
                "kind": "priority",
                "title": item["title"],
                "reason": reason,
                "action": "प्राधान्य यादीत जाऊन काम पूर्ण करा.",
                "score": int(item.get("score", 0)),
            }
        )
    for item in store.list_site_visits(limit=100):
        follow_up = item.get("follow_up_at")
        if not follow_up:
            continue
        due = datetime.fromisoformat(follow_up.replace("Z", "+00:00"))
        if due <= now:
            suggestions.append(
                {
                    "id": f"site:{item['id']}",
                    "kind": "site_visit",
                    "title": f"{item['site_name']} — पाठपुरावा",
                    "reason": "साइट भेटीचा पाठपुरावा दिनांक आला आहे किंवा उलटला आहे.",
                    "action": item.get("next_action") or "साइट संपर्काची स्थिती तपासा.",
                    "score": 90,
                }
            )
    suggestions.sort(key=lambda item: (-item["score"], item["title"]))
    for item in get_workspace_reflection_store().list_decisions(
        include_completed=False
    ):
        if item.get("next_step"):
            suggestions.append(
                {
                    "id": f"decision:{item['id']}",
                    "kind": "decision",
                    "title": item["title"],
                    "reason": "या निर्णयासाठी नोंदवलेले पुढील पाऊल बाकी आहे.",
                    "action": item["next_step"],
                    "score": 85,
                }
            )
    suggestions.sort(key=lambda item: (-item["score"], item["title"]))
    return suggestions[:50]


__all__ = [
    "WorkspaceReflectionStore",
    "get_workspace_reflection_store",
    "search_workspace_records",
    "build_proactive_suggestions",
]
