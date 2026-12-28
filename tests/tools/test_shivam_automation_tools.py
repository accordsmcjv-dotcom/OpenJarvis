"""Tests for explicit-approval automation tools."""

from unittest.mock import Mock, patch

from openjarvis.tools.home_assistant_tv import (
    HomeAssistantTvTool,
    _private_home_assistant_url,
)
from openjarvis.tools.zapier import ZapierWebhookTool, _valid_zapier_hook


def test_zapier_hook_validation_and_confirmation_gate(monkeypatch):
    assert _valid_zapier_hook("https://hooks.zapier.com/hooks/catch/123/abc/")
    assert not _valid_zapier_hook(
        "https://hooks.zapier.com.evil.test/hooks/catch/123/abc/"
    )  # noqa: E501
    assert not _valid_zapier_hook("http://hooks.zapier.com/hooks/catch/123/abc/")
    assert ZapierWebhookTool().spec.requires_confirmation is True
    monkeypatch.setenv(
        "SHIVAM_ZAPIER_WEBHOOK_URL", "https://hooks.zapier.com/hooks/catch/123/abc/"
    )  # noqa: E501
    response = Mock(status_code=200)
    with patch("openjarvis.tools.zapier.httpx.post", return_value=response) as post:
        result = ZapierWebhookTool().execute(event="task.done", data={"id": "1"})
    assert result.success
    assert post.call_args.kwargs["json"] == {"event": "task.done", "data": {"id": "1"}}


def test_home_assistant_url_and_actions_are_lan_bounded(monkeypatch):
    assert _private_home_assistant_url("http://192.168.1.20:8123")
    assert not _private_home_assistant_url("https://example.com:8123")
    assert not _private_home_assistant_url("http://127.0.0.1:8123")
    assert not _private_home_assistant_url("http://192.168.1.20:9000")
    tool = HomeAssistantTvTool()
    assert tool.spec.requires_confirmation is True
    monkeypatch.setenv("SHIVAM_HOME_ASSISTANT_URL", "http://192.168.1.20:8123")
    monkeypatch.setenv("SHIVAM_HOME_ASSISTANT_TOKEN", "test-token")
    response = Mock(status_code=200)
    with patch(
        "openjarvis.tools.home_assistant_tv.httpx.post", return_value=response
    ) as post:  # noqa: E501
        result = tool.execute(
            action="set_volume", entity_id="media_player.living_room", volume=0.5
        )  # noqa: E501
    assert result.success
    assert post.call_args.kwargs["json"] == {
        "entity_id": "media_player.living_room",
        "volume_level": 0.5,
    }  # noqa: E501
    assert not tool.execute(
        action="set_volume", entity_id="media_player.living_room", volume=2
    ).success  # noqa: E501
    assert post.call_args.kwargs["json"] == {"entity_id": "media_player.living_room", "volume_level": 0.5}  # noqa: E501
    assert not tool.execute(action="set_volume", entity_id="media_player.living_room", volume=2).success  # noqa: E501
