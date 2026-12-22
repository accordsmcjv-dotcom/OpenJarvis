from __future__ import annotations

from openjarvis.server import memory_search_routes


class FakeStore:
    def list_memories(self, limit=100):
        return [
            {
                "id": "one",
                "title": "Pune travel plan",
                "content": "Visit the museum",
                "category": "travel",
                "tags": ["pune", "museum"],
                "importance": 3,
                "pinned": False,
                "updated_at": "2026-01-01",
            },
            {
                "id": "two",
                "title": "Shopping list",
                "content": "Buy groceries",
                "category": "home",
                "tags": [],
                "importance": 2,
                "pinned": False,
                "updated_at": "2026-01-02",
            },
        ]


def test_memory_search_ranks_title_and_content(monkeypatch):
    monkeypatch.setattr(
        "openjarvis.tools.long_term_memory.get_long_term_memory_store",
        lambda: FakeStore(),
    )
    result = memory_search_routes.search_memories("pune museum", 10)
    assert result["count"] == 1
    assert result["items"][0]["id"] == "one"
    assert result["items"][0]["score"] > 0


def test_memory_search_rejects_blank_query():
    from fastapi import HTTPException

    try:
        memory_search_routes.search_memories("   ", 10)
    except HTTPException as exc:
        assert exc.status_code == 400
    else:
        raise AssertionError("blank query should be rejected")


def test_memory_search_respects_limit(monkeypatch):
    monkeypatch.setattr(
        "openjarvis.tools.long_term_memory.get_long_term_memory_store",
        lambda: FakeStore(),
    )
    result = memory_search_routes.search_memories("pune", 1)
    assert len(result["items"]) == 1
