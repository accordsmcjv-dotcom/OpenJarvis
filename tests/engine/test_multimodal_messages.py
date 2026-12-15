"""Tests for OpenAI-compatible multimodal message serialization."""

from openjarvis.core.types import Message, Role
from openjarvis.engine._base import messages_to_openai_dicts


def test_messages_to_openai_dicts_serializes_images_as_image_url_parts():
    message = Message(
        role=Role.USER,
        content="Read this screenshot",
        images=["aGVsbG8="],
        metadata={"image_mime_types": ["image/jpeg"]},
    )

    result = messages_to_openai_dicts([message])

    assert result == [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Read this screenshot"},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": "data:image/jpeg;base64,aGVsbG8=",
                        "detail": "high",
                    },
                },
            ],
        }
    ]


def test_messages_to_openai_dicts_keeps_plain_text_messages_unchanged():
    message = Message(role=Role.USER, content="Hello")

    assert messages_to_openai_dicts([message]) == [{"role": "user", "content": "Hello"}]
