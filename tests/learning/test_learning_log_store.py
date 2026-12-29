"""Persistence and privacy tests for the independent Learning Log store."""

import pytest

from openjarvis.learning.learning_log import LearningLogStore


def test_learning_log_persists_sanitized_results(tmp_path):
    path = tmp_path / "learning-log.db"
    store = LearningLogStore(str(path))
    try:
        item = store.record(
            {
                "status": "completed",
                "sft_pairs": 3,
                "routing_classes": 2,
                "training_data": ["private example"],
                "examples": ["private example"],
                "raw_traces": ["private trace"],
                "messages": ["private message"],
            }
        )
        assert item["status"] == "completed"
        assert item["details"] == {
            "status": "completed",
            "sft_pairs": 3,
            "routing_classes": 2,
        }
        assert "private" not in str(store.list_runs())
    finally:
        store.close()

    reopened = LearningLogStore(str(path))
    try:
        runs = reopened.list_runs()
        assert len(runs) == 1
        assert runs[0]["id"] == item["id"]
        assert runs[0]["details"]["sft_pairs"] == 3
    finally:
        reopened.close()


def test_learning_log_rejects_invalid_records_and_limits(tmp_path):
    store = LearningLogStore(str(tmp_path / "learning-log.db"))
    try:
        with pytest.raises(ValueError, match="must be an object"):
            store.record(["not", "an", "object"])
        for limit in (0, 201, True, "10"):
            with pytest.raises(ValueError, match="limit must be"):
                store.list_runs(limit=limit)
    finally:
        store.close()


def test_learning_log_is_append_only_and_returns_newest_first(tmp_path):
    store = LearningLogStore(str(tmp_path / "learning-log.db"))
    try:
        older = store.record({"status": "completed", "sft_pairs": 1})
        newer = store.record({"status": "failed", "sft_pairs": 0})
        runs = store.list_runs()
        assert [run["id"] for run in runs] == [newer["id"], older["id"]]
        assert runs[0]["status"] == "failed"
    finally:
        store.close()


def test_learning_log_redacts_nested_credentials_and_bounds_payloads(tmp_path):
    store = LearningLogStore(str(tmp_path / "learning-log.db"))
    try:
        redacted = store.record(
            {
                "status": "completed",
                "sft_pairs": 4,
                "metadata": {
                    "api_key": "do-not-store",
                    "safe_count": 2,
                    "nested": {"password": "hidden", "class": "routing"},
                },
            }
        )
        rendered = str(redacted["details"])
        assert "do-not-store" not in rendered
        assert "hidden" not in rendered
        assert redacted["details"]["metadata"]["safe_count"] == 2

        bounded = store.record(
            {
                "status": "completed",
                "many": ["x" * 500 for _ in range(50)],
            }
        )
        assert bounded["details"] == {"truncated": True}
    finally:
        store.close()
