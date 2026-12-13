from __future__ import annotations

import pytest

from openjarvis.tools.intelligence_memory import IntelligenceMemoryStore


def test_knowledge_create_search_update_delete(tmp_path):
    store = IntelligenceMemoryStore(str(tmp_path / "intel.sqlite"))
    item = store.save_knowledge(
        "Trip plan",
        "Visit Pune museum",
        "travel",
        ["Pune", "museum"],
    )
    assert store.search("pune museum")[0]["id"] == item["id"]
    updated = store.save_knowledge(
        "Trip plan revised",
        "Visit Pune museum",
        "travel",
        ["Pune"],
        item["id"],
    )
    assert updated["title"] == "Trip plan revised"
    assert store.delete_knowledge(item["id"])
    assert store.search("pune") == []
    store.close()


def test_knowledge_persists_between_instances(tmp_path):
    path = str(tmp_path / "intel.sqlite")
    first = IntelligenceMemoryStore(path)
    saved = first.save_knowledge("Personal notes", "A saved private note")
    first.close()
    second = IntelligenceMemoryStore(path)
    assert second.list_knowledge()[0]["id"] == saved["id"]
    second.close()


def test_learning_feedback_summary_and_validation(tmp_path):
    store = IntelligenceMemoryStore(str(tmp_path / "intel.sqlite"))
    store.record_feedback("calendar", "success", 5)
    store.record_feedback("calendar", "partial", 3, "needs better time parsing")
    summary = store.learning_summary()[0]
    assert summary["skill"] == "calendar"
    assert summary["total"] == 2
    assert summary["successes"] == 1
    with pytest.raises(ValueError):
        store.record_feedback("calendar", "unknown", 4)
    store.close()


def test_rejects_invalid_knowledge_and_search(tmp_path):
    store = IntelligenceMemoryStore(str(tmp_path / "intel.sqlite"))
    with pytest.raises(ValueError):
        store.save_knowledge("", "content")
    with pytest.raises(ValueError):
        store.search("")
    store.close()
