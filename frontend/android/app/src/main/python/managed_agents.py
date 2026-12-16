"""Persistent local storage and HTTP routes for SHIVAM managed agents.

This module deliberately stores agent definitions and task history locally. It
does not execute agents or claim that scheduled jobs have run.
"""
import datetime
import json
import os
import re
import tempfile
import threading
import uuid

_STORE_LOCK = threading.RLock()
_VALID_STATUSES = {"idle", "running", "paused", "error", "archived", "needs_attention", "budget_exceeded", "stalled"}


class AgentStore:
    def __init__(self, directory):
        self.path = os.path.join(directory, "managed_agents.json")

    def _read(self):
        try:
            with open(self.path, "r", encoding="utf-8") as stream:
                data = json.load(stream)
        except FileNotFoundError:
            data = {"agents": [], "tasks": []}
        if not isinstance(data, dict) or not isinstance(data.get("agents", []), list) or not isinstance(data.get("tasks", []), list):
            raise ValueError("managed_agents.json has an invalid structure")
        data.setdefault("agents", [])
        data.setdefault("tasks", [])
        return data

    def _write(self, data):
        directory = os.path.dirname(self.path)
        os.makedirs(directory, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(prefix=".managed_agents.", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            try:
                os.chmod(temp_path, 0o600)
            except OSError:
                pass
            os.replace(temp_path, self.path)
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def list_agents(self):
        with _STORE_LOCK:
            return list(self._read()["agents"])

    def get_agent(self, agent_id):
        with _STORE_LOCK:
            return next((a for a in self._read()["agents"] if a.get("id") == agent_id), None)

    def create_agent(self, name, agent_type="assistant", config=None):
        name = name.strip() if isinstance(name, str) else ""
        if not name or len(name) > 120:
            raise ValueError("Agent name must contain 1 to 120 characters")
        if not isinstance(config, dict):
            config = {}
        now = datetime.datetime.now(datetime.timezone.utc).timestamp()
        agent = {
            "id": uuid.uuid4().hex,
            "name": name,
            "agent_type": agent_type if isinstance(agent_type, str) and len(agent_type) <= 80 else "assistant",
            "config": config,
            "status": "idle",
            "summary_memory": "",
            "created_at": now,
            "updated_at": now,
            "total_runs": 0,
            "total_cost": 0.0,
            "total_tokens": 0,
            "learning_enabled": bool(config.get("learning_enabled", False)),
        }
        with _STORE_LOCK:
            data = self._read()
            data["agents"].append(agent)
            self._write(data)
        return agent

    def update_agent(self, agent_id, changes):
        if not isinstance(changes, dict):
            raise ValueError("Update body must be an object")
        with _STORE_LOCK:
            data = self._read()
            agent = next((a for a in data["agents"] if a.get("id") == agent_id), None)
            if agent is None:
                return None
            if "status" in changes:
                if changes["status"] not in _VALID_STATUSES:
                    raise ValueError("Invalid agent status")
                agent["status"] = changes["status"]
            if "name" in changes:
                name = changes["name"]
                if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
                    raise ValueError("Invalid agent name")
                agent["name"] = name.strip()
            if "agent_type" in changes:
                if not isinstance(changes["agent_type"], str) or len(changes["agent_type"]) > 80:
                    raise ValueError("Invalid agent type")
                agent["agent_type"] = changes["agent_type"]
            if "config" in changes:
                if not isinstance(changes["config"], dict):
                    raise ValueError("Config must be an object")
                agent["config"] = changes["config"]
                agent["learning_enabled"] = bool(changes["config"].get("learning_enabled", False))
            agent["updated_at"] = datetime.datetime.now(datetime.timezone.utc).timestamp()
            self._write(data)
            return agent

    def set_status(self, agent_id, status):
        if status not in _VALID_STATUSES:
            raise ValueError("Invalid agent status")
        return self.update_agent(agent_id, {"status": status})

    def delete_agent(self, agent_id):
        with _STORE_LOCK:
            data = self._read()
            before = len(data["agents"])
            data["agents"] = [a for a in data["agents"] if a.get("id") != agent_id]
            if len(data["agents"]) == before:
                return False
            data["tasks"] = [t for t in data["tasks"] if t.get("agent_id") != agent_id]
            self._write(data)
            return True

    def list_tasks(self, agent_id):
        with _STORE_LOCK:
            data = self._read()
            if not any(a.get("id") == agent_id for a in data["agents"]):
                return None
            return [t for t in data["tasks"] if t.get("agent_id") == agent_id]

    def create_task(self, agent_id, description):
        if not isinstance(description, str) or not description.strip() or len(description.strip()) > 5000:
            raise ValueError("Task description must contain 1 to 5000 characters")
        with _STORE_LOCK:
            data = self._read()
            if not any(a.get("id") == agent_id for a in data["agents"]):
                return None
            task = {
                "id": uuid.uuid4().hex,
                "agent_id": agent_id,
                "description": description.strip(),
                "status": "pending",
                "progress": {},
                "findings": [],
                "created_at": datetime.datetime.now(datetime.timezone.utc).timestamp(),
            }
            data["tasks"].append(task)
            data["tasks"] = data["tasks"][-2000:]
            self._write(data)
            return task


def handle_managed_agent_request(handler, method):
    """Handle supported /v1/managed-agents routes; return True if matched."""
    route = handler.path.split("?", 1)[0]
    if route == "/v1/templates" and method == "GET":
        handler.send_json(200, {"templates": []})
        return True
    if not route.startswith("/v1/managed-agents"):
        return False

    store = AgentStore(os.path.dirname(os.path.abspath(__file__)))
    collection = "/v1/managed-agents"
    if route == collection:
        if method == "GET":
            handler.send_json(200, {"agents": store.list_agents()})
            return True
        if method == "POST":
            try:
                body = _read_body(handler)
                agent = store.create_agent(body.get("name"), body.get("agent_type", "assistant"), body.get("config"))
                handler.send_json(201, agent)
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
            return True
        return False

    match = re.fullmatch(r"/v1/managed-agents/([a-f0-9]{32})(?:/(tasks|pause|resume|run|recover|state|learning(?:/run)?|traces(?:/[a-f0-9]{32})?|channels|messages))?", route)
    if not match:
        handler.send_json(404, {"detail": "Managed agent route not found"})
        return True
    agent_id, action = match.groups()
    agent = store.get_agent(agent_id)
    if agent is None:
        handler.send_json(404, {"detail": "Agent not found"})
        return True

    if action is None:
        if method == "GET":
            handler.send_json(200, agent)
        elif method == "PATCH":
            try:
                updated = store.update_agent(agent_id, _read_body(handler))
                handler.send_json(200, updated)
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
        elif method == "DELETE":
            store.delete_agent(agent_id)
            handler.send_json(200, {"success": True})
        else:
            return False
        return True

    if action == "tasks":
        if method == "GET":
            handler.send_json(200, {"tasks": store.list_tasks(agent_id)})
        elif method == "POST":
            try:
                task = store.create_task(agent_id, _read_body(handler).get("description"))
                handler.send_json(201, task)
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
        else:
            return False
        return True
    if action in ("pause", "resume") and method == "POST":
        updated = store.set_status(agent_id, "paused" if action == "pause" else "idle")
        handler.send_json(200, {"success": True, "agent": updated})
        return True
    if action == "recover" and method == "POST":
        handler.send_json(200, {"recovered": False, "checkpoint": None, "detail": "No recovery checkpoint is available"})
        return True
    if action == "state" and method == "GET":
        handler.send_json(200, {"agent": agent, "tasks": store.list_tasks(agent_id), "channels": [], "messages": [], "checkpoint": None})
        return True
    if action == "learning" and method == "GET":
        handler.send_json(200, {"learning_log": []})
        return True
    if action in ("traces", "channels", "messages") and method == "GET":
        key = {"traces": "traces", "channels": "bindings", "messages": "messages"}[action]
        handler.send_json(200, {key: []})
        return True
    if action == "run" and method == "POST":
        handler.send_json(501, {"detail": "Agent execution runtime is not connected; no task was started"})
        return True
    if action == "learning/run" and method == "POST":
        handler.send_json(501, {"detail": "Learning runtime is not connected"})
        return True
    handler.send_json(405, {"detail": "Method not allowed"})
    return True


def _read_body(handler):
    try:
        length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        raise ValueError("Invalid Content-Length")
    if length <= 0 or length > 65536:
        raise ValueError("Request body must be between 1 and 65536 bytes")
    body = json.loads(handler.rfile.read(length).decode("utf-8"))
    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object")
    return body
