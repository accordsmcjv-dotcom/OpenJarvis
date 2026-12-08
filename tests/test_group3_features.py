from __future__ import annotations

from openjarvis.learning.learning_log import LearningLogStore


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
