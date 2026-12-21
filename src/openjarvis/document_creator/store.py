"""Template-based document drafting with isolated SQLite persistence."""

from __future__ import annotations

import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

TEMPLATES: dict[str, tuple[str, ...]] = {
    "blank": (),
    "letter": (
        "प्रति",
        "विषय",
        "महोदय / महोदया",
        "मुख्य मजकूर",
        "आपला / आपली विश्वासू",
    ),
    "report": ("सारांश", "पार्श्वभूमी", "मुख्य निरीक्षणे", "निष्कर्ष", "पुढील कृती"),
    "proposal": (
        "उद्दिष्ट",
        "समस्या / संधी",
        "प्रस्तावित उपाय",
        "अंमलबजावणी",
        "अपेक्षित परिणाम",
    ),
    "meeting_notes": (
        "बैठकीचा उद्देश",
        "उपस्थित सदस्य",
        "चर्चेचे मुद्दे",
        "निर्णय",
        "जबाबदाऱ्या व पुढील कृती",
    ),
    "project_plan": ("ध्येय", "कामाचा आवाका", "टप्पे", "कालमर्यादा", "जोखीम", "यशाचे निकष"),
}
TEMPLATE_LABELS = {
    "blank": "रिकामा दस्तऐवज",
    "letter": "पत्र",
    "report": "अहवाल",
    "proposal": "प्रस्ताव",
    "meeting_notes": "बैठक नोंदी",
    "project_plan": "प्रकल्प आराखडा",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def render_document(title: str, template: str, body: str, output_format: str) -> str:
    """Render an editable scaffold without implying model-generated claims."""
    if template not in TEMPLATES:
        raise ValueError("Unsupported document template")
    if output_format not in {"markdown", "text"}:
        raise ValueError("Format must be markdown or text")
    title = title.strip()
    if not title:
        raise ValueError("Title is required")
    body = body.strip()
    if not TEMPLATES[template]:
        if output_format == "markdown":
            return f"# {title}\n\n{body}\n"
        return f"{title}\n\n{body}\n"

    sections = TEMPLATES[template]
    if output_format == "markdown":
        parts = [f"# {title}", ""]
        for section in sections:
            parts.extend([f"## {section}", ""])
            if section == "मुख्य मजकूर" and body:
                parts.extend([body, ""])
        if body and "मुख्य मजकूर" not in sections:
            parts.extend(["## अतिरिक्त माहिती", "", body, ""])
        return "\n".join(parts).rstrip() + "\n"

    parts = [title, "=" * min(len(title), 72), ""]
    for section in sections:
        parts.extend([section, "-" * min(len(section), 72)])
        if section == "मुख्य मजकूर" and body:
            parts.append(body)
        parts.append("")
    if body and "मुख्य मजकूर" not in sections:
        parts.extend(["अतिरिक्त माहिती", body, ""])
    return "\n".join(parts).rstrip() + "\n"


class DocumentStore:
    """Persist user-authored document drafts in a feature-owned database."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "smart_document_creator.sqlite3")
        path = Path(db_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._conn:
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    template TEXT NOT NULL,
                    format TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )"""
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_documents_updated_at "
                "ON documents(updated_at DESC)"
            )

    @staticmethod
    def _validate(title: str, template: str, output_format: str, content: str) -> None:
        if not isinstance(title, str) or not title.strip() or len(title) > 200:
            raise ValueError("Title must contain 1 to 200 characters")
        if template not in TEMPLATES:
            raise ValueError("Unsupported document template")
        if output_format not in {"markdown", "text"}:
            raise ValueError("Format must be markdown or text")
        if not isinstance(content, str) or len(content) > 200_000:
            raise ValueError("Content must be text up to 200000 characters")

    def create(
        self, title: str, template: str, output_format: str, content: str
    ) -> dict[str, Any]:
        self._validate(title, template, output_format, content)
        now = _now()
        item = {
            "id": uuid.uuid4().hex,
            "title": title.strip(),
            "template": template,
            "format": output_format,
            "content": render_document(title, template, content, output_format),
            "created_at": now,
            "updated_at": now,
        }
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?)",
                tuple(
                    item[key]
                    for key in (
                        "id",
                        "title",
                        "template",
                        "format",
                        "content",
                        "created_at",
                        "updated_at",
                    )
                ),
            )
        return item

    def update(
        self,
        document_id: str,
        title: str,
        template: str,
        output_format: str,
        content: str,
    ) -> dict[str, Any] | None:
        self._validate(title, template, output_format, content)
        with self._lock:
            row = self._conn.execute(
                "SELECT created_at FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
        if row is None:
            return None
        item = {
            "id": document_id,
            "title": title.strip(),
            "template": template,
            "format": output_format,
            "content": content.strip(),
            "created_at": row["created_at"],
            "updated_at": _now(),
        }
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE documents SET title=?, template=?, format=?, "
                "content=?, updated_at=? WHERE id=?",
                (
                    item["title"],
                    template,
                    output_format,
                    item["content"],
                    item["updated_at"],
                    document_id,
                ),
            )
        return item

    def get(self, document_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM documents WHERE id=?", (document_id,)
            ).fetchone()
        return dict(row) if row else None

    def list(self, query: str = "", limit: int = 100) -> list[dict[str, Any]]:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 200
        ):
            raise ValueError("Limit must be between 1 and 200")
        term = f"%{query.strip()}%"
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM documents "
                "WHERE (? = '%%' OR title LIKE ? OR content LIKE ?) "
                "ORDER BY updated_at DESC, rowid DESC LIMIT ?",
                (term, term, term, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete(self, document_id: str) -> bool:
        with self._lock, self._conn:
            cursor = self._conn.execute(
                "DELETE FROM documents WHERE id=?", (document_id,)
            )
            return cursor.rowcount > 0

    def close(self) -> None:
        with self._lock:
            self._conn.close()
