"""SHIVAM managed-agent runtime, persistent history and scheduler.

Agent inference uses the configured Gemini API key only. No external tools or
side-effecting actions are executed by this runtime.
"""
import datetime
import json
import os
import re
import tempfile
import threading
import time
import uuid
from urllib.parse import urlsplit, parse_qs
from telegram_connector import handle_telegram_request, send_message as telegram_send_message, start_polling as start_telegram_polling
import service_connectors
from agent_security import authorize_channel_sender, normalize_tool_policy

_STORE_LOCK = threading.RLock()
_RUN_LOCKS = {}
_RUN_LOCKS_LOCK = threading.Lock()
_SCHEDULER_LOCK = threading.Lock()
_SCHEDULER_STARTED = False
_VALID_STATUSES = {"idle", "running", "paused", "error", "archived", "needs_attention", "budget_exceeded", "stalled"}
_MAX_ITEMS = 2000


def _now():
    return datetime.datetime.now(datetime.timezone.utc).timestamp()


def _id():
    return uuid.uuid4().hex


class AgentStore:
    def __init__(self, directory):
        self.directory = directory
        self.path = os.path.join(directory, "managed_agents.json")

    def _read(self):
        try:
            with open(self.path, "r", encoding="utf-8") as stream:
                data = json.load(stream)
        except FileNotFoundError:
            data = {}
        if not isinstance(data, dict):
            raise ValueError("managed_agents.json has an invalid structure")
        for key in ("agents", "tasks", "traces", "learning_log", "messages", "channels"):
            if key not in data:
                data[key] = []
            if not isinstance(data[key], list):
                raise ValueError("managed_agents.json has an invalid " + key + " collection")
        return data

    def _write(self, data):
        os.makedirs(self.directory, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(prefix=".managed_agents.", suffix=".tmp", dir=self.directory)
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

    def _mutate(self, callback):
        with _STORE_LOCK:
            data = self._read()
            result = callback(data)
            self._write(data)
            return result

    def list_agents(self):
        with _STORE_LOCK:
            return list(self._read()["agents"])

    def get_agent(self, agent_id):
        with _STORE_LOCK:
            return next((a for a in self._read()["agents"] if a.get("id") == agent_id), None)

    def create_agent(self, name, agent_type="assistant", config=None, template_id=None):
        name = name.strip() if isinstance(name, str) else ""
        if not name or len(name) > 120:
            raise ValueError("Agent name must contain 1 to 120 characters")
        if not isinstance(config, dict):
            config = {}
        now = _now()
        agent = {
            "id": _id(), "name": name,
            "template_id": template_id if isinstance(template_id, str) and len(template_id) <= 100 else None,
            "agent_type": agent_type if isinstance(agent_type, str) and len(agent_type) <= 80 else "assistant",
            "config": config, "status": "idle", "summary_memory": "",
            "created_at": now, "updated_at": now, "total_runs": 0,
            "total_cost": 0.0, "total_tokens": 0,
            "learning_enabled": bool(config.get("learning_enabled", False)),
        }
        self._mutate(lambda data: data["agents"].append(agent))
        return agent

    def update_agent(self, agent_id, changes):
        if not isinstance(changes, dict):
            raise ValueError("Update body must be an object")
        def apply(data):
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
            for key in ("summary_memory", "last_run_at", "last_scheduled_at", "last_schedule_minute", "last_error", "total_runs", "total_tokens", "total_cost"):
                if key in changes:
                    agent[key] = changes[key]
            agent["updated_at"] = _now()
            return agent
        return self._mutate(apply)

    def set_status(self, agent_id, status):
        if status not in _VALID_STATUSES:
            raise ValueError("Invalid agent status")
        return self.update_agent(agent_id, {"status": status})

    def delete_agent(self, agent_id):
        def apply(data):
            before = len(data["agents"])
            data["agents"] = [a for a in data["agents"] if a.get("id") != agent_id]
            if len(data["agents"]) == before:
                return False
            for key in ("tasks", "traces", "learning_log", "messages", "channels"):
                data[key] = [item for item in data[key] if item.get("agent_id") != agent_id]
            return True
        return self._mutate(apply)

    def list_tasks(self, agent_id):
        with _STORE_LOCK:
            data = self._read()
            if not any(a.get("id") == agent_id for a in data["agents"]):
                return None
            return [t for t in data["tasks"] if t.get("agent_id") == agent_id]

    def create_task(self, agent_id, description):
        if not isinstance(description, str) or not description.strip() or len(description.strip()) > 5000:
            raise ValueError("Task description must contain 1 to 5000 characters")
        def apply(data):
            if not any(a.get("id") == agent_id for a in data["agents"]):
                return None
            task = {"id": _id(), "agent_id": agent_id, "description": description.strip(),
                    "status": "pending", "progress": {}, "findings": [], "created_at": _now()}
            data["tasks"].append(task)
            data["tasks"] = data["tasks"][-_MAX_ITEMS:]
            return task
        return self._mutate(apply)

    def update_task(self, task_id, changes):
        def apply(data):
            task = next((t for t in data["tasks"] if t.get("id") == task_id), None)
            if task is None:
                return None
            task.update(changes)
            task["updated_at"] = _now()
            return task
        return self._mutate(apply)

    def add_record(self, collection, record):
        if collection not in ("traces", "learning_log", "messages", "channels"):
            raise ValueError("Unsupported record collection")
        def apply(data):
            data[collection].append(record)
            data[collection] = data[collection][-_MAX_ITEMS:]
            return record
        return self._mutate(apply)

    def list_records(self, collection, agent_id, limit=100):
        with _STORE_LOCK:
            data = self._read()
            return [r for r in data[collection] if r.get("agent_id") == agent_id][-limit:][::-1]

    def get_record(self, collection, agent_id, record_id):
        with _STORE_LOCK:
            data = self._read()
            return next((r for r in data[collection]
                         if r.get("agent_id") == agent_id and r.get("id") == record_id), None)

    def delete_record(self, collection, agent_id, record_id):
        def apply(data):
            before = len(data[collection])
            data[collection] = [r for r in data[collection]
                                if not (r.get("agent_id") == agent_id and r.get("id") == record_id)]
            return len(data[collection]) != before
        return self._mutate(apply)


def _gemini_api_key(directory):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        return key
    try:
        with open(os.path.join(directory, "tool_credentials.json"), "r", encoding="utf-8") as stream:
            credentials = json.load(stream)
        if isinstance(credentials, dict):
            candidates = [credentials.get("GEMINI_API_KEY")]
            gemini = credentials.get("gemini")
            if isinstance(gemini, dict):
                candidates.extend([gemini.get("api_key"), gemini.get("GEMINI_API_KEY")])
            for candidate in candidates:
                if isinstance(candidate, str) and candidate.strip():
                    return candidate.strip()
    except (OSError, ValueError, TypeError):
        pass
    env_path = os.path.join(directory, ".env")
    try:
        with open(env_path, "r", encoding="utf-8") as stream:
            for line in stream:
                if line.strip().startswith("GEMINI_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def _gemini_generate(directory, agent, prompt):
    key = _gemini_api_key(directory)
    if not key:
        raise RuntimeError("Gemini API Key उपलब्ध नाही. Settings मध्ये GEMINI_API_KEY सेव्ह करा.")
    try:
        import httpx
    except ImportError as exc:
        raise RuntimeError("Gemini सेवा वापरण्यासाठी httpx पॅकेज उपलब्ध नाही.") from exc
    config = agent.get("config") if isinstance(agent.get("config"), dict) else {}
    model = config.get("model") if isinstance(config.get("model"), str) else ""
    if not model.startswith("gemini-"):
        model = "gemini-2.5-flash"
    instruction = config.get("instruction") or config.get("instructions") or ""
    if not isinstance(instruction, str):
        instruction = ""
    memory = agent.get("summary_memory") or ""
    system_text = (
        "You are SHIVAM, a careful task-focused assistant. Use Marathi by default when "
        "the user writes Marathi. Do not claim external actions or tool execution. "
        "If the request needs external access or a side effect, explain the limitation "
        "and ask for approval rather than pretending it happened.\n"
        + "Agent name: " + str(agent.get("name", "SHIVAM Agent")) + "\n"
        + "Agent instructions: " + instruction[:8000] + "\n"
        + "Saved run context: " + str(memory)[:4000]
    )
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
    response = httpx.post(
        url, params={"key": key},
        json={
            "systemInstruction": {"parts": [{"text": system_text}]},
            "contents": [{"role": "user", "parts": [{"text": prompt[:12000]}]}],
            "generationConfig": {"temperature": float(config.get("temperature", 0.4) or 0.4),
                                 "maxOutputTokens": 2048},
        },
        timeout=60.0,
    )
    if response.status_code >= 400:
        detail = ""
        try:
            detail = response.json().get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            pass
        raise RuntimeError("Gemini API त्रुटी (" + str(response.status_code) + "): " + str(detail)[:300])
    payload = response.json()
    candidates = payload.get("candidates") or []
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    answer = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict) and isinstance(p.get("text"), str)).strip()
    if not answer:
        raise RuntimeError("Gemini कडून वापरण्यायोग्य उत्तर मिळाले नाही.")
    usage = payload.get("usageMetadata") or {}
    return answer, usage, model


