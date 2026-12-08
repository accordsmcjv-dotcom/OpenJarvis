from __future__ import annotations

from openjarvis.learning.learning_log import LearningLogStore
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


def test_learning_log_records_cycles_without_raw_trace_payloads(tmp_path):
    store = LearningLogStore(str(tmp_path / "learning-log.db"))
    store.record(
        {
            "status": "completed",
            "sft_pairs": 4,
            "routing_classes": 2,
            "raw_traces": [{"private": "must not be persisted"}],
        }
    )
    runs = store.list_runs()
    assert len(runs) == 1
    assert runs[0]["status"] == "completed"
    assert runs[0]["details"]["sft_pairs"] == 4
    assert "raw_traces" not in runs[0]["details"]
    store.close()


def test_learning_log_rejects_invalid_limit(tmp_path):
    store = LearningLogStore(str(tmp_path / "learning-log.db"))
    try:
        store.list_runs(limit=0)
        assert False, "invalid limit should be rejected"
    except ValueError:
        pass
    store.close()
