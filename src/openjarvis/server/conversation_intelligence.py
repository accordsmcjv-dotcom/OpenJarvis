"""Lightweight, request-local adaptation for chat conversations.

This module deliberately derives guidance only from the recent messages already
provided with the current request. It does not persist profiles or infer
sensitive traits.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

_ADAPTATION_MARKER = "[OpenJarvis adaptive conversation guidance]"

_CONCISE_CUES = re.compile(
    r"\b(briefly|be brief|keep it short|short answer|concise|quick answer)\b"
    r"|थोडक्यात|संक्षिप्त|लहान उत्तर|फास्ट|लवकर",
    re.IGNORECASE,
)
_DETAILED_CUES = re.compile(
    r"\b(step by step|in detail|explain fully|more detail|walk me through)\b"
    r"|सविस्तर|टप्प्याटप्प्याने|समजावून सांगा|पूर्ण माहिती",
    re.IGNORECASE,
)


def _role(message: Any) -> str:
    value = getattr(message, "role", "")
    return str(getattr(value, "value", value)).lower()


def _content(message: Any) -> str:
    value = getattr(message, "content", "")
    return value if isinstance(value, str) else ""


def adaptive_conversation_guidance(messages: Iterable[Any]) -> str:
    """Build conservative response guidance from the latest user turns."""
    user_turns = [
        _content(message).strip()
        for message in messages
        if _role(message) == "user" and _content(message).strip()
    ][-6:]
    if not user_turns:
        return ""

    latest = user_turns[-1]
    guidance = [
        _ADAPTATION_MARKER,
        (
            "Use the language of the user's latest message unless they explicitly "
            "request another language."
        ),
        (
            "Use the supplied conversation history to preserve context and "
            "corrections; do not ask the user to repeat details already provided."
        ),
    ]

    if _CONCISE_CUES.search(latest):
        guidance.append(
            "The user requested a concise response; lead with the answer and "
            "omit unnecessary explanation."
        )
    elif _DETAILED_CUES.search(latest):
        guidance.append(
            "The user requested detail; explain the reasoning clearly and "
            "organize multi-step work in numbered steps."
        )

    return "\n".join(guidance)


__all__ = ["adaptive_conversation_guidance"]
