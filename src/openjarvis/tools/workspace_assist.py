"""Context notifications, quick capture, and deterministic smart replies."""

# fmt: off

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir


class WorkspaceAssistStore:
    """Private local store for quick captures and dismissed context alerts."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "workspace_assist.db")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS quick_captures (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL,
                category TEXT NOT NULL, created_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS dismissed_notifications (
                notification_id TEXT PRIMARY KEY, dismissed_at TEXT NOT NULL
            )"""
        )
        self._conn.commit()

    def create_capture(self, title: str, content: str, category: str = "note") -> dict[str, Any]:  # noqa: E501
        title, content, category = title.strip(), content.strip(), category.strip().lower()  # noqa: E501
        if not title or len(title) > 180:
            raise ValueError("title must contain 1 to 180 characters")
        if len(content) > 12000:
            raise ValueError("content must be at most 12000 characters")
        if category not in {"note", "task", "idea", "contact", "reminder"}:
            raise ValueError("unsupported capture category")
        item = {
            "id": uuid.uuid4().hex[:16],
            "title": title,
            "content": content,
            "category": category,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._conn.execute(
            "INSERT INTO quick_captures VALUES (:id,:title,:content,:category,:created_at)",  # noqa: E501
            item,
        )
        self._conn.commit()
        return item

    def list_captures(self, limit: int = 50, query: str = "") -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        if not isinstance(query, str) or len(query) > 180:
            raise ValueError("query must be at most 180 characters")
        sql = "SELECT * FROM quick_captures"
        params: list[Any] = []
        if query.strip():
            pattern = f"%{query.strip()}%"
            sql += " WHERE title LIKE ? OR content LIKE ? OR category LIKE ?"
            params.extend((pattern, pattern, pattern))
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        rows = self._conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def update_capture(
        self, capture_id: str, title: str, content: str, category: str = "note"
    ) -> dict[str, Any] | None:
        title = title.strip()
        content = content.strip()
        category = category.strip().lower()
        if not title or len(title) > 180:
            raise ValueError("title must contain 1 to 180 characters")
        if len(content) > 12000:
            raise ValueError("content must be at most 12000 characters")
        if category not in {"note", "task", "idea", "contact", "reminder"}:
            raise ValueError("unsupported capture category")
        cursor = self._conn.execute(
            "UPDATE quick_captures SET title=?, content=?, category=? WHERE id=?",
            (title, content, category, capture_id),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            return None
        row = self._conn.execute(
            "SELECT * FROM quick_captures WHERE id=?", (capture_id,)
        ).fetchone()
        return dict(row) if row else None

    def delete_capture(self, capture_id: str) -> bool:
        cursor = self._conn.execute("DELETE FROM quick_captures WHERE id = ?", (capture_id,))  # noqa: E501
        self._conn.commit()
        return cursor.rowcount > 0

    def dismiss_notification(self, notification_id: str) -> None:
        if not notification_id or len(notification_id) > 240:
            raise ValueError("notification_id must contain 1 to 240 characters")
        self._conn.execute(
            "INSERT OR REPLACE INTO dismissed_notifications VALUES (?, ?)",
            (notification_id, datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()

    def dismissed_ids(self) -> set[str]:
        rows = self._conn.execute("SELECT notification_id FROM dismissed_notifications").fetchall()  # noqa: E501
        return {row["notification_id"] for row in rows}

    def close(self) -> None:
        self._conn.close()


_default_store: WorkspaceAssistStore | None = None


def get_workspace_assist_store() -> WorkspaceAssistStore:
    global _default_store
    if _default_store is None:
        _default_store = WorkspaceAssistStore()
    return _default_store


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def build_context_notifications(limit: int = 30) -> list[dict[str, Any]]:
    """Summarize due workspace items; never send or perform an external action."""
    from openjarvis.tools.follow_up import get_follow_up_store
    from openjarvis.tools.workspace_memory import get_workspace_memory_store

    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    store = get_workspace_assist_store()
    dismissed = store.dismissed_ids()
    now = datetime.now(timezone.utc)
    horizon = now + timedelta(hours=24)
    alerts: list[dict[str, Any]] = []

    for item in get_follow_up_store().list(status="active"):
        due = _parse_datetime(item.get("due_at"))
        if due and due <= horizon:
            identifier = f"followup:{item.get('id', item.get('follow_up_id', ''))}"
            if identifier and identifier not in dismissed:
                alerts.append({
                    "id": identifier, "kind": "follow_up", "title": item.get("title", "पाठपुरावा"),  # noqa: E501
                    "reason": "पाठपुराव्याची वेळ आली आहे." if due <= now else "पुढील २४ तासांत पाठपुरावा करायचा आहे.",  # noqa: E501
                    "due_at": due.isoformat(), "context": item.get("context", ""),
                })

    workspace = get_workspace_memory_store()
    for item in workspace.list_priorities(status="active", limit=100):
        due = _parse_datetime(item.get("due_at"))
        if due and due <= horizon:
            identifier = f"priority:{item['id']}"
            if identifier not in dismissed:
                alerts.append({
                    "id": identifier, "kind": "priority", "title": item["title"],
                    "reason": "कामाची मुदत संपली आहे." if due <= now else "कामाची मुदत पुढील २४ तासांत आहे.",  # noqa: E501
                    "due_at": due.isoformat(), "context": item.get("details", ""),
                })

    for item in workspace.list_site_visits(limit=100):
        due = _parse_datetime(item.get("follow_up_at"))
        if due and due <= horizon:
            identifier = f"site-followup:{item['id']}"
            if identifier not in dismissed:
                alerts.append({
                    "id": identifier, "kind": "site_visit", "title": f"{item['site_name']} — पाठपुरावा",  # noqa: E501
                    "reason": "साइट भेटीचा पाठपुरावा करायचा आहे.",
                    "due_at": due.isoformat(), "context": item.get("next_action", ""),
                })
    alerts.sort(key=lambda item: item["due_at"])
    return alerts[:limit]


def generate_smart_replies(message: str, language: str = "auto") -> list[dict[str, str]]:  # noqa: E501
    """Generate editable, local template replies; never send a message."""
    message = message.strip()
    if not message or len(message) > 6000:
        raise ValueError("message must contain 1 to 6000 characters")
    language = language.strip().lower()
    if language not in {"auto", "marathi", "english"}:
        raise ValueError("language must be auto, marathi, or english")
    marathi = language == "marathi" or (
        language == "auto" and any("\u0900" <= char <= "\u097f" for char in message)
    )
    normalized = message.casefold()
    if marathi:
        if any(word in normalized for word in ("कधी", "कधीपर्यंत", "when", "काय वेळ")):
            replies = ["मी वेळ तपासून लगेच कळवतो.", "आज संध्याकाळपर्यंत निश्चित वेळ सांगतो.", "थोडा वेळ द्या, मी खात्री करून उत्तर देतो."]  # noqa: E501
        elif any(word in normalized for word in ("धन्यवाद", "thanks", "thank you")):
            replies = ["आपले स्वागत आहे!", "काही हरकत नाही, मदत करून आनंद झाला.", "नक्की—आणखी काही मदत लागल्यास सांगा."]  # noqa: E501
        elif any(word in normalized for word in ("हो", "ठीक", "ok", "okay", "confirm")):
            replies = ["ठीक आहे, तसे पुढे करूया.", "समजले. मी यानुसार पुढील काम करतो.", "ठीक आहे—काही बदल असल्यास कळवा."]  # noqa: E501
        else:
            replies = ["नमस्कार, संदेश मिळाला. मी तपासून लवकर उत्तर देतो.", "समजले. कृपया थोडा वेळ द्या.", "धन्यवाद. याबाबत अधिक माहिती मिळाल्यावर कळवतो."]  # noqa: E501
        labels = ["संक्षिप्त", "सभ्य", "पाठपुरावा"]
    else:
        if any(word in normalized for word in ("when", "what time", "deadline", "by what time")):  # noqa: E501
            replies = ["I’ll check the timing and get back to you shortly.", "I’ll confirm the exact time by this evening.", "Please give me a moment to verify."]  # noqa: E501
        elif any(word in normalized for word in ("thank", "thanks")):
            replies = ["You’re welcome!", "Happy to help.", "Anytime—let me know if you need anything else."]  # noqa: E501
        elif any(word in normalized for word in ("yes", "okay", "ok", "confirm")):
            replies = ["Sounds good. Let’s proceed.", "Understood—I’ll follow that plan.", "Confirmed. Please let me know if anything changes."]  # noqa: E501
        else:
            replies = ["Thanks for the message. I’ll check and reply shortly.", "Understood. Please give me a little time.", "Thanks—I’ll get back to you once I have the details."]  # noqa: E501
        labels = ["Brief", "Polite", "Follow-up"]
    return [{"label": label, "text": text} for label, text in zip(labels, replies, strict=True)]  # noqa: E501


__all__ = [
    "WorkspaceAssistStore",
    "get_workspace_assist_store",
    "build_context_notifications",
    "generate_smart_replies",
]

# fmt: on
