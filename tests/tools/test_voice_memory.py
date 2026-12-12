"""Tests for private local voice memory."""

from __future__ import annotations

import json

import pytest

from openjarvis.tools.voice_memory import (
    VoiceMemoryStore,
    VoiceMemoryTool,
    extract_voice_key_points,
)


@pytest.fixture
def store(tmp_path):
    instance = VoiceMemoryStore(str(tmp_path / "voice.db"))
    yield instance
    instance.close()


def test_save_and_persist_transcript(tmp_path):
    db_path = str(tmp_path / "voice.db")
    store = VoiceMemoryStore(db_path)
    item = store.save(
        "उद्या सकाळी बैठक आहे",
        title="बैठक",
        language="mr",
        source="voice_capture",
        tags=["काम"],
    )
    store.close()

    reopened = VoiceMemoryStore(db_path)
    assert item["title"] == "बैठक"
    assert item["tags"] == ["काम"]
    assert reopened.search("बैठक")[0]["id"] == item["id"]
    reopened.close()


def test_default_title_uses_transcript(store):
    item = store.save("Remember this note")
    assert item["title"] == "Remember this note"


def test_search_is_case_insensitive_and_limit_is_bounded(store):
    store.save("Call the supplier tomorrow")
    store.save("Prepare the weekly report")
    assert len(store.search("SUPPLIER")) == 1
    with pytest.raises(ValueError, match="between 1 and 100"):
        store.search(limit=101)


@pytest.mark.parametrize(
    ("transcript", "kwargs", "message"),
    [
        ("", {}, "transcript is required"),
        ("x" * 20_001, {}, "exceeds"),
        ("valid", {"language": 12}, "must be strings"),
        ("valid", {"tags": ["ok", " "]}, "non-empty strings"),
    ],
)
def test_invalid_save_inputs(store, transcript, kwargs, message):
    with pytest.raises(ValueError, match=message):
        store.save(transcript, **kwargs)


def test_delete_only_removes_matching_memory(store):
    item = store.save("Private note")
    assert store.delete(item["id"])
    assert not store.delete(item["id"])
    assert store.search() == []


def test_tool_save_search_and_delete(store):
    tool = VoiceMemoryTool(store)
    saved = tool.execute(
        action="save",
        transcript="Discuss project timeline",
        language="en",
    )
    assert saved.success
    memory_id = json.loads(saved.content)["id"]

    found = tool.execute(action="search", query="timeline")
    assert found.success
    assert json.loads(found.content)[0]["id"] == memory_id

    deleted = tool.execute(action="delete", memory_id=memory_id)
    assert deleted.success


def test_tool_requires_explicit_action_and_rejects_unknown_action(store):
    tool = VoiceMemoryTool(store)
    assert not tool.execute(action="save", transcript=" ").success
    assert not tool.execute(action="archive").success


def test_tool_spec_declares_local_private_memory(store):
    tool = VoiceMemoryTool(store)
    assert tool.spec.name == "voice_memory"
    assert tool.is_local
    assert "never stores or uploads audio" in tool.spec.description



def test_saved_memory_includes_local_key_points(store):
    item = store.save(
        "सकाळी बाजारात जाऊ. उद्या दहा वाजता महत्त्वाची बैठक आहे. "
        "बैठकीनंतर अहवाल पाठवायचा आहे."
    )
    assert item["key_points"] == [
        "उद्या दहा वाजता महत्त्वाची बैठक आहे.",
        "बैठकीनंतर अहवाल पाठवायचा आहे.",
        "सकाळी बाजारात जाऊ.",
    ]


def test_key_points_are_bounded_and_empty_safe():
    assert extract_voice_key_points("  ") == []
    assert len(extract_voice_key_points("One. Two. Three. Four.", limit=2)) == 2
