"""Runtime CRUD integration tests for Site Management API (desktop and Android mirrors)."""
import importlib.util
import json
import os
import sys
import tempfile
import threading
import types
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The Site Management routes do not use these optional integrations. Stubs keep
# this focused API test independent from model/provider packages in CI.
tools_engine = types.ModuleType("tools_engine")
tools_engine.execute_tool = lambda *args, **kwargs: None
tools_engine.get_available_tools = lambda *args, **kwargs: []
sys.modules.setdefault("tools_engine", tools_engine)
managed_agents = types.ModuleType("managed_agents")
managed_agents.handle_managed_agent_request = lambda *args, **kwargs: None
managed_agents.start_scheduler = lambda *args, **kwargs: None
sys.modules.setdefault("managed_agents", managed_agents)
httpx = types.ModuleType("httpx")
httpx.post = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("httpx is not used in this test"))
sys.modules.setdefault("httpx", httpx)


def load_api_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


API_MODULES = [
    ("desktop", ROOT / "api_server.py"),
    ("android", ROOT / "frontend/android/app/src/main/python/api_server.py"),
]


class SiteManagementCrudTests(unittest.TestCase):
    def exercise_api(self, label, path):
        module = load_api_module("site_api_" + label, path)
        with tempfile.TemporaryDirectory() as data_dir:
            module.BASE_DIR = data_dir
            module.SITE_REGISTER_FILE = os.path.join(data_dir, "sites.json")
            module.SITE_VISITS_FILE = os.path.join(data_dir, "site_visits.json")
            visit_records = [{"id": "visit-keep", "site": "Unrelated Site", "observations": "preserve"}]
            with open(module.SITE_VISITS_FILE, "w", encoding="utf-8") as saved:
                json.dump(visit_records, saved)
            self.assertEqual(os.path.commonpath([data_dir, module.SITE_REGISTER_FILE]), data_dir)
            server = ThreadingHTTPServer(("127.0.0.1", 0), module.JarvisAPI)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = "http://127.0.0.1:%s" % server.server_address[1]

            def request(method, route, payload=None):
                body = None if payload is None else json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    base + route, data=body, method=method,
                    headers={"Content-Type": "application/json"} if body is not None else {},
                )
                try:
                    with urllib.request.urlopen(req, timeout=5) as response:
                        return response.status, json.loads(response.read().decode("utf-8"))
                except urllib.error.HTTPError as error:
                    return error.code, json.loads(error.read().decode("utf-8"))

            site = {
                "name": "CI Test Site", "client": "SHIVAM QA",
                "location": "Gadhinglaj", "phone": "0000000000",
                "status": "active", "startDate": "2026-12-01",
                "targetDate": "2027-01-01", "notes": "CRUD integration check",
            }
            try:
                status, data = request("GET", "/v1/sites")
                self.assertEqual(status, 200, label)
                self.assertEqual(data["sites"], [], label)

                status, data = request("POST", "/v1/sites", site)
                self.assertEqual(status, 201, "%s: %s" % (label, data))
                created = data["site"]
                self.assertTrue(created["id"], label)
                site_id = created["id"]

                status, data = request("GET", "/v1/sites?q=Gadhinglaj")
                self.assertEqual(status, 200, label)
                self.assertEqual([item["id"] for item in data["sites"]], [site_id], label)

                updated_input = dict(site, name="Updated CI Site", status="on-hold")
                status, data = request("PUT", "/v1/sites/" + site_id, updated_input)
                self.assertEqual(status, 200, "%s: %s" % (label, data))
                self.assertEqual(data["site"]["name"], "Updated CI Site", label)
                self.assertEqual(data["site"]["status"], "on-hold", label)

                status, data = request("POST", "/v1/sites", dict(site, name=""))
                self.assertEqual(status, 400, label)
                status, data = request("POST", "/v1/sites", dict(site, notes="x" * 4001))
                self.assertEqual(status, 400, label)

                status, data = request("PUT", "/v1/sites/" + site_id, dict(site, startDate="not-a-date"))
                self.assertEqual(status, 400, label)
                status, data = request("PUT", "/v1/sites/" + site_id, dict(site, status="unknown"))
                self.assertEqual(status, 400, label)
                status, data = request("PUT", "/v1/sites/not-a-uuid", site)
                self.assertEqual(status, 404, label)

                second_status, second_data = request("POST", "/v1/sites", dict(site, name="Second CI Site"))
                self.assertEqual(second_status, 201, label)
                second_id = second_data["site"]["id"]

                status, data = request("DELETE", "/v1/sites/" + site_id)
                self.assertEqual(status, 200, label)
                self.assertTrue(data["success"], label)

                status, data = request("GET", "/v1/sites")
                self.assertEqual(status, 200, label)
                self.assertEqual([item["id"] for item in data["sites"]], [second_id], label)

                status, data = request("DELETE", "/v1/sites/not-a-uuid")
                self.assertEqual(status, 404, label)
                status, data = request("DELETE", "/v1/sites/" + second_id)
                self.assertEqual(status, 200, label)

                status, data = request("GET", "/v1/sites")
                self.assertEqual(status, 200, label)
                self.assertEqual(data["sites"], [], label)

                with open(module.SITE_REGISTER_FILE, encoding="utf-8") as saved:
                    self.assertEqual(json.load(saved), [], label)
                with open(module.SITE_VISITS_FILE, encoding="utf-8") as saved:
                    self.assertEqual(json.load(saved), visit_records, label)
                self.assertFalse(os.path.exists(module.SITE_REGISTER_FILE + ".tmp"), label)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

    def test_site_management_crud_on_desktop_and_android_servers(self):
        for label, path in API_MODULES:
            with self.subTest(server=label):
                self.exercise_api(label, path)


if __name__ == "__main__":
    unittest.main()
