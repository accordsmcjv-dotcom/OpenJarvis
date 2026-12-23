"""Default-deny authorization helpers for managed-agent tools and channels.

This module only evaluates policy. It never executes a tool or sends a message.
"""
import re

_DEFAULT_POLICY = {
    "default": "deny",
    "allowed_tools": [],
    "approval_required_tools": [],
}
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def normalize_tool_policy(value):
    """Validate and normalize an agent's explicit tool allowlist."""
    if not isinstance(value, dict):
        raise ValueError("Tool policy must be an object")
    default = value.get("default", "deny")
    if default != "deny":
        raise ValueError("Tool policy default must remain deny")

    allowed = value.get("allowed_tools", [])
    approvals = value.get("approval_required_tools", [])
    if not isinstance(allowed, list) or not isinstance(approvals, list):
        raise ValueError("Tool lists must be arrays")
    if len(allowed) > 100 or len(approvals) > 100:
        raise ValueError("Tool policy contains too many entries")

    def clean(items):
        result = []
        for item in items:
            if not isinstance(item, str) or not _TOOL_NAME.fullmatch(item):
                raise ValueError("Invalid tool name in policy")
            if item not in result:
                result.append(item)
        return result

    allowed = clean(allowed)
    approvals = clean(approvals)
    if not set(approvals).issubset(set(allowed)):
        raise ValueError("Approval-required tools must also be explicitly allowed")
    return {
        "default": "deny",
        "allowed_tools": allowed,
        "approval_required_tools": approvals,
    }


def authorize_tool(policy, tool_name, approval_granted=False):
    """Return a decision; unknown or unconfigured tools are always denied."""
    try:
        normalized = normalize_tool_policy(policy or _DEFAULT_POLICY)
    except ValueError:
        return {"allowed": False, "status": "denied", "reason": "invalid_policy"}
    if not isinstance(tool_name, str) or tool_name not in normalized["allowed_tools"]:
        return {"allowed": False, "status": "denied", "reason": "not_allowlisted"}
    if tool_name in normalized["approval_required_tools"] and approval_granted is not True:
        return {"allowed": False, "status": "pending_approval", "reason": "user_approval_required"}
    return {"allowed": True, "status": "allowed", "reason": "explicitly_allowlisted"}


def authorize_channel_sender(config, chat_id, sender_id):
    """Require an enabled binding, exact chat, and explicit sender allowlist."""
    if not isinstance(config, dict) or config.get("enabled") is not True:
        return False
    configured_chat = str(config.get("chat_id", "")).strip()
    if not configured_chat or configured_chat != str(chat_id).strip():
        return False
    allowed_ids = config.get("allowed_user_ids")
    if not isinstance(allowed_ids, list) or not allowed_ids:
        return False
    sender = str(sender_id).strip()
    return bool(sender) and sender in {str(item).strip() for item in allowed_ids if str(item).strip()}
