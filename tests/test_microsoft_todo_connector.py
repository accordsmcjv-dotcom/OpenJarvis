import unittest
from unittest.mock import Mock, patch
import service_connectors


class MicrosoftTodoConnectorTests(unittest.TestCase):
    def setUp(self):
        self.credentials = patch("service_connectors._credentials",
            return_value={"microsoft_todo": {"access_token": "test-token"}})
        self.credentials.start()
        self.addCleanup(self.credentials.stop)

    @staticmethod
    def response(payload, status=200):
        item = Mock(status_code=status)
        item.json.return_value = payload
        return item

    @patch("httpx.get")
    def test_lists_tasks_and_filters_titles(self, get):
        get.side_effect = [
            self.response({"value": [{"id": "list 1", "displayName": "Personal"}]}),
            self.response({"value": [
                {"id": "task-1", "title": "Pay electricity bill", "status": "notStarted",
                 "importance": "high", "dueDateTime": {"dateTime": "2026-12-22T00:00:00Z"},
                 "body": {"content": "Before evening"}},
                {"id": "task-2", "title": "Buy groceries", "status": "completed"}
            ]})
        ]
        result = service_connectors.list_microsoft_todo_tasks("unused", 20, "electricity")
        self.assertTrue(result["success"])
        self.assertEqual(len(result["tasks"]), 1)
        self.assertEqual(result["tasks"][0]["title"], "Pay electricity bill")
        self.assertEqual(result["tasks"][0]["list_name"], "Personal")
        self.assertEqual(get.call_args_list[1].args[0],
                         "https://graph.microsoft.com/v1.0/me/todo/lists/list%201/tasks")
        self.assertFalse(get.call_args_list[1].kwargs["follow_redirects"])

    @patch("httpx.get")
    def test_follows_valid_task_pagination(self, get):
        first = "https://graph.microsoft.com/v1.0/me/todo/lists/L/tasks?$skiptoken=next"
        get.side_effect = [
            self.response({"value": [{"id": "L", "displayName": "List"}]}),
            self.response({"value": [{"id": "a", "title": "First"}], "@odata.nextLink": first}),
            self.response({"value": [{"id": "b", "title": "Second"}]})
        ]
        result = service_connectors.list_microsoft_todo_tasks("unused", 10)
        self.assertEqual([x["id"] for x in result["tasks"]], ["a", "b"])
        self.assertEqual(get.call_args_list[2].args[0], first)

    @patch("httpx.get")
    def test_rejects_untrusted_pagination_host(self, get):
        get.side_effect = [
            self.response({"value": [{"id": "L"}]}),
            self.response({"value": [], "@odata.nextLink":
                "https://attacker.example/steal?token=1"})
        ]
        result = service_connectors.list_microsoft_todo_tasks("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)
        self.assertNotIn("test-token", repr(result))

    @patch("httpx.get")
    def test_handles_network_and_malformed_json(self, get):
        import httpx
        get.side_effect = httpx.ConnectError("offline")
        result = service_connectors.list_microsoft_todo_tasks("unused")
        self.assertFalse(result["success"])
        get.side_effect = [self.response({"value": [{"id": "L"}]}),
                           Mock(status_code=200, json=Mock(side_effect=ValueError("bad json")))]
        result = service_connectors.list_microsoft_todo_tasks("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("httpx.get")
    def test_rejects_wrong_payload_shape(self, get):
        get.return_value = self.response({"unexpected": []})
        result = service_connectors.list_microsoft_todo_tasks("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    def test_requires_authorized_account_and_validates_inputs(self):
        with patch("service_connectors._credentials", return_value={}):
            with self.assertRaises(RuntimeError):
                service_connectors.list_microsoft_todo_tasks("unused")
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                service_connectors.list_microsoft_todo_tasks("unused", size)
        with self.assertRaises(ValueError):
            service_connectors.list_microsoft_todo_tasks("unused", 10, "x" * 201)


if __name__ == "__main__":
    unittest.main()