def _run_lock(agent_id):
    with _RUN_LOCKS_LOCK:
        return _RUN_LOCKS.setdefault(agent_id, threading.Lock())


def _execute_agent(store, agent_id, prompt, task_id=None, source="manual"):
    lock = _run_lock(agent_id)
    if not lock.acquire(blocking=False):
        raise RuntimeError("हा Agent आधीपासून काम करत आहे.")
    agent = store.get_agent(agent_id)
    if agent is None:
        lock.release()
        raise RuntimeError("Agent सापडला नाही.")
    if agent.get("status") == "paused":
        lock.release()
        raise RuntimeError("Agent paused आहे. आधी Resume करा.")
    started = _now()
    trace = {"id": _id(), "agent_id": agent_id, "outcome": "running",
             "started_at": started, "duration": 0, "steps": [],
             "metadata": {"source": source}}
    try:
        if not isinstance(prompt, str) or not prompt.strip():
            raise RuntimeError("Agent साठी Task किंवा Instruction आवश्यक आहे.")
        if task_id:
            store.update_task(task_id, {"status": "running", "started_at": started})
        store.set_status(agent_id, "running")
        step_start = _now()
        answer, usage, model = _gemini_generate(store.directory, agent, prompt)
        ended = _now()
        trace["steps"].append({"step_type": "gemini_generate", "input": prompt[:1000],
                               "output": answer[:5000], "duration": ended-step_start,
                               "metadata": {"model": model, "usage": usage}})
        trace.update({"outcome": "success", "duration": ended-started,
                      "steps_count": len(trace["steps"]), "result": answer})
        store.add_record("traces", trace)
        if task_id:
            store.update_task(task_id, {"status": "completed", "completed_at": ended,
                                        "findings": [{"text": answer}], "result": answer})
        current = store.get_agent(agent_id) or agent
        store.update_agent(agent_id, {
            "status": "idle", "last_run_at": ended, "last_error": None,
            "total_runs": int(current.get("total_runs", 0)) + 1,
            "total_tokens": int(current.get("total_tokens", 0)) + int(usage.get("totalTokenCount", 0) or 0),
        })
        return {"answer": answer, "trace": trace, "usage": usage}
    except Exception as exc:
        ended = _now()
        trace.update({"outcome": "error", "duration": ended-started,
                      "error_message": str(exc)[:500], "steps_count": len(trace["steps"])})
        store.add_record("traces", trace)
        if task_id:
            store.update_task(task_id, {"status": "failed", "completed_at": ended,
                                        "error": str(exc)[:500]})
        store.update_agent(agent_id, {"status": "error", "last_error": str(exc)[:500]})
        raise
    finally:
        lock.release()


