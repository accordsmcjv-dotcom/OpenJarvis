"""Storage, ranking, validation, persistence, and isolation tests for Personal KB."""

from openjarvis.tools.personal_knowledge_base import PersonalKnowledgeBaseStore


def test_personal_kb_store_persists_and_searches_independently(tmp_path):
    db_path = tmp_path / "personal_kb.db"
    store = PersonalKnowledgeBaseStore(str(db_path))
    try:
        first = store.save(
            title="Voice architecture",
            content="Offline Marathi assistant",
            source="design",
            tags=["Voice", "offline", "voice"],
        )
        store.save(title="Shopping", content="Grocery list", tags=["home"])
        assert first["tags"] == ["voice", "offline"]
        matches = store.search("marathi offline", limit=5)
        assert any(item["id"] == first["id"] for item in matches)
        assert matches[0]["score"] >= 2
    finally:
        store.close()

    reopened = PersonalKnowledgeBaseStore(str(db_path))
    try:
        # Timestamp ordering can place the second insert first; assert the
        # original record is present rather than assuming it is newest.
        persisted = reopened.list_items(limit=10)
        assert any(item["id"] == first["id"] for item in persisted)
        tables = {
            row[0]
            for row in reopened._conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert tables == {"knowledge_items"}
    finally:
        reopened.close()


def test_personal_kb_store_rejects_invalid_fields_and_limits(tmp_path):
    store = PersonalKnowledgeBaseStore(str(tmp_path / "validation.db"))
    try:
        invalid = [
            {"title": "", "content": "valid"},
            {"title": "valid", "content": " "},
            {"title": "valid", "content": "body", "tags": [""]},
            {"title": "valid", "content": "body", "tags": ["x" * 61]},
        ]
        for payload in invalid:
            try:
                store.save(**payload)
            except ValueError:
                pass
            else:
                raise AssertionError(f"invalid record accepted: {payload!r}")

        for limit in (0, 201, True, "3"):
            try:
                store.list_items(limit)
            except ValueError:
                pass
            else:
                raise AssertionError(f"invalid limit accepted: {limit!r}")
    finally:
        store.close()
