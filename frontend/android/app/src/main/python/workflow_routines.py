"""Persistent, approval-safe multi-step workflow routines for SHIVAM.

Routines sequence Gemini-backed agent prompts. They do not directly invoke
external tools, send messages, modify device settings, or perform purchases.
"""
import datetime
import json
import os
import re
import tempfile
import threading
import uuid

_LOCK = threading.RLock()
_MAX_ROUTINES = 500
_MAX_HISTORY = 1000


def _now():
    return datetime.datetime.now(datetime.timezone.utc).timestamp()


def _id():
    return uuid.uuid4().hex


class WorkflowStore:
    def __init__(self, directory):
        self.directory = directory
        self.path = os.path.join(directory, "workflow_routines.json")

    def _read(self):
        try:
            with open(self.path, "r", encoding="utf-8") as stream:
                data = json.load(stream)
        except FileNotFoundError:
            data = {}
        if not isinstance(data, dict):
            raise ValueError("Workflow storage has an invalid structure")
        for key in ("routines", "history"):
            if not isinstance(data.get(key, []), list):
                raise ValueError("Workflow storage has an invalid " + key + " collection")
            data.setdefault(key, [])
        return data

    def _write(self, data):
        os.makedirs(self.directory, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".workflow-routines.", suffix=".tmp", dir=self.directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            try:
                os.chmod(temp, 0o600)
            except OSError:
                pass
            os.replace(temp, self.path)
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass
        finally:
            if os.path.exists(temp):
                os.unlink(temp)

    def _mutate(self, callback):
        with _LOCK:
            data = self._read()
            result = callback(data)
            self._write(data)
            return result

    def list(self):
        with _LOCK:
            return list(self._read()["routines"])

    def get(self, routine_id):
        with _LOCK:
            return next((item for item in self._read()["routines"] if item.get("id") == routine_id), None)

    def create(self, name, agent_id, steps, schedule_type="manual", schedule_value=""):
        name, agent_id, steps, schedule_type, schedule_value = _validate(name, agent_id, steps, schedule_type, schedule_value)
        routine = {"id": _id(), "name": name, "agent_id": agent_id, "steps": steps,
                   "enabled": True, "status": "idle", "schedule_type": schedule_type,
                   "schedule_value": schedule_value, "created_at": _now(), "updated_at": _now(),
                   "last_run_at": None, "last_schedule_minute": None}
        def apply(data):
            if len(data["routines"]) >= _MAX_ROUTINES:
                raise ValueError("Routine limit reached")
            data["routines"].append(routine)
            return routine
        return self._mutate(apply)

    def update(self, routine_id, changes):
        allowed = {"name", "agent_id", "steps", "schedule_type", "schedule_value", "enabled"}
        if not isinstance(changes, dict) or set(changes) - allowed:
            raise ValueError("Unsupported workflow update fields")
        def apply(data):
            routine = next((item for item in data["routines"] if item.get("id") == routine_id), None)
            if routine is None:
                return None
            merged = {key: routine.get(key) for key in ("name", "agent_id", "steps", "schedule_type", "schedule_value")}
            merged.update({key: value for key, value in changes.items() if key in allowed})
            name, agent_id, steps, schedule_type, schedule_value = _validate(
                merged["name"], merged["agent_id"], merged["steps"],
                merged["schedule_type"], merged["schedule_value"])
            routine.update({"name": name, "agent_id": agent_id, "steps": steps,
                            "schedule_type": schedule_type, "schedule_value": schedule_value})
            if "enabled" in changes:
                if not isinstance(changes["enabled"], bool):
                    raise ValueError("enabled must be a boolean")
                routine["enabled"] = changes["enabled"]
                routine["status"] = "idle" if changes["enabled"] else "paused"
            routine["updated_at"] = _now()
            return routine
        return self._mutate(apply)

    def delete(self, routine_id):
        def apply(data):
            before = len(data["routines"])
            data["routines"] = [item for item in data["routines"] if item.get("id") != routine_id]
            return len(data["routines"]) != before
        return self._mutate(apply)

    def add_history(self, record):
        def apply(data):
            existing = next((index for index, item in enumerate(data["history"])
                             if item.get("id") == record.get("id")), None)
            if existing is None:
                data["history"].append(record)
            else:
                data["history"][existing] = record
            data["history"] = data["history"][-_MAX_HISTORY:]
            return record
        return self._mutate(apply)

    def history(self, routine_id, limit=50):
        with _LOCK:
            rows = [item for item in self._read()["history"] if item.get("routine_id") == routine_id]
            return rows[-max(1, min(200, limit)):][::-1]

    def mark_started(self, routine_id, minute_key=None):
        def apply(data):
            routine = next((item for item in data["routines"] if item.get("id") == routine_id), None)
            if (not routine or not routine.get("enabled") or routine.get("status") == "running"
                    or (minute_key is not None and routine.get("last_schedule_minute") == minute_key)):
                return None
            routine["status"] = "running"
            routine["last_run_at"] = _now()
            if minute_key is not None:
                routine["last_schedule_minute"] = minute_key
            routine["updated_at"] = _now()
            return routine
        return self._mutate(apply)

    def mark_finished(self, routine_id, status):
        return self.update_runtime(routine_id, status)

    def update_runtime(self, routine_id, status):
        def apply(data):
            routine = next((item for item in data["routines"] if item.get("id") == routine_id), None)
            if routine:
                routine["status"] = status
                routine["updated_at"] = _now()
            return routine
        return self._mutate(apply)


def _validate(name, agent_id, steps, schedule_type, schedule_value):
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
        raise ValueError("Routine name must contain 1 to 120 characters")
    if not isinstance(agent_id, str) or not re.fullmatch(r"[a-f0-9]{32}", agent_id):
        raise ValueError("A valid agent_id is required")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 10:
        raise ValueError("A workflow must contain 1 to 10 steps")
    clean_steps = []
    for step in steps:
        if not isinstance(step, str) or not step.strip() or len(step.strip()) > 5000:
            raise ValueError("Each workflow step must contain 1 to 5000 characters")
        clean_steps.append(step.strip())
    if schedule_type not in ("manual", "daily", "weekly", "interval", "cron"):
        raise ValueError("Unsupported schedule type")
    if not isinstance(schedule_value, str) or len(schedule_value) > 100:
        raise ValueError("Invalid schedule value")
    value = schedule_value.strip()
    if schedule_type == "manual":
        value = ""
    elif schedule_type == "daily":
        if not re.fullmatch(r"(?:[01]?\d|2[0-3]):[0-5]\d", value):
            raise ValueError("Daily schedule must use HH:MM")
    elif schedule_type == "weekly":
        if not re.fullmatch(r"[1-7]@(\d|[01]\d|2[0-3]):[0-5]\d", value):
            raise ValueError("Weekly schedule must use weekday@HH:MM (1=Monday)")
    elif schedule_type == "interval":
        if not re.fullmatch(r"[1-9]\d{0,5}", value) or int(value) < 30:
            raise ValueError("Interval must be at least 30 seconds")
    elif schedule_type == "cron":
        if len(value.split()) != 5:
            raise ValueError("Cron schedule must contain five fields")
    return name.strip(), agent_id, clean_steps, schedule_type, value


def _is_due(routine, now):
    if not routine.get("enabled") or routine.get("status") in ("paused", "running"):
        return False
    kind, value = routine.get("schedule_type"), routine.get("schedule_value", "")
    if kind == "manual" or not value:
        return False
    local = datetime.datetime.fromtimestamp(now).astimezone()
    if kind == "interval":
        return now - float(routine.get("last_run_at") or routine.get("created_at") or now) >= int(value)
    if kind == "daily":
        hour, minute = map(int, value.split(":"))
        return (local.hour, local.minute) == (hour, minute)
    if kind == "weekly":
        day, clock = value.split("@", 1)
        hour, minute = map(int, clock.split(":"))
        return local.isoweekday() == int(day) and (local.hour, local.minute) == (hour, minute)
    if kind == "cron":
        fields = value.split()
        if len(fields) != 5:
            return False
        current = [local.minute, local.hour, local.day, local.month, local.isoweekday() % 7]
        bounds = [(0,59),(0,23),(1,31),(1,12),(0,7)]
        for field, value_now, (lo, hi) in zip(fields, current, bounds):
            if field == "*":
                continue
            try:
                allowed = set()
                for part in field.split(","):
                    if "-" in part:
                        a, b = map(int, part.split("-", 1))
                        if a < lo or b > hi or a > b:
                            return False
                        allowed.update(range(a, b + 1))
                    else:
                        n = int(part)
                        if n < lo or n > hi:
                            return False
                        allowed.add(n)
                if value_now not in allowed and not (value_now == 0 and hi == 7 and 7 in allowed):
                    return False
            except ValueError:
                return False
        return True
    return False


def run_workflow(store, routine_id, agent_store, execute_agent, source="manual", minute_key=None):
    routine = store.mark_started(routine_id, minute_key)
    if not routine:
        raise RuntimeError("Workflow is disabled, already running, or unavailable.")
    run_id = _id()
    record = {"id": run_id, "routine_id": routine_id, "name": routine["name"],
              "source": source, "status": "running", "started_at": _now(), "steps": []}
    store.add_history(record)
    try:
        agent = agent_store.get_agent(routine["agent_id"])
        if not agent:
            raise RuntimeError("Workflow agent was not found.")
        for index, prompt in enumerate(routine["steps"], start=1):
            task = agent_store.create_task(routine["agent_id"], prompt)
            result = execute_agent(agent_store, routine["agent_id"], prompt,
                                   task_id=task.get("id") if task else None,
                                   source="workflow:" + source)
            record["steps"].append({"step": index, "prompt": prompt,
                                    "status": "completed", "result": result.get("answer", "")[:5000]})
            store.add_history(record)
        record.update({"status": "completed", "completed_at": _now()})
        store.add_history(record)
        store.mark_finished(routine_id, "idle")
        return record
    except Exception as exc:
        record["status"] = "failed"
        record["error"] = str(exc)[:500]
        record["completed_at"] = _now()
        store.add_history(record)
        store.mark_finished(routine_id, "error")
        raise


def process_due_workflows(directory, agent_store, execute_agent, now=None):
    store = WorkflowStore(directory)
    now = _now() if now is None else now
    minute_key = int(now // 60)
    for routine in store.list():
        if not _is_due(routine, now) or routine.get("last_schedule_minute") == minute_key:
            continue
        try:
            threading.Thread(target=_scheduled_run,
                             args=(store, routine["id"], agent_store, execute_agent, minute_key),
                             daemon=True, name="shivam-workflow-" + routine["id"][:8]).start()
        except Exception:
            continue


def _scheduled_run(store, routine_id, agent_store, execute_agent, minute_key):
    try:
        run_workflow(store, routine_id, agent_store, execute_agent, source="schedule", minute_key=minute_key)
    except Exception:
        pass


def handle_workflow_request(handler, method, directory, agent_store, execute_agent):
    from urllib.parse import urlsplit, parse_qs
    route = urlsplit(handler.path).path
    if route == "/v1/workflows":
        store = WorkflowStore(directory)
        if method == "GET":
            handler.send_json(200, {"workflows": store.list()})
            return True
        if method == "POST":
            try:
                body = _read_body(handler)
                if not agent_store.get_agent(body.get("agent_id")):
                    handler.send_json(404, {"detail": "Agent not found"})
                    return True
                routine = store.create(body.get("name"), body.get("agent_id"), body.get("steps"),
                                       body.get("schedule_type", "manual"), body.get("schedule_value", ""))
                handler.send_json(201, routine)
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
            return True
        return False
    match = re.fullmatch(r"/v1/workflows/([a-f0-9]{32})(?:/(run|pause|resume|history))?", route)
    if not match:
        return False
    routine_id, action = match.groups()
    store = WorkflowStore(directory)
    routine = store.get(routine_id)
    if not routine:
        handler.send_json(404, {"detail": "Workflow not found"})
        return True
    if action is None and method == "PATCH":
        try:
            body = _read_body(handler)
            if "agent_id" in body and not agent_store.get_agent(body["agent_id"]):
                handler.send_json(404, {"detail": "Agent not found"})
                return True
            handler.send_json(200, store.update(routine_id, body))
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            handler.send_json(400, {"detail": str(exc)})
        return True
    if action is None and method == "DELETE":
        handler.send_json(200, {"success": store.delete(routine_id)})
        return True
    if action == "history" and method == "GET":
        try:
            limit = int(parse_qs(urlsplit(handler.path).query).get("limit", ["50"])[0])
        except (TypeError, ValueError):
            limit = 50
        handler.send_json(200, {"history": store.history(routine_id, limit)})
        return True
    if action == "pause" and method == "POST":
        handler.send_json(200, store.update(routine_id, {"enabled": False}))
        return True
    if action == "resume" and method == "POST":
        handler.send_json(200, store.update(routine_id, {"enabled": True}))
        return True
    if action == "run" and method == "POST":
        try:
            result = run_workflow(store, routine_id, agent_store, execute_agent)
            handler.send_json(200, {"success": True, "run": result})
        except RuntimeError as exc:
            handler.send_json(409, {"detail": str(exc)})
        except Exception as exc:
            handler.send_json(502, {"detail": str(exc)[:500]})
        return True
    handler.send_json(405, {"detail": "Method not allowed"})
    return True


def _read_body(handler):
    raw_length = handler.headers.get("Content-Length", "0")
    length = int(raw_length)
    if length < 0 or length > 65536:
        raise ValueError("Request body is too large")
    body = json.loads(handler.rfile.read(length).decode("utf-8")) if length else {}
    if not isinstance(body, dict):
        raise ValueError("Request body must be an object")
    return body