def _read_optional_body(handler):
    raw_length = handler.headers.get("Content-Length", "0")
    try:
        length = int(raw_length)
    except (TypeError, ValueError):
        raise ValueError("Invalid Content-Length")
    if length == 0:
        return {}
    if length < 0 or length > 65536:
        raise ValueError("Request body is too large")
    body = json.loads(handler.rfile.read(length).decode("utf-8"))
    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object")
    return body


def _send_sse(handler, answer, usage=None):
    body = (
        "data: " + json.dumps({"choices": [{"delta": {"content": answer}}]}, ensure_ascii=False) + "\n\n"
        + "data: " + json.dumps({"usage": usage or {}}, ensure_ascii=False) + "\n\n"
        + "data: [DONE]\n\n"
    ).encode("utf-8")
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-cache")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_cors_headers()
    handler.end_headers()
    handler.wfile.write(body)


def _schedule_due(agent, now):
    config = agent.get("config") if isinstance(agent.get("config"), dict) else {}
    schedule_type = config.get("schedule_type", "manual")
    value = str(config.get("schedule_value") or "").strip()
    if schedule_type == "daily":
        schedule_type, value = "cron", (value if len(value.split()) == 5 else "0 9 * * *")
    elif schedule_type == "weekly":
        schedule_type, value = "cron", (value if len(value.split()) == 5 else "0 9 * * 1")
    elif schedule_type == "hourly":
        schedule_type, value = "interval", (value if value else "3600")
    if schedule_type == "manual" or not value or agent.get("status") in ("paused", "archived", "running"):
        return False
    dt = datetime.datetime.fromtimestamp(now).astimezone()
    if schedule_type == "interval":
        match = re.fullmatch(r"(\d+(?:\.\d+)?)(s|m|h|d)?", value)
        if not match:
            try:
                seconds = float(value)
            except ValueError:
                return False
        else:
            amount = float(match.group(1))
            seconds = amount * {"s": 1, "m": 60, "h": 3600, "d": 86400, None: 1}.get(match.group(2), 1)
        last = float(agent.get("last_scheduled_at", agent.get("created_at", now)) or now)
        return seconds >= 30 and now - last >= seconds
    if schedule_type != "cron":
        return False
    fields = value.split()
    if len(fields) != 5:
        return False
    minute, hour, day, month, weekday = fields
    def field_matches(field, current, minimum, maximum):
        if field == "*":
            return True
        try:
            for part in field.split(","):
                if "-" in part:
                    left, right = [int(x) for x in part.split("-", 1)]
                    if left <= current <= right:
                        return True
                elif int(part) == current:
                    return True
        except ValueError:
            return False
        return False
    cron_weekday = dt.isoweekday() % 7
    weekday_match = field_matches(weekday, dt.isoweekday(), 0, 7) or (cron_weekday == 0 and field_matches(weekday, 7, 0, 7))
    return (field_matches(minute, dt.minute, 0, 59)
            and field_matches(hour, dt.hour, 0, 23)
            and field_matches(day, dt.day, 1, 31)
            and field_matches(month, dt.month, 1, 12)
            and weekday_match)


