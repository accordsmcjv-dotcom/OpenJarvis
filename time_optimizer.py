"""Pure scheduling suggestions for SHIVAM's Smart Time Optimizer.

This module never changes reminders. Applying a suggestion requires a separate,
explicitly confirmed API request.
"""
from __future__ import annotations

import datetime
import math
from typing import Any


def _as_due_datetime(item: Any) -> datetime.datetime | None:
    if not isinstance(item, dict):
        return None
    try:
        raw_due = item.get("due", 0)
        if isinstance(raw_due, bool):
            return None
        due = float(raw_due)
        if not math.isfinite(due) or due <= 0:
            return None
        return datetime.datetime.fromtimestamp(due).astimezone()
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _within_one_hour(candidate: datetime.datetime, existing: list[datetime.datetime]) -> bool:
    return any(abs((candidate - value).total_seconds()) < 3600 for value in existing)


def build_time_optimizer(
    reminders: Any,
    now: datetime.datetime | None = None,
) -> dict[str, Any]:
    """Return overdue rescheduling suggestions and upcoming time conflicts."""
    current = now or datetime.datetime.now().astimezone()
    if current.tzinfo is None:
        current = current.astimezone()

    dated: list[tuple[datetime.datetime, dict[str, Any]]] = []
    if isinstance(reminders, list):
        for item in reminders:
            due = _as_due_datetime(item)
            if due is not None:
                dated.append((due, item))

    dated.sort(key=lambda entry: entry[0])
    upcoming = [due for due, _ in dated if due >= current]
    conflicts: list[dict[str, str]] = []
    for index, (first_due, first_item) in enumerate(dated):
        if first_due < current:
            continue
        for second_due, second_item in dated[index + 1:]:
            if second_due < current:
                continue
            gap = (second_due - first_due).total_seconds()
            if gap > 3600:
                break
            conflicts.append({
                "first": str(first_item.get("text", "आठवण"))[:160],
                "second": str(second_item.get("text", "आठवण"))[:160],
                "time": second_due.isoformat(),
                "reason": "दोन आठवणी एका तासाच्या अंतरात आहेत.",
            })
            if len(conflicts) >= 20:
                break
        if len(conflicts) >= 20:
            break

    suggestions: list[dict[str, Any]] = []
    proposed: list[datetime.datetime] = []
    for due, item in dated:
        if due >= current:
            break
        slot = current + datetime.timedelta(hours=2)
        # Avoid collisions with existing upcoming reminders and other proposed
        # overdue reminders. Keep searching in 30-minute increments for up to
        # 48 hours rather than assigning every overdue reminder the same time.
        for _ in range(96):
            if not _within_one_hour(slot, upcoming + proposed):
                break
            slot += datetime.timedelta(minutes=30)
        proposed.append(slot)
        reminder_text = str(item.get("text", ""))
        suggestions.append({
            "title": reminder_text[:200] or "आठवण",
            "reminder_text": reminder_text,
            "current_due": due.isoformat(),
            "suggested_due": slot.isoformat(),
            "reason": "आठवणीची वेळ निघून गेली आहे.",
            "requires_confirmation": True,
        })
        if len(suggestions) >= 20:
            break

    return {
        "generated_at": current.isoformat(),
        "suggestions": suggestions,
        "conflicts": conflicts,
        "automatic_reschedule": False,
    }


def validate_reschedule_timestamps(
    old_due: Any,
    new_due: Any,
    now_timestamp: float | None = None,
) -> tuple[float, float]:
    """Validate finite Unix timestamps before a confirmed reminder update."""
    if isinstance(old_due, bool) or isinstance(new_due, bool):
        raise ValueError("Invalid timestamp")
    try:
        old_value = float(old_due)
        new_value = float(new_due)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Invalid timestamp") from exc
    current = now_timestamp if now_timestamp is not None else datetime.datetime.now().timestamp()
    if not math.isfinite(old_value) or not math.isfinite(new_value):
        raise ValueError("Invalid timestamp")
    if not math.isfinite(current) or old_value <= 0 or new_value <= current:
        raise ValueError("Invalid timestamp")
    return old_value, new_value
