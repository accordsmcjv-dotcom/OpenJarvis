from __future__ import annotations

from openjarvis.tools.long_term_memory import LongTermMemoryStore


def test_long_term_memory_persists_user_saved_records(tmp_path):
    path = tmp_path / "long-term-memory.db"
    store = LongTermMemoryStore(str(path))
    item = store.save(
        "Project preference",
        "Keep work one feature at a time",
        category="preferences",
        tags=["project", "workflow", "project"],
        importance=5,
        pinned=True,
    )
    assert item["tags"] == ["project", "workflow"]
    assert item["pinned"] is True
    store.close()

    reopened = LongTermMemoryStore(str(path))
    items = reopened.list_memories()
    assert len(items) == 1
    assert items[0]["content"] == "Keep work one feature at a time"
    assert items[0]["importance"] == 5
    assert reopened.delete(item["id"]) is True
    assert reopened.delete(item["id"]) is False
    reopened.close()


def test_long_term_memory_updates_existing_record(tmp_path):
    store = LongTermMemoryStore(str(tmp_path / "long-term-memory.db"))
    item = store.save("Title", "First")
    updated = store.save("Updated", "Second", memory_id=item["id"])
    assert updated["id"] == item["id"]
    assert updated["title"] == "Updated"
    assert updated["content"] == "Second"
    store.close()


def test_long_term_memory_validates_fields_and_limits(tmp_path):
    store = LongTermMemoryStore(str(tmp_path / "long-term-memory.db"))
    for operation in (
        lambda: store.save("", "Content"),
        lambda: store.save("Title", "Content", importance=6),
        lambda: store.list_memories(limit=0),
    ):
        try:
            operation()
            assert False, "invalid input should be rejected"
        except ValueError:
            pass
    store.close()
