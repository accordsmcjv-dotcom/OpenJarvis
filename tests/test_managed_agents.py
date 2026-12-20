import datetime
import io
import json
import tempfile
import unittest
from unittest.mock import patch

import managed_agents
from managed_agents import AgentStore


class FakeHandler:
    def __init__(self, path, method="GET", body=None):
        self.path = path
        self.headers = {"Content-Length": str(len(body or b""))}
        self.rfile = io.BytesIO(body or b"")
        self.status = None
        self.payload = None
        self.wfile = io.BytesIO()

    def send_json(self, status, payload):
        self.status = status
        self.payload = payload

    def send_cors_headers(self):
        pass


class AgentStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = AgentStore(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_create_and_reload_agent(self):
        agent = self.store.create_agent("मराठी सहाय्यक", config={"schedule_type": "manual"})
        self.assertEqual(agent["status"], "idle")
        self.assertEqual(AgentStore(self.temp.name).get_agent(agent["id"])["name"], "मराठी सहाय्यक")
        with open(self.store.path, encoding="utf-8") as stream:
            persisted = json.load(stream)
        self.assertEqual(persisted["agents"][0]["id"], agent["id"])

    def test_agent_template_id_is_persisted(self):
        agent = self.store.create_agent("Research", config={}, template_id="research-monitor")
        self.assertEqual(self.store.get_agent(agent["id"])["template_id"], "research-monitor")

    def test_templates_endpoint_returns_built_in_templates(self):
        handler = FakeHandler("/v1/templates")
        self.assertTrue(managed_agents.handle_managed_agent_request(handler, "GET"))
        ids = {item["id"] for item in handler.payload["templates"]}
        self.assertIn("daily-briefing", ids)
        self.assertIn("research-monitor", ids)

    def test_channel_binding_create_and_delete(self):
        agent = self.store.create_agent("Agent")
        body = json.dumps({"channel_type": "sendblue", "config": {"enabled": True}}).encode()
        handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/channels", "POST", body)
        with patch("managed_agents.AgentStore", return_value=self.store):
            managed_agents.handle_managed_agent_request(handler, "POST")
        binding_id = handler.payload["id"]
        self.assertEqual(len(self.store.list_records("channels", agent["id"])), 1)
        delete_handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/channels/{binding_id}", "DELETE")
        with patch("managed_agents.AgentStore", return_value=self.store):
            managed_agents.handle_managed_agent_request(delete_handler, "DELETE")
        self.assertTrue(delete_handler.payload["success"])
        self.assertEqual(self.store.list_records("channels", agent["id"]), [])

    def test_tool_policy_endpoint_defaults_to_deny_and_persists_allowlist(self):
        agent = self.store.create_agent("Policy Agent")
        get_handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/tool-policy")
        with patch("managed_agents.AgentStore", return_value=self.store):
            managed_agents.handle_managed_agent_request(get_handler, "GET")
        self.assertEqual(get_handler.payload["policy"]["default"], "deny")
        self.assertEqual(get_handler.payload["policy"]["allowed_tools"], [])

        body = json.dumps({"policy": {
            "default": "deny",
            "allowed_tools": ["get_current_time", "open_android_app"],
            "approval_required_tools": ["open_android_app"],
        }}).encode()
        patch_handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/tool-policy", "PATCH", body)
        with patch("managed_agents.AgentStore", return_value=self.store):
            managed_agents.handle_managed_agent_request(patch_handler, "PATCH")
        self.assertEqual(patch_handler.status, 200)
        self.assertEqual(
            self.store.get_agent(agent["id"])["config"]["tool_policy"]["approval_required_tools"],
            ["open_android_app"],
        )

    def test_tool_policy_endpoint_rejects_allow_by_default_and_invalid_tool_names(self):
        agent = self.store.create_agent("Policy Agent")
        for policy in (
            {"default": "allow", "allowed_tools": ["get_current_time"], "approval_required_tools": []},
            {"default": "deny", "allowed_tools": ["*"], "approval_required_tools": []},
            {"default": "deny", "allowed_tools": [], "approval_required_tools": ["delete_note"]},
        ):
            body = json.dumps({"policy": policy}).encode()
            handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/tool-policy", "PATCH", body)
            with patch("managed_agents.AgentStore", return_value=self.store):
                managed_agents.handle_managed_agent_request(handler, "PATCH")
            self.assertEqual(handler.status, 400)

    def test_telegram_message_without_sender_allowlist_is_ignored(self):
        agent = self.store.create_agent("Telegram Agent")
        self.store.add_record("channels", {
            "id": "channel1", "agent_id": agent["id"], "channel_type": "telegram",
            "config": {"enabled": True, "chat_id": "42", "allowed_user_ids": ["9"]}
        })
        with patch("managed_agents.AgentStore", return_value=self.store), \
             patch("managed_agents._execute_agent") as execute, \
             patch("managed_agents.telegram_send_message") as send:
            managed_agents._process_telegram_message(self.temp.name, {
                "chat": {"id": 42}, "from": {"id": 9, "is_bot": False}, "text": "नमस्कार"
            })
        execute.assert_not_called()
        send.assert_not_called()
        self.assertEqual(self.store.list_records("messages", agent["id"], 10), [])

    def test_update_agent_preserves_unmodified_fields(self):
        agent = self.store.create_agent("Agent")
        updated = self.store.update_agent(agent["id"], {"name": "Updated"})
        self.assertEqual(updated["name"], "Updated")
        self.assertEqual(updated["agent_type"], "assistant")

    def test_pause_and_resume_status_are_persisted(self):
        agent = self.store.create_agent("Agent")
        self.assertEqual(self.store.set_status(agent["id"], "paused")["status"], "paused")
        self.assertEqual(self.store.set_status(agent["id"], "idle")["status"], "idle")

    def test_task_history_is_persistent_and_scoped(self):
        first = self.store.create_agent("First")
        second = self.store.create_agent("Second")
        task = self.store.create_task(first["id"], "पहिले काम")
        self.assertEqual(task["status"], "pending")
        self.assertEqual(AgentStore(self.temp.name).list_tasks(first["id"]), [task])
        self.assertEqual(self.store.list_tasks(second["id"]), [])

    def test_task_rejects_empty_or_oversized_description(self):
        agent = self.store.create_agent("Agent")
        for description in (" ", "x" * 5001):
            with self.assertRaises(ValueError):
                self.store.create_task(agent["id"], description)

    def test_delete_agent_removes_related_history(self):
        agent = self.store.create_agent("Agent")
        task = self.store.create_task(agent["id"], "Task")
        self.store.add_record("messages", {"id": "m1", "agent_id": agent["id"]})
        self.store.add_record("traces", {"id": "t1", "agent_id": agent["id"]})
        self.assertTrue(self.store.delete_agent(agent["id"]))
        self.assertIsNone(self.store.get_agent(agent["id"]))
        self.assertEqual(self.store.list_agents(), [])
        self.assertIsNone(self.store.list_tasks(agent["id"]))

    @patch("managed_agents._gemini_generate", return_value=("काम पूर्ण झाले", {"totalTokenCount": 18}, "gemini-2.5-flash"))
    def test_agent_run_persists_result_trace_and_token_usage(self, _mock):
        agent = self.store.create_agent("Agent", config={"instruction": "काम करा"})
        task = self.store.create_task(agent["id"], "नमुना काम")
        result = managed_agents._execute_agent(self.store, agent["id"], task["description"], task["id"])
        saved_task = self.store.list_tasks(agent["id"])[0]
        saved_agent = self.store.get_agent(agent["id"])
        traces = self.store.list_records("traces", agent["id"])
        self.assertEqual(result["answer"], "काम पूर्ण झाले")
        self.assertEqual(saved_task["status"], "completed")
        self.assertEqual(saved_task["result"], "काम पूर्ण झाले")
        self.assertEqual(saved_agent["status"], "idle")
        self.assertEqual(saved_agent["total_runs"], 1)
        self.assertEqual(saved_agent["total_tokens"], 18)
        self.assertEqual(traces[0]["outcome"], "success")

    @patch("managed_agents._gemini_generate", side_effect=RuntimeError("Gemini key missing"))
    def test_agent_run_failure_is_recorded_not_marked_success(self, _mock):
        agent = self.store.create_agent("Agent")
        task = self.store.create_task(agent["id"], "काम")
        with self.assertRaises(RuntimeError):
            managed_agents._execute_agent(self.store, agent["id"], "काम", task["id"])
        self.assertEqual(self.store.list_tasks(agent["id"])[0]["status"], "failed")
        self.assertEqual(self.store.get_agent(agent["id"])["status"], "error")
        self.assertEqual(self.store.list_records("traces", agent["id"])[0]["outcome"], "error")

    def test_paused_agent_is_not_changed_to_error(self):
        agent = self.store.create_agent("Agent")
        self.store.set_status(agent["id"], "paused")
        with self.assertRaises(RuntimeError):
            managed_agents._execute_agent(self.store, agent["id"], "काम")
        self.assertEqual(self.store.get_agent(agent["id"])["status"], "paused")

    def test_learning_compacts_completed_task_history(self):
        agent = self.store.create_agent("Agent", config={"learning_enabled": True})
        task = self.store.create_task(agent["id"], "नमुना काम")
        self.store.update_task(task["id"], {"status": "completed", "result": "काम पूर्ण"})
        handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/learning/run", "POST")
        with patch("managed_agents.AgentStore", return_value=self.store):
            self.assertTrue(managed_agents.handle_managed_agent_request(handler, "POST"))
        self.assertEqual(handler.status, 200)
        self.assertIn("नमुना काम", self.store.get_agent(agent["id"])["summary_memory"])
        self.assertEqual(len(self.store.list_records("learning_log", agent["id"])), 1)

    def test_learning_requires_enabled_flag_and_completed_history(self):
        agent = self.store.create_agent("Agent")
        handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/learning/run", "POST")
        with patch("managed_agents.AgentStore", return_value=self.store):
            managed_agents.handle_managed_agent_request(handler, "POST")
        self.assertEqual(handler.status, 409)

    def test_gemini_key_is_loaded_from_local_credentials_without_exposing_it(self):
        path = self.store.directory + "/tool_credentials.json"
        with open(path, "w", encoding="utf-8") as stream:
            json.dump({"gemini": {"GEMINI_API_KEY": "test-secret"}}, stream)
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            self.assertEqual(managed_agents._gemini_api_key(self.store.directory), "test-secret")

    def test_scheduler_supports_daily_cron_and_interval(self):
        local = datetime.datetime(2026, 12, 16, 9, 0).astimezone()
        daily = {"config": {"schedule_type": "daily", "schedule_value": "0 9 * * *"},
                 "status": "idle", "created_at": local.timestamp() - 86400}
        self.assertTrue(managed_agents._schedule_due(daily, local.timestamp()))
        interval = {"config": {"schedule_type": "interval", "schedule_value": "60"},
                    "status": "idle", "created_at": local.timestamp() - 120}
        self.assertTrue(managed_agents._schedule_due(interval, local.timestamp()))

    def test_run_endpoint_executes_pending_task_and_returns_answer(self):
        agent = self.store.create_agent("Agent", config={"instruction": "काम करा"})
        task = self.store.create_task(agent["id"], "चाचणी काम")
        handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/run", "POST")
        result = {"answer": "पूर्ण", "trace": {"outcome": "success"}}
        with patch("managed_agents.AgentStore", return_value=self.store), patch("managed_agents._execute_agent", return_value=result):
            managed_agents.handle_managed_agent_request(handler, "POST")
        self.assertEqual(handler.status, 200)
        self.assertEqual(handler.payload["answer"], "पूर्ण")

    def test_recovery_requeues_latest_failed_task(self):
        agent = self.store.create_agent("Agent")
        task = self.store.create_task(agent["id"], "पुन्हा करा")
        self.store.update_task(task["id"], {"status": "failed", "error": "temporary"})
        handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/recover", "POST")
        with patch("managed_agents.AgentStore", return_value=self.store):
            managed_agents.handle_managed_agent_request(handler, "POST")
        self.assertTrue(handler.payload["recovered"])
        self.assertEqual(self.store.list_tasks(agent["id"])[0]["status"], "pending")
        self.assertEqual(self.store.get_agent(agent["id"])["status"], "idle")

    def test_messages_endpoint_runs_and_persists_both_sides(self):
        agent = self.store.create_agent("Agent")
        body = json.dumps({"content": "नमस्कार", "mode": "immediate", "stream": False}).encode()
        handler = FakeHandler(f"/v1/managed-agents/{agent['id']}/messages", "POST", body)
        with patch("managed_agents.AgentStore", return_value=self.store), patch("managed_agents._execute_agent", return_value={"answer": "नमस्कार!", "usage": {}, "trace": {}}):
            managed_agents.handle_managed_agent_request(handler, "POST")
        self.assertEqual(handler.status, 200)
        self.assertEqual(handler.payload["content"], "नमस्कार!")
        messages = self.store.list_records("messages", agent["id"], 10)
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["direction"], "agent_to_user")
        self.assertEqual(messages[1]["direction"], "user_to_agent")


    def test_telegram_inbound_message_runs_bound_agent_and_delivers_reply(self):
        agent = self.store.create_agent("Telegram Agent")
        self.store.add_record("channels", {
            "id": "channel1", "agent_id": agent["id"], "channel_type": "telegram",
            "config": {"enabled": True, "chat_id": "42", "allowed_user_ids": ["9"]}
        })
        with patch("managed_agents.AgentStore", return_value=self.store), \
             patch("managed_agents._execute_agent", return_value={"answer": "नमस्कार", "usage": {}, "trace": {}}), \
             patch("managed_agents.telegram_send_message") as send:
            managed_agents._process_telegram_message(self.temp.name, {
                "chat": {"id": 42}, "from": {"id": 9, "is_bot": False}, "text": "नमस्कार SHIVAM"
            })
        send.assert_called_once_with(self.temp.name, "42", "नमस्कार")
        records = self.store.list_records("messages", agent["id"], 10)
        self.assertEqual({item["status"] for item in records}, {"delivered", "sent"})
        self.assertTrue(all(item["channel"] == "telegram" for item in records))

    def test_telegram_delivery_failure_is_recorded_as_failed(self):
        agent = self.store.create_agent("Telegram Agent")
        self.store.add_record("channels", {
            "id": "channel1", "agent_id": agent["id"], "channel_type": "telegram",
            "config": {"enabled": True, "chat_id": "42"}
        })
        with patch("managed_agents.AgentStore", return_value=self.store), \
             patch("managed_agents._execute_agent", return_value={"answer": "नमस्कार", "usage": {}, "trace": {}}), \
             patch("managed_agents.telegram_send_message", side_effect=RuntimeError("network unavailable")):
            managed_agents._process_telegram_message(self.temp.name, {
                "chat": {"id": 42}, "from": {"id": 9, "is_bot": False}, "text": "नमस्कार SHIVAM"
            })
        records = self.store.list_records("messages", agent["id"], 10)
        outbound = next(item for item in records if item["direction"] == "agent_to_user")
        self.assertEqual(outbound["status"], "failed")
        self.assertNotIn("network unavailable", outbound.get("error", ""))


if __name__ == "__main__":
    unittest.main()
