"""Tests for multimodal content accepted by the chat API."""

import pytest
from fastapi import HTTPException

from openjarvis.core.types import Role
from openjarvis.server.models import ChatMessage
from openjarvis.server.routes import _to_messages


def test_chat_message_accepts_openai_image_content_parts():
    message = ChatMessage(
        role="user",
        content=[
            {"type": "text", "text": "Describe this page"},
            {
                "type": "image_url",
                "image_url": {
                    "url": "data:image/png;base64,aGVsbG8=",
                    "detail": "high",
                },
            },
        ],
    )

    converted = _to_messages([message])[0]

    assert converted.role == Role.USER
    assert converted.content == "Describe this page"
    assert converted.images == ["aGVsbG8="]
    assert converted.metadata["image_mime_types"] == ["image/png"]


def test_chat_message_rejects_remote_image_urls():
    message = ChatMessage(
        role="user",
        content=[
            {
                "type": "image_url",
                "image_url": {"url": "https://example.com/image.png"},
            }
        ],
    )

    with pytest.raises(HTTPException) as exc:
        _to_messages([message])

    assert exc.value.status_code == 400


def test_chat_message_rejects_invalid_base64():
    message = ChatMessage(
        role="user",
        content=[
            {
                "type": "image_url",
                "image_url": {"url": "data:image/png;base64,not-base64!"},
            }
        ],
    )

    with pytest.raises(HTTPException) as exc:
        _to_messages([message])

    assert exc.value.status_code == 400
