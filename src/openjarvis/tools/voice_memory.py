"""Private, local-first memory for user-approved voice transcripts."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir
from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_MAX_TRANSCRIPT_CHARS = 20_000
_MAX_TAGS = 20


def _has_invalid_tags(tags: list[str]) -> bool:
    return any(not isinstance(tag, str) or not tag.strip() for tag in tags)


def extract_voice_key_points(transcript: str, *, limit: int = 3) -> list[str]:
    """Extract concise transcript highlights without sending text to a model."""
    import re

    if not isinstance(transcript, str) or not transcript.strip():
        return []
    sentences = [
        part.strip(" \\t-•")
        for part in re.split(r"(?<=[.!?।])\\s+|[\\r\\n]+", transcript)
        if part.strip(" \\t-•")
    ]
    if not sentences:
        return []
    important = re.compile(
        r"important|remember|must|need|deadline|meeting|call|follow.?up|"
        r"करायचे|करायचा|करायची|लक्षात|महत्त्वाचे|उद्या|आज|तारीख|वेळ|बैठक|फोन",
        re.IGNORECASE,
    )
    ranked = sorted(
        enumerate(sentences),
        key=lambda pair: (bool(important.search(pair[1])), len(pair[1].split())),
        reverse=True,
    )
    chosen = sorted(ranked[: max(1, min(limit, 10))], key=lambda pair: pair[0])
    return [sentence for _, sentence in chosen]


class VoiceMemoryStore:
    """Persist transcript text and metadata locally; never stores audio bytes."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "voice_memory.db")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS voice_memories (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                transcript TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_voice_memories_created "
            "ON voice_memories(created_at)"
        )
        self._conn.commit()

    def save(
        self,
        transcript: str,
        *,
        title: str = "",
        language: str = "",
        source: str = "",
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(transcript, str) or not transcript.strip():
            raise ValueError("transcript is required")
        transcript = transcript.strip()
        if len(transcript) > _MAX_TRANSCRIPT_CHARS:
            raise ValueError(f"transcript exceeds {_MAX_TRANSCRIPT_CHARS} characters")
        if any(not isinstance(value, str) for value in (title, language, source)):
            raise ValueError("title, language, and source must be strings")
        normalized_tags = tags or []
        if (
            not isinstance(normalized_tags, list)
            or len(normalized_tags) > _MAX_TAGS
            or _has_invalid_tags(normalized_tags)
        ):
            raise ValueError(
                f"tags must be a list of up to {_MAX_TAGS} non-empty strings"
            )
        clean_title = title.strip() or transcript[:80]
        item = {
            "id": uuid.uuid4().hex[:12],
            "title": clean_title,
            "transcript": transcript,
            "language": language.strip(),
            "source": source.strip(),
            "tags": normalized_tags,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "key_points": extract_voice_key_points(transcript),
        }
        self._conn.execute(
            """
            INSERT INTO voice_memories
            (id, title, transcript, language, source, tags, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                item["title"],
                item["transcript"],
                item["language"],
                item["source"],
                json.dumps(normalized_tags, ensure_ascii=False),
                item["created_at"],
            ),
        )
        self._conn.commit()
        return item

    def search(self, query: str = "", *, limit: int = 20) -> list[dict[str, Any]]:
        if not isinstance(query, str):
            raise ValueError("query must be a string")
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        if query.strip():
            pattern = f"%{query.strip()}%"
            rows = self._conn.execute(
                """
                SELECT * FROM voice_memories
                WHERE title LIKE ? COLLATE NOCASE
                   OR transcript LIKE ? COLLATE NOCASE
                   OR tags LIKE ? COLLATE NOCASE
                ORDER BY created_at DESC LIMIT ?
                """,
                (pattern, pattern, pattern, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM voice_memories ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                **dict(row),
                "tags": json.loads(row["tags"]),
                "key_points": extract_voice_key_points(row["transcript"]),
            }
            for row in rows
        ]

    def delete(self, memory_id: str) -> bool:
        if not isinstance(memory_id, str) or not memory_id.strip():
            raise ValueError("memory_id is required")
        cursor = self._conn.execute(
            "DELETE FROM voice_memories WHERE id = ?", (memory_id.strip(),)
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def close(self) -> None:
        self._conn.close()


_default_store: VoiceMemoryStore | None = None


def get_voice_memory_store() -> VoiceMemoryStore:
    """Return the process-wide local voice-memory store."""
    global _default_store
    if _default_store is None:
        _default_store = VoiceMemoryStore()
    return _default_store


@ToolRegistry.register("voice_memory")
class VoiceMemoryTool(BaseTool):
    """Save, search, list, or delete explicitly approved voice transcripts."""

    tool_id = "voice_memory"
    is_local = True

    def __init__(self, store: VoiceMemoryStore | None = None) -> None:
        self._store = store

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="voice_memory",
            description=(
                "Manage private local voice memories. Save only when the user "
                "explicitly asks to remember a transcript. Stores transcript text "
                "and metadata only; never stores or uploads audio recordings."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["save", "search", "list", "delete"],
                    },
                    "transcript": {"type": "string"},
                    "title": {"type": "string"},
                    "language": {"type": "string"},
                    "source": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "query": {"type": "string"},
                    "limit": {"type": "integer"},
                    "memory_id": {"type": "string"},
                },
                "required": ["action"],
            },
            category="memory",
        )

    def execute(self, **params: Any) -> ToolResult:
        store = self._store or get_voice_memory_store()
        action = params.get("action")
        try:
            if action == "save":
                item = store.save(
                    params.get("transcript", ""),
                    title=params.get("title", ""),
                    language=params.get("language", ""),
                    source=params.get("source", ""),
                    tags=params.get("tags"),
                )
                return ToolResult(
                    tool_name=self.spec.name,
                    content=json.dumps(item, ensure_ascii=False),
                    success=True,
                    metadata={"memory_id": item["id"]},
                )
            if action in {"search", "list"}:
                items = store.search(
                    params.get("query", "") if action == "search" else "",
                    limit=params.get("limit", 20),
                )
                return ToolResult(
                    tool_name=self.spec.name,
                    content=json.dumps(items, ensure_ascii=False),
                    success=True,
                    metadata={"count": len(items)},
                )
            if action == "delete":
                memory_id = params.get("memory_id", "")
                deleted = store.delete(memory_id)
                return ToolResult(
                    tool_name=self.spec.name,
                    content=(
                        "Voice memory deleted."
                        if deleted
                        else "Voice memory not found."
                    ),
                    success=deleted,
                    metadata={"memory_id": memory_id, "deleted": deleted},
                )
            return ToolResult(
                tool_name=self.spec.name,
                content=f"Unknown action: {action}",
                success=False,
            )
        except (TypeError, ValueError) as exc:
            return ToolResult(tool_name=self.spec.name, content=str(exc), success=False)


__all__ = [
    "VoiceMemoryStore",
    "VoiceMemoryTool",
    "extract_voice_key_points",
    "get_voice_memory_store",
]
