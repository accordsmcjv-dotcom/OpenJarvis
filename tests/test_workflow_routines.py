import datetime
import json
import tempfile
import unittest
from unittest.mock import patch

from workflow_routines import WorkflowStore, _is_due, run_workflow, handle_workflow_request


class FakeAgentStore:
    def __init__(self):
        self.agents = {"a" * 32: {"id": "a" * 32}}
        self.tasks = []

    def get_agent(self, agent_id):
        return self.agents.get(agent_id)

    def create_task(self, agent_id, prompt):
        task = {"id": str(len(self.tasks) + 1), "agent_id": agent_id, "description": prompt}
        self.tasks.append(task)
        return task


class WorkflowRoutineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = WorkflowStore(self.temp.name)
        self.agent_store = FakeAgentStore()

    def tearDown(self):
        self.temp.cleanup()

    def create(self, **changes):
        values = {"name": "सकाळची दिनचर्या", "agent_id": "a" * 32,
                  "steps": ["आजची कामे तपासा", "कामांचा प्राधान्यक्रम तयार करा"]}
        values.update(changes)
        return self.store.create(**values)

    def test_create_persists_routine_and_steps(self):
        routine = self.create()
        restored = WorkflowStore(self.temp.name).get(routine["id"])
        self.assertEqual(restored["steps"], ["आजची कामे तपासा", "कामांचा प्राधान्यक्रम तयार करा"])
        self.assertTrue(restored["enabled"])

    def test_rejects_invalid_agent_steps_and_schedule(self):
        with self.assertRaises(ValueError):
            self.create(agent_id="bad")
        with self.assertRaises(ValueError):
            self.create(steps=[])
        with self.assertRaises(ValueError):
            self.create(steps=["x" * 5001])
        with self.assertRaises(ValueError):
            self.create(schedule_type="daily", schedule_value="9am")

    def test_update_pause_resume_and_delete(self):
        routine = self.create()
        paused = self.store.update(routine["id"], {"enabled": False})
        self.assertFalse(paused["enabled"])
        self.assertEqual(paused["status"], "paused")
        resumed = self.store.update(routine["id"], {"enabled": True})
        self.assertTrue(resumed["enabled"])
        self.assertTrue(self.store.delete(routine["id"]))
        self.assertIsNone(self.store.get(routine["id"]))

    def test_daily_and_weekly_schedule_match_local_time(self):
        moment = datetime.datetime(2026, 12, 21, 9, 15).astimezone()
        stamp = moment.timestamp()
        daily = {"enabled": True, "status": "idle", "schedule_type": "daily",
                 "schedule_value": "09:15"}
        weekly = {"enabled": True, "status": "idle", "schedule_type": "weekly",
                  "schedule_value": str(moment.isoweekday()) + "@09:15"}
        self.assertTrue(_is_due(daily, stamp))
        self.assertTrue(_is_due(weekly, stamp))
        self.assertFalse(_is_due({**daily, "enabled": False}, stamp))

    def test_interval_schedule_requires_elapsed_seconds(self):
        now = 10000
        routine = {"enabled": True, "status": "idle", "schedule_type": "interval",
                   "schedule_value": "60", "created_at": now - 61, "last_run_at": None}
        self.assertTrue(_is_due(routine, now))
        self.assertFalse(_is_due({**routine, "created_at": now - 20}, now))

    def test_run_executes_steps_in_order_and_records_history(self):
        routine = self.create()
        calls = []
        def execute(store, agent_id, prompt, task_id=None, source="manual"):
            calls.append((agent_id, prompt, source))
            return {"answer": "पूर्ण: " + prompt}
        result = run_workflow(self.store, routine["id"], self.agent_store, execute)
        self.assertEqual(result["status"], "completed")
        self.assertEqual([call[1] for call in calls], routine["steps"])
        self.assertEqual(len(self.store.history(routine["id"])), 1)
        self.assertEqual(len(self.store.history(routine["id"])[0]["steps"]), 2)
        self.assertEqual(self.store.get(routine["id"])["status"], "idle")

    def test_failed_step_marks_run_and_routine_failed(self):
        routine = self.create()
        def fail(*args, **kwargs):
            raise RuntimeError("Gemini unavailable")
        with self.assertRaises(RuntimeError):
            run_workflow(self.store, routine["id"], self.agent_store, fail)
        self.assertEqual(self.store.history(routine["id"])[0]["status"], "failed")
        self.assertEqual(self.store.get(routine["id"])["status"], "error")

    def test_crud_and_run_routes(self):
        routine = self.create()
        class Handler:
            def __init__(self, path, body=None):
                import io
                raw = json.dumps(body or {}).encode()
                self.path = path
                self.headers = {"Content-Length": str(len(raw))}
                self.rfile = io.BytesIO(raw)
                self.status = None
                self.payload = None
            def send_json(self, status, payload):
                self.status, self.payload = status, payload
        handler = Handler("/v1/workflows")
        self.assertTrue(handle_workflow_request(handler, "GET", self.temp.name,
                                                self.agent_store, lambda *a, **k: {"answer": "ok"}))
        self.assertEqual(handler.payload["workflows"][0]["id"], routine["id"])


if __name__ == "__main__":
    unittest.main()
