import sys
from pathlib import Path

PYTHON_SOURCE = (
    Path(__file__).resolve().parents[1]
    / "frontend"
    / "android"
    / "app"
    / "src"
    / "main"
    / "python"
)
sys.path.insert(0, str(PYTHON_SOURCE))

from agent_security import (  # noqa: E402
    authorize_channel_sender,
    authorize_tool,
    normalize_tool_policy,
)


def test_policy_denies_by_default_and_honors_approval():
    assert authorize_tool({}, "open_android_app")["status"] == "denied"
    policy = normalize_tool_policy(
        {
            "default": "deny",
            "allowed_tools": ["open_android_app"],
            "approval_required_tools": ["open_android_app"],
        }
    )
    assert authorize_tool(policy, "open_android_app")["status"] == "pending_approval"
    assert authorize_tool(policy, "open_android_app", True)["allowed"]


def test_policy_rejects_allow_default_and_wildcard():
    invalid_policies = (
        {"default": "allow", "allowed_tools": ["x"]},
        {"default": "deny", "allowed_tools": ["*"]},
    )
    for policy in invalid_policies:
        try:
            normalize_tool_policy(policy)
        except ValueError:
            pass
        else:
            raise AssertionError("unsafe policy accepted")


def test_telegram_sender_requires_exact_chat_and_allowlist():
    config = {"enabled": True, "chat_id": "123", "allowed_user_ids": ["456"]}
    assert authorize_channel_sender(config, "123", "456")
    assert not authorize_channel_sender(config, "123", "789")
    assert not authorize_channel_sender(config, "999", "456")
