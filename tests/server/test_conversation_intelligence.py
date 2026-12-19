"""Tests for request-local adaptive conversation guidance."""

from types import SimpleNamespace

from openjarvis.server.conversation_intelligence import (
    adaptive_conversation_guidance,
)


def _message(role: str, content: str):
    return SimpleNamespace(role=role, content=content)


def test_uses_latest_user_language_and_preserves_history_context():
    guidance = adaptive_conversation_guidance(
        [
            _message("user", "Please answer in English."),
            _message("assistant", "Sure."),
            _message("user", "आता मराठीत उत्तर द्या."),
        ]
    )

    assert "language of the user's latest message" in guidance
    assert "preserve context and corrections" in guidance


def test_adapts_to_explicit_concise_request():
    guidance = adaptive_conversation_guidance(
        [_message("user", "Please keep it short.")]
    )

    assert "requested a concise response" in guidance
    assert "requested detail" not in guidance


def test_adapts_to_explicit_step_by_step_request():
    guidance = adaptive_conversation_guidance(
        [_message("user", "Explain this step by step.")]
    )

    assert "requested detail" in guidance
    assert "numbered steps" in guidance


def test_ignores_non_user_messages_and_empty_history():
    assert (
        adaptive_conversation_guidance([_message("assistant", "Please be brief.")])
        == ""
    )
    assert adaptive_conversation_guidance([]) == ""


def test_only_latest_user_turn_controls_verbosity():
    guidance = adaptive_conversation_guidance(
        [
            _message("user", "Please explain in detail."),
            _message("assistant", "Certainly."),
            _message("user", "Now keep it short."),
        ]
    )

    assert "requested a concise response" in guidance
    assert "requested detail" not in guidance
