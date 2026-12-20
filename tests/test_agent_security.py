import unittest

from agent_security import authorize_channel_sender, authorize_tool, normalize_tool_policy


class AgentToolPolicyTests(unittest.TestCase):
    def test_default_policy_denies_everything(self):
        self.assertEqual(authorize_tool({}, "get_current_time")["status"], "denied")

    def test_only_explicitly_allowlisted_tool_is_allowed(self):
        policy = {"default": "deny", "allowed_tools": ["get_current_time"]}
        self.assertTrue(authorize_tool(policy, "get_current_time")["allowed"])
        self.assertFalse(authorize_tool(policy, "open_android_app")["allowed"])

    def test_sensitive_tool_waits_for_explicit_approval(self):
        policy = {
            "default": "deny",
            "allowed_tools": ["open_android_app"],
            "approval_required_tools": ["open_android_app"],
        }
        self.assertEqual(authorize_tool(policy, "open_android_app")["status"], "pending_approval")
        self.assertTrue(authorize_tool(policy, "open_android_app", True)["allowed"])

    def test_invalid_policy_and_wildcards_are_rejected(self):
        with self.assertRaises(ValueError):
            normalize_tool_policy({"default": "allow", "allowed_tools": ["*"]})
        self.assertFalse(authorize_tool({"default": "allow"}, "get_current_time")["allowed"])

    def test_approval_list_must_be_subset_of_allowlist(self):
        with self.assertRaises(ValueError):
            normalize_tool_policy({
                "default": "deny", "allowed_tools": [],
                "approval_required_tools": ["delete_note"],
            })


class AgentChannelAuthorizationTests(unittest.TestCase):
    def test_requires_enabled_exact_chat_and_allowlisted_sender(self):
        config = {"enabled": True, "chat_id": "42", "allowed_user_ids": ["9"]}
        self.assertTrue(authorize_channel_sender(config, "42", "9"))
        self.assertFalse(authorize_channel_sender(config, "43", "9"))
        self.assertFalse(authorize_channel_sender(config, "42", "10"))

    def test_missing_sender_allowlist_is_denied(self):
        self.assertFalse(authorize_channel_sender(
            {"enabled": True, "chat_id": "42"}, "42", "9"
        ))

    def test_disabled_or_unbound_channel_is_denied(self):
        self.assertFalse(authorize_channel_sender(
            {"enabled": False, "chat_id": "42", "allowed_user_ids": ["9"]}, "42", "9"
        ))
        self.assertFalse(authorize_channel_sender(
            {"enabled": True, "allowed_user_ids": ["9"]}, "42", "9"
        ))


if __name__ == "__main__":
    unittest.main()
