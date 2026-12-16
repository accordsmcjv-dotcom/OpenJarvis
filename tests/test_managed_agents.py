import json
import tempfile
import unittest

from managed_agents import AgentStore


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

    def test_delete_agent_removes_its_task_history(self):
        agent = self.store.create_agent("Agent")
        self.store.create_task(agent["id"], "Task")
        self.assertTrue(self.store.delete_agent(agent["id"]))
        self.assertIsNone(self.store.get_agent(agent["id"]))
        self.assertEqual(self.store.list_agents(), [])


if __name__ == "__main__":
    unittest.main()
