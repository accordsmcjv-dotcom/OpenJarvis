from __future__ import annotations

from openjarvis.tools.digital_twin import DigitalTwinStore


def test_digital_twin_facts_are_user_managed_and_persistent(tmp_path):
    path = tmp_path / "digital-twin.db"
    store = DigitalTwinStore(str(path))
    fact = store.save("preferences", "Language", "Simple Marathi")
    assert fact["category"] == "preferences"
    assert store.summary()["fact_count"] == 1

    updated = store.save("preferences", "Language", "Marathi", fact_id=fact["id"])
    assert updated["content"] == "Marathi"
    store.close()

    reopened = DigitalTwinStore(str(path))
    assert reopened.list_facts()[0]["content"] == "Marathi"
    assert reopened.delete(fact["id"]) is True
    assert reopened.delete(fact["id"]) is False
    reopened.close()


def test_digital_twin_validates_required_fields_and_limits(tmp_path):
    store = DigitalTwinStore(str(tmp_path / "digital-twin.db"))
    try:
        store.save("", "Title", "Content")
        assert False, "empty category should be rejected"
    except ValueError:
        pass
    try:
        store.list_facts(limit=0)
        assert False, "invalid limit should be rejected"
    except ValueError:
        pass
    store.close()


