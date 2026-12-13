"""Local, user-controlled notification prioritization and focus filtering."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_DEFAULTS = {
    "vip_keywords": [],
    "muted_keywords": ["promotion", "advertisement", "जाहिरात"],
    "urgent_keywords": [
        "urgent",
        "emergency",
        "otp",
        "fraud",
        "payment failed",
        "आपत्कालीन",
        "तातडीचे",
        "ओटीपी",
        "फसवणूक",
    ],
    "focus_mode": False,
}
_ALLOWED = set(_DEFAULTS)


class AttentionFilterStore:
    """Persists explicit attention rules locally; never reads device notifications."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "attention_filter.db")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            "INSERT OR IGNORE INTO settings (id, value) VALUES (1, ?)",
            (json.dumps(_DEFAULTS, ensure_ascii=False),),
        )
        self._conn.commit()

    def get_settings(self) -> dict[str, Any]:
        row = self._conn.execute("SELECT value FROM settings WHERE id=1").fetchone()
        stored = json.loads(row["value"]) if row else {}
        return {**_DEFAULTS, **stored}

    def update_settings(self, changes: dict[str, Any]) -> dict[str, Any]:
        if set(changes) - _ALLOWED:
            raise ValueError("unsupported attention-filter setting")
        current = self.get_settings()
        for key, value in changes.items():
            if key == "focus_mode":
                if not isinstance(value, bool):
                    raise ValueError("focus_mode must be boolean")
                current[key] = value
                continue
            if not isinstance(value, list) or len(value) > 50:
                raise ValueError(f"{key} must be a list of at most 50 phrases")
            cleaned = []
            for phrase in value:
                if (
                    not isinstance(phrase, str)
                    or not phrase.strip()
                    or len(phrase) > 80
                ):
                    raise ValueError(f"{key} contains an invalid phrase")
                cleaned.append(phrase.strip())
            current[key] = list(dict.fromkeys(cleaned))
        self._conn.execute(
            "UPDATE settings SET value=? WHERE id=1",
            (json.dumps(current, ensure_ascii=False),),
        )
        self._conn.commit()
        return current

    def classify(self, title: str, body: str = "", sender: str = "") -> dict[str, Any]:
        if not isinstance(title, str) or not title.strip() or len(title) > 240:
            raise ValueError("title must contain 1 to 240 characters")
        if not isinstance(body, str) or len(body) > 4000:
            raise ValueError("body must be at most 4000 characters")
        if not isinstance(sender, str) or len(sender) > 180:
            raise ValueError("sender must be at most 180 characters")
        settings = self.get_settings()
        text = " ".join((title, body, sender)).casefold()
        urgent = [
            word for word in settings["urgent_keywords"] if word.casefold() in text
        ]
        vip = [word for word in settings["vip_keywords"] if word.casefold() in text]
        muted = [word for word in settings["muted_keywords"] if word.casefold() in text]

        if urgent:
            priority, reason = "urgent", "तातडीचा शब्द आढळला"
        elif vip:
            priority, reason = "vip", "तुमच्या प्राधान्य यादीतील संपर्क/शब्द"
        elif muted:
            priority, reason = "muted", "लक्ष विचलित करणारा शब्द आढळला"
        else:
            priority, reason = "normal", "सामान्य सूचना"

        visible = priority in {"urgent", "vip"} or not settings["focus_mode"]
        if priority == "muted":
            visible = False
        return {
            "priority": priority,
            "reason": reason,
            "visible": visible,
            "focus_mode": settings["focus_mode"],
        }

    def close(self) -> None:
        self._conn.close()


_default_store: AttentionFilterStore | None = None


def get_attention_filter_store() -> AttentionFilterStore:
    global _default_store
    if _default_store is None:
        _default_store = AttentionFilterStore()
    return _default_store


__all__ = ["AttentionFilterStore", "get_attention_filter_store"]