def _scheduler_loop(directory):
    store = AgentStore(directory)
    while True:
        try:
            now = _now()
            minute_key = int(now // 60)
            for agent in store.list_agents():
                if not _schedule_due(agent, now):
                    continue
                if int(agent.get("last_schedule_minute", -1)) == minute_key:
                    continue
                updated = store.update_agent(agent["id"], {
                    "last_schedule_minute": minute_key, "last_scheduled_at": now
                })
                if not updated:
                    continue
                task_text = (agent.get("config") or {}).get("instruction") or (agent.get("config") or {}).get("instructions")
                if not isinstance(task_text, str) or not task_text.strip():
                    store.update_agent(agent["id"], {"status": "needs_attention",
                                                      "last_error": "Scheduled run needs an agent instruction."})
                    continue
                task = store.create_task(agent["id"], task_text[:5000])
                if task:
                    threading.Thread(target=_scheduled_run, args=(store, agent["id"], task["id"], task_text),
                                     daemon=True).start()
        except Exception as exc:
            print("[SHIVAM AGENT SCHEDULER]", type(exc).__name__, str(exc)[:200])
        time.sleep(30)


def _scheduled_run(store, agent_id, task_id, prompt):
    try:
        _execute_agent(store, agent_id, prompt, task_id=task_id, source="schedule")
    except Exception:
        pass


def _data_directory():
    configured = os.getenv("SHIVAM_DATA_DIR", "").strip()
    return os.path.abspath(configured) if configured else os.path.dirname(os.path.abspath(__file__))


def _process_telegram_message(directory, message):
    if not isinstance(message, dict) or not isinstance(message.get("chat"), dict):
        return
    sender = message.get("from") if isinstance(message.get("from"), dict) else {}
    if sender.get("is_bot"):
        return
    chat_id = str(message["chat"].get("id", "")).strip()
    sender_id = str(sender.get("id", "")).strip()
    content = message.get("text")
    if not chat_id or not sender_id or not isinstance(content, str) or not content.strip():
        return
    store = AgentStore(directory)
    selected = []
    for candidate in store.list_agents():
        for binding in store.list_records("channels", candidate.get("id"), 100):
            if str(binding.get("channel_type", "")).casefold() != "telegram":
                continue
            config = binding.get("config") if isinstance(binding.get("config"), dict) else {}
            if authorize_channel_sender(config, chat_id, sender_id):
                selected.append(candidate)
    if len(selected) != 1:
        print("[SHIVAM Telegram] Message ignored: sender is not uniquely authorized for an Agent.")
        return
    agent = selected[0]
    agent_id = agent.get("id")
    user_record = {"id": _id(), "agent_id": agent_id, "direction": "user_to_agent",
                   "channel": "telegram", "chat_id": chat_id, "content": content.strip(),
                   "status": "delivered", "created_at": _now()}
    store.add_record("messages", user_record)
    task = store.create_task(agent_id, content.strip())
    try:
        result = _execute_agent(store, agent_id, content.strip(),
                                task_id=task.get("id") if task else None, source="telegram")
        answer = result["answer"]
        telegram_send_message(directory, chat_id, answer)
        assistant_record = {"id": _id(), "agent_id": agent_id, "direction": "agent_to_user",
                            "channel": "telegram", "chat_id": chat_id, "content": answer,
                            "status": "sent", "created_at": _now()}
        store.add_record("messages", assistant_record)
    except Exception as exc:
        error_text = "SHIVAM कडून उत्तर तयार करता आले नाही. कृपया पुन्हा प्रयत्न करा."
        failed_record = {"id": _id(), "agent_id": agent_id, "direction": "agent_to_user",
                         "channel": "telegram", "chat_id": chat_id, "content": error_text,
                         "status": "failed", "error": type(exc).__name__, "created_at": _now()}
        store.add_record("messages", failed_record)
        try:
            telegram_send_message(directory, chat_id, error_text)
        except Exception:
            pass
        print("[SHIVAM Telegram] Agent response failed:", type(exc).__name__)


def start_scheduler(directory=None):
    global _SCHEDULER_STARTED
    with _SCHEDULER_LOCK:
        if _SCHEDULER_STARTED:
            return
        _SCHEDULER_STARTED = True
    target = directory or os.path.dirname(os.path.abspath(__file__))
    threading.Thread(target=_scheduler_loop, args=(target,), name="shivam-agent-scheduler", daemon=True).start()
    start_telegram_polling(target, _process_telegram_message)


def handle_managed_agent_request(handler, method):
    directory = _data_directory()
    if service_connectors.handle_request(handler, method, directory):
        return True
    if handle_telegram_request(handler, method, directory):
        return True
    route = urlsplit(handler.path).path
    params = parse_qs(urlsplit(handler.path).query)
    if route == "/v1/templates" and method == "GET":
        handler.send_json(200, {"templates": [
            {"id": "daily-briefing", "name": "Daily Briefing", "description": "Daily email, calendar and weather summary.", "source": "built-in", "agent_type": "assistant"},
            {"id": "research-monitor", "name": "Research Monitor", "description": "Track a topic and summarize useful findings.", "source": "built-in", "agent_type": "research"},
            {"id": "code-reviewer", "name": "Code Reviewer", "description": "Review changes for bugs, security and quality.", "source": "built-in", "agent_type": "developer"},
            {"id": "meeting-prep", "name": "Meeting Prep", "description": "Prepare context and talking points for meetings.", "source": "built-in", "agent_type": "assistant"},
            {"id": "personal_deep_research", "name": "Personal Deep Research", "description": "Research a question across connected personal sources.", "source": "built-in", "agent_type": "research"},
            {"id": "inbox_triager", "name": "Inbox Triager", "description": "Prioritize and summarize incoming messages.", "source": "built-in", "agent_type": "assistant"}
        ]})
        return True
    if not route.startswith("/v1/managed-agents"):
        return False
    store = AgentStore(directory)
    collection = "/v1/managed-agents"
    if route == collection:
        if method == "GET":
            handler.send_json(200, {"agents": store.list_agents()})
        elif method == "POST":
            try:
                body = _read_optional_body(handler)
                handler.send_json(201, store.create_agent(body.get("name"), body.get("agent_type", "assistant"), body.get("config"), body.get("template_id")))
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
        else:
            return False
        return True

    match = re.fullmatch(r"/v1/managed-agents/([a-f0-9]{32})(?:/(tasks|pause|resume|run|recover|state|learning(?:/run)?|traces(?:/[a-f0-9]{32})?|channels(?:/[a-f0-9]{32})?|tool-policy|messages))?", route)
    if not match:
        handler.send_json(404, {"detail": "Managed agent route not found"})
        return True
    agent_id, action = match.groups()
    agent = store.get_agent(agent_id)
    if agent is None:
        handler.send_json(404, {"detail": "Agent not found"})
        return True
    if action == "tool-policy":
        config = agent.get("config") if isinstance(agent.get("config"), dict) else {}
        current_policy = config.get("tool_policy", {"default": "deny", "allowed_tools": [], "approval_required_tools": []})
        if method == "GET":
            try:
                handler.send_json(200, {"policy": normalize_tool_policy(current_policy)})
            except ValueError:
                handler.send_json(200, {"policy": {"default": "deny", "allowed_tools": [], "approval_required_tools": []}})
        elif method == "PATCH":
            try:
                body = _read_optional_body(handler)
                policy = normalize_tool_policy(body.get("policy"))
                config["tool_policy"] = policy
                updated = store.update_agent(agent_id, {"config": config})
                handler.send_json(200, {"policy": policy, "agent_id": agent_id})
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
        else:
            return False
        return True

    if action is None:
        if method == "GET":
            handler.send_json(200, agent)
        elif method == "PATCH":
            try:
                updated = store.update_agent(agent_id, _read_optional_body(handler))
                handler.send_json(200 if updated else 404, updated or {"detail": "Agent not found"})
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
        elif method == "DELETE":
            handler.send_json(200, {"success": store.delete_agent(agent_id)})
        else:
            return False
        return True

    if action == "tasks":
        if method == "GET":
            handler.send_json(200, {"tasks": store.list_tasks(agent_id)})
        elif method == "POST":
            try:
                task = store.create_task(agent_id, _read_optional_body(handler).get("description"))
                handler.send_json(201 if task else 404, task or {"detail": "Agent not found"})
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
        else:
            return False
        return True
    if action in ("pause", "resume") and method == "POST":
        updated = store.set_status(agent_id, "paused" if action == "pause" else "idle")
        handler.send_json(200, {"success": True, "agent": updated})
        return True
    if action == "run" and method == "POST":
        try:
            body = _read_optional_body(handler)
            tasks = store.list_tasks(agent_id) or []
            pending = next((t for t in reversed(tasks) if t.get("status") == "pending"), None)
            prompt = body.get("input") or (pending or {}).get("description")
            if not prompt:
                config = agent.get("config") if isinstance(agent.get("config"), dict) else {}
                prompt = config.get("instruction") or config.get("instructions")
            if not prompt:
                handler.send_json(400, {"detail": "Run करण्यासाठी Task किंवा Agent instruction आवश्यक आहे."})
                return True
            result = _execute_agent(store, agent_id, prompt, task_id=(pending or {}).get("id"))
            handler.send_json(200, {"success": True, "answer": result["answer"], "trace": result["trace"]})
        except (ValueError, json.JSONDecodeError) as exc:
            handler.send_json(400, {"detail": str(exc)})
        except RuntimeError as exc:
            handler.send_json(503, {"detail": str(exc)})
        return True
    if action == "messages":
        if method == "GET":
            handler.send_json(200, {"messages": store.list_records("messages", agent_id, 200)})
            return True
        if method == "POST":
            try:
                body = _read_optional_body(handler)
                content = body.get("content")
                if not isinstance(content, str) or not content.strip() or len(content) > 12000:
                    raise ValueError("Message must contain 1 to 12000 characters")
                now = _now()
                user_message = {"id": _id(), "agent_id": agent_id, "direction": "user_to_agent",
                                "content": content.strip(), "mode": body.get("mode", "queued"),
                                "status": "delivered", "created_at": now}
                store.add_record("messages", user_message)
                task = store.create_task(agent_id, content.strip())
                result = _execute_agent(store, agent_id, content.strip(), task_id=task["id"] if task else None, source="message")
                answer = result["answer"]
                assistant_message = {"id": _id(), "agent_id": agent_id, "direction": "agent_to_user",
                                      "content": answer, "mode": body.get("mode", "queued"),
                                      "status": "responded", "created_at": _now()}
                store.add_record("messages", assistant_message)
                if body.get("stream") is True:
                    _send_sse(handler, answer, result.get("usage"))
                else:
                    handler.send_json(200, assistant_message)
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
            except RuntimeError as exc:
                handler.send_json(503, {"detail": str(exc)})
            return True
        return False
    if action == "learning":
        if method == "GET":
            handler.send_json(200, {"learning_log": store.list_records("learning_log", agent_id, 200)})
            return True
        if method == "POST":
            return False
    if action == "learning/run" and method == "POST":
        if not agent.get("learning_enabled"):
            handler.send_json(409, {"detail": "Agent साठी Learning बंद आहे."})
            return True
        tasks = store.list_tasks(agent_id) or []
        recent = [t for t in tasks if t.get("status") == "completed"][-10:]
        if not recent:
            handler.send_json(409, {"detail": "Learning साठी पूर्ण झालेली Task History उपलब्ध नाही."})
            return True
        summary_lines = []
        for task in recent:
            summary_lines.append("- " + task.get("description", "")[:250] + " => " + str(task.get("result", ""))[:350])
        memory = "\n".join(summary_lines)[-3000:]
        store.update_agent(agent_id, {"summary_memory": memory})
        entry = {"id": _id(), "agent_id": agent_id, "event_type": "experience_compacted",
                 "description": "Completed task outcomes were summarized into the agent's local context memory.",
                 "data": {"tasks_reviewed": len(recent), "summary": memory}, "created_at": _now()}
        store.add_record("learning_log", entry)
        handler.send_json(200, {"success": True, "learning_log": entry})
        return True
    if action == "traces":
        if method == "GET":
            try:
                limit = max(1, min(100, int(params.get("limit", ["20"])[0])))
            except (TypeError, ValueError):
                limit = 20
            handler.send_json(200, {"traces": store.list_records("traces", agent_id, limit)})
            return True
        return False
    trace_match = re.fullmatch(r"traces/([a-f0-9]{32})", action or "")
    if trace_match and method == "GET":
        trace = store.get_record("traces", agent_id, trace_match.group(1))
        handler.send_json(200 if trace else 404, trace or {"detail": "Trace not found"})
        return True
    if action == "channels":
        if method == "GET":
            handler.send_json(200, {"bindings": store.list_records("channels", agent_id, 100)})
        elif method == "POST":
            try:
                body = _read_optional_body(handler)
                channel_type = body.get("channel_type")
                if not isinstance(channel_type, str) or not channel_type.strip() or len(channel_type) > 80:
                    raise ValueError("Invalid channel_type")
                binding = {"id": _id(), "agent_id": agent_id, "channel_type": channel_type.strip(),
                           "config": body.get("config") if isinstance(body.get("config"), dict) else {},
                           "routing_mode": body.get("routing_mode", "dedicated"), "created_at": _now()}
                store.add_record("channels", binding)
                handler.send_json(201, binding)
            except (ValueError, json.JSONDecodeError) as exc:
                handler.send_json(400, {"detail": str(exc)})
        else:
            return False
        return True
    channel_match = re.fullmatch(r"channels/([a-f0-9]{32})", action or "")
    if channel_match and method == "DELETE":
        handler.send_json(200, {"success": store.delete_record("channels", agent_id, channel_match.group(1))})
        return True
    if action == "state" and method == "GET":
        handler.send_json(200, {"agent": store.get_agent(agent_id), "tasks": store.list_tasks(agent_id),
                                "channels": store.list_records("channels", agent_id, 100),
                                "messages": store.list_records("messages", agent_id, 100), "checkpoint": None})
        return True
    if action == "recover" and method == "POST":
        tasks = store.list_tasks(agent_id) or []
        failed = next((t for t in reversed(tasks) if t.get("status") == "failed"), None)
        if not failed:
            handler.send_json(200, {"recovered": False, "checkpoint": None, "detail": "No failed task is available"})
            return True
        store.update_task(failed["id"], {"status": "pending", "error": None})
        store.set_status(agent_id, "idle")
        handler.send_json(200, {"recovered": True, "checkpoint": {"task_id": failed["id"]}})
        return True
    handler.send_json(405, {"detail": "Method not allowed"})
    return True
