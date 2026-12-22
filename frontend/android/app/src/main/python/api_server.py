from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import datetime
import json
import os
import shutil
import math
import ast
import asyncio
import time
import threading
import tempfile
import httpx
from contextlib import contextmanager
import uuid
import re
import urllib.parse
import hmac
import mimetypes
from tools_engine import execute_tool, get_available_tools

HOST = "127.0.0.1"
PORT = 8000
CODE_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.environ.get("SHIVAM_DATA_DIR", CODE_DIR))
STATIC_DIR = os.path.abspath(os.environ.get(
    "SHIVAM_STATIC_DIR",
    os.path.join(CODE_DIR, "src", "openjarvis", "server", "static")
))
MEMORY_FILE = os.path.join(BASE_DIR, "memory.json")
MEMORY_CATEGORIES_FILE = os.path.join(BASE_DIR, "memory_categories.json")
HISTORY_FILE = os.path.join(BASE_DIR, "chat_history.json")
JARVIS_FILE = os.path.join(CODE_DIR, "jarvis_source.txt")

APPROVALS_FILE = os.path.join(BASE_DIR, "pending_approvals.json")
APPROVAL_LOCK = threading.Lock()
MODELS_CACHE_FILE = os.path.join(BASE_DIR, "models_cache.json")
NOTES_FILE = os.path.join(BASE_DIR, "notes.json")
TASKS_FILE = os.path.join(BASE_DIR, "tasks.json")
REMINDERS_FILE = os.path.join(BASE_DIR, "reminders.json")
SITE_VISITS_FILE = os.path.join(BASE_DIR, "site_visits.json")
TOOL_CREDENTIALS_FILE = os.path.join(BASE_DIR, "tool_credentials.json")
SELF_LEARNING_FILE = os.path.join(BASE_DIR, "self_learning.json")
EMAIL_DRAFTS_FILE = os.path.join(BASE_DIR, "email_drafts.json")
CALENDAR_EVENTS_FILE = os.path.join(BASE_DIR, "calendar_events.json")
FINANCE_FILE = os.path.join(BASE_DIR, "finance_records.json")
TRAVEL_PLANS_FILE = os.path.join(BASE_DIR, "travel_plans.json")
WORKFLOWS_FILE = os.path.join(BASE_DIR, "workflows.json")


def load_tool_credentials():
    data = load_json(TOOL_CREDENTIALS_FILE, {})
    return data if isinstance(data, dict) else {}

def save_tool_credentials(data):
    temp = TOOL_CREDENTIALS_FILE + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.chmod(temp, 0o600)
    os.replace(temp, TOOL_CREDENTIALS_FILE)
    os.chmod(TOOL_CREDENTIALS_FILE, 0o600)

def get_openrouter_api_key():
    """Load the existing OpenRouter key without exposing it in logs or responses."""
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if key:
        return key

    credentials = load_tool_credentials()
    candidates = [
        credentials.get("OPENROUTER_API_KEY"),
        credentials.get("openrouter", {}).get("OPENROUTER_API_KEY")
        if isinstance(credentials.get("openrouter"), dict) else None,
        credentials.get("openrouter", {}).get("api_key")
        if isinstance(credentials.get("openrouter"), dict) else None,
    ]
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()

    env_path = os.path.join(BASE_DIR, ".env")
    try:
        with open(env_path, "r", encoding="utf-8") as env_file:
            for line in env_file:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                name, value = line.split("=", 1)
                if name.strip() == "OPENROUTER_API_KEY":
                    value = value.strip().strip('"').strip("'")
                    if value:
                        return value
    except OSError:
        pass
    return ""

def tavily_web_search(query, max_results=5):
    if not isinstance(query, str) or not query.strip() or len(query) > 500:
        raise ValueError("Search प्रश्न 1 ते 500 अक्षरांचा असावा.")
    if isinstance(max_results, bool) or not isinstance(max_results, int) or not 1 <= max_results <= 10:
        raise ValueError("निकालांची संख्या 1 ते 10 असावी.")
    credentials = load_tool_credentials().get("web_search", {})
    key = credentials.get("TAVILY_API_KEY") if isinstance(credentials, dict) else None
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Settings मध्ये Tavily API Key सेव्ह करा.")
    response = httpx.post(
        "https://api.tavily.com/search",
        json={"api_key": key.strip(), "query": query.strip(),
              "search_depth": "basic", "max_results": max_results,
              "include_answer": True},
        timeout=30
    )
    response.raise_for_status()
    data = response.json()
    results = []
    for item in data.get("results", []):
        if isinstance(item, dict):
            results.append({
                "title": str(item.get("title", ""))[:300],
                "url": str(item.get("url", ""))[:1000],
                "content": str(item.get("content", ""))[:2000]
            })
    return {"query": query.strip(),
            "answer": str(data.get("answer", ""))[:3000],
            "results": results}


def load_approvals():
    data = load_json(APPROVALS_FILE, [])
    return data if isinstance(data, list) else []


def save_approvals(data):
    save_json(APPROVALS_FILE, data)


def set_approval_status(action_id, status, execution_result=None):
    """Update one approval against the latest queue without overwriting concurrent additions."""
    with APPROVAL_LOCK:
        approvals = load_approvals()
        action = next((item for item in approvals if item.get("id") == action_id), None)
        if action is None:
            return False
        action["status"] = status
        if execution_result is not None:
            action["execution_result"] = execution_result
        save_approvals(approvals)
        return True


def create_tool_approval(tool_name, arguments):
    import datetime
    import uuid
    allowed = {
        "save_memory_item", "update_memory_item", "forget_memory_item",
        "add_note", "delete_note"
    }
    if tool_name not in allowed or not isinstance(arguments, dict):
        raise ValueError("या कृतीसाठी मंजुरी तयार करता येत नाही.")
    now = datetime.datetime.now(datetime.timezone.utc)
    action = {
        "id": str(uuid.uuid4()),
        "action_type": "tool_execution",
        "description": "SHIVAM कृती मंजुरी: " + tool_name,
        "payload": {"tool_name": tool_name, "arguments": arguments},
        "permission_key": "assistant.mutate_data",
        "tier": "high",
        "status": "pending",
        "created_at": now.isoformat(),
        "expires_at": (now + datetime.timedelta(minutes=5)).isoformat()
    }
    with APPROVAL_LOCK:
        approvals = load_approvals()
        approvals.append(action)
        save_approvals(approvals)
    return action

def create_approval(app_name):
    import datetime
    import uuid
    allowed_apps = {"chrome", "youtube", "gmail", "whatsapp", "camera", "settings", "phone", "maps", "calendar", "contacts", "messages", "clock", "files"}
    if not isinstance(app_name, str) or app_name.strip().lower() not in allowed_apps:
        raise ValueError("हे App परवानगी यादीत नाही.")
    app_name = app_name.strip().lower()

    now = datetime.datetime.now(datetime.timezone.utc)
    action = {
        "id": str(uuid.uuid4()),
        "action_type": "open_android_app",
        "description": f"{app_name} App उघडण्याची परवानगी",
        "payload": {"app_name": app_name},
        "permission_key": "android.open_app",
        "tier": "medium",
        "status": "pending",
        "created_at": now.isoformat(),
        "expires_at": (now + datetime.timedelta(minutes=5)).isoformat()
    }

    with APPROVAL_LOCK:
        approvals = load_approvals()
        approvals.append(action)
        save_approvals(approvals)
    return action

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def correct_marathi(text):
    """सामान्य मराठी शब्दप्रयोग आणि व्याकरण सुरक्षितपणे सुधारा."""
    if not isinstance(text, str) or not text:
        return text

    text = text.replace("मी शिवम आहे, तुम्हाला AI मदत करायची.", "मी शिवम आहे. मी तुम्हाला AI च्या मदतीने सहाय्य करतो.")

    corrections = {
        "मी तुमचे प्रश्न सोप्या मराठीत उत्तरांसह सोडवतो": "मी तुमच्या प्रश्नांची उत्तरे सोप्या मराठीत देतो",
        "उत्तर देणाराहो": "उत्तर देईन",
        "उत्तर देशोय": "उत्तर देत आहे",
        "इतर भाषा मध्ये": "इतर भाषांमध्ये",
        "तुम्ही कसा समजले?": "तुम्हाला हे समजले का?",
        "आजचा नवीन शिकवणारी गोष्ट": "आजची नवीन शिकवणारी गोष्ट",
        "प्रकाशाची गती कसे जाणवते": "प्रकाशाचा वेग किती आहे?",
        "मला समजला नाही": "मला समजले नाही",
        "मी मदत करू शकतो तुम्हाला": "मी तुम्हाला मदत करू शकतो",
        "तुम्हाला AI मदत करायची": "तुम्हाला AI द्वारे मदत करायची",
        "मी शिवम आहे, तुम्हाला AI मदत करायची": "मी शिवम आहे. मी तुम्हाला AI च्या मदतीने सहाय्य करतो",
        "तुम्ही काय म्हणतो": "तुम्ही काय म्हणता",
        "कृपया करून": "कृपया",
        "माझे नाव आहे शिवम": "माझे नाव शिवम आहे",

        "मला मदत पाहिजे आहे": "मला मदत हवी आहे",
        "मी या माहितीचा स्मरण आता करतो": "ही माहिती मला आठवते",
        "मी या माहितीचे स्मरण आता करतो": "ही माहिती मला आठवते",
        "तुम्हाला ही माहिती आहे का?": "या माहितीमध्ये काही दुरुस्ती आहे का?",
        "काही ओर सांगायचे आहे का?": "आणखी काही सांगायचे आहे का?",
        "काही ओर": "आणखी काही",
        "तुम्ही तिला सोनू म्हणता": "तुम्ही त्यांना सोनू म्हणता",
        "मी प्रयत्न करत आहे": "मी प्रयत्न करीत आहे",
        "तुम्ही मला सांगू शकता": "तुम्ही मला सांगू शकाल का?",
        "हे मला माहिती नाही आहे": "हे मला माहीत नाही",
        "माझ्याकडून चूक झाली आहे": "माझी चूक झाली आहे",
        "तुम्हाला काय पाहिजे आहे": "तुम्हाला काय हवे आहे",

    }

    corrections.update({
        "क्या आप मेरी मदद कर सकते हैं": "तुम्ही मला मदत करू शकता का?",
        "मुझे समझ में नहीं आया": "मला समजले नाही",
        "आप कैसे हैं": "तुम्ही कसे आहात",
        "बहुत अच्छा": "खूप छान",
        "धन्यवाद आपका": "तुमचे आभार",
        "कोई बात नहीं": "काही हरकत नाही",
        "मुझे लगता है": "मला वाटते",
        "अभी के लिए": "सध्यापुरते",
        "इसके अलावा": "याशिवाय",
        "कृपया बताइए": "कृपया सांगा",
    })

    corrections.update({
        "मी तुम्हाला मदत करेल": "मी तुम्हाला मदत करीन",
        "तुम्ही कसा आहात?": "तुम्ही कसे आहात?",
        "तुम्ही कुठे जातो?": "तुम्ही कुठे जाता?",
        "तुम्हाला कसे वाटतो?": "तुम्हाला कसे वाटते?",
        "मला हे समजत नाहीये": "मला हे समजत नाही",
        "मी तुमचे आभारी आहे": "मी तुमचा आभारी आहे",
        "तुमचे स्वागत आहे": "तुमचे मनापासून स्वागत आहे",
    })

    corrections.update({
        "How are you?": "तुम्ही कसे आहात?",
        "I am fine": "मी ठीक आहे",
        "Thank you": "धन्यवाद",
        "Good morning": "शुभ सकाळ",
        "Please help me": "कृपया मला मदत करा",
        "I don't understand": "मला समजत नाही",
        "What is your name?": "तुमचे नाव काय आहे?",
        "Where are you going?": "तुम्ही कुठे जात आहात?",
    })

    for wrong, right in corrections.items():
        text = text.replace(wrong, right)

    text = re.sub(r"[ \\t]{2,}", " ", text)
    text = text.replace("जी २०२१ मध्ये निधन झाली", "ज्यांचे २०२१ मध्ये निधन झाले")
    text = text.replace("जी 2021 मध्ये निधन झाले", "ज्यांचे 2021 मध्ये निधन झाले")
    return text
@contextmanager
def openrouter_stream(client, headers, payload):
    body = dict(payload)

    def send_with_retry(url, req_headers, req_body, provider):
        for attempt in range(3):
            try:
                response = client.send(
                    client.build_request(
                        "POST", url,
                        headers=req_headers,
                        json=req_body
                    ),
                    stream=True
                )
            except httpx.TimeoutException as exc:
                record_recovery_diagnostic(f"{provider}_TIMEOUT_RETRY_{attempt + 1}", exc)
                print(f"[SHIVAM {provider} TIMEOUT RETRY] {attempt + 1}/3: {exc}")
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
                continue
            except httpx.TransportError as exc:
                record_recovery_diagnostic(f"{provider}_TRANSPORT_RETRY_{attempt + 1}", exc)
                print(f"[SHIVAM {provider} RETRY] {attempt + 1}/3: {exc}")
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
                continue

            if (response.status_code in (408, 429) or 500 <= response.status_code <= 599) and attempt < 2:
                retry_after = response.headers.get("Retry-After", "")
                try:
                    retry_delay = min(max(float(retry_after), 0), 30) if retry_after else attempt + 1
                except (TypeError, ValueError):
                    retry_delay = attempt + 1
                record_recovery_diagnostic(f"{provider}_HTTP_{response.status_code}_RETRY_{attempt + 1}", RuntimeError("Provider HTTP retry"))
                print(f"[SHIVAM {provider} RETRY] HTTP {response.status_code}, wait {retry_delay}s, {attempt + 1}/3")
                response.close()
                time.sleep(retry_delay)
                continue
            return response

        raise RuntimeError(provider + " request failed")

    response = None
    try:
        response = send_with_retry(OPENROUTER_URL, headers, body, "OPENROUTER")

        if response.status_code in (402, 404) and body.get("model") != "openrouter/free":
            response.close()
            body["model"] = "openrouter/free"
            body["max_tokens"] = 8192
            body["reasoning"] = {"effort": "low"}
            if body.get("messages") and body["messages"][0].get("role") == "system":
                body["messages"][0]["content"] += "\nसध्या प्रत्यक्ष वापरलेला मॉडेल पर्याय OpenRouter Free Model आहे. त्याला OpenRouter Auto म्हणू नकोस."
            print("[SHIVAM] OpenRouter Free Model वापरत आहे.")
            response = send_with_retry(OPENROUTER_URL, headers, body, "OPENROUTER FREE")

    except httpx.TimeoutException as exc:
        print("[SHIVAM] OpenRouter timeout:", repr(exc))
        if not os.getenv("GROQ_API_KEY"):
            raise
        response = None
    except httpx.TransportError as exc:
        print("[SHIVAM] OpenRouter network failure:", repr(exc))
        if not os.getenv("GROQ_API_KEY"):
            raise
        response = None

    if response is None or (
        (response.status_code in (404, 408, 429) or 500 <= response.status_code <= 599)
        and os.getenv("GROQ_API_KEY")
    ):
        if response is not None:
            print("[SHIVAM] OpenRouter अनुपलब्ध. Groq पर्यायी सेवा वापरत आहे.")
            response.close()

        groq_body = dict(body)
        groq_body["model"] = "openai/gpt-oss-20b"
        groq_body["max_tokens"] = 2048
        groq_body["reasoning_effort"] = "low"
        groq_body.pop("reasoning", None)
        groq_headers = {
            "Authorization": "Bearer " + os.getenv("GROQ_API_KEY"),
            "Content-Type": "application/json"
        }
        try:
            response = send_with_retry(
                "https://api.groq.com/openai/v1/chat/completions",
                groq_headers, groq_body, "GROQ"
            )
        except (httpx.TransportError, httpx.TimeoutException) as exc:
            raise RuntimeError("OpenRouter आणि Groq दोन्ही सेवा उपलब्ध नाहीत: " + str(exc)) from exc
        if response.status_code != 200:
            error_text = response.read().decode("utf-8", errors="replace")
            response.close()
            raise RuntimeError("Groq API error " + str(response.status_code) + ": " + error_text[:1000])
        response.extensions["jarvis_model"] = "Groq: openai/gpt-oss-20b"

    if not response.extensions.get("jarvis_model"):
        response.extensions["jarvis_model"] = body.get("model", "")

    try:
        yield response
    finally:
        response.close()




def friendly_provider_error(status_code, error_text="", provider="AI"):
    messages = {
        401: "AI सेवा वापरण्यासाठी API Key योग्य नाही. API Key तपासा.",
        403: "AI सेवेकडून प्रवेश नाकारला गेला. API परवानग्या तपासा.",
        402: "AI सेवेचा उपलब्ध वापर किंवा क्रेडिट संपला आहे.",
        404: "निवडलेले AI मॉडेल सध्या उपलब्ध नाही.",
        408: "AI सेवेकडून उत्तर मिळण्यास वेळ लागला. पुन्हा प्रयत्न करा.",
        429: "AI सेवेची वापर मर्यादा पूर्ण झाली आहे. थोड्या वेळाने पुन्हा प्रयत्न करा.",
        500: "AI सेवेमध्ये अंतर्गत अडचण आहे. पुन्हा प्रयत्न करा.",
        502: "AI सेवा सध्या योग्य प्रतिसाद देत नाही.",
        503: "AI सेवा तात्पुरती अनुपलब्ध आहे.",
        504: "AI सेवेकडून उत्तर मिळण्यास खूप वेळ लागला."
    }
    try:
        code = int(status_code)
    except (TypeError, ValueError):
        code = 0
    return messages.get(
        code,
        "AI कडून उत्तर मिळवताना अडचण आली. कृपया पुन्हा प्रयत्न करा."
    )


def safe_stream_lines(response, stage):
    completed = False
    interrupted = False
    try:
        try:
            for line in response.iter_lines():
                if isinstance(line, bytes):
                    line = line.decode("utf-8", errors="replace")
                if line.startswith("data:") and line[5:].strip() == "[DONE]":
                    if completed:
                        continue
                    completed = True
                yield line
        except httpx.TimeoutException as exc:
            interrupted = True
            print(f"[SHIVAM STREAM TIMEOUT] {stage}: {exc!r}")
            warning = {
                "choices": [{
                    "delta": {
                        "content": "\\n[उत्तर मिळण्यास वेळ लागला आणि प्रवाह थांबला. उपलब्ध उत्तर येथे दिले आहे.]"
                    }
                }]
            }
            yield "data: " + json.dumps(warning, ensure_ascii=False)
        except (httpx.TransportError, OSError, TimeoutError) as exc:
            interrupted = True
            print(f"[SHIVAM STREAM INTERRUPTED] {stage}: {exc!r}")
            warning = {
                "choices": [{
                    "delta": {
                        "content": "\\n[उत्तराचा प्रवाह मध्येच खंडित झाला. उपलब्ध उत्तर येथे दिले आहे.]"
                    }
                }]
            }
            yield "data: " + json.dumps(warning, ensure_ascii=False)

        if not completed and not interrupted:
            print(f"[SHIVAM STREAM INCOMPLETE] {stage}: DONE event missing")
            warning = {
                "choices": [{
                    "delta": {
                        "content": "\\n[उत्तराचा प्रवाह पूर्ण होण्यापूर्वी थांबला. उपलब्ध उत्तर येथे दिले आहे.]"
                    }
                }]
            }
            yield "data: " + json.dumps(warning, ensure_ascii=False)
    finally:
        try:
            response.close()
        except Exception as exc:
            print(f"[SHIVAM STREAM CLOSE] {stage}: {exc!r}")



def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    os.replace(temp, path)


def load_reminders_data():
    reminders = load_json(REMINDERS_FILE, [])
    if not isinstance(reminders, list):
        return []
    changed = False
    for item in reminders:
        if isinstance(item, dict) and not item.get("id"):
            item["id"] = uuid.uuid4().hex
            changed = True
    if changed:
        save_json(REMINDERS_FILE, reminders)
    return reminders


def load_prompt():
    tree = ast.parse(open(JARVIS_FILE, encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == "base_prompt"
                   for t in node.targets):
                return ast.literal_eval(node.value)
    raise RuntimeError("JARVIS base_prompt सापडला नाही")


def is_sensitive_memory(key, value):
    text = str(key) + " " + str(value)
    if str(key).strip().isdigit():
        return True
    return bool(re.search(
        r"password|passcode|api.?key|secret|token|otp|पासवर्ड|गुप्त.?कळ|"
        r"(?:jarvis|shivam)[-_ ]?\d{3,}",
        text, re.I
    ))



def _read_notes():
    notes = load_json(NOTES_FILE, [])
    if not isinstance(notes, list) or not all(isinstance(item, dict) for item in notes):
        raise ValueError("notes.json मधील माहिती योग्य स्वरूपात नाही.")
    return notes


def _write_notes(notes):
    temp_path = NOTES_FILE + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(notes, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.chmod(temp_path, 0o600)
    os.replace(temp_path, NOTES_FILE)
    os.chmod(NOTES_FILE, 0o600)


def add_note(text, title=""):
    import uuid
    text = str(text).strip()
    title = str(title).strip()
    if not text or len(text) > 10000:
        return {"success": False, "error": "नोंदीचा मजकूर 1 ते 10000 अक्षरांचा असावा."}
    if len(title) > 200:
        return {"success": False, "error": "नोंदीचे शीर्षक 200 अक्षरांपेक्षा मोठे नसावे."}
    notes = _read_notes()
    note = {
        "id": str(uuid.uuid4()),
        "title": title,
        "text": text,
        "created_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    }
    notes.append(note)
    _write_notes(notes)
    return {"success": True, "note": note}


def list_notes():
    notes = _read_notes()
    return {"success": True, "count": len(notes), "notes": notes}


def search_notes(query):
    query = str(query).strip().casefold()
    if not query:
        return {"success": False, "error": "शोधण्यासाठी शब्द द्या."}
    matches = [
        note for note in _read_notes()
        if query in str(note.get("title", "")).casefold()
        or query in str(note.get("text", "")).casefold()
    ]
    return {"success": True, "count": len(matches), "notes": matches}


def delete_note(note_id):
    note_id = str(note_id).strip()
    notes = _read_notes()
    remaining = [note for note in notes if str(note.get("id", "")) != note_id]
    if len(remaining) == len(notes):
        return {"success": False, "error": "या ID ची नोंद सापडली नाही."}
    _write_notes(remaining)
    return {"success": True, "message": "नोंद हटवली आहे."}


def verify_tool_result(result):
    """Tool निकालातील यश, अपयश आणि मंजुरीची प्रतीक्षा वेगळी ओळखा."""
    if not isinstance(result, dict):
        return {"success": result is not None, "status": "success" if result is not None else "error"}
    payload = result.get("result", result)
    if isinstance(payload, dict):
        if payload.get("pending_approval") is True:
            return {"success": False, "status": "pending_approval"}
        if payload.get("success") is False or payload.get("error") or result.get("error"):
            return {"success": False, "status": "error"}
    elif result.get("error"):
        return {"success": False, "status": "error"}
    return {"success": True, "status": "success"}


def retry_read_operation(operation, stage):
    """फक्त सुरक्षित read-only कामात exception आल्यास एकदाच पुनर्प्रयत्न."""
    try:
        return operation()
    except Exception as first_error:
        record_recovery_diagnostic(str(stage) + "_RETRY_1", first_error)
        try:
            time.sleep(0.2)
            return operation()
        except Exception as retry_error:
            record_recovery_diagnostic(str(stage) + "_RETRY_2", retry_error)
            raise


def validate_tool_arguments(tool_name, arguments, tool_specs):
    if not isinstance(arguments, dict):
        return "Tool Arguments अवैध आहेत."
    spec = next((x.get("function", {}) for x in tool_specs
                 if x.get("function", {}).get("name") == tool_name), None)
    if not spec:
        return "हे Tool उपलब्ध किंवा अनुमत नाही."
    schema = spec.get("parameters", {})
    props = schema.get("properties", {})
    if schema.get("additionalProperties") is False and set(arguments) - set(props):
        return "अनोळखी Tool Arguments आहेत."
    for key in schema.get("required", []):
        if key not in arguments:
            return "आवश्यक Tool माहिती अपूर्ण आहे."
    for key, value in arguments.items():
        rule = props.get(key, {})
        kind = rule.get("type")
        valid = (
            kind is None
            or (kind == "string" and isinstance(value, str))
            or (kind == "integer" and isinstance(value, int) and not isinstance(value, bool))
            or (kind == "number" and isinstance(value, (int, float)) and not isinstance(value, bool))
            or (kind == "boolean" and isinstance(value, bool))
            or (kind == "object" and isinstance(value, dict))
            or (kind == "array" and isinstance(value, list))
        )
        if not valid:
            return "Tool मधील " + key + " चा प्रकार चुकीचा आहे."
        if "enum" in rule and value not in rule["enum"]:
            return "Tool मधील " + key + " साठी मूल्य अनुमत नाही."
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in rule and value < rule["minimum"]:
                return key + " किमान मर्यादेपेक्षा कमी आहे."
            if "maximum" in rule and value > rule["maximum"]:
                return key + " कमाल मर्यादेपेक्षा जास्त आहे."
    return None


def classify_user_intent(text):
    """वापरकर्त्याच्या संदेशाचा प्राथमिक हेतू ओळखा."""
    value = str(text or "").casefold()

    rules = (
        ("memory", ("आठव", "मागे सांगितले", "माझी माहिती", "विसर", "जतन कर", "memory", "remember", "previous conversation", "aathav", "athav", "maghe sangitle", "mazi mahiti", "visar", "jatan kar")),
        ("calculation", ("किती बेरीज", "गुणाकार", "भागाकार", "हिशोब", "calculate", "calculator", "solve", " + ", " × ", " ÷ ", "berij", "gunakar", "bhagakar", "hishob", "ganit")),
        ("web_search", ("इंटरनेटवर शोध", "वेब सर्च", "ताजी माहिती", "बातम्या", "शोधून सांग", "search online", "web search", "latest news", "research", "internet var shodh", "taji mahiti", "batmya", "shodhun sang", "सरकारी योजना", "शासकीय योजना", "योजनेची पात्रता", "योजनेचा अर्ज", "government scheme", "government schemes", "scheme eligibility", "सरकारची योजना", "महाराष्ट्र योजना", "पीएम किसान", "pm-kisan", "mahadbt", "आयुष्मान", "घरकुल योजना", "शिष्यवृत्ती", "अनुदान योजना", "योजना पात्रता", "योजनेचा लाभ", "scholarship scheme", "pension scheme")),
        ("weather", ("हवामान", "पाऊस", "तापमान", "थंडी", "weather", "forecast", "havaaman", "hawaman", "paus", "tapman", "thandi")),
        ("time", (
            "आत्ताची वेळ", "आत्ताची वेळ किती", "आत्ता किती वाजले",
            "किती वाजले", "सध्या किती वाजले", "आज तारीख काय",
            "आज कोणता दिवस", "आजची तारीख", "आज कोणता वार",
            "current time", "today's date", "what day is it",
            "atta chi vel", "atta vel kay aahe", "vel kay zali",
            "kiti vajle", "aata kiti vajle", "aatachi vel",
            "aajchi tarikh", "aaj tarikh kay", "aaj konta var",
            "aaj kay vaar aahe", "udya konta var"
        )),
        ("device_action", ("उघड", "सुरू कर", "चालू कर", "बंद कर", "लॉन्च", "open app", "close app", "launch", "ughad", "suru kar", "chalu kar", "band kar", "app ughad")),
    )

    # मागील संभाषणाचा स्पष्ट संदर्भ असल्यास Memory ला प्राधान्य.
    memory_context = (
        "मागील संभाषण", "मागच्या संभाषण", "आधी काय सांगितले", "मागे काय विचारले", "मी आधी काय सांगितले",
        "मी काय विचारले", "तू काय सांगितले", "तुला आठवतं",
        "तुला आठवते", "previous conversation", "what did i ask",
        "what did you tell me", "remember what i said"
    )
    if any(phrase in value for phrase in memory_context):
        return "memory"

    # App चे नाव आणि स्पष्ट कृती दोन्ही असल्यासच Device Action निवड.
    action_phrases = (
        "उघड", "सुरू कर", "चालू कर", "बंद कर", "लॉन्च",
        "open", "close", "launch", "ughad", "suru kar",
        "chalu kar", "band kar", "app ughad"
    )
    app_targets = (
        "youtube", "यूट्यूब", "whatsapp", "व्हॉट्सॲप",
        "व्हॉट्सअॅप", "व्हाट्सअॅप", "chrome", "क्रोम",
        "gmail", "जीमेल", "google maps", "maps", "नकाशे",
        "calendar", "कॅलेंडर", "google photos", "photos", "फोटो",
        "file manager", "files", "फाइल्स",
        "camera", "कॅमेरा", "settings", "setting",
        "सेटिंग", "सेटिंग्स", "phone", "dialer", "फोन"
    )

    def phrase_matches(phrase):
        if re.search(r"[a-z]", phrase):
            pattern = r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])"
            return bool(re.search(pattern, value))
        return phrase in value

    has_action = any(phrase_matches(x) for x in action_phrases)
    has_app_target = any(phrase_matches(x) for x in app_targets)

    if has_action and has_app_target:
        return "device_action"

    # उरलेल्या हेतूंमध्ये सर्वाधिक विशिष्ट जुळणारे वाक्य निवड.
    priority = {
        "time": 5,
        "weather": 4,
        "calculation": 4,
        "memory": 3,
        "web_search": 2,
        "device_action": 1,
    }
    matches = []
    for intent, keywords in rules:
        if intent == "device_action":
            continue
        for word in keywords:
            if phrase_matches(word):
                matches.append((len(word), priority.get(intent, 0), intent))

    if matches:
        return max(matches)[2]
    return "general"


def intent_guidance(intent):
    guidance = {
        "memory": "हा Memory संदर्भातील प्रश्न आहे. आवश्यक असल्यास संबंधित Memory किंवा संभाषण शोधूनच उत्तर दे.",
        "calculation": "हा गणिताचा प्रश्न असू शकतो. शक्य असल्यास smart_calculate Tool वापरून अचूक गणना कर.",
        "weather": "हा हवामानाचा प्रश्न आहे. get_weather Tool वापर आणि उपलब्ध माहितीपुरतेच उत्तर दे.",
        "time": "वेळ, तारीख किंवा वार विचारले असल्यास get_current_time Tool वापर.",
        "device_action": "ही Android कृतीची विनंती असू शकते. आवश्यक Tool वापर; आवश्यक मंजुरीशिवाय कृती करू नकोस.",
        "web_search": "हा ताजी किंवा बदलणारी माहितीचा प्रश्न आहे. web_search Tool वापरून विश्वासार्ह आणि शक्यतो प्राथमिक स्रोत तपास. सरकारी योजनांसाठी केंद्र सरकार, संबंधित मंत्रालय, महाराष्ट्र शासन किंवा अधिकृत योजनेचे पोर्टल यांनाच प्राधान्य दे. पात्रता, लाभाची रक्कम, कागदपत्रे, अर्जाची तारीख आणि स्थिती यांसाठी स्रोताची लिंक व उपलब्ध दिनांक सांग. अधिकृत पुष्टी नसेल तर अंदाजाने उत्तर देऊ नकोस; शोध उपलब्ध नसेल तर ते स्पष्ट सांग.",
        "general": "प्रश्नाचा संदर्भ समजून योग्य Tool आवश्यक असल्यास वापर. माहिती नसेल तर अंदाज लावू नकोस."
    }
    return guidance.get(intent, guidance["general"])


def build_system_prompt():
    prompt = load_prompt()
    prompt = prompt.replace(
        "तुझे नाव JARVIS आहे.",
        "तुझे नाव SHIVAM (शिवम) आहे.",
        1
    )
    prompt = prompt.replace(
        "स्वतःला Flint किंवा Recursive म्हणू नकोस.",
        "स्वतःला JARVIS, Flint किंवा Recursive म्हणू नकोस.",
        1
    )
    prompt += (
        "प्रत्येक उत्तर पाठवण्यापूर्वी मनातल्या मनात मराठी व्याकरण आणि वाक्यरचना तपास. "
        "अर्थहीन, चुकीचे किंवा अर्धवट शब्दप्रयोग वापरू नकोस. "
        "हिंदी आणि मराठी शब्दांची अनावश्यक सरमिसळ करू नकोस. "
        "वाक्य नैसर्गिक, पूर्ण आणि स्पष्ट मराठीत पुन्हा मांड. "
"मी उत्तर देईन, मी उत्तर देत आहे, मला समजले, मी मदत करू शकतो असे योग्य शब्दप्रयोग वापर. "
"लिंग, वचन, काळ, विभक्ती आणि क्रियापद यांचे व्याकरण जुळव. "
"हिंदी ढंगाची वाक्यरचना टाळ आणि संभाषणातील मराठी भाषा नैसर्गिक ठेव. "
"अतिशय अवघड किंवा कृत्रिम शब्दांऐवजी सर्वसामान्यांना समजणारे मराठी शब्द वापर. "
        "उदाहरणार्थ, 'हा वेळतून' असे चुकीचे वाक्य न वापरता 'मी नेहमी सोप्या मराठीत उत्तर देतो' असे लिही. "
        "मागील संभाषणाचा उपलब्ध संदर्भ वापर. "
        "वापरकर्त्याने सध्याची वेळ, तारीख किंवा वार विचारल्यास "
        "get_current_time Tool नक्की वापर. "
        "Tool मधून मिळालेल्या अचूक माहितीनुसारच उत्तर दे. "
        "Android App उघडण्यापूर्वी वापरकर्त्याची स्पष्ट मंजुरी आवश्यक आहे. "
        "मंजुरी मिळेपर्यंत App उघडू नकोस. "
        "जतन केलेली माहिती शोधण्यासाठी search_memory Tool वापर. " +
        "वापरकर्ता आधीच्या संभाषणाचा, निर्णयाचा, पसंतीचा किंवा प्रोजेक्टच्या प्रगतीचा संदर्भ देत असल्यास उत्तर देण्यापूर्वी संबंधित Memory शोध. " +
        "शोधताना प्रश्नातील मुख्य शब्द, प्रोजेक्टचे नाव आणि संबंधित Category वापर. " +
        "सापडलेल्या माहितीचा सध्याच्या प्रश्नाशी संबंध तपासूनच उत्तरात वापर. " +
        "असंबंधित Memory उत्तरात आणू नकोस. " +
        "Memory मध्ये माहिती सापडली नाही तर अंदाजाने जुनी माहिती तयार करू नकोस; स्पष्टपणे सांग. " +
        "वापरकर्त्याने स्पष्टपणे सांगितलेली दीर्घकाळ उपयोगी माहिती ओळखून योग्य Category मध्ये जतन कर. " +
        "भाषा, उत्तर देण्याची पद्धत आणि कायमच्या आवडी preference मध्ये जतन कर. " +
        "प्रोजेक्टचे नाव, उद्दिष्टे, तांत्रिक निर्णय आणि प्रगती project मध्ये जतन कर. " +
        "पुढील संभाषणात उपयोगी ठरणारे स्पष्ट वैयक्तिक संदर्भ personal_context मध्ये जतन कर. " +
"वापरकर्त्याने स्वतःचे नाव, कुटुंबातील सदस्यांची नावे, पती-पत्नी, मुले, आई-वडील किंवा इतर नातेसंबंध कायम लक्षात ठेवण्यास सांगितल्यास ती माहिती जतन करण्यायोग्य समज. " +
"अनेक कुटुंबीयांची माहिती एकाच वेळी दिल्यास सर्व नावे, नाती आणि स्पष्टपणे सांगितलेले तपशील एका व्यवस्थित family_details नोंदीत एकत्र कर. " +
"जतन करण्यापूर्वी search_memory वापरून आधीची family_details किंवा संबंधित नोंद तपास; नवीन माहिती असल्यास योग्य पद्धतीने जतन कर आणि मंजुरी माग. " +
"मंजुरी मिळेपर्यंत माहिती जतन झाल्याचा दावा करू नकोस. मंजुरीनंतर Memory Tool चा निकाल तपासूनच यशस्वी जतन झाल्याचे सांग. " +
        "तात्पुरते प्रश्न, एकदाच केलेल्या विनंत्या किंवा AI चे स्वतःचे अंदाज Memory मध्ये जतन करू नकोस. " +
        "जतन करण्यापूर्वी search_memory वापरून आधीची माहिती तपास. " +
        "माहिती आधीपासून असल्यास नवीन Duplicate तयार करू नकोस. " +
        "नवीन माहिती जतन करण्यासाठी save_memory_item Tool वापर. "
        "नवीन माहिती जतन करण्यापूर्वी Memory मधील Key तपास आणि समान माहिती पुन्हा जतन करू नकोस. "
        "आधीची माहिती बदलण्याची स्पष्ट विनंती असल्यास update_memory_item Tool वापर. "
        "जतन केलेली माहिती विसरण्याची स्पष्ट विनंती असल्यास forget_memory_item Tool वापर. "
        "Update किंवा Forget करण्यापूर्वी संबंधित अचूक Memory Key शोध. "
        "Key निश्चित नसेल तर स्पष्टीकरण विचार. "
        "पासवर्ड, API Keys, OTP किंवा संवेदनशील माहिती जतन करू नकोस. "
        "Memory Tool यशस्वी झाल्याशिवाय माहिती जतन, अपडेट किंवा हटवली असे सांगू नकोस. "
        "तथ्यात्मक प्रश्नांची उत्तरे देताना उपलब्ध पुरावा आणि खात्री यांचा विचार कर. "
        "माहिती खात्रीशीर नसेल तर अनिश्चितता स्पष्ट सांग; अंदाजाला तथ्य म्हणून मांडू नकोस. "
        "गणिती उत्तरासाठी उपलब्ध Calculator Tool वापर आणि त्याचा निकाल बदलू नकोस. "
        "वेळ, हवामान, डिव्हाइस आणि Memory बाबत प्रत्यक्ष Tool निकालालाच प्राधान्य दे. "
        "महत्त्वाचे तथ्य सांगण्यापूर्वी उपलब्ध पुरावे तपास. "
        "ताजी किंवा बदलणारी माहिती असल्यास Web Search किंवा योग्य Tool वापर. "
        "सरकारी योजना, पात्रता, लाभ, कागदपत्रे, अर्ज प्रक्रिया, अंतिम तारीख किंवा अर्जस्थिती विचारल्यास Web Search Tool वापरून केंद्र किंवा संबंधित राज्य सरकारच्या अधिकृत वेबसाइटना प्राधान्य दे. " +
        "महाराष्ट्रातील योजनांसाठी महाराष्ट्र शासनाचे अधिकृत पोर्टल आणि केंद्राच्या योजनांसाठी संबंधित मंत्रालयाचे अधिकृत पोर्टल तपास. " +
        "योजनेचे नाव, पात्रता, लाभाची रक्कम, तारीख किंवा कागदपत्रे अधिकृत स्रोताने पुष्टी न केल्यास निश्चित म्हणून सांगू नकोस. " +
        "अधिकृत स्रोत उपलब्ध नसल्यास ते स्पष्ट सांग आणि अर्जापूर्वी अधिकृत विभागाकडून खात्री करण्यास सांग. " +
        "Search किंवा Tool वापरला नसेल तर तपासल्याचा दावा करू नकोस. "
        "स्रोतांमध्ये विरोधाभास असल्यास तो स्पष्ट सांग. "
        "पुरावा अपुरा असल्यास संभाव्य उत्तर आणि खात्रीशीर तथ्य यांत फरक ठेव. "
        "नावे, तारखा, आकडे, आवृत्त्या आणि तांत्रिक तपशील स्वतःहून तयार करू नकोस. "
        "Tool कडून मिळालेला निकाल बदलू नकोस किंवा त्यात नसलेली माहिती जोडू नकोस. "
        "Memory मधील जुनी माहिती सध्याची आहे असे पडताळणीशिवाय सांगू नकोस. "
        "उत्तर देण्यासाठी आवश्यक माहिती उपलब्ध नसेल तर स्पष्टपणे सांग किंवा एक नेमका प्रश्न विचार. "
        "Tool अपयशी ठरल्यास कृती पूर्ण झाली असे सांगू नकोस. "
        "वापरकर्त्याने दिलेली माहिती आणि तुझा निष्कर्ष यांत फरक स्पष्ट ठेव. "
        "उत्तर प्रश्नापुरते नेमके, सुसंगत आणि अनावश्यक पुनरावृत्तीविरहित ठेव. "
    )

    memory = load_json(MEMORY_FILE, {})
    categories = load_json(MEMORY_CATEGORIES_FILE, {})
    allowed_categories = ("preference", "project", "personal_context", "general")

    if isinstance(memory, dict) and memory:
        if not isinstance(categories, dict):
            categories = {}

        grouped = {category: [] for category in allowed_categories}
        for key, value in memory.items():
            if not isinstance(value, str) or is_sensitive_memory(key, value):
                continue

            category = categories.get(key, "general")
            if category not in allowed_categories:
                category = "general"

            grouped[category].append("- " + str(key) + ": " + value)

        labels = {
            "preference": "वापरकर्त्याच्या पसंती",
            "project": "प्रोजेक्ट माहिती",
            "personal_context": "वैयक्तिक संदर्भ",
            "general": "इतर माहिती"
        }

        sections = []
        for category in allowed_categories:
            if grouped[category]:
                sections.append(
                    labels[category] + ":\\n" + "\\n".join(grouped[category][-20:])
                )

        if sections:
            prompt += "\\nलक्षात ठेवलेली माहिती (Category नुसार):\\n"
            prompt += "\\n".join(sections)[:3000]

    return prompt






def infer_memory_category(key, value):
    """माहितीच्या आशयानुसार प्राथमिक Memory Category निवडा."""
    text = (str(key) + " " + str(value)).casefold()

    preference_words = (
        "पसंती", "आवड", "सूचना", "कार्यपद्धती", "नेहमी",
        "कायम", "preference", "prefer", "always", "style"
    )
    project_words = (
        "प्रोजेक्ट", "प्रकल्प", "कोड", "अॅप", "ॲप",
        "project", "github", "termux", "api", "development"
    )
    personal_words = (
        "माझे नाव", "माझं नाव", "माझे काम", "माझा व्यवसाय",
        "my name", "my job", "my business", "family"
    )

    if any(word in text for word in preference_words):
        return "preference"
    if any(word in text for word in project_words):
        return "project"
    if any(word in text for word in personal_words):
        return "personal_context"
    return "general"


def memory_integrity_check():
    """Memory आणि Category फाइलमधील सुसंगतता तपासा; नोंदी बदलू नका."""
    memory = load_json(MEMORY_FILE, {})
    categories = load_json(MEMORY_CATEGORIES_FILE, {})
    if not isinstance(memory, dict):
        return {"error": "Memory फाइलमध्ये वैध Dictionary नाही."}
    if not isinstance(categories, dict):
        return {"error": "Category फाइलमध्ये वैध Dictionary नाही."}

    allowed = ("preference", "project", "personal_context", "general")
    missing = sum(1 for key in memory if key not in categories)
    invalid = sum(1 for key in memory if categories.get(key, "general") not in allowed)
    orphan = sum(1 for key in categories if key not in memory)
    sensitive = sum(
        1 for key, value in memory.items()
        if isinstance(value, str) and is_sensitive_memory(key, value)
    )

    return {
        "total_memory": len(memory),
        "total_categories": len(categories),
        "missing_categories": missing,
        "invalid_categories": invalid,
        "orphan_categories": orphan,
        "sensitive_entries_excluded_from_search": sensitive,
        "integrity": "needs_attention" if (missing or invalid or orphan) else "ok",
        "note": "हा तपासणी अहवाल आहे. कोणतीही Memory नोंद बदललेली नाही."
    }






def memory_dashboard():
    """Memory ची Category नुसार आकडेवारी आणि आरोग्य दाखवा."""
    memory = load_json(MEMORY_FILE, {})
    categories = load_json(MEMORY_CATEGORIES_FILE, {})
    if not isinstance(memory, dict):
        return {"error": "Memory फाइल अवैध आहे."}
    if not isinstance(categories, dict):
        categories = {}
    counts = {"preference": 0, "project": 0, "personal_context": 0, "general": 0}
    sensitive = 0
    for key, value in memory.items():
        if not isinstance(key, str) or not isinstance(value, str):
            continue
        if is_sensitive_memory(key, value):
            sensitive += 1
            continue
        category = categories.get(key) or infer_memory_category(key, value)
        if category not in counts:
            category = "general"
        counts[category] += 1
    return {
        "total_safe_memories": sum(counts.values()),
        "category_counts": counts,
        "sensitive_entries_excluded": sensitive,
        "backup_count": list_memory_backups().get("count", 0)
    }


def detect_memory_conflicts():
    """समान अर्थाच्या Key मधील संभाव्य विरोधाभास शोधा; बदल करू नका."""
    memory = load_json(MEMORY_FILE, {})
    if not isinstance(memory, dict):
        return {"error": "Memory फाइल अवैध आहे."}
    entries = []
    for key, value in memory.items():
        if not isinstance(key, str) or not isinstance(value, str):
            continue
        if is_sensitive_memory(key, value):
            continue
        words = set(re.findall(r"[a-zA-Z0-9अ-ह]+", key.lower()))
        if words:
            entries.append((key, value, words))
    conflicts = []
    for i, (key1, value1, words1) in enumerate(entries):
        for key2, value2, words2 in entries[i + 1:]:
            overlap = len(words1 & words2) / max(1, min(len(words1), len(words2)))
            if overlap >= 0.6 and value1.strip().casefold() != value2.strip().casefold():
                conflicts.append({
                    "key_1": key1, "value_1": value1,
                    "key_2": key2, "value_2": value2,
                    "reason": "समान Key शब्द; मूल्य वेगवेगळे. कृपया पडताळा."
                })
                if len(conflicts) >= 30:
                    break
        if len(conflicts) >= 30:
            break
    return {"possible_conflicts": len(conflicts), "items": conflicts,
            "note": "ही संभाव्य जुळणी आहे; आपोआप कोणतीही Memory बदललेली नाही."}


def recall_conversation_context(query="", limit=8):
    """जुन्या संभाषणातून सर्वाधिक संबंधित संदर्भ शोधा."""
    if not isinstance(query, str) or not query.strip():
        return {"error": "शोधण्यासाठी प्रश्न किंवा शब्द आवश्यक आहेत."}

    try:
        limit = max(1, min(int(limit), 12))
    except (TypeError, ValueError):
        limit = 8

    history = load_history()
    normalized_query = " ".join(query.casefold().split())
    stop_words = {
        "आहे", "आहेत", "होते", "होता", "होती", "मला", "माझे",
        "माझा", "माझी", "तुझे", "तुमचे", "काय", "कसे", "कशी",
        "आणि", "किंवा", "कर", "करा", "the", "is", "are", "was",
        "what", "when", "where", "how", "did", "you", "me"
    }
    terms = [
        term for term in re.findall(r"[^\W_]+", normalized_query, re.UNICODE)
        if len(term) > 1 and term not in stop_words
    ]

    if not terms:
        return {"query": query, "matches": [], "count": 0}

    matches = []
    for position, item in enumerate(history):
        content = item.get("content", "")
        if not isinstance(content, str):
            continue

        lowered = " ".join(content.casefold().split())
        score = sum(min(lowered.count(term), 3) for term in set(terms))

        if normalized_query in lowered:
            score += 5

        if score:
            matches.append({
                "role": item.get("role", ""),
                "content": content[:700],
                "match_score": score,
                "_position": position
            })

    matches.sort(
        key=lambda item: (item["match_score"], item["_position"]),
        reverse=True
    )

    results = [
        {key: value for key, value in item.items() if key != "_position"}
        for item in matches[:limit]
    ]
    return {"query": query, "matches": results, "count": len(results)}

def preview_memory_backup(filename):
    """Backup पुनर्संचयित करण्यापूर्वी सुरक्षितपणे तपासा; फाइल बदलू नका."""
    if not isinstance(filename, str) or os.path.basename(filename) != filename:
        return {"error": "Backup फाइलचे नाव अवैध आहे."}
    if not filename.endswith(".json") or not filename.startswith(("memory_", "memory_categories_")):
        return {"error": "ही अनुमत Memory Backup फाइल नाही."}
    path = os.path.join(BASE_DIR, "MEMORY_BACKUPS", filename)
    if not os.path.isfile(path):
        return {"error": "Backup फाइल सापडली नाही."}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {"error": "Backup मधील JSON Dictionary नाही."}
        return {
            "valid": True,
            "filename": filename,
            "entries": len(data),
            "size_bytes": os.path.getsize(path),
            "restore_status": "preview_only",
            "message": "Backup वैध आहे. मूळ Memory मध्ये कोणताही बदल केलेला नाही."
        }
    except Exception as exc:
        return {"valid": False, "error": type(exc).__name__}


def list_memory_backups():
    """स्थानिक Memory Backups ची यादी आणि JSON वैधता तपासा."""
    folder = os.path.join(BASE_DIR, "MEMORY_BACKUPS")
    if not os.path.isdir(folder):
        return {"count": 0, "backups": [], "message": "अजून Backup उपलब्ध नाही."}

    backups = []
    for filename in sorted(os.listdir(folder), reverse=True):
        if not filename.endswith(".json"):
            continue
        if not filename.startswith(("memory_", "memory_categories_")):
            continue

        path = os.path.join(folder, filename)
        try:
            with open(path, "r", encoding="utf-8") as f:
                json.load(f)
            valid = True
        except Exception:
            valid = False

        stat = os.stat(path)
        backups.append({
            "file": filename,
            "valid_json": valid,
            "size_bytes": stat.st_size,
            "modified": datetime.datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds")
        })

    return {"count": len(backups), "backups": backups[:20]}


def backup_memory_state():
    """Memory बदलण्यापूर्वी पडताळलेला बॅकअप; जुने बॅकअप कधीही आपोआप हटवू नका."""
    stage = "backup_start"
    folder = os.path.join(BASE_DIR, "MEMORY_BACKUPS")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    created = []

    for name in ("memory.json", "memory_categories.json"):
        source = os.path.join(BASE_DIR, name)
        if not os.path.isfile(source):
            print("[SHIVAM MEMORY]", stage, name, "not_present")
            continue

        stage = "backup_" + name
        with open(source, "r", encoding="utf-8") as src:
            original = json.load(src)
        if not isinstance(original, dict):
            raise ValueError(name + " मध्ये JSON Dictionary अपेक्षित आहे.")

        target_name = name.replace(".json", "_" + stamp + ".json")
        target = os.path.join(folder, target_name)
        shutil.copy2(source, target)
        with open(target, "r", encoding="utf-8") as check:
            copied = json.load(check)
        if copied != original:
            raise IOError("Backup पडताळणी अयशस्वी: " + target_name)
        created.append(target_name)
        print("[SHIVAM MEMORY]", stage, "verified", target_name)

    return created


def _write_memory_json_atomic(path, data):
    """त्याच फोल्डरमध्ये temp लिहा, fsync व JSON पडताळणी करूनच replace करा."""
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=BASE_DIR,
            prefix=".memory-safe-", suffix=".tmp", delete=False
        ) as temp:
            temp_path = temp.name
            json.dump(data, temp, ensure_ascii=False, indent=4)
            temp.write("\n")
            temp.flush()
            os.fsync(temp.fileno())

        with open(temp_path, "r", encoding="utf-8") as check:
            verified = json.load(check)
        if verified != data:
            raise IOError("तात्पुरत्या JSON फाइलची पडताळणी अयशस्वी.")

        os.replace(temp_path, path)
        temp_path = None
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def save_memory_item(key, value, category="general"):
    stage = "validate"
    try:
        if not isinstance(key, str) or not isinstance(value, str):
            return {"success": False, "error": "Memory माहिती अवैध आहे.", "stage": stage}

        key = key.strip()[:80]
        value = " ".join(value.strip().split())[:500]

        if not key or not value:
            return {"success": False, "error": "Memory Key आणि Value आवश्यक आहेत.", "stage": stage}
        allowed_categories = ("preference", "project", "personal_context", "general")
        if category in (None, "", "auto"):
            category = infer_memory_category(key, value)
        if category not in allowed_categories:
            return {"success": False, "error": "Memory Category अवैध आहे.", "stage": stage}
        if is_sensitive_memory(key, value):
            return {"success": False, "error": "संवेदनशील माहिती सुरक्षिततेसाठी Memory मध्ये जतन केली जाणार नाही.", "stage": stage}

        stage = "read_existing_memory"
        if os.path.exists(MEMORY_FILE):
            with open(MEMORY_FILE, "r", encoding="utf-8") as source:
                memory = json.load(source)
            if not isinstance(memory, dict):
                raise ValueError("memory.json मध्ये JSON Dictionary अपेक्षित आहे; मूळ फाइल बदललेली नाही.")
        else:
            memory = {}

        normalized_value = " ".join(
            re.sub(r"[^\w\s]", " ", value.casefold()).split()
        )
        for existing_key, existing_value in memory.items():
            if not isinstance(existing_value, str):
                continue
            existing_normalized = " ".join(
                re.sub(r"[^\w\s]", " ", existing_value.casefold()).split()
            )
            if existing_normalized == normalized_value:
                if existing_key == key:
                    return {"success": True, "result": "हीच Memory आधीपासून जतन आहे. Duplicate तयार केली नाही."}
                return {
                    "success": True,
                    "result": "ही माहिती आधीपासून '" + str(existing_key) +
                              "' या Key खाली जतन आहे. Duplicate तयार केली नाही."
                }

        if key in memory:
            return {
                "success": False,
                "error": "ही Key आधीपासून अस्तित्वात आहे. जुनी माहिती बदलण्यासाठी update_memory_item वापरा.",
                "stage": "duplicate_key"
            }

        stage = "read_existing_categories"
        if os.path.exists(MEMORY_CATEGORIES_FILE):
            with open(MEMORY_CATEGORIES_FILE, "r", encoding="utf-8") as source:
                categories = json.load(source)
            if not isinstance(categories, dict):
                raise ValueError("memory_categories.json मध्ये JSON Dictionary अपेक्षित आहे; मूळ फाइल बदललेली नाही.")
        else:
            categories = {}

        stage = "backup"
        backups = backup_memory_state()

        updated_memory = dict(memory)
        updated_memory[key] = value
        updated_categories = dict(categories)
        updated_categories[key] = category

        stage = "write_memory"
        _write_memory_json_atomic(MEMORY_FILE, updated_memory)
        print("[SHIVAM MEMORY]", stage, "success", "entries", len(updated_memory))

        try:
            stage = "write_categories"
            _write_memory_json_atomic(MEMORY_CATEGORIES_FILE, updated_categories)
            print("[SHIVAM MEMORY]", stage, "success", "entries", len(updated_categories))
        except Exception:
            stage = "rollback_memory"
            _write_memory_json_atomic(MEMORY_FILE, memory)
            print("[SHIVAM MEMORY]", stage, "success")
            raise

        print("[SHIVAM MEMORY]", "complete", "key_saved", "category", category)
        return {
            "success": True,
            "result": "नवीन Memory सुरक्षितपणे जतन झाली. Category: " + category,
            "stage": "complete",
            "backups": backups
        }

    except Exception as exc:
        print("[SHIVAM MEMORY ERROR]", stage, type(exc).__name__, str(exc)[:300])
        try:
            record_recovery_diagnostic("save_memory_item:" + stage, exc)
        except Exception as diagnostic_error:
            print("[SHIVAM MEMORY DIAGNOSTIC ERROR]", type(diagnostic_error).__name__)
        return {
            "success": False,
            "error": "Memory जतन करता आली नाही.",
            "stage": stage,
            "reason": type(exc).__name__ + ": " + str(exc)[:200],
            "original_data_preserved": True
        }

def auto_save_explicit_preference(user_text):
    """स्पष्टपणे सांगितलेली कायमची माहिती मंजुरीसाठी जतन करा."""
    if not isinstance(user_text, str):
        return None
    text = user_text.strip()
    patterns = [
        r"^(?:हे|ही|हा)\s+(?:लक्षात ठेव|आठवणीत ठेव|जतन कर|नोंद करून ठेव)[,:\s]*(?:की\s*)?(.+)$",
        r"^(.+?)\s*,?\s*(?:हे|ही|हा)?\s*(?:लक्षात ठेव|आठवणीत ठेव|जतन कर|नोंद करून ठेव)[.!।\s]*$",
        r"^माझे\s+(.+?)\s+(?:लक्षात ठेव|आठवणीत ठेव|जतन कर)[.!।\s]*$",
    ]
    value = None
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            value = match.group(1).strip(" \t\n\"'“”‘’.,।")
            break
    if not value or len(value) > 500:
        return None
    if re.search(r"password|api.?key|otp|पासवर्ड|गुप्त.?कळ", value, re.I):
        return None
    with APPROVAL_LOCK:
        for action in load_approvals():
            payload = action.get("payload", {})
            arguments = payload.get("arguments", {}) if isinstance(payload, dict) else {}
            if (action.get("status") == "pending"
                    and payload.get("tool_name") == "save_memory_item"
                    and arguments.get("value") == value):
                print("[SHIVAM VOICE MEMORY] Duplicate approval reused")
                return action
    result = create_tool_approval("save_memory_item", {
        "key": "आवाजातून-जतन-" + datetime.datetime.now().strftime("%Y%m%d%H%M%S"),
        "value": value,
        "category": "auto",
    })
    print("[SHIVAM VOICE MEMORY APPROVAL]", result)
    return result

def update_memory_item(key, value):
    if not isinstance(key, str) or not isinstance(value, str):
        return {"error": "Memory माहिती अवैध आहे."}

    key = key.strip()[:80]
    value = " ".join(value.strip().split())[:500]

    if not key or not value:
        return {"error": "Memory Key आणि Value आवश्यक आहेत."}

    if is_sensitive_memory(key, value):
        return {"error": "संवेदनशील माहिती सुरक्षिततेसाठी Memory मध्ये अपडेट केली जाणार नाही."}

    memory = load_json(MEMORY_FILE, {})
    if not isinstance(memory, dict) or key not in memory:
        return {"error": "ही Memory Key सापडली नाही."}

    normalized_value = " ".join(
        __import__("re").sub(r"[^\\w\\s]", " ", value.casefold()).split()
    )
    for other_key, other_value in memory.items():
        if other_key == key or not isinstance(other_value, str):
            continue
        existing = " ".join(
            __import__("re").sub(r"[^\\w\\s]", " ", other_value.casefold()).split()
        )
        if existing == normalized_value:
            return {"error": "ही माहिती दुसऱ्या '" + str(other_key) + "' Key खाली आधीपासून आहे."}

    if memory[key] == value:
        return {"result": "माहिती आधीपासून तशीच आहे. बदल केला नाही."}

    backup_memory_state()
    memory[key] = value
    save_json(MEMORY_FILE, memory)
    return {"result": "Memory यशस्वीपणे अपडेट झाली."}


def forget_memory_item(key):
    if not isinstance(key, str) or not key.strip():
        return {"error": "अचूक Memory Key आवश्यक आहे."}

    key = key.strip()
    memory = load_json(MEMORY_FILE, {})

    if not isinstance(memory, dict) or key not in memory:
        return {"error": "ही Memory Key सापडली नाही."}

    backup_memory_state()
    del memory[key]
    save_json(MEMORY_FILE, memory)
    categories = load_json(MEMORY_CATEGORIES_FILE, {})
    if isinstance(categories, dict) and key in categories:
        del categories[key]
        save_json(MEMORY_CATEGORIES_FILE, categories)
    return {"result": "निवडलेली Memory हटवली आहे."}



def memory_maintenance():
    """फक्त अवैध नोंदी आणि अनाथ Category नोंदी साफ करा."""
    memory = load_json(MEMORY_FILE, {})
    categories = load_json(MEMORY_CATEGORIES_FILE, {})

    if not isinstance(memory, dict):
        memory = {}
    if not isinstance(categories, dict):
        categories = {}

    clean_memory = {
        key: value for key, value in memory.items()
        if isinstance(key, str) and key.strip()
        and isinstance(value, str) and value.strip()
    }
    clean_categories = {
        key: value for key, value in categories.items()
        if key in clean_memory
    }

    removed = len(memory) - len(clean_memory)
    removed_categories = len(categories) - len(clean_categories)

    if removed:
        save_json(MEMORY_FILE, clean_memory)
    if removed_categories:
        save_json(MEMORY_CATEGORIES_FILE, clean_categories)

    return {
        "removed_invalid": removed,
        "removed_orphan_categories": removed_categories
    }


def smart_calculate(expression):
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 200:
        raise ValueError("गणिती उदाहरण अवैध आहे.")
    digit_map = str.maketrans("०१२३४५६७८९", "0123456789")
    expression = expression.translate(digit_map)
    expression = expression.replace("^", "**").replace("×", "*").replace("÷", "/").replace(",", "")

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp):
            a, b = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(b) > 100:
                raise ValueError("घातांक खूप मोठा आहे.")
            operations = {
                ast.Add: lambda: a + b, ast.Sub: lambda: a - b,
                ast.Mult: lambda: a * b, ast.Div: lambda: a / b,
                ast.FloorDiv: lambda: a // b, ast.Mod: lambda: a % b,
                ast.Pow: lambda: a ** b
            }
            operation = operations.get(type(node.op))
            if operation is None:
                raise ValueError("अवैध गणिती क्रिया.")
            return operation()
        if isinstance(node, ast.UnaryOp):
            value = evaluate(node.operand)
            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.UAdd):
                return value
        raise ValueError("हे गणित समजले नाही.")

    result = evaluate(ast.parse(expression, mode="eval"))
    if type(result) not in (int, float) or not math.isfinite(result) or abs(result) > 1e100:
        raise ValueError("उत्तर मर्यादेबाहेर आहे.")
    return result



def smart_unit_convert(value, from_unit, to_unit):
    """सामान्य एककांचे सुरक्षित रूपांतर."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("रूपांतरासाठी वैध संख्या आवश्यक आहे.")
    if abs(value) > 1e100:
        raise ValueError("दिलेली संख्या खूप मोठी आहे.")

    aliases = {
        "km": ("length", 1000.0), "kilometer": ("length", 1000.0), "kilometers": ("length", 1000.0), "किमी": ("length", 1000.0),
        "m": ("length", 1.0), "meter": ("length", 1.0), "meters": ("length", 1.0), "मीटर": ("length", 1.0),
        "cm": ("length", 0.01), "centimeter": ("length", 0.01), "सेंमी": ("length", 0.01),
        "mm": ("length", 0.001), "millimeter": ("length", 0.001),
        "mi": ("length", 1609.344), "mile": ("length", 1609.344), "miles": ("length", 1609.344),
        "ft": ("length", 0.3048), "feet": ("length", 0.3048), "foot": ("length", 0.3048),
        "in": ("length", 0.0254), "inch": ("length", 0.0254), "inches": ("length", 0.0254),
        "kg": ("mass", 1.0), "kilogram": ("mass", 1.0), "किलो": ("mass", 1.0),
        "g": ("mass", 0.001), "gram": ("mass", 0.001), "grams": ("mass", 0.001), "ग्रॅम": ("mass", 0.001),
        "mg": ("mass", 0.000001), "milligram": ("mass", 0.000001),
        "lb": ("mass", 0.45359237), "lbs": ("mass", 0.45359237), "pound": ("mass", 0.45359237),
        "l": ("volume", 1.0), "liter": ("volume", 1.0), "litre": ("volume", 1.0), "लिटर": ("volume", 1.0),
        "ml": ("volume", 0.001), "milliliter": ("volume", 0.001), "millilitre": ("volume", 0.001), "मिली": ("volume", 0.001),
        "s": ("time", 1.0), "sec": ("time", 1.0), "second": ("time", 1.0), "seconds": ("time", 1.0),
        "min": ("time", 60.0), "minute": ("time", 60.0), "minutes": ("time", 60.0),
        "h": ("time", 3600.0), "hr": ("time", 3600.0), "hour": ("time", 3600.0), "hours": ("time", 3600.0),
        "day": ("time", 86400.0), "days": ("time", 86400.0),
        "c": ("temperature", None), "°c": ("temperature", None), "celsius": ("temperature", None), "सेल्सिअस": ("temperature", None),
        "f": ("temperature", None), "°f": ("temperature", None), "fahrenheit": ("temperature", None),
    }

    source = str(from_unit).strip().casefold()
    target = str(to_unit).strip().casefold()
    if source not in aliases or target not in aliases:
        raise ValueError("एकक ओळखता आले नाही. km, m, cm, kg, g, l, ml, c, f अशी एकके वापरा.")
    source_type, source_factor = aliases[source]
    target_type, target_factor = aliases[target]
    if source_type != target_type:
        raise ValueError("वेगवेगळ्या प्रकारच्या एककांचे रूपांतर करता येत नाही.")

    result = float(value)
    if source_type == "temperature":
        if source in ("c", "°c", "celsius", "सेल्सिअस"):
            result = result * 9 / 5 + 32 if target in ("f", "°f", "fahrenheit") else result
        else:
            result = (result - 32) * 5 / 9 if target in ("c", "°c", "celsius", "सेल्सिअस") else result
    else:
        result = result * source_factor / target_factor

    if not math.isfinite(result) or abs(result) > 1e100:
        raise ValueError("रूपांतराचे उत्तर मर्यादेबाहेर आहे.")
    return {"value": value, "from_unit": from_unit, "to_unit": to_unit, "converted_value": round(result, 10)}

def search_memory(query="", category="", limit=10):
    allowed_categories = ("preference", "project", "personal_context", "general")
    importance = {
        "preference": 4,
        "project": 3,
        "personal_context": 2,
        "general": 1
    }

    if not isinstance(query, str) or not isinstance(category, str):
        return {"error": "शोध माहिती अवैध आहे."}

    query = query.strip()[:100].casefold()
    category = category.strip()

    if category and category not in allowed_categories:
        return {"error": "Memory Category अवैध आहे."}
    if not query and not category:
        return {"error": "शोधण्यासाठी Query किंवा Category आवश्यक आहे."}

    try:
        limit = max(1, min(int(limit), 10))
    except (TypeError, ValueError):
        limit = 10

    cleanup = memory_maintenance()
    memory = load_json(MEMORY_FILE, {})
    categories = load_json(MEMORY_CATEGORIES_FILE, {})

    if not isinstance(memory, dict):
        memory = {}
    if not isinstance(categories, dict):
        categories = {}

    matches = []
    for key, value in memory.items():
        if not isinstance(value, str) or is_sensitive_memory(key, value):
            continue

        item_category = categories.get(key, "general")
        if item_category not in allowed_categories:
            item_category = "general"

        if category and item_category != category:
            continue
        if query and query not in (str(key) + " " + value).casefold():
            continue

        matches.append({
            "key": str(key),
            "value": value,
            "category": item_category,
            "importance": importance[item_category]
        })

    matches.sort(key=lambda item: item["importance"], reverse=True)

    return {
        "count": min(len(matches), limit),
        "matches": matches[:limit],
        "cleanup": cleanup
    }


def normalize_history(history):
    if not isinstance(history, list):
        return []

    valid = []
    for item in history:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = item.get("content")
        if role not in ("user", "assistant"):
            continue
        if not isinstance(content, str) or not content.strip():
            continue

        message = {"role": role, "content": content}
        if valid and valid[-1] == message:
            continue
        valid.append(message)

    return valid[-20:]


def load_history():
    return normalize_history(load_json(HISTORY_FILE, []))


def save_history(history):
    valid = normalize_history(history)
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=BASE_DIR,
            prefix=".chat_history_",
            suffix=".tmp",
            delete=False
        ) as temp:
            temp_path = temp.name
            json.dump(valid, temp, ensure_ascii=False, indent=2)
            temp.flush()
            os.fsync(temp.fileno())

        os.replace(temp_path, HISTORY_FILE)
    except Exception as exc:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
        print("[SHIVAM HISTORY] Save error:", str(exc))




def build_adaptive_conversation_guidance(user_text, history):
    """प्रश्न आणि संभाषणाच्या संदर्भानुसार पूरक सूचना."""
    text = str(user_text or "").strip().casefold()
    recent = [x for x in history[-6:] if isinstance(x, dict)]
    guidance = [
        "आधीचा संदर्भ प्रश्नाशी संबंधित असेल तरच वापर.",
        "कृती केली नसताना केल्याचा दावा करू नकोस.",
        "एकच आवश्यक माहिती कमी असेल तर एकच स्पष्ट प्रश्न विचार."
    ]
    if any(w in text for w in ("कसे करू", "कसं करू", "how to", "पद्धत", "स्टेप")):
        guidance.append("प्रक्रिया सोप्या क्रमवार टप्प्यांत समजाव.")
    if any(w in text for w in ("तुला आठवतं", "आधी सांगितलं", "मागच्या वेळी", "पूर्वी", "याआधी")):
        guidance.append("जुना संदर्भ उपलब्ध नसेल तर अंदाज बांधू नकोस.")
    if any(w in text for w in ("तुलना", "फरक", "compare", "vs")):
        guidance.append("पर्यायांची समान निकषांवर तुलना करून निष्कर्ष दे.")
    if len(recent) >= 4:
        guidance.append("अलीकडील पूर्ण निर्णयांची अनावश्यक पुनरावृत्ती टाळ.")
    return "Adaptive Conversation मार्गदर्शन: " + " ".join(guidance)


def build_personal_context_guidance(user_text):
    """जतन केलेल्या पसंती आणि संबंधित वैयक्तिक संदर्भ संभाषणात जोडा."""
    sections = []
    seen = set()
    for category, label in (
        ("preference", "वापरकर्त्याच्या कायमच्या पसंती"),
        ("project", "चालू प्रकल्पांचे संदर्भ"),
        ("personal_context", "उपयुक्त वैयक्तिक संदर्भ"),
    ):
        try:
            result = search_memory(category=category, limit=6)
            matches = result.get("matches", []) if isinstance(result, dict) else []
            lines = []
            for item in matches:
                if not isinstance(item, dict):
                    continue
                key = str(item.get("key", "")).strip()[:80]
                value = str(item.get("value", "")).strip()[:300]
                identity = (key.casefold(), value.casefold())
                if not key or not value or identity in seen:
                    continue
                seen.add(identity)
                lines.append("- " + key + ": " + value)
                if len(lines) >= 6:
                    break
            if lines:
                sections.append(label + ":\n" + "\n".join(lines))
        except Exception as exc:
            print("[SHIVAM CONTEXT] Memory read skipped:", type(exc).__name__)

    if not sections:
        return ""
    content = "संदर्भानुसार उत्तर देण्यासाठी जतन केलेली माहिती:\n" + "\n".join(sections)
    return content[:2200]


def build_context_summary(history):
    """जुन्या संभाषणातील महत्त्वाचे निर्णय आणि संदर्भ जतन करा."""
    history = normalize_history(history)
    older = history[:-6]
    if not older:
        return ""

    important_terms = (
        "महत्त्वाचे", "लक्षात ठेव", "यापुढे", "नेहमी", "नको",
        "हवे", "ठरवले", "समस्या", "पूर्ण झाले", "बाकी",
        "api", "model", "error", "backup", "termux",
        "openjarvis", "shivam", "jarvis"
    )

    candidates = []
    for index, item in enumerate(older):
        content = " ".join(item["content"].split())
        if not content:
            continue

        lowered = content.casefold()
        score = 3 if item["role"] == "user" else 1
        score += sum(2 for term in important_terms if term in lowered)
        score += min(sum(ch.isdigit() for ch in content) // 4, 2)

        candidates.append({
            "index": index,
            "role": item["role"],
            "content": content,
            "score": score
        })

    selected = []
    total = 0
    for item in sorted(candidates, key=lambda x: (x["score"], x["index"]), reverse=True):
        label = "वापरकर्ता" if item["role"] == "user" else "SHIVAM"
        part = label + ": " + item["content"][:500]
        if total + len(part) > 3000:
            continue
        selected.append((item["index"], part))
        total += len(part)

    selected.sort(key=lambda x: x[0])
    if not selected:
        return ""

    return "महत्त्वाचे जुने संभाषण (कालक्रमानुसार):\n" + "\n".join(
        part for _, part in selected
    )

def record_recovery_diagnostic(stage, exc):
    try:
        path = os.path.join(BASE_DIR, "recovery_diagnostics.jsonl")
        if os.path.exists(path) and os.path.getsize(path) >= 1024 * 1024:
            backup = path + ".1"
            if os.path.exists(backup):
                os.remove(backup)
            os.replace(path, backup)
        entry = {
            "time": time.time(),
            "stage": str(stage)[:60],
            "error_type": type(exc).__name__
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as log_error:
        print("[SHIVAM DIAGNOSTICS] Log error:", type(log_error).__name__)


def protect_conversation_context(history, max_messages=20, max_chars=24000):
    history = normalize_history(history)
    selected = []
    total = 0

    for message in reversed(history):
        size = len(message.get("content", ""))
        if selected and (len(selected) >= max_messages or total + size > max_chars):
            break
        selected.append(message)
        total += size

    selected.reverse()
    return selected


def get_badnera_weather(arguments):
    """बदनेरा, अमरावतीचे प्रत्यक्ष हवामान Open-Meteo वरून मिळवा."""
    forecast_type = arguments.get("forecast_type", "current")
    allowed = {"current", "tomorrow", "7day", "rain_today", "rain_tomorrow"}
    if forecast_type not in allowed:
        return {"error": "हवामानाचा प्रकार अवैध आहे."}

    params = {
        "latitude": 20.8648,
        "longitude": 77.73521,
        "timezone": "Asia/Kolkata",
        "forecast_days": 7 if forecast_type == "7day" else (2 if forecast_type in ("tomorrow", "rain_tomorrow") else 1),
    }
    if forecast_type == "current":
        params["current"] = "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code"
        params["daily"] = "precipitation_probability_max"
    else:
        params["daily"] = "temperature_2m_max,temperature_2m_min,precipitation_probability_max"

    try:
        response = httpx.get("https://api.open-meteo.com/v1/forecast", params=params, timeout=20)
        response.raise_for_status()
        data = response.json()
        daily = data.get("daily", {})
        if forecast_type == "current":
            current = data["current"]
            conditions = {0: "आकाश निरभ्र आहे", 1: "मुख्यतः निरभ्र आहे", 2: "अंशतः ढगाळ आहे", 3: "ढगाळ आहे", 45: "धुके आहे", 48: "धुके आहे", 51: "हलका रिमझिम पाऊस आहे", 53: "रिमझिम पाऊस आहे", 55: "जोरदार रिमझिम पाऊस आहे", 61: "हलका पाऊस आहे", 63: "मध्यम पाऊस आहे", 65: "जोरदार पाऊस आहे", 80: "पावसाच्या सरी येऊ शकतात", 81: "पावसाच्या सरी येऊ शकतात", 82: "जोरदार सरी येऊ शकतात", 95: "मेघगर्जनेसह पाऊस होऊ शकतो"}
            code = current.get("weather_code")
            answer = ("बदनेरा येथील सध्याचे हवामान: " + conditions.get(code, "हवामान बदलते आहे") + ". "
                      + "तापमान " + str(current.get("temperature_2m")) + " अंश सेल्सिअस. "
                      + "जाणवणारे तापमान " + str(current.get("apparent_temperature")) + " अंश. "
                      + "आर्द्रता " + str(current.get("relative_humidity_2m")) + " टक्के. "
                      + "वाऱ्याचा वेग " + str(current.get("wind_speed_10m")) + " किलोमीटर प्रति तास. "
                      + "आज पावसाची शक्यता " + str((daily.get("precipitation_probability_max") or ["माहिती उपलब्ध नाही"])[0]) + " टक्के.")
        elif forecast_type in ("rain_today", "rain_tomorrow"):
            index = 1 if forecast_type == "rain_tomorrow" else 0
            values = daily.get("precipitation_probability_max", [])
            answer = ("उद्या" if index else "आज") + " बदनेरा येथे पावसाची शक्यता " + str(values[index] if len(values) > index else "माहिती उपलब्ध नाही") + " टक्के आहे."
        else:
            indices = [1] if forecast_type == "tomorrow" else range(len(daily.get("time", [])))
            answer = "बदनेरा येथील उद्याचा हवामान अंदाज: " if forecast_type == "tomorrow" else "बदनेरा येथील पुढील सात दिवसांचा हवामान अंदाज: "
            weekdays = ["सोमवार", "मंगळवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
            for i in indices:
                if i >= len(daily.get("time", [])):
                    continue
                date_text = daily["time"][i]
                from datetime import date
                day = date.fromisoformat(date_text)
                answer += (weekdays[day.weekday()] + " " + day.strftime("%d-%m") + ": किमान तापमान "
                           + str(daily["temperature_2m_min"][i]) + " अंश, कमाल तापमान "
                           + str(daily["temperature_2m_max"][i]) + " अंश, पावसाची शक्यता "
                           + str(daily["precipitation_probability_max"][i]) + " टक्के. ")
        return {"result": answer.strip(), "location": "बदनेरा, अमरावती", "source": "Open-Meteo", "forecast_type": forecast_type}
    except Exception as exc:
        return {"error": "बदनेरा येथील हवामान मिळवता आले नाही: " + str(exc)[:250]}



GENERATED_DOCUMENTS_DIR = os.path.join(BASE_DIR, "generated_documents")

def create_document_file(arguments):
    """Create a local DOCX or XLSX using only Python's standard library."""
    import uuid
    import zipfile
    import csv
    import io
    from xml.sax.saxutils import escape

    def xml_safe(value):
        # XML 1.0 forbids most C0 control characters; strip them before escaping.
        return "".join(ch for ch in str(value) if ch in "\t\n\r" or 0x20 <= ord(ch) <= 0xD7FF or 0xE000 <= ord(ch) <= 0xFFFD or 0x10000 <= ord(ch) <= 0x10FFFF)

    fmt = arguments.get("format")
    title = arguments.get("title", "")
    filename = arguments.get("filename", "")
    content = arguments.get("content", "")
    headers = arguments.get("headers", [])
    rows = arguments.get("rows", [])
    if fmt not in ("word", "excel"):
        raise ValueError("फाइलचा प्रकार Word किंवा Excel असावा.")
    if not isinstance(title, str) or not title.strip() or len(title) > 180:
        raise ValueError("फाइलचे शीर्षक आवश्यक आहे.")
    title = title.strip()
    if not isinstance(filename, str):
        raise ValueError("फाइलचे नाव अवैध आहे.")
    filename = filename.strip()
    if not isinstance(content, str) or len(content) > 100000:
        raise ValueError("फाइलमधील मजकूर अवैध किंवा खूप मोठा आहे.")
    if not isinstance(headers, list) or len(headers) > 80 or any(not isinstance(x, str) for x in headers):
        raise ValueError("Excel शीर्षके अवैध आहेत.")
    if not isinstance(rows, list) or len(rows) > 5000:
        raise ValueError("Excel मधील ओळींची संख्या अवैध आहे.")
    for row in rows:
        if not isinstance(row, list) or len(row) > 80 or any(not isinstance(v, (str, int, float)) or isinstance(v, bool) for v in row):
            raise ValueError("Excel मधील डेटा अवैध आहे.")
    if fmt == "excel" and not headers and not rows:
        csv_text = content.lstrip("\ufeff")
        if csv_text.strip():
            first_line = csv_text.splitlines()[0]
            delimiter = "\t" if "\t" in first_line else ","
            parsed_rows = [
                row for row in csv.reader(io.StringIO(csv_text), delimiter=delimiter)
                if any(cell.strip() for cell in row)
            ]
            if parsed_rows:
                headers = [cell.strip() for cell in parsed_rows[0]]
                rows = [[cell.strip() for cell in row] for row in parsed_rows[1:]]
        else:
            headers, rows = ["माहिती"], [[title]]
    if len(headers) > 80 or any(not isinstance(x, str) for x in headers):
        raise ValueError("Excel शीर्षके अवैध आहेत किंवा खूप जास्त आहेत.")
    if len(rows) > 5000:
        raise ValueError("Excel मध्ये जास्तीत जास्त 5000 ओळी असू शकतात.")
    for row in rows:
        if not isinstance(row, list) or len(row) > 80:
            raise ValueError("Excel मधील ओळींची रचना अवैध आहे.")
        for value in row:
            if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                raise ValueError("Excel मधील डेटा अवैध आहे.")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("Excel मधील संख्या मर्यादेबाहेर आहे.")
    if fmt == "word" and not content.strip():
        raise ValueError("Word फाइलसाठी मजकूर आवश्यक आहे.")

    safe_name = re.sub(r"[^\w .()-]", "", filename, flags=re.UNICODE).strip(" .")[:100]
    if not safe_name:
        safe_name = re.sub(r"[^\w-]", "_", title, flags=re.UNICODE)[:70] or "SHIVAM_Document"
    extension = ".docx" if fmt == "word" else ".xlsx"
    if safe_name.lower().endswith((".docx", ".xlsx")):
        safe_name = safe_name.rsplit(".", 1)[0]
    download_name = safe_name + extension
    os.makedirs(GENERATED_DOCUMENTS_DIR, exist_ok=True)
    file_id = str(uuid.uuid4())
    path = os.path.join(GENERATED_DOCUMENTS_DIR, file_id + extension)

    if fmt == "word":
        paragraphs = []
        for line in content.splitlines():
            line = line.rstrip()
            style = ""
            if line.startswith("# "):
                line, style = line[2:], '<w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            elif line.startswith("## "):
                line, style = line[3:], '<w:pPr><w:pStyle w:val="Heading2"/></w:pPr>'
            text_xml = escape(xml_safe(line)).replace("\t", "    ")
            paragraphs.append('<w:p>' + style + '<w:r><w:t xml:space="preserve">' + text_xml + '</w:t></w:r></w:p>')
        title_xml = '<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr><w:r><w:t xml:space="preserve">' + escape(xml_safe(title)) + '</w:t></w:r></w:p>'
        document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
            + title_xml + "".join(paragraphs) + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>'
            '</w:body></w:document>')
        styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/>'
            '<w:rPr><w:rFonts w:ascii="Aptos" w:hAnsi="Aptos"/><w:sz w:val="22"/></w:rPr></w:style>'
            '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/>'
            '<w:pPr><w:spacing w:after="240"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>'
            '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>'
            '<w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120"/></w:pPr><w:rPr><w:b/><w:sz w:val="30"/></w:rPr></w:style>'
            '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/>'
            '<w:pPr><w:keepNext/><w:spacing w:before="180" w:after="80"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style>'
            '</w:styles>')
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
            archive.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            archive.writestr("word/_rels/document.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
            archive.writestr("word/document.xml", document)
            archive.writestr("word/styles.xml", styles)
        mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        def col_letter(number):
            result = ""
            while number:
                number, remainder = divmod(number - 1, 26)
                result = chr(65 + remainder) + result
            return result
        def cell_xml(value, reference):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return '<c r="' + reference + '" t="n"><v>' + str(value) + '</v></c>'
            return '<c r="' + reference + '" t="inlineStr"><is><t xml:space="preserve">' + escape(xml_safe(value)) + '</t></is></c>'
        sheet_rows = ['<row r="1">' + cell_xml(title, "A1") + '</row>']
        if headers:
            sheet_rows.append('<row r="3">' + "".join(cell_xml(value, col_letter(i + 1) + "3") for i, value in enumerate(headers)) + '</row>')
            for row_index, row in enumerate(rows, 4):
                values = list(row[:80])
                if len(values) < len(headers):
                    values.extend([""] * (len(headers) - len(values)))
                sheet_rows.append('<row r="' + str(row_index) + '">' + "".join(cell_xml(value, col_letter(i + 1) + str(row_index)) for i, value in enumerate(values)) + '</row>')
        else:
            for row_index, row in enumerate(rows, 3):
                sheet_rows.append('<row r="' + str(row_index) + '">' + "".join(cell_xml(value, col_letter(i + 1) + str(row_index)) for i, value in enumerate(row)) + '</row>')
        sheet = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + "".join(sheet_rows) + '</sheetData></worksheet>'
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
            archive.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
            archive.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="माहिती" sheetId="1" r:id="rId1"/></sheets></workbook>')
            archive.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            archive.writestr("xl/worksheets/sheet1.xml", sheet)
        mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    with open(os.path.join(GENERATED_DOCUMENTS_DIR, file_id + ".json"), "w", encoding="utf-8") as metadata_file:
        json.dump({"filename": download_name, "format": fmt}, metadata_file, ensure_ascii=False)
    return {"success": True, "file_id": file_id, "filename": download_name,
            "format": fmt, "download_url": "/v1/documents/download/" + file_id,
            "message": "फाइल तयार झाली आहे."}


class JarvisAPI(BaseHTTPRequestHandler):

    def allowed_origins(self):
        defaults = {
            "https://localhost",
            "http://localhost",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "tauri://localhost",
            "http://tauri.localhost",
            "https://tauri.localhost",
        }
        configured = os.getenv("OPENJARVIS_ALLOWED_ORIGINS", "")
        return defaults | {item.strip() for item in configured.split(",") if item.strip()}

    def send_cors_headers(self):
        origin = self.headers.get("Origin")
        if origin and origin in self.allowed_origins():
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-File-Name")
            self.send_header("Access-Control-Expose-Headers", "Content-Disposition")

    def parse_request(self):
        if not super().parse_request():
            return False

        origin = self.headers.get("Origin")
        if origin and origin not in self.allowed_origins():
            self.send_error(403, "Origin not allowed")
            return False

        route = urllib.parse.urlsplit(self.path).path
        api_route = route.startswith("/v1/") or route.startswith("/api/")
        if api_route and self.command != "OPTIONS":
            expected = os.getenv("OPENJARVIS_API_KEY", "").strip()
            if expected:
                supplied = self.headers.get("Authorization", "")
                token = supplied[7:].strip() if supplied.startswith("Bearer ") else ""
                if not token or not hmac.compare_digest(token, expected):
                    self.send_error(401, "Missing or invalid API key")
                    return False
        return True

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_json(200, {"status": "ok"})

    def do_GET(self):
        route = self.path.split("?", 1)[0]
        params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        document_match = re.fullmatch(r"/v1/documents/download/([a-f0-9-]{36})", route)
        if document_match:
            file_id = document_match.group(1)
            file_path = next((os.path.join(GENERATED_DOCUMENTS_DIR, file_id + ext) for ext in (".docx", ".xlsx") if os.path.isfile(os.path.join(GENERATED_DOCUMENTS_DIR, file_id + ext))), None)
            if not file_path:
                self.send_json(404, {"error": "फाइल सापडली नाही किंवा हटवली आहे."})
                return
            extension = os.path.splitext(file_path)[1]
            mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document" if extension == ".docx" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(os.path.getsize(file_path)))
            metadata_path = os.path.join(GENERATED_DOCUMENTS_DIR, file_id + ".json")
            try:
                with open(metadata_path, "r", encoding="utf-8") as metadata_file:
                    original_name = json.load(metadata_file).get("filename", file_id + extension)
            except Exception:
                original_name = file_id + extension
            fallback_name = re.sub(r"[^A-Za-z0-9._-]", "_", original_name)
            encoded_name = urllib.parse.quote(original_name)
            self.send_header("Content-Disposition", 'attachment; filename="' + fallback_name + '"; filename*=UTF-8\'\'' + encoded_name)
            self.send_cors_headers()
            self.end_headers()
            with open(file_path, "rb") as document_file:
                shutil.copyfileobj(document_file, self.wfile)
            return


        # SHIVAM_FEATURE_44_FILE_MANAGER
        if route == "/v1/file-manager":
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            query = str(params.get("query", [""])[0]).strip().lower()[:160]
            kind = str(params.get("type", ["all"])[0]).strip().lower()
            roots = [
                (GENERATED_DOCUMENTS_DIR, "कागदपत्रे"),
                (os.path.join(BASE_DIR, "MEMORY_BACKUPS"), "बॅकअप")
            ]
            items = []
            for root, category in roots:
                if not os.path.isdir(root):
                    continue
                try:
                    for current, directories, filenames in os.walk(root, followlinks=False):
                        directories[:] = sorted(
                            name for name in directories
                            if not os.path.islink(os.path.join(current, name))
                        )
                        relative_dir = os.path.relpath(current, root)
                        if relative_dir == ".":
                            relative_dir = ""
                        for name in directories:
                            relative_path = os.path.join(relative_dir, name).replace(os.sep, "/")
                            if query and query not in relative_path.lower():
                                continue
                            full_path = os.path.join(current, name)
                            try:
                                stat = os.stat(full_path, follow_symlinks=False)
                                items.append({
                                    "name": name[:180], "path": relative_path[:512],
                                    "category": category, "size": 0, "is_dir": True,
                                    "modified": datetime.datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat()
                                })
                            except OSError:
                                continue
                        for name in filenames:
                            full_path = os.path.join(current, name)
                            if os.path.islink(full_path):
                                continue
                            if category == "कागदपत्रे" and not name.lower().endswith((".docx", ".xlsx", ".pdf")):
                                continue
                            if category == "बॅकअप" and name.endswith(".tmp"):
                                continue
                            relative_path = os.path.relpath(full_path, root).replace(os.sep, "/")
                            if query and query not in relative_path.lower():
                                continue
                            try:
                                stat = os.stat(full_path, follow_symlinks=False)
                                items.append({
                                    "name": name[:180], "path": relative_path[:512],
                                    "category": category, "size": stat.st_size, "is_dir": False,
                                    "modified": datetime.datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat()
                                })
                            except OSError:
                                continue
                except OSError:
                    continue
            allowed_data = {
                "memory.json", "chat_history.json", "notes.json", "tasks.json",
                "reminders.json", "site_visits.json", "email_drafts.json",
                "calendar_events.json", "finance_records.json", "business_followups.json"
            }
            if kind in ("all", "data"):
                for name in allowed_data:
                    path = os.path.join(BASE_DIR, name)
                    if not os.path.isfile(path) or os.path.islink(path) or (query and query not in name.lower()):
                        continue
                    try:
                        stat = os.stat(path, follow_symlinks=False)
                        items.append({
                            "name": name, "path": name, "category": "वैयक्तिक डेटा",
                            "size": stat.st_size, "is_dir": False,
                            "modified": datetime.datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat()
                        })
                    except OSError:
                        continue
            if kind in ("documents", "backups"):
                selected = {"documents": "कागदपत्रे", "backups": "बॅकअप"}[kind]
                items = [item for item in items if item["category"] == selected]
            items.sort(key=lambda item: (not item["is_dir"], item["name"].lower()))
            self.send_json(200, {
                "items": items[:1000], "count": len(items), "read_only": False,
                "message": "कागदपत्रे आणि बॅकअप व्यवस्थापित करता येतात. वैयक्तिक डेटा फक्त वाचता येतो."
            })
            return

        if route == "/v1/smart-backup":
            self.send_json(200, list_memory_backups())
            return

        if route == "/v1/offline-status":
            self.send_json(200, {
                "mode": "limited_offline",
                "local_features": ["कामांची यादी", "नोंदी", "आठवणी", "स्थानिक बॅकअप"],
                "ai_chat_available_offline": False,
                "internet_required_for_ai": True,
                "message": "स्थानिक डेटा सुविधा उपलब्ध; AI उत्तरांसाठी इंटरनेट आवश्यक आहे."
            })
            return


        if route == "/v1/email-drafts":
            items = load_json(EMAIL_DRAFTS_FILE, [])
            if not isinstance(items, list): items = []
            self.send_json(200, {"items": items[-200:], "count": len(items)})
            return
        if route == "/v1/calendar-events":
            items = load_json(CALENDAR_EVENTS_FILE, [])
            if not isinstance(items, list): items = []
            items = [x for x in items if isinstance(x, dict)]
            items.sort(key=lambda x: (x.get("date", ""), x.get("time", "")))
            self.send_json(200, {"items": items[-500:], "count": len(items)})
            return
        if route == "/v1/finance":
            data = load_json(FINANCE_FILE, {"items": [], "budgets": []})
            if not isinstance(data, dict): data = {"items": [], "budgets": []}
            items = data.get("items", [])
            budgets = data.get("budgets", [])
            if not isinstance(items, list): items = []
            if not isinstance(budgets, list): budgets = []
            valid_items = [x for x in items if isinstance(x, dict)]
            total_income = sum(float(x.get("amount", 0)) for x in valid_items if x.get("type") == "income")
            total_expense = sum(float(x.get("amount", 0)) for x in valid_items if x.get("type") == "expense")
            self.send_json(200, {"items": valid_items[-500:], "budgets": [x for x in budgets if isinstance(x, dict)][-300:], "count": len(valid_items), "income": round(total_income,2), "expense": round(total_expense,2), "balance": round(total_income-total_expense,2)})
            return
        if route == "/v1/travel-plans":
            items = load_json(TRAVEL_PLANS_FILE, [])
            if not isinstance(items, list): items = []
            items = [x for x in items if isinstance(x, dict)]
            items.sort(key=lambda x: (x.get("date", ""), x.get("created_at", "")))
            self.send_json(200, {"items": items[-500:], "count": len(items)})
            return
        if route == "/v1/workflows":
            items = load_json(WORKFLOWS_FILE, [])
            if not isinstance(items, list): items = []
            items = [x for x in items if isinstance(x, dict)]
            items.sort(key=lambda x: x.get("updated_at", x.get("created_at", "")), reverse=True)
            self.send_json(200, {"items": items[:500], "count": len(items)})
            return
        if route == "/v1/business-followups":
            items = load_json(os.path.join(BASE_DIR, "business_followups.json"), [])
            if not isinstance(items, list): items = []
            items = [x for x in items if isinstance(x, dict)]
            items.sort(key=lambda x: (x.get("status") == "completed", x.get("due_date", "")))
            self.send_json(200, {"items": items[:500], "count": len(items)})
            return

        if route == "/v1/work-organizer":
            tasks = load_json(TASKS_FILE, [])
            if not isinstance(tasks, list): tasks = []
            items = []
            for i, task in enumerate(tasks):
                if not isinstance(task, dict) or task.get("done") is True: continue
                title = str(task.get("task", "")).strip()[:500]
                if not title: continue
                low = title.lower()
                if any(w in low for w in ("आज","तातडी","लगेच","urgent","deadline")):
                    priority, reason = "high", "तातडी दर्शवणारे शब्द"
                elif any(w in low for w in ("उद्या","लवकर","परवा","tomorrow","soon")):
                    priority, reason = "medium", "लवकर पूर्ण करण्याची गरज"
                else:
                    priority, reason = "normal", "सामान्य प्राधान्य"
                items.append({"id":i,"task":title,"priority":priority,"reason":reason,"next_step":"पुढची छोटी कृती ठरवा"})
            items.sort(key=lambda x: ({"high":0,"medium":1,"normal":2}[x["priority"]],x["id"]))
            self.send_json(200, {"items":items,"count":len(items),"read_only":True})
            return

    # SHIVAM_BATCH_28_30_BACKEND
        if route == "/v1/self-learning":
            store = load_json(SELF_LEARNING_FILE, {"enabled": False, "entries": []})
            if not isinstance(store, dict):
                store = {"enabled": False, "entries": []}
            entries = store.get("entries", [])
            if not isinstance(entries, list):
                entries = []
            self.send_json(200, {
                "enabled": store.get("enabled") is True,
                "entries": entries[-200:],
                "count": len(entries)
            })
            return

        if route == "/v1/digital-twin":
            store = load_json(SELF_LEARNING_FILE, {"enabled": False, "entries": []})
            if not isinstance(store, dict) or store.get("enabled") is not True:
                self.send_json(200, {
                    "enabled": False, "entry_count": 0, "categories": {},
                    "message": "Digital Twin साठी Self Learning सुरू केलेले नाही."
                })
                return
            entries = store.get("entries", [])
            if not isinstance(entries, list):
                entries = []
            categories = {}
            for item in entries:
                if isinstance(item, dict):
                    category = str(item.get("category", "other"))[:40]
                    categories[category] = categories.get(category, 0) + 1
            self.send_json(200, {
                "enabled": True, "entry_count": len(entries),
                "categories": categories, "profile": entries[-50:],
                "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "inference": False
            })
            return

        if route == "/v1/info":
            self.send_json(200, {
                "model": os.getenv("JARVIS_MODEL", "openrouter/auto"),
                "agent": "SHIVAM",
                "engine": "OpenRouter"
            })
            return
        if route == "/v1/smart-recall":
            query = str((params.get("q", [""])[0] if isinstance(params.get("q"), list) else params.get("q", ""))).strip()[:100]
            if not query:
                self.send_json(400, {"success": False, "error": "शोधण्यासाठी प्रश्न किंवा शब्द द्या."})
                return

            note_result = search_notes(query)
            memory_result = search_memory(query=query, limit=10)

            notes = note_result.get("notes", []) if isinstance(note_result, dict) else []
            memories = memory_result.get("matches", []) if isinstance(memory_result, dict) else []

            self.send_json(200, {
                "success": True,
                "query": query,
                "notes_count": len(notes),
                "notes": notes[:10],
                "memory_count": len(memories),
                "memories": memories[:10]
            })
            return

        if route == "/v1/predictive-intelligence":
            now=datetime.datetime.now().astimezone()
            tasks=load_json(TASKS_FILE,[])
            reminders=load_reminders_data()
            out=[]
            for x in tasks if isinstance(tasks,list) else []:
                if isinstance(x,dict) and not x.get("done") and str(x.get("task","")).strip():
                    out.append({"kind":"task","title":str(x["task"])[:200],"reason":"काम अजून बाकी आहे."})
            for x in reminders if isinstance(reminders,list) else []:
                if not isinstance(x,dict): continue
                try:
                    due=float(x.get("due",0))
                    if due<=0: continue
                    dt=datetime.datetime.fromtimestamp(due).astimezone()
                    hours=(dt-now).total_seconds()/3600
                    if hours<=72:
                        out.append({"kind":"reminder","title":str(x.get("text") or x.get("message") or "आठवण")[:200],"due_at":dt.isoformat(),"urgency":"overdue" if hours<0 else "soon"})
                except (ValueError,TypeError,OverflowError,OSError): pass
            self.send_json(200,{"success":True,"generated_at":now.isoformat(),"predictions":out[:20],"automatic_actions_taken":False})
            return

        if route == "/v1/life-context":
            q=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("q",[""])[0].strip()[:100]
            if len(q)<2:
                self.send_json(400,{"success":False,"error":"किमान २ अक्षरांचा शोध द्या."}); return
            mr=search_memory(query=q,limit=10)
            def find(path,fields):
                data=load_json(path,[])
                return [x for x in data if isinstance(x,dict) and q.casefold() in " ".join(str(x.get(k,"")) for k in fields).casefold()][:10] if isinstance(data,list) else []
            history=find(HISTORY_FILE,("content",))
            self.send_json(200,{"success":True,"query":q,"memories":mr.get("matches",[]) if isinstance(mr,dict) else [],"tasks":find(TASKS_FILE,("task",)),"reminders":find(REMINDERS_FILE,("text","message","title")),"notes":find(NOTES_FILE,("title","content","text")),"site_visits":find(SITE_VISITS_FILE,("title","site","observations","next_action")),"recent_conversations":[{"role":x.get("role",""),"content":str(x.get("content",""))[:500]} for x in history[-5:]]})
            return

        if route == "/v1/missions":
            data=load_json(os.path.join(BASE_DIR,"missions.json"),[])
            self.send_json(200,{"success":True,"missions":data[-100:] if isinstance(data,list) else []})
            return

        if route == "/v1/time-optimizer":
            now = datetime.datetime.now().astimezone()
            reminders = load_reminders_data()
            reminders = reminders if isinstance(reminders, list) else []
            dated, suggestions = [], []
            for item in reminders:
                if not isinstance(item, dict):
                    continue
                try:
                    due = float(item.get("due", 0))
                    if due <= 0:
                        continue
                    dt = datetime.datetime.fromtimestamp(due).astimezone()
                    dated.append((dt, item))
                    if dt < now:
                        suggestions.append({
                            "title": str(item.get("text", "आठवण"))[:200],
                            "reminder_text": str(item.get("text", "")),
                            "current_due": dt.isoformat(),
                            "suggested_due": (now + datetime.timedelta(hours=2)).isoformat(),
                            "reason": "आठवणीची वेळ निघून गेली आहे.",
                            "requires_confirmation": True
                        })
                except (TypeError, ValueError, OverflowError, OSError):
                    continue
            dated.sort(key=lambda x: x[0])
            conflicts = []
            for i in range(1, len(dated)):
                if (dated[i][0] - dated[i-1][0]).total_seconds() <= 3600:
                    conflicts.append({
                        "first": str(dated[i-1][1].get("text", "आठवण"))[:160],
                        "second": str(dated[i][1].get("text", "आठवण"))[:160],
                        "time": dated[i][0].isoformat(),
                        "reason": "दोन आठवणी एका तासाच्या अंतरात आहेत."
                    })
            self.send_json(200, {"generated_at": now.isoformat(),
                "suggestions": suggestions[:20], "conflicts": conflicts[:20],
                "automatic_reschedule": False})
            return

        if route == "/v1/knowledge-graph":
            nodes, edges, seen = [], [], set()
            def add_node(kind, label, source):
                label = str(label or "").strip()[:180]
                key = (kind, label.casefold())
                if not label or key in seen:
                    return None
                seen.add(key)
                node_id = kind + ":" + str(len(nodes) + 1)
                nodes.append({"id": node_id, "type": kind, "label": label, "source": source})
                return node_id
            def add_link(a, b, relation):
                if a and b and a != b:
                    edges.append({"from": a, "to": b, "relation": str(relation)[:80]})
            tasks = load_json(TASKS_FILE, [])
            for item in tasks if isinstance(tasks, list) else []:
                if isinstance(item, dict):
                    add_node("task", item.get("task"), "tasks")
            reminders = load_reminders_data()
            for item in reminders if isinstance(reminders, list) else []:
                if isinstance(item, dict):
                    add_node("reminder", item.get("text"), "reminders")
            visits = load_json(SITE_VISITS_FILE, [])
            for item in visits if isinstance(visits, list) else []:
                if isinstance(item, dict):
                    site = add_node("site", item.get("site") or item.get("title"), "site_visits")
                    action = add_node("follow_up", item.get("next_action"), "site_visits")
                    add_link(site, action, "follow_up")
            decisions = load_json(os.path.join(BASE_DIR, "decision_memory.json"), [])
            for item in decisions if isinstance(decisions, list) else []:
                if isinstance(item, dict):
                    add_node("decision", item.get("decision"), "decision_memory")
            saved = load_json(os.path.join(BASE_DIR, "knowledge_graph_links.json"), [])
            for item in saved if isinstance(saved, list) else []:
                if isinstance(item, dict):
                    source_label = str(item.get("from", "")).strip()
                    target_label = str(item.get("to", "")).strip()
                    a = next((n["id"] for n in nodes if n["label"].casefold() == source_label.casefold()), None)
                    b = next((n["id"] for n in nodes if n["label"].casefold() == target_label.casefold()), None)
                    a = a or add_node("link", source_label, "user_link")
                    b = b or add_node("link", target_label, "user_link")
                    add_link(a, b, item.get("relation", "related"))
            self.send_json(200, {"success": True, "nodes": nodes[:500],
                "edges": edges[:800], "node_count": len(nodes), "edge_count": len(edges)})
            return

        if route == "/v1/risk-predictor":
            now = datetime.datetime.now().astimezone()
            risks = []
            tasks = load_json(TASKS_FILE, [])
            for item in tasks if isinstance(tasks, list) else []:
                if isinstance(item, dict) and not item.get("done") and str(item.get("task", "")).strip():
                    risks.append({"type": "task", "severity": "normal",
                        "title": str(item.get("task"))[:200],
                        "reason": "काम अपूर्ण आहे; due date उपलब्ध नसल्याने विलंब निश्चित सांगता येत नाही."})
            reminders = load_reminders_data()
            for item in reminders if isinstance(reminders, list) else []:
                if not isinstance(item, dict):
                    continue
                try:
                    due = float(item.get("due", 0))
                    if 0 < due < now.timestamp():
                        risks.append({"type": "overdue_reminder", "severity": "high",
                            "title": str(item.get("text", "आठवण"))[:200],
                            "reason": "आठवणीची निर्धारित वेळ निघून गेली आहे.",
                            "due_at": datetime.datetime.fromtimestamp(due).astimezone().isoformat()})
                except (TypeError, ValueError, OverflowError, OSError):
                    continue
            visits = load_json(SITE_VISITS_FILE, [])
            for item in visits if isinstance(visits, list) else []:
                if isinstance(item, dict) and str(item.get("next_action", "")).strip():
                    risks.append({"type": "site_follow_up", "severity": "normal",
                        "title": str(item.get("site") or item.get("title", "Site"))[:160],
                        "reason": "साइट व्हिजिटमधील पुढील कृती तपासण्याची गरज आहे.",
                        "next_action": str(item.get("next_action"))[:300]})
            risks.sort(key=lambda x: 0 if x["severity"] == "high" else 1)
            self.send_json(200, {"generated_at": now.isoformat(),
                "risk_count": len(risks), "high": sum(x["severity"] == "high" for x in risks),
                "risks": risks[:50], "automatic_actions_taken": False})
            return

        if route == "/v1/proactive-suggestions":
            tasks = load_json(TASKS_FILE, [])
            reminders = load_reminders_data()
            tasks = tasks if isinstance(tasks, list) else []
            reminders = reminders if isinstance(reminders, list) else []
            suggestions = []

            for item in tasks:
                if not isinstance(item, dict) or item.get("done", False):
                    continue
                title = str(item.get("task", "")).strip()
                if title:
                    suggestions.append({
                        "kind": "task",
                        "title": title[:200],
                        "action": "हे काम पूर्ण करण्यासाठी पुढची छोटी पायरी ठरवा."
                    })

            for item in reminders:
                if not isinstance(item, dict):
                    continue
                title = str(item.get("message") or item.get("title") or item.get("text") or "").strip()
                if title:
                    suggestions.append({
                        "kind": "reminder",
                        "title": title[:200],
                        "action": "या आठवणीसाठी तयारी किंवा आवश्यक वस्तू तपासा."
                    })

            self.send_json(200, {
                "success": True,
                "generated_at": datetime.datetime.now().astimezone().isoformat(),
                "count": len(suggestions[:12]),
                "suggestions": suggestions[:12],
                "approval_required": True
            })
            return

        if route == "/v1/night-review":
            now = datetime.datetime.now().astimezone()
            today = now.date()
            tomorrow = today + datetime.timedelta(days=1)

            tasks = load_json(TASKS_FILE, [])
            tasks = tasks if isinstance(tasks, list) else []
            valid_tasks = [t for t in tasks if isinstance(t, dict)]
            pending = [
                str(t.get("task", "")).strip()
                for t in valid_tasks
                if not t.get("done", False) and str(t.get("task", "")).strip()
            ]
            completed_tasks = [t for t in valid_tasks if t.get("done", False)]
            completed_total = len(completed_tasks)
            completed_today = []
            for task in completed_tasks:
                raw_completed = task.get("completed_at", "")
                try:
                    completed_dt = datetime.datetime.fromisoformat(str(raw_completed).replace("Z", "+00:00")).astimezone()
                    if completed_dt.date() == today:
                        completed_today.append({
                            "task": str(task.get("task", ""))[:300],
                            "completed_at": completed_dt.isoformat()
                        })
                except (ValueError, TypeError, OverflowError):
                    continue
            completed_today.sort(key=lambda item: item["completed_at"])

            notes = load_json(NOTES_FILE, [])
            notes = notes if isinstance(notes, list) else []
            todays_notes = []
            for note in notes:
                if not isinstance(note, dict):
                    continue
                raw_date = note.get("updated_at") or note.get("created_at") or note.get("date") or ""
                note_date = None
                try:
                    note_date = datetime.datetime.fromisoformat(str(raw_date).replace("Z", "+00:00")).astimezone().date()
                except (ValueError, TypeError, OverflowError):
                    try:
                        note_date = datetime.datetime.strptime(str(raw_date), "%d-%m-%Y %I:%M %p").date()
                    except (ValueError, TypeError):
                        pass
                if note_date == today:
                    todays_notes.append({
                        "title": str(note.get("title") or "शीर्षक नसलेली नोंद")[:200],
                        "text": str(note.get("text") or note.get("content") or "")[:500],
                    })

            reminders = load_reminders_data()
            reminders = reminders if isinstance(reminders, list) else []
            tomorrow_reminders = []
            for item in reminders:
                if not isinstance(item, dict):
                    continue
                try:
                    due = float(item.get("due", 0))
                    if due <= 0:
                        continue
                    due_date = datetime.datetime.fromtimestamp(due).astimezone().date()
                    if due_date == tomorrow:
                        tomorrow_reminders.append({
                            "text": str(item.get("text", "आठवण"))[:300],
                            "due_at": datetime.datetime.fromtimestamp(due).astimezone().isoformat(),
                        })
                except (TypeError, ValueError, OverflowError, OSError):
                    continue

            tomorrow_reminders.sort(key=lambda x: x["due_at"])
            self.send_json(200, {
                "generated_at": now.isoformat(),
                "tasks": {
                    "pending_count": len(pending),
                    "pending": pending[:20],
                    "completed_total": completed_total,
                    "completed_today_count": len(completed_today),
                    "completed_today": completed_today[:20],
                    "completion_dates_available": True
                },
                "notes": {"today_count": len(todays_notes), "items": todays_notes[:20]},
                "tomorrow_reminders": {
                    "count": len(tomorrow_reminders),
                    "items": tomorrow_reminders[:20]
                }
            })
            return

        if route == "/v1/smart-actions":
            tasks = load_json(TASKS_FILE, [])
            reminders = load_reminders_data()
            tasks = tasks if isinstance(tasks, list) else []
            reminders = reminders if isinstance(reminders, list) else []
            now = datetime.datetime.now().astimezone()
            suggestions = []
            for task in tasks:
                if isinstance(task, dict) and not task.get("done", False):
                    title = str(task.get("task", "")).strip()
                    if title:
                        suggestions.append({
                            "kind": "task", "title": title[:250],
                            "suggestion": "या कामाची पुढची छोटी कृती ठरवा.",
                            "approval_required": True
                        })
            for item in reminders:
                if not isinstance(item, dict):
                    continue
                try:
                    due = float(item.get("due", 0))
                    if due > 0 and (due - now.timestamp()) <= 86400:
                        suggestions.append({
                            "kind": "reminder",
                            "title": str(item.get("text", "आठवण"))[:250],
                            "suggestion": "वेळेपूर्वी आवश्यक तयारी करून ठेवा.",
                            "due_at": datetime.datetime.fromtimestamp(due).astimezone().isoformat(),
                            "approval_required": True
                        })
                except (TypeError, ValueError, OverflowError, OSError):
                    continue
            self.send_json(200, {"suggestions": suggestions[:20]})
            return

        if route == "/v1/daily-briefing":
            tasks = load_json(TASKS_FILE, [])
            reminders = load_reminders_data()
            if not isinstance(tasks, list):
                tasks = []
            if not isinstance(reminders, list):
                reminders = []

            valid_tasks = [t for t in tasks if isinstance(t, dict)]
            pending = [
                {"task": str(t.get("task", "")), "done": False}
                for t in valid_tasks if not t.get("done", False)
            ]
            completed = sum(1 for t in valid_tasks if t.get("done", False))

            now = datetime.datetime.now().timestamp()
            reminder_items = []
            for item in reminders:
                if not isinstance(item, dict):
                    continue
                try:
                    due = float(item.get("due", 0))
                    if due <= 0:
                        continue
                    due_dt = datetime.datetime.fromtimestamp(due)
                    repeat = item.get("repeat")
                    reminder_items.append({
                        "id": str(item.get("id", "")),
                        "text": str(item.get("text", "आठवण")),
                        "due": due,
                        "due_at": due_dt.isoformat(),
                        "repeat": repeat if repeat in ("daily", "weekly") else None,
                        "overdue": due <= now
                    })
                except (TypeError, ValueError, OverflowError, OSError):
                    continue

            reminder_items.sort(key=lambda x: x["due"])
            self.send_json(200, {
                "generated_at": datetime.datetime.now().astimezone().isoformat(),
                "tasks": {
                    "total": len(valid_tasks),
                    "pending": len(pending),
                    "completed": completed,
                    "items": pending[:8]
                },
                "reminders": {
                    "total": len(reminder_items),
                    "items": reminder_items[:8]
                }
            })
            return

        if route == "/v1/priority":
            tasks = load_json(TASKS_FILE, [])
            reminders = load_reminders_data()
            tasks = tasks if isinstance(tasks, list) else []
            reminders = reminders if isinstance(reminders, list) else []
            now = datetime.datetime.now().astimezone()
            items = []

            for task in tasks:
                if isinstance(task, dict) and not task.get("done", False):
                    title = str(task.get("task", "")).strip()
                    if title:
                        lowered = title.lower()
                        high_words = ("आज", "तातडी", "लगेच", "urgent", "deadline")
                        medium_words = ("उद्या", "लवकर", "परवा", "tomorrow", "soon")
                        if any(word in lowered for word in high_words):
                            task_priority, task_reason, task_order = "high", "तातडी दर्शवणारे शब्द", 1
                        elif any(word in lowered for word in medium_words):
                            task_priority, task_reason, task_order = "normal", "लवकर पूर्ण करण्याची गरज", 2
                        else:
                            task_priority, task_reason, task_order = "normal", "बाकी असलेले काम", 3
                        items.append({
                            "type": "task", "title": title[:300],
                            "priority": task_priority, "reason": task_reason,
                            "due_at": None, "sort_order": task_order
                        })

            for reminder in reminders:
                if not isinstance(reminder, dict):
                    continue
                try:
                    due = float(reminder.get("due", 0))
                    if due <= 0:
                        continue
                    due_dt = datetime.datetime.fromtimestamp(due).astimezone()
                    hours = (due_dt - now).total_seconds() / 3600
                    if hours < 0:
                        priority, reason, order = "urgent", "आठवणीची वेळ निघून गेली", 0
                    elif hours <= 24:
                        priority, reason, order = "high", "पुढील २४ तासांत", 1
                    elif hours <= 72:
                        priority, reason, order = "normal", "पुढील ३ दिवसांत", 2
                    else:
                        continue
                    items.append({
                        "type": "reminder",
                        "title": str(reminder.get("text", "आठवण"))[:300],
                        "priority": priority, "reason": reason,
                        "due_at": due_dt.isoformat(), "sort_order": order
                    })
                except (TypeError, ValueError, OverflowError, OSError):
                    continue

            items.sort(key=lambda item: (item["sort_order"], item.get("due_at") or "", item["title"]))
            for item in items:
                item.pop("sort_order", None)
            self.send_json(200, {
                "generated_at": now.isoformat(),
                "urgent": sum(1 for item in items if item["priority"] == "urgent"),
                "high": sum(1 for item in items if item["priority"] == "high"),
                "total": len(items),
                "items": items[:15]
            })
            return

        if route == "/v1/self-health":
            key_configured = bool(get_openrouter_api_key())
            checks = [
                {"name": "API server", "status": "ok", "detail": "SHIVAM API चालू आहे."},
                {"name": "OpenRouter configuration",
                 "status": "ok" if key_configured else "warning",
                 "detail": "API Key उपलब्ध आहे." if key_configured else "API Key सेट केलेली नाही."}
            ]
            for label, path in (("Memory", MEMORY_FILE), ("Chat history", HISTORY_FILE),
                                ("Tasks", TASKS_FILE), ("Reminders", REMINDERS_FILE)):
                exists = os.path.isfile(path)
                checks.append({"name": label, "status": "ok" if exists else "info",
                               "detail": "फाइल उपलब्ध आहे." if exists else "फाइल अजून तयार झालेली नाही."})
            try:
                disk = shutil.disk_usage(BASE_DIR)
                free_mb = round(disk.free / (1024 * 1024), 1)
                checks.append({"name": "Storage", "status": "ok" if free_mb >= 200 else "warning",
                               "free_mb": free_mb, "detail": "उपलब्ध जागा तपासली."})
            except OSError:
                checks.append({"name": "Storage", "status": "warning",
                               "detail": "Storage तपासता आले नाही."})
            warnings = sum(x["status"] == "warning" for x in checks)
            self.send_json(200, {
                "generated_at": datetime.datetime.now().astimezone().isoformat(),
                "status": "warning" if warnings else "ok",
                "checks": checks, "warning_count": warnings
            })
            return

        if route == "/v1/attention-filter":
            tasks = load_json(TASKS_FILE, [])
            reminders = load_reminders_data()
            approvals = load_approvals()
            tasks = tasks if isinstance(tasks, list) else []
            reminders = reminders if isinstance(reminders, list) else []
            approvals = approvals if isinstance(approvals, list) else []
            now = datetime.datetime.now().astimezone()
            items = []
            for item in tasks:
                if isinstance(item, dict) and not item.get("done", False):
                    title = str(item.get("task", "")).strip()
                    if title:
                        lowered = title.lower()
                        high_words = ("आज", "तातडी", "लगेच", "urgent", "deadline")
                        if any(word in lowered for word in high_words):
                            items.append({"type": "task", "title": title[:300],
                                          "level": "high", "reason": "तातडी दर्शवणारे शब्द"})
            for item in reminders:
                if not isinstance(item, dict):
                    continue
                try:
                    due = float(item.get("due", 0))
                    if due <= 0:
                        continue
                    due_dt = datetime.datetime.fromtimestamp(due).astimezone()
                    hours = (due_dt - now).total_seconds() / 3600
                    if hours > 24:
                        continue
                    level = "urgent" if hours < 0 else "high" if hours <= 24 else "normal"
                    items.append({"type": "reminder",
                                  "title": str(item.get("text", "आठवण"))[:300],
                                  "level": level, "due_at": due_dt.isoformat(),
                                  "reason": "वेळ निघून गेली." if hours < 0 else "लवकरच आठवण करून द्यायची आहे."})
                except (TypeError, ValueError, OverflowError, OSError):
                    continue
            for item in approvals:
                if isinstance(item, dict) and item.get("status") in ("pending", "awaiting_approval"):
                    items.append({"type": "approval",
                                  "title": str(item.get("tool_name") or item.get("action_type") or "प्रलंबित कृती")[:300],
                                  "level": "high", "reason": "तुमच्या मंजुरीची प्रतीक्षा आहे."})
            rank = {"urgent": 0, "high": 1, "normal": 2}
            items.sort(key=lambda x: (rank.get(x["level"], 3), x["type"], x["title"]))
            self.send_json(200, {
                "generated_at": now.isoformat(),
                "urgent": sum(x["level"] == "urgent" for x in items),
                "high": sum(x["level"] == "high" for x in items),
                "total": len(items), "items": items[:30]
            })
            return

        if route == "/v1/site-visits":
            visits = load_json(SITE_VISITS_FILE, [])
            if not isinstance(visits, list):
                visits = []
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("q", [""])[0].strip().casefold()
            visits = [v for v in visits if isinstance(v, dict)]
            if query:
                visits = [v for v in visits if query in " ".join(str(v.get(k, "")) for k in ("title", "site", "observations", "next_action")).casefold()]
            visits.sort(key=lambda v: str(v.get("visit_date", "")), reverse=True)
            self.send_json(200, {"visits": visits[:300]})
            return

        if route == "/v1/notes":
            notes = load_json(NOTES_FILE, [])
            if not isinstance(notes, list):
                notes = []
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("q", [""])[0].strip().casefold()
            if query:
                notes = [n for n in notes if isinstance(n, dict) and query in (str(n.get("title", "")) + " " + str(n.get("content", ""))).casefold()]
            notes.sort(key=lambda n: str(n.get("updated_at", "")), reverse=True)
            self.send_json(200, {"notes": notes})
            return
        if self.path == "/v1/speech/tts/health":
            self.send_json(200, {
                "available": True,
                "backend": "edge-tts",
                "voice_id": "mr-IN-ManoharNeural",
                "voices": ["mr-IN-ManoharNeural", "mr-IN-ManoharNeural"],
                "speed": 1.0
            })
        elif self.path == "/health":
            self.send_json(200, {
                "status": "online",
                "name": "SHIVAM",
                "message": "SHIVAM API Server चालू आहे."
            })
        elif self.path == "/v1/models":
            # The public OpenRouter model catalogue can be fetched without an API key.
            # A key is still required separately for chat/completion inference.
            api_key = get_openrouter_api_key()
            try:
                headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
                response = httpx.get(
                    "https://openrouter.ai/api/v1/models",
                    headers=headers,
                    timeout=30
                )
                response.raise_for_status()
                catalog = response.json().get("data", [])
                models = [{
                    "id": "openrouter/auto",
                    "object": "model",
                    "created": 0,
                    "owned_by": "openrouter",
                    "name": "OpenRouter Auto"
                }]
                for model in catalog:
                    if not isinstance(model, dict) or not model.get("id"):
                        continue
                    models.append({
                        "id": model["id"],
                        "object": "model",
                        "created": model.get("created", 0),
                        "owned_by": model.get("id", "openrouter").split("/")[0],
                        "name": model.get("name", model["id"])
                    })
                result = {"object": "list", "data": models}
                if len(models) > 1:
                    save_json(MODELS_CACHE_FILE, result)
                self.send_json(200, result)
            except Exception as exc:
                cached = load_json(MODELS_CACHE_FILE, None)
                if isinstance(cached, dict) and isinstance(cached.get("data"), list) and cached["data"]:
                    print("[SHIVAM] शेवटची जतन केलेली Model List वापरत आहे.")
                    self.send_json(200, cached)
                else:
                    self.send_json(502, {
                        "error": "Model Catalog आणि Cache दोन्ही उपलब्ध नाहीत",
                        "details": str(exc)[:250]
                    })
        elif route == "/v1/tools/openrouter/credentials/status":
            self.send_json(200, {
                "OPENROUTER_API_KEY": bool(get_openrouter_api_key())
            })
        elif route == "/v1/tools/web_search/credentials/status":
            credentials = load_tool_credentials().get("web_search", {})
            self.send_json(200, {
                "TAVILY_API_KEY": isinstance(credentials, dict) and bool(credentials.get("TAVILY_API_KEY"))
            })
        elif self.path == "/v1/tools":
            self.send_json(200, {
                "tools": get_available_tools()
            })
        elif self.path == "/v1/cloud/status":
            self.send_json(200, {
                "OPENROUTER_API_KEY": bool(get_openrouter_api_key())
            })
        elif self.path == "/v1/approvals/pending":
            now = datetime.datetime.now(datetime.timezone.utc)
            # Expiry updates and queue reads must not race with approval creation/completion.
            with APPROVAL_LOCK:
                approvals = load_approvals()
                pending = []
                changed = False

                for action in approvals:
                    if action.get("status") == "processing":
                        try:
                            started = datetime.datetime.fromisoformat(
                                action.get("processing_at", "").replace("Z", "+00:00")
                            )
                            stale = now - started > datetime.timedelta(minutes=2)
                        except Exception:
                            stale = True
                        if stale:
                            action["status"] = "interrupted"
                            action["execution_result"] = {
                                "error": "Server व्यत्ययामुळे मंजुरीची कृती थांबली असू शकते. पुन्हा करण्यापूर्वी Memory किंवा Notes तपासा."
                            }
                            changed = True
                        continue
                    if action.get("status") != "pending":
                        continue
                    try:
                        expires = datetime.datetime.fromisoformat(
                            action["expires_at"].replace("Z", "+00:00")
                        )
                        if expires <= now:
                            action["status"] = "expired"
                            changed = True
                            continue
                    except Exception:
                        action["status"] = "expired"
                        changed = True
                        continue
                    pending.append(action)

                if changed:
                    save_approvals(approvals)

            self.send_json(200, {"actions": pending})
        else:
            static_root = os.path.realpath(STATIC_DIR)
            relative_path = urllib.parse.unquote(route.lstrip("/"))
            candidate = os.path.realpath(os.path.join(static_root, relative_path))

            try:
                safe_path = os.path.commonpath([static_root, candidate]) == static_root
            except ValueError:
                safe_path = False

            if not safe_path:
                self.send_json(404, {"error": "File not found"})
                return

            if route == "/":
                candidate = os.path.join(static_root, "index.html")
            elif not os.path.isfile(candidate) and not route.startswith(("/v1/", "/api/")):
                last_part = os.path.basename(route)
                if "." not in last_part:
                    candidate = os.path.join(static_root, "index.html")

            if not os.path.isfile(candidate):
                self.send_json(404, {"error": "API endpoint not found"})
                return

            try:
                with open(candidate, "rb") as static_file:
                    body = static_file.read()
                mime_type = mimetypes.guess_type(candidate)[0] or "application/octet-stream"
                self.send_response(200)
                self.send_header("Content-Type", mime_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                self.send_json(500, {"error": "Static file read failed"})

    def do_POST(self):

        if self.path.split("?",1)[0] in ("/v1/email-drafts", "/v1/calendar-events", "/v1/finance", "/v1/travel-plans", "/v1/quick-capture", "/v1/workflows", "/v1/file-manager"):
            route = self.path.split("?",1)[0]
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 20000:
                    self.send_json(400, {"error": "माहितीचा आकार अवैध आहे."}); return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict): raise ValueError("माहिती अवैध आहे.")
                if route == "/v1/file-manager":
                    action = data.get("action")
                    category = data.get("category")
                    if category not in ("documents", "backups"):
                        raise ValueError("फक्त कागदपत्रे किंवा बॅकअप व्यवस्थापित करता येतात.")
                    roots = {
                        "documents": GENERATED_DOCUMENTS_DIR,
                        "backups": os.path.join(BASE_DIR, "MEMORY_BACKUPS")
                    }
                    source_root = os.path.realpath(roots[category])
                    os.makedirs(source_root, mode=0o700, exist_ok=True)

                    def safe_relative(value, allow_empty=False):
                        if not isinstance(value, str) or len(value) > 512 or "\\" in value:
                            raise ValueError("फाइलचा मार्ग अवैध आहे.")
                        value = value.strip().strip("/")
                        if not value and allow_empty:
                            return ""
                        parts = value.split("/")
                        if not value or any(part in ("", ".", "..") or len(part) > 180 for part in parts):
                            raise ValueError("फाइलचा मार्ग अवैध आहे.")
                        return os.path.join(*parts)

                    def safe_path(root, relative, must_exist=False):
                        candidate = os.path.join(root, safe_relative(relative))
                        resolved = os.path.realpath(candidate)
                        if os.path.commonpath((root, resolved)) != root:
                            raise ValueError("फोल्डरच्या बाहेर प्रवेश मान्य नाही.")
                        current = root
                        for part in safe_relative(relative).split(os.sep):
                            current = os.path.join(current, part)
                            if os.path.islink(current):
                                raise ValueError("Symbolic link व्यवस्थापित करता येत नाही.")
                        if must_exist and not os.path.exists(candidate):
                            raise ValueError("फाइल किंवा फोल्डर सापडला नाही.")
                        return candidate

                    if action == "create_folder":
                        if data.get("confirm") is not True:
                            raise ValueError("फोल्डर तयार करण्यासाठी पुष्टीकरण आवश्यक आहे.")
                        parent = safe_relative(data.get("parent_path", ""), allow_empty=True)
                        parent_path = source_root if not parent else safe_path(source_root, parent, True)
                        if not os.path.isdir(parent_path):
                            raise ValueError("निवडलेला फोल्डर उपलब्ध नाही.")
                        name = data.get("name")
                        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100 or name.strip() in (".", "..") or "/" in name or "\\" in name:
                            raise ValueError("फोल्डरचे नाव 1 ते 100 अक्षरांचे असावे.")
                        target = os.path.join(parent_path, name.strip())
                        if os.path.lexists(target):
                            raise ValueError("या नावाचा फाइल किंवा फोल्डर आधीपासून आहे.")
                        os.mkdir(target, 0o700)
                        self.send_json(200, {"success": True, "message": "फोल्डर तयार केला."})
                        return

                    if data.get("confirm") is not True:
                        raise ValueError("ही कृती करण्यासाठी पुष्टीकरण आवश्यक आहे.")
                    source_rel = safe_relative(data.get("path"))
                    source = safe_path(source_root, source_rel, True)
                    if os.path.islink(source) or not (os.path.isfile(source) or os.path.isdir(source)):
                        raise ValueError("फक्त सुरक्षित फाइल किंवा फोल्डरवर ही कृती करता येते.")
                    source_is_dir = os.path.isdir(source)
                    if action == "delete":
                        if source_is_dir:
                            os.rmdir(source)
                            self.send_json(200, {"success": True, "message": "रिकामा फोल्डर हटवला."})
                        else:
                            os.remove(source)
                            self.send_json(200, {"success": True, "message": "फाइल हटवली."})
                        return
                    if action not in ("rename", "copy", "move"):
                        raise ValueError("कृती rename, copy, move किंवा delete असावी.")
                    if source_is_dir and action == "copy":
                        raise ValueError("सुरक्षेसाठी फोल्डरची प्रत करण्याऐवजी स्वतंत्र फोल्डर तयार करा.")
                    destination_category = data.get("destination_category", category)
                    if destination_category not in roots:
                        raise ValueError("गंतव्य फोल्डर अवैध आहे.")
                    destination_root = os.path.realpath(roots[destination_category])
                    os.makedirs(destination_root, mode=0o700, exist_ok=True)
                    if action == "rename":
                        destination_dir = os.path.dirname(source)
                        new_name = data.get("new_name")
                    else:
                        destination_rel = safe_relative(data.get("destination_path", ""), allow_empty=True)
                        destination_dir = destination_root if not destination_rel else safe_path(destination_root, destination_rel, True)
                        new_name = data.get("new_name") or os.path.basename(source)
                    if not os.path.isdir(destination_dir) or os.path.islink(destination_dir):
                        raise ValueError("गंतव्य फोल्डर उपलब्ध नाही.")
                    if source_is_dir and action == "move":
                        try:
                            if os.path.commonpath((os.path.realpath(source), os.path.realpath(destination_dir))) == os.path.realpath(source):
                                raise ValueError("फोल्डर स्वतःच्या आत हलवता येत नाही.")
                        except ValueError as error:
                            if "स्वतःच्या आत" in str(error):
                                raise
                    if not isinstance(new_name, str) or not new_name.strip() or len(new_name.strip()) > 180 or new_name.strip() in (".", "..") or "/" in new_name or "\\\\" in new_name:
                        raise ValueError("नवीन फाइलचे नाव अवैध आहे.")
                    target = os.path.join(destination_dir, new_name.strip())
                    if os.path.lexists(target):
                        raise ValueError("या नावाची फाइल आधीपासून आहे; जुनी फाइल बदलली जाणार नाही.")
                    if action == "copy":
                        if source_is_dir:
                            raise ValueError("फोल्डरची प्रत समर्थित नाही.")
                        shutil.copy2(source, target, follow_symlinks=False)
                    elif action == "move":
                        shutil.move(source, target)
                    else:
                        os.rename(source, target)
                    self.send_json(200, {"success": True, "message": {"rename": "फाइलचे नाव बदलले.", "copy": "फाइलची प्रत तयार केली.", "move": "फाइल हलवली."}[action]})
                    return
                now = datetime.datetime.now().astimezone().isoformat()
                if route == "/v1/quick-capture":
                    kind = data.get("type")
                    content = data.get("text")
                    if kind not in ("task", "reminder"):
                        raise ValueError("नोंदीचा प्रकार task किंवा reminder असावा.")
                    if not isinstance(content, str) or not content.strip() or len(content) > 3000:
                        raise ValueError("मजकूर 1 ते 3000 अक्षरांचा असावा.")
                    content = content.strip()
                    if kind == "task":
                        items = load_json(TASKS_FILE, [])
                        if not isinstance(items, list): items = []
                        item = {"task": content, "done": False}
                        items.append(item)
                        save_json(TASKS_FILE, items[-1000:])
                        path = TASKS_FILE
                    else:
                        due_value = data.get("due")
                        if not isinstance(due_value, str) or not due_value.strip():
                            raise ValueError("Reminder साठी तारीख आणि वेळ आवश्यक आहे.")
                        due = datetime.datetime.fromisoformat(due_value.strip())
                        if due.tzinfo is None:
                            due = due.astimezone()
                        if due.timestamp() <= time.time():
                            raise ValueError("Reminder ची वेळ भविष्यातील असावी.")
                        items = load_reminders_data()
                        if not isinstance(items, list): items = []
                        item = {"text": content, "due": due.timestamp()}
                        items.append(item)
                        save_json(REMINDERS_FILE, items[-1000:])
                        path = REMINDERS_FILE
                    try: os.chmod(path, 0o600)
                    except OSError: pass
                    self.send_json(200, {"success": True, "type": kind, "item": item})
                    return
                if route == "/v1/email-drafts":
                    to = data.get("to", "")
                    subject = data.get("subject", "")
                    body = data.get("body", "")
                    if not all(isinstance(x, str) for x in (to, subject, body)):
                        raise ValueError("ईमेल माहिती मजकूर स्वरूपात द्या.")
                    if not subject.strip() or not body.strip():
                        raise ValueError("Subject आणि ईमेल मजकूर आवश्यक आहे.")
                    if len(to)>500 or len(subject)>500 or len(body)>10000:
                        raise ValueError("ईमेलची मर्यादा ओलांडली.")
                    path, items = EMAIL_DRAFTS_FILE, load_json(EMAIL_DRAFTS_FILE, [])
                    if not isinstance(items, list): items=[]
                    item={"id":str(uuid.uuid4()),"to":to.strip(),"subject":subject.strip(),"body":body.strip(),"created_at":now}
                    items.append(item); items=items[-500:]
                    save_json(path, items)
                    try: os.chmod(path, 0o600)
                    except OSError: pass
                    self.send_json(200, {"success":True,"item":item}); return
                if route == "/v1/calendar-events":
                    title, date_value, time_value, note = (data.get(k,"") for k in ("title","date","time","note"))
                    if not all(isinstance(x,str) for x in (title,date_value,time_value,note)):
                        raise ValueError("कार्यक्रम माहिती मजकूर स्वरूपात द्या.")
                    if not title.strip() or not date_value.strip():
                        raise ValueError("कार्यक्रमाचे नाव आणि तारीख आवश्यक आहे.")
                    datetime.date.fromisoformat(date_value.strip())
                    if len(title)>300 or len(time_value)>30 or len(note)>3000:
                        raise ValueError("माहितीची मर्यादा ओलांडली.")
                    path, items = CALENDAR_EVENTS_FILE, load_json(CALENDAR_EVENTS_FILE, [])
                    if not isinstance(items,list): items=[]
                    item={"id":str(uuid.uuid4()),"title":title.strip(),"date":date_value.strip(),"time":time_value.strip(),"note":note.strip(),"created_at":now}
                    items.append(item); items=items[-1000:]
                    save_json(path,items)
                    try: os.chmod(path,0o600)
                    except OSError: pass
                    self.send_json(200,{"success":True,"item":item}); return
                if route == "/v1/finance":
                    action = data.get("action", "create")
                    store = load_json(FINANCE_FILE, {"items": [], "budgets": []})
                    if not isinstance(store, dict): store = {"items": [], "budgets": []}
                    items = store.get("items", [])
                    budgets = store.get("budgets", [])
                    if not isinstance(items, list): items = []
                    if not isinstance(budgets, list): budgets = []
                    if action == "delete":
                        record_id = data.get("id")
                        if not isinstance(record_id, str) or not record_id.strip():
                            raise ValueError("नोंदीचा क्रमांक आवश्यक आहे.")
                        updated = [x for x in items if not isinstance(x, dict) or x.get("id") != record_id]
                        if len(updated) == len(items):
                            self.send_json(404, {"error": "नोंद सापडली नाही."}); return
                        store["items"] = updated
                        result = {"success": True, "deleted": record_id}
                    elif action == "budget":
                        month_value, category, amount = data.get("month"), data.get("category"), data.get("amount")
                        if not isinstance(month_value, str) or not re.fullmatch(r"\d{4}-\d{2}", month_value):
                            raise ValueError("बजेटचा महिना YYYY-MM स्वरूपात द्या.")
                        datetime.date.fromisoformat(month_value + "-01")
                        if not isinstance(category, str) or not category.strip() or len(category) > 100:
                            raise ValueError("बजेटचा प्रकार आवश्यक आहे.")
                        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount <= 0 or amount > 1000000000:
                            raise ValueError("बजेटची रक्कम वैध असावी.")
                        budget = {"month": month_value, "category": category.strip(), "amount": round(float(amount), 2), "updated_at": now}
                        budgets = [x for x in budgets if not (isinstance(x, dict) and x.get("month") == month_value and x.get("category") == category.strip())]
                        budgets.append(budget)
                        store["budgets"] = budgets[-300:]
                        result = {"success": True, "budget": budget}
                    elif action in ("create", "update"):
                        kind, amount, category, note, date_value = (data.get(k) for k in ("type", "amount", "category", "note", "date"))
                        if kind not in ("income", "expense"): raise ValueError("प्रकार income किंवा expense असावा.")
                        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount <= 0 or amount > 1000000000:
                            raise ValueError("रक्कम वैध असावी.")
                        if not all(isinstance(x, str) for x in (category, note, date_value)):
                            raise ValueError("आर्थिक नोंद मजकूर स्वरूपात द्या.")
                        if not category.strip() or not date_value.strip(): raise ValueError("वर्ग आणि तारीख आवश्यक आहे.")
                        datetime.date.fromisoformat(date_value.strip())
                        if len(category) > 100 or len(note) > 2000: raise ValueError("माहितीची मर्यादा ओलांडली.")
                        if action == "update":
                            record_id = data.get("id")
                            if not isinstance(record_id, str) or not record_id.strip():
                                raise ValueError("नोंदीचा क्रमांक आवश्यक आहे.")
                            existing = next((x for x in items if isinstance(x, dict) and x.get("id") == record_id), None)
                            if existing is None:
                                self.send_json(404, {"error": "नोंद सापडली नाही."}); return
                            item = {"id": record_id, "type": kind, "amount": round(float(amount), 2), "category": category.strip(), "note": note.strip(), "date": date_value.strip(), "created_at": existing.get("created_at", now), "updated_at": now}
                            items = [item if isinstance(x, dict) and x.get("id") == record_id else x for x in items]
                        else:
                            item = {"id": str(uuid.uuid4()), "type": kind, "amount": round(float(amount), 2), "category": category.strip(), "note": note.strip(), "date": date_value.strip(), "created_at": now}
                            items.append(item)
                        store["items"] = items[-2000:]
                        result = {"success": True, "item": item}
                    else:
                        raise ValueError("अवैध आर्थिक कृती.")
                    save_json(FINANCE_FILE, store)
                    try: os.chmod(FINANCE_FILE, 0o600)
                    except OSError: pass
                    self.send_json(200, result); return
                if route == "/v1/travel-plans":
                    origin = data.get("origin", "")
                    destination = data.get("destination", "")
                    date_value = data.get("date", "")
                    mode = data.get("mode", "car")
                    notes = data.get("notes", "")
                    checklist = data.get("checklist", [])
                    return_date = data.get("return_date", "")
                    budget = data.get("budget", 0)
                    accommodation = data.get("accommodation", "")
                    stops = data.get("stops", [])
                    companions = data.get("companions", "")
                    if not all(isinstance(x, str) for x in (origin, destination, date_value, mode, notes, return_date, accommodation, companions)):
                        raise ValueError("प्रवासाची माहिती मजकूर स्वरूपात द्या.")
                    if not origin.strip() or not destination.strip() or not date_value.strip():
                        raise ValueError("सुरुवात, गंतव्य आणि तारीख आवश्यक आहे.")
                    datetime.date.fromisoformat(date_value.strip())
                    if return_date.strip():
                        datetime.date.fromisoformat(return_date.strip())
                        if return_date.strip() < date_value.strip():
                            raise ValueError("परतीची तारीख निघण्याच्या तारखेपूर्वी असू शकत नाही.")
                    if not isinstance(budget, (int, float)) or isinstance(budget, bool) or budget < 0 or budget > 100000000:
                        raise ValueError("प्रवासाचे बजेट वैध असावे.")
                    if len(accommodation) > 300 or len(companions) > 500:
                        raise ValueError("राहण्याची किंवा सहप्रवाशांची माहिती खूप मोठी आहे.")
                    if not isinstance(stops, list) or len(stops) > 30 or not all(isinstance(x, str) and len(x) <= 200 for x in stops):
                        raise ValueError("मधली ठिकाणे अवैध आहेत.")
                    if mode not in ("car", "bike", "bus", "train", "flight", "walk"):
                        raise ValueError("प्रवासाचा प्रकार वैध नाही.")
                    if len(origin) > 250 or len(destination) > 250 or len(notes) > 3000:
                        raise ValueError("माहितीची मर्यादा ओलांडली.")
                    if not isinstance(checklist, list) or len(checklist) > 100 or not all(isinstance(x, str) and len(x) <= 200 for x in checklist):
                        raise ValueError("Packing Checklist अवैध आहे.")
                    items = load_json(TRAVEL_PLANS_FILE, [])
                    if not isinstance(items, list): items = []
                    item = {
                        "id": str(uuid.uuid4()), "origin": origin.strip(),
                        "destination": destination.strip(), "date": date_value.strip(),
                        "mode": mode, "notes": notes.strip(),
                        "checklist": [x.strip() for x in checklist if x.strip()],
                        "return_date": return_date.strip(),
                        "budget": round(float(budget), 2),
                        "accommodation": accommodation.strip(),
                        "stops": [x.strip() for x in stops if x.strip()],
                        "companions": companions.strip(),
                        "created_at": now
                    }
                    items.append(item)
                    save_json(TRAVEL_PLANS_FILE, items[-500:])
                    try: os.chmod(TRAVEL_PLANS_FILE, 0o600)
                    except OSError: pass
                    self.send_json(200, {"success": True, "item": item}); return
                if route == "/v1/workflows":
                    action = data.get("action")
                    items = load_json(WORKFLOWS_FILE, [])
                    if not isinstance(items, list): items = []
                    if action == "create":
                        title = data.get("title")
                        steps = data.get("steps")
                        template = data.get("template", "custom")
                        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
                            raise ValueError("Workflow चे नाव 1 ते 200 अक्षरांचे असावे.")
                        if not isinstance(template, str) or len(template) > 50:
                            raise ValueError("Template प्रकार अवैध आहे.")
                        if not isinstance(steps, list) or not 1 <= len(steps) <= 50:
                            raise ValueError("किमान 1 आणि कमाल 50 टप्पे आवश्यक आहेत.")
                        clean_steps = []
                        for step in steps:
                            if not isinstance(step, str) or not step.strip() or len(step.strip()) > 200:
                                raise ValueError("प्रत्येक टप्पा 1 ते 200 अक्षरांचा असावा.")
                            clean_steps.append({"id": str(uuid.uuid4()), "title": step.strip(), "done": False})
                        item = {"id": str(uuid.uuid4()), "title": title.strip(), "template": template, "steps": clean_steps, "created_at": now, "updated_at": now}
                        items.append(item)
                        items = items[-500:]
                    elif action == "update_step":
                        workflow_id, step_id, done = data.get("workflow_id"), data.get("step_id"), data.get("done")
                        if not isinstance(workflow_id, str) or not isinstance(step_id, str) or not isinstance(done, bool):
                            raise ValueError("Workflow टप्प्याची माहिती अवैध आहे.")
                        item = next((x for x in items if isinstance(x, dict) and x.get("id") == workflow_id), None)
                        if item is None: raise ValueError("Workflow सापडला नाही.")
                        step = next((x for x in item.get("steps", []) if isinstance(x, dict) and x.get("id") == step_id), None)
                        if step is None: raise ValueError("Workflow टप्पा सापडला नाही.")
                        step["done"] = done
                        item["updated_at"] = now
                    elif action == "delete":
                        workflow_id = data.get("workflow_id")
                        if not isinstance(workflow_id, str): raise ValueError("Workflow ID अवैध आहे.")
                        updated = [x for x in items if not isinstance(x, dict) or x.get("id") != workflow_id]
                        if len(updated) == len(items): raise ValueError("Workflow सापडला नाही.")
                        items = updated
                        item = {"id": workflow_id, "deleted": True}
                    else:
                        raise ValueError("Workflow क्रिया create, update_step किंवा delete असावी.")
                    save_json(WORKFLOWS_FILE, items)
                    try: os.chmod(WORKFLOWS_FILE, 0o600)
                    except OSError: pass
                    self.send_json(200, {"success": True, "item": item})
                    return
            except Exception as e:
                self.send_json(400, {"error":str(e)[:300]}); return
        if self.path.split("?",1)[0] == "/v1/business-followups":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 20000:
                    self.send_json(400, {"error": "माहितीचा आकार अवैध आहे."}); return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("माहिती अवैध आहे.")
                path = os.path.join(BASE_DIR, "business_followups.json")
                items = load_json(path, [])
                if not isinstance(items, list): items = []
                action = data.get("action", "create")
                now = datetime.datetime.now().astimezone().isoformat()
                if action in ("complete", "update"):
                    item = next((x for x in items if isinstance(x, dict) and x.get("id") == data.get("id")), None)
                    if not item:
                        self.send_json(404, {"error": "फॉलो-अप सापडला नाही."}); return
                    if action == "complete":
                        item["status"] = "completed"
                    else:
                        status = data.get("status", item.get("status", "pending"))
                        priority = data.get("priority", item.get("priority", "normal"))
                        if status not in ("pending", "in_progress", "completed"):
                            raise ValueError("फॉलो-अप स्थिती अवैध आहे.")
                        if priority not in ("low", "normal", "high"):
                            raise ValueError("प्राधान्य अवैध आहे.")
                        item["status"], item["priority"] = status, priority
                        for field, limit in (("phone", 40), ("email", 160), ("category", 80)):
                            value = data.get(field, item.get(field, ""))
                            if not isinstance(value, str) or len(value) > limit:
                                raise ValueError("क्लायंटची संपर्क माहिती अवैध आहे.")
                            item[field] = value.strip()
                    item["updated_at"] = now
                    save_json(path, items)
                    try: os.chmod(path, 0o600)
                    except OSError: pass
                    self.send_json(200, {"success": True, "item": item}); return
                client = data.get("client", "")
                project = data.get("project", "")
                due_date = data.get("due_date", "")
                note = data.get("note", "")
                if not all(isinstance(x, str) for x in (client, project, due_date, note)):
                    raise ValueError("सर्व माहिती मजकूर स्वरूपात द्या.")
                if not client.strip() or not project.strip() or not note.strip():
                    raise ValueError("क्लायंट, प्रकल्प आणि फॉलो-अप नोंद आवश्यक आहे.")
                if len(client) > 160 or len(project) > 180 or len(due_date) > 20 or len(note) > 3000:
                    raise ValueError("माहितीची मर्यादा ओलांडली आहे.")
                priority = data.get("priority", "normal")
                if priority not in ("low", "normal", "high"):
                    raise ValueError("प्राधान्य low, normal किंवा high असावे.")
                for field, limit in (("phone", 40), ("email", 160), ("category", 80)):
                    value = data.get(field, "")
                    if not isinstance(value, str) or len(value) > limit:
                        raise ValueError("क्लायंटची संपर्क माहिती अवैध आहे.")
                if due_date.strip(): date.fromisoformat(due_date.strip())
                item = {"id": str(uuid.uuid4()), "client": client.strip(),
                    "project": project.strip(), "due_date": due_date.strip(),
                    "note": note.strip(), "status": "pending",
                    "phone": data.get("phone", "").strip(),
                    "email": data.get("email", "").strip(),
                    "category": data.get("category", "सामान्य").strip(),
                    "priority": priority,
                    "created_at": now, "updated_at": now}
                items.append(item)
                save_json(path, items[-1000:])
                try: os.chmod(path, 0o600)
                except OSError: pass
                self.send_json(201, {"success": True, "item": item})
            except Exception as exc:
                self.send_json(400, {"error": "फॉलो-अप जतन करता आला नाही: " + str(exc)[:120]})
            return

        if self.path.split("?",1)[0] == "/v1/missions":
            try:
                n=int(self.headers.get("Content-Length","0"))
                if n<=0 or n>20000: raise ValueError("विनंतीचा आकार अवैध आहे.")
                d=json.loads(self.rfile.read(n).decode("utf-8"))
                if not isinstance(d,dict) or d.get("confirmed") is not True:
                    self.send_json(403,{"success":False,"error":"स्पष्ट संमती आवश्यक आहे."}); return
                path=os.path.join(BASE_DIR,"missions.json")
                missions=load_json(path,[])
                if not isinstance(missions,list): missions=[]
                now=datetime.datetime.now().astimezone().isoformat()
                if d.get("action","create")=="create":
                    goal=d.get("goal"); steps=d.get("steps")
                    if not isinstance(goal,str) or not 3<=len(goal.strip())<=500 or not isinstance(steps,list) or not 1<=len(steps)<=30 or any(not isinstance(x,str) or not x.strip() or len(x)>300 for x in steps):
                        self.send_json(400,{"success":False,"error":"योग्य उद्दिष्ट आणि १ ते ३० टप्पे द्या."}); return
                    m={"id":str(uuid.uuid4()),"goal":goal.strip(),"steps":[{"id":str(uuid.uuid4()),"title":x.strip(),"status":"pending"} for x in steps],"status":"active","created_at":now,"updated_at":now}
                    missions.append(m); save_json(path,missions[-200:])
                    self.send_json(201,{"success":True,"mission":m}); return
                if d.get("action")=="update_step":
                    m=next((x for x in missions if isinstance(x,dict) and x.get("id")==d.get("mission_id")),None)
                    step=next((x for x in m.get("steps",[]) if isinstance(x,dict) and x.get("id")==d.get("step_id")),None) if m else None
                    status=d.get("status")
                    if not step or status not in ("pending","in_progress","completed"):
                        self.send_json(404,{"success":False,"error":"योजना किंवा टप्पा सापडला नाही."}); return
                    step["status"]=status; step["completed_at"]=now if status=="completed" else None
                    m["status"]="completed" if all(x.get("status")=="completed" for x in m["steps"]) else "active"
                    m["updated_at"]=now; save_json(path,missions)
                    self.send_json(200,{"success":True,"mission":m}); return
                self.send_json(400,{"success":False,"error":"अवैध कृती."})
            except Exception as e:
                print("[MISSION ERROR]",type(e).__name__)
                self.send_json(400,{"success":False,"error":"योजना जतन करता आली नाही."})
            return

        route = self.path.split("?", 1)[0]



        if route == "/v1/privacy/scan":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 20000:
                    self.send_json(400, {"error": "मजकूराचा आकार अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                raw = data.get("text", "") if isinstance(data, dict) else ""
                if not isinstance(raw, str):
                    self.send_json(400, {"error": "योग्य मजकूर द्या."})
                    return
                patterns = [
                    ("ईमेल", r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
                    ("मोबाइल क्रमांक", r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"),
                    ("आधार क्रमांक", r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"),
                    ("PAN क्रमांक", r"\b[A-Z]{5}\d{4}[A-Z]\b"),
                    ("कार्ड क्रमांक", r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
                    ("गुप्त कळ / पासवर्ड / OTP", r"\b(?:api[_ -]?key|password|token|secret|otp)\b\s*[:=]\s*\S+")
                ]
                found = []
                masked = raw
                for label, pattern in patterns:
                    if re.search(pattern, raw, re.I):
                        found.append(label)
                        masked = re.sub(pattern, "[लपवलेली माहिती]", masked, flags=re.I)
                self.send_json(200, {
                    "risk": "high" if found else "low",
                    "detected": found,
                    "count": len(found),
                    "masked_preview": masked[:5000],
                    "stored": False,
                    "message": "तपासलेला मूळ मजकूर जतन केलेला नाही."
                })
            except Exception:
                self.send_json(400, {"error": "मजकूर तपासता आला नाही."})
            return

        if route == "/v1/smart-backup":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 4000:
                    self.send_json(400, {"success": False, "error": "विनंती अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    self.send_json(403, {"success": False, "error": "बॅकअपसाठी स्पष्ट संमती आवश्यक आहे."})
                    return
                created = backup_memory_state()
                self.send_json(200, {"success": True, "created": created, "backups": list_memory_backups()})
            except Exception as exc:
                print("[SHIVAM BACKUP ERROR]", type(exc).__name__)
                self.send_json(500, {"success": False, "error": "बॅकअप तयार करता आला नाही."})
            return

        if route == "/v1/smart-backup/restore":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 4000:
                    self.send_json(400, {"success": False, "error": "विनंती अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    self.send_json(403, {"success": False, "error": "Restore साठी स्पष्ट संमती आवश्यक आहे."})
                    return
                filename = data.get("filename")
                preview = preview_memory_backup(filename)
                if preview.get("valid") is not True:
                    self.send_json(400, {"success": False, "error": preview.get("error", "Backup वैध नाही.")})
                    return
                target = MEMORY_CATEGORIES_FILE if filename.startswith("memory_categories_") else MEMORY_FILE
                backup_memory_state()
                backup_path = os.path.join(BASE_DIR, "MEMORY_BACKUPS", filename)
                with open(backup_path, "r", encoding="utf-8") as source:
                    restored = json.load(source)
                _write_memory_json_atomic(target, restored)
                self.send_json(200, {"success": True, "message": "Memory Backup सुरक्षितपणे Restore झाला.", "restored_file": os.path.basename(target)})
            except Exception as exc:
                print("[SHIVAM RESTORE ERROR]", type(exc).__name__)
                self.send_json(500, {"success": False, "error": "Restore पूर्ण करता आला नाही. मूळ डेटा तपासा."})
            return

        if route == "/v1/self-learning":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 12000:
                    self.send_json(400, {"success": False, "error": "विनंतीचा आकार अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    self.send_json(403, {"success": False, "error": "स्पष्ट संमती आवश्यक आहे."})
                    return

                store = load_json(SELF_LEARNING_FILE, {"enabled": False, "entries": []})
                if not isinstance(store, dict):
                    store = {"enabled": False, "entries": []}
                entries = store.get("entries", [])
                if not isinstance(entries, list):
                    entries = []
                action = data.get("action")

                if action == "enable":
                    store["enabled"] = True
                elif action == "disable":
                    store["enabled"] = False
                    store["entries"] = []
                elif action == "add":
                    if store.get("enabled") is not True:
                        self.send_json(403, {"success": False, "error": "आधी Self Learning सुरू करा."})
                        return
                    title, value = data.get("title"), data.get("value")
                    category = data.get("category", "preference")
                    if (not isinstance(title, str) or not 2 <= len(title.strip()) <= 80
                            or not isinstance(value, str) or not 2 <= len(value.strip()) <= 500
                            or category not in ("preference", "routine", "workflow")):
                        self.send_json(400, {"success": False, "error": "शीर्षक, माहिती किंवा प्रकार योग्य नाही."})
                        return
                    if is_sensitive_memory(title, value):
                        self.send_json(400, {"success": False, "error": "संवेदनशील माहिती जतन करता येणार नाही."})
                        return
                    entries.append({
                        "id": str(uuid.uuid4()), "title": title.strip(),
                        "value": value.strip(), "category": category,
                        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
                    })
                    store["entries"] = entries[-200:]
                elif action == "delete":
                    entry_id = str(data.get("id", ""))
                    updated = [x for x in entries if not isinstance(x, dict) or x.get("id") != entry_id]
                    if len(updated) == len(entries):
                        self.send_json(404, {"success": False, "error": "नोंद सापडली नाही."})
                        return
                    store["entries"] = updated
                else:
                    self.send_json(400, {"success": False, "error": "अवैध कृती."})
                    return

                temp = SELF_LEARNING_FILE + ".tmp"
                with open(temp, "w", encoding="utf-8") as f:
                    json.dump(store, f, ensure_ascii=False, indent=2)
                    f.write("\n")
                os.chmod(temp, 0o600)
                os.replace(temp, SELF_LEARNING_FILE)
                os.chmod(SELF_LEARNING_FILE, 0o600)
                saved = store.get("entries", [])
                self.send_json(200, {
                    "success": True, "enabled": store.get("enabled") is True,
                    "entries": saved, "count": len(saved)
                })
            except Exception as exc:
                print("[SELF LEARNING ERROR]", type(exc).__name__)
                self.send_json(400, {"success": False, "error": "Self Learning बदलता आले नाही."})
            return

        if route == "/v1/deep-research":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 8000:
                    self.send_json(400, {"success": False, "error": "विनंतीचा आकार अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    self.send_json(403, {"success": False, "error": "ऑनलाइन संशोधनासाठी स्पष्ट संमती आवश्यक आहे."})
                    return
                query = data.get("query")
                if not isinstance(query, str) or not 3 <= len(query.strip()) <= 500:
                    self.send_json(400, {"success": False, "error": "संशोधनाचा विषय ३ ते ५०० अक्षरांचा असावा."})
                    return
                result = tavily_web_search(query.strip(), max_results=8)
                findings = [
                    {"title": item.get("title", ""), "summary": item.get("content", ""),
                     "url": item.get("url", "")}
                    for item in result.get("results", []) if isinstance(item, dict)
                ]
                self.send_json(200, {
                    "success": True, "query": result.get("query", query.strip()),
                    "summary": result.get("answer", ""),
                    "findings": findings, "sources": findings,
                    "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "note": "हा शोध-स्रोतांवर आधारित प्राथमिक अहवाल आहे. महत्त्वाचे निष्कर्ष मूळ स्रोतांत पडताळा."
                })
            except ValueError as exc:
                self.send_json(400, {"success": False, "error": str(exc)[:250]})
            except httpx.HTTPError:
                self.send_json(502, {"success": False, "error": "ऑनलाइन शोध सेवा सध्या उपलब्ध नाही."})
            except Exception as exc:
                print("[DEEP RESEARCH ERROR]", type(exc).__name__)
                self.send_json(500, {"success": False, "error": "संशोधन पूर्ण करता आले नाही."})
            return

        if route == "/v1/time-optimizer/reschedule":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 12000:
                    self.send_json(400, {"success": False, "error": "विनंती योग्य नाही."})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    self.send_json(403, {"success": False, "error": "वेळ बदलण्यासाठी स्पष्ट संमती आवश्यक आहे."})
                    return
                text = str(data.get("text", "")).strip()
                old_due = float(data.get("old_due", 0))
                new_due = float(data.get("new_due", 0))
                if not text or old_due <= 0 or new_due <= datetime.datetime.now().timestamp():
                    self.send_json(400, {"success": False, "error": "आठवण किंवा नवीन वेळ योग्य नाही."})
                    return
                reminders = load_reminders_data()
                if not isinstance(reminders, list):
                    reminders = []
                target = None
                for item in reminders:
                    if not isinstance(item, dict) or str(item.get("text", "")).strip() != text:
                        continue
                    try:
                        if abs(float(item.get("due", 0)) - old_due) < 0.01:
                            target = item
                            break
                    except (TypeError, ValueError):
                        continue
                if target is None:
                    self.send_json(404, {"success": False, "error": "जुनी वेळ असलेली आठवण सापडली नाही."})
                    return
                target["due"] = new_due
                save_json(REMINDERS_FILE, reminders)
                self.send_json(200, {"success": True, "message": "आठवणीची वेळ बदलली.", "new_due": new_due})
            except Exception as exc:
                print("[TIME OPTIMIZER ERROR]", type(exc).__name__)
                self.send_json(400, {"success": False, "error": "आठवणीची वेळ बदलता आली नाही."})
            return

        if route == "/v1/knowledge-graph/link":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 12000:
                    self.send_json(400, {"success": False, "error": "विनंती योग्य नाही."})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    self.send_json(403, {"success": False, "error": "संबंध जतन करण्यासाठी स्पष्ट संमती आवश्यक आहे."})
                    return
                source = str(data.get("from", "")).strip()
                target = str(data.get("to", "")).strip()
                relation = str(data.get("relation", "related")).strip()
                if not source or not target or source.casefold() == target.casefold() or len(source) > 180 or len(target) > 180 or not relation or len(relation) > 80:
                    self.send_json(400, {"success": False, "error": "संबंधातील माहिती योग्य नाही."})
                    return
                path = os.path.join(BASE_DIR, "knowledge_graph_links.json")
                links = load_json(path, [])
                if not isinstance(links, list):
                    links = []
                entry = {"from": source, "to": target, "relation": relation, "created_at": datetime.datetime.now().astimezone().isoformat()}
                links.append(entry)
                save_json(path, links[-500:])
                self.send_json(201, {"success": True, "link": entry})
            except Exception as exc:
                print("[KNOWLEDGE GRAPH ERROR]", type(exc).__name__)
                self.send_json(400, {"success": False, "error": "संबंध जतन करता आला नाही."})
            return

        if self.path == "/v1/decision-memory":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 12000:
                    self.send_json(400, {"success": False, "error": "माहितीची लांबी योग्य नाही."})
                    return
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload, dict) or payload.get("confirmed") is not True:
                    self.send_json(403, {"success": False, "error": "स्पष्ट संमती आवश्यक आहे."})
                    return
                decision = str(payload.get("decision", "")).strip()
                if not 5 <= len(decision) <= 2000:
                    self.send_json(400, {"success": False, "error": "निर्णय 5 ते 2000 अक्षरांचा असावा."})
                    return
                if is_sensitive_memory("decision", decision):
                    self.send_json(400, {"success": False, "error": "संवेदनशील माहिती जतन करता येणार नाही."})
                    return
                path = os.path.join(BASE_DIR, "decision_memory.json")
                records = load_json(path, [])
                if not isinstance(records, list):
                    records = []
                records.append({
                    "decision": decision,
                    "saved_at": datetime.datetime.now().astimezone().isoformat()
                })
                save_json(path, records[-500:])
                self.send_json(200, {"success": True, "saved": True})
            except Exception as exc:
                print("[DECISION MEMORY ERROR]", type(exc).__name__)
                self.send_json(500, {"success": False, "error": "निर्णय जतन करता आला नाही."})
            return

        if self.path == "/v1/reminders/action":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 12000:
                    self.send_json(400, {"success": False, "error": "विनंती योग्य नाही."})
                    return
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload, dict):
                    self.send_json(400, {"success": False, "error": "विनंतीतील माहिती चुकीची आहे."})
                    return
                target_id = str(payload.get("id", "")).strip()
                target_text = str(payload.get("text", "")).strip()
                try:
                    target_due = float(payload.get("due"))
                except (TypeError, ValueError):
                    target_due = 0
                action = str(payload.get("action", "")).strip()
                if (not target_id and (not target_text or target_due <= 0)) or action not in ("complete", "5", "10", "15", "30", "tomorrow"):
                    self.send_json(400, {"success": False, "error": "आठवण किंवा कृती योग्य नाही."})
                    return

                reminders = load_reminders_data()
                if not isinstance(reminders, list):
                    reminders = []
                matches = []
                for index, item in enumerate(reminders):
                    if not isinstance(item, dict):
                        continue
                    if target_id:
                        matched = str(item.get("id", "")) == target_id
                    else:
                        try:
                            same_due = abs(float(item.get("due", 0)) - target_due) < 0.01
                        except (TypeError, ValueError):
                            same_due = False
                        matched = same_due and str(item.get("text", "")).strip() == target_text
                    if matched:
                        matches.append(index)
                if len(matches) != 1:
                    self.send_json(409, {"success": False, "error": "आठवण सापडली नाही किंवा जुळणाऱ्या अनेक आठवणी आहेत. यादी पुन्हा लोड करा."})
                    return

                index = matches[0]
                item = reminders[index]
                if action == "complete":
                    repeat = item.get("repeat")
                    if repeat in ("daily", "weekly"):
                        due = datetime.datetime.fromtimestamp(float(item["due"]))
                        now = datetime.datetime.now()
                        step = 1 if repeat == "daily" else 7
                        while due.timestamp() <= now.timestamp():
                            due += datetime.timedelta(days=step)
                        item["due"] = due.timestamp()
                        item.pop("notified_at", None)
                        result = "आठवण पूर्ण; पुढची पुनरावृत्ती ठेवली आहे."
                    else:
                        reminders.pop(index)
                        result = "एकदाची आठवण पूर्ण करून हटवली."
                else:
                    delay = {"5": 5, "10": 10, "15": 15, "30": 30, "tomorrow": 1440}[action]
                    item["due"] = max(float(item["due"]), datetime.datetime.now().timestamp()) + delay * 60
                    item.pop("notified_at", None)
                    result = "आठवण पुढे ढकलली."
                save_json(REMINDERS_FILE, reminders)
                self.send_json(200, {"success": True, "message": result})
            except Exception as exc:
                print("[REMINDER ACTION ERROR]", type(exc).__name__)
                self.send_json(500, {"success": False, "error": "आठवणीवर कृती करता आली नाही."})
            return

        if self.path == "/v1/smart-reply":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 12000:
                    self.send_json(400, {"success": False, "error": "संदेशाची लांबी योग्य नाही."})
                    return
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                message = str(payload.get("message", "")).strip() if isinstance(payload, dict) else ""
                if not message or len(message) > 5000:
                    self.send_json(400, {"success": False, "error": "कृपया योग्य संदेश द्या."})
                    return

                api_key = get_openrouter_api_key()
                if not api_key:
                    self.send_json(503, {"success": False, "error": "AI सेवा उपलब्ध नाही."})
                    return

                upstream = httpx.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": "Bearer " + api_key,
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "openrouter/free",
                        "messages": [
                            {
                                "role": "system",
                                "content": "तू SHIVAM आहेस. दिलेल्या संदेशाला उत्तराचा सभ्य, स्पष्ट आणि नैसर्गिक मसुदा तयार कर. शक्यतो सोप्या मराठीत उत्तर दे. मूळ संदेशाचा संदर्भ आणि अपेक्षित भावना जप. फक्त मसुदा दे. कोणताही संदेश पाठवू नकोस."
                            },
                            {"role": "user", "content": message}
                        ],
                        "temperature": 0.6,
                        "max_tokens": 500
                    },
                    timeout=45
                )
                upstream.raise_for_status()
                data = upstream.json()
                draft = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                if isinstance(draft, list):
                    draft = "".join(
                        str(part.get("text", "")) for part in draft
                        if isinstance(part, dict)
                    )
                draft = str(draft).strip()
                if not draft:
                    raise ValueError("रिकामा मसुदा मिळाला.")

                self.send_json(200, {
                    "success": True,
                    "draft": draft,
                    "sent": False,
                    "approval_required": True
                })
            except httpx.HTTPError:
                self.send_json(502, {"success": False, "error": "AI सेवेकडून उत्तर मिळाले नाही."})
            except Exception as exc:
                print("[SMART REPLY ERROR]", type(exc).__name__)
                self.send_json(500, {"success": False, "error": "उत्तराचा मसुदा तयार करता आला नाही."})
            return

        if self.path == "/v1/converter/extract":
            try:
                import io
                import csv
                import zipfile
                import posixpath
                import xml.etree.ElementTree as ET
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 20 * 1024 * 1024:
                    self.send_json(400, {"error": "DOCX/XLSX फाइल 20 MB पेक्षा लहान असावी."})
                    return
                filename = urllib.parse.unquote(self.headers.get("X-File-Name", ""))
                extension = os.path.splitext(filename)[1].lower()
                if extension not in (".docx", ".xlsx"):
                    self.send_json(400, {"error": "फक्त DOCX किंवा XLSX फाइल समर्थित आहे."})
                    return
                raw = self.rfile.read(length)
                with zipfile.ZipFile(io.BytesIO(raw), "r") as archive:
                    if sum(item.file_size for item in archive.infolist()) > 50 * 1024 * 1024:
                        raise ValueError("उघडल्यानंतर फाइलचा आकार 50 MB पेक्षा जास्त आहे.")
                    if extension == ".docx":
                        root = ET.fromstring(archive.read("word/document.xml"))
                        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                        paragraphs = []
                        for paragraph in root.findall(".//w:p", ns):
                            parts = []
                            for node in paragraph.iter():
                                if node.tag == "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t":
                                    parts.append(node.text or "")
                                elif node.tag == "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tab":
                                    parts.append("\t")
                                elif node.tag == "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}br":
                                    parts.append("\n")
                            line = "".join(parts)
                            if line:
                                paragraphs.append(line)
                        extracted = "\n".join(paragraphs)
                        output_name = os.path.splitext(os.path.basename(filename))[0] + ".txt"
                        output_format = "text"
                    else:
                        ns = {
                            "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
                            "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
                            "rel": "http://schemas.openxmlformats.org/package/2006/relationships"
                        }
                        shared = []
                        if "xl/sharedStrings.xml" in archive.namelist():
                            shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
                            for item in shared_root.findall("m:si", ns):
                                shared.append("".join(node.text or "" for node in item.findall(".//m:t", ns)))
                        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
                        first_sheet = workbook.find("m:sheets/m:sheet", ns)
                        if first_sheet is None:
                            raise ValueError("Excel शीट सापडली नाही.")
                        rel_id = first_sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
                        rel_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
                        target = next((rel.attrib.get("Target", "") for rel in rel_root.findall("rel:Relationship", ns) if rel.attrib.get("Id") == rel_id), "")
                        if not target:
                            raise ValueError("Excel शीटचा मार्ग सापडला नाही.")
                        sheet_path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
                        sheet_root = ET.fromstring(archive.read(sheet_path))
                        rows = []
                        for row_node in sheet_root.findall(".//m:sheetData/m:row", ns):
                            values = {}
                            max_col = 0
                            for cell in row_node.findall("m:c", ns):
                                ref = cell.attrib.get("r", "")
                                letters = "".join(ch for ch in ref if ch.isalpha())
                                col = 0
                                for ch in letters.upper():
                                    col = col * 26 + ord(ch) - 64
                                if not col:
                                    continue
                                max_col = max(max_col, col)
                                cell_type = cell.attrib.get("t", "")
                                if cell_type == "inlineStr":
                                    value = "".join(node.text or "" for node in cell.findall(".//m:t", ns))
                                else:
                                    value_node = cell.find("m:v", ns)
                                    value = value_node.text if value_node is not None and value_node.text is not None else ""
                                    if cell_type == "s" and value:
                                        try:
                                            value = shared[int(value)]
                                        except (ValueError, IndexError):
                                            value = ""
                                    elif cell_type == "b":
                                        value = "TRUE" if value == "1" else "FALSE"
                                values[col] = value
                            rows.append([values.get(index, "") for index in range(1, max_col + 1)])
                        output = io.StringIO(newline="")
                        writer = csv.writer(output)
                        writer.writerows(rows)
                        extracted = output.getvalue()
                        output_name = os.path.splitext(os.path.basename(filename))[0] + ".csv"
                        output_format = "csv"
                if not extracted.strip():
                    raise ValueError("या फाइलमध्ये वाचण्याजोगा मजकूर आढळला नाही.")
                self.send_json(200, {"success": True, "filename": output_name, "format": output_format, "text": extracted})
            except Exception as exc:
                self.send_json(400, {"error": "फाइलमधील मजकूर काढता आला नाही: " + str(exc)[:180]})
            return

        if self.path == "/v1/documents/create":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 150000:
                    self.send_json(400, {"error":"दस्तऐवजाचा मजकूर मर्यादेबाहेर आहे."}); return
                data = json.loads(self.rfile.read(length))
                if not isinstance(data,dict) or data.get("confirmed") is not True:
                    self.send_json(403, {"error":"स्पष्ट मंजुरी आवश्यक आहे."}); return
                fmt, content = data.get("format"), data.get("content")
                if fmt not in ("word","excel") or not isinstance(content,str) or not content.strip():
                    self.send_json(400, {"error":"Word/Excel आणि मजकूर आवश्यक आहे."}); return
                result = create_document_file({"format":fmt,"title":str(data.get("title","SHIVAM Document"))[:120],"filename":str(data.get("filename",""))[:120],"content":content[:100000]})
                self.send_json(201,result)
            except Exception as exc:
                self.send_json(400, {"error":str(exc)[:220]})
            return

        if self.path == "/v1/converter/convert":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 150000:
                    self.send_json(400, {"error": "रूपांतरणासाठी फाइलचा मजकूर 100 KB पेक्षा कमी असावा."})
                    return
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError("रूपांतरण विनंती अवैध आहे.")
                fmt = data.get("format")
                title = data.get("title", "")
                filename = data.get("filename", "")
                source_text = data.get("content", "")
                if fmt not in ("word", "excel") or not isinstance(source_text, str):
                    raise ValueError("फाइलचा प्रकार किंवा मजकूर अवैध आहे.")
                if fmt == "word":
                    arguments = {"format": "word", "title": title, "filename": filename, "content": source_text}
                else:
                    if not source_text.strip():
                        raise ValueError("CSV फाइल रिकामी आहे.")
                    arguments = {"format": "excel", "title": title, "filename": filename, "content": source_text}
                result = create_document_file(arguments)
                self.send_json(201, result)
            except Exception as exc:
                self.send_json(400, {"error": str(exc)[:220] or "फाइल रूपांतरित करता आली नाही."})
            return

        if self.path.split("?", 1)[0] == "/v1/tools/openrouter/credentials":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 5000:
                    self.send_json(400, {"error": "Credential request आकार अवैध आहे"})
                    return
                data = json.loads(self.rfile.read(length))
                key = data.get("OPENROUTER_API_KEY") if isinstance(data, dict) and set(data) == {"OPENROUTER_API_KEY"} else None
                if not isinstance(key, str) or not key.strip() or len(key.strip()) > 500:
                    self.send_json(400, {"error": "OpenRouter API Key अवैध आहे"})
                    return
                credentials = load_tool_credentials()
                if not isinstance(credentials.get("openrouter"), dict):
                    credentials["openrouter"] = {}
                credentials["openrouter"]["OPENROUTER_API_KEY"] = key.strip()
                save_tool_credentials(credentials)
                self.send_json(200, {"success": True})
            except Exception:
                self.send_json(400, {"error": "OpenRouter Credential सेव्ह करता आली नाही"})
            return

        if self.path == "/v1/tools/web_search/credentials":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 5000:
                    self.send_json(400, {"error": "Credential request आकार अवैध आहे"})
                    return
                data = json.loads(self.rfile.read(length))
                key = data.get("TAVILY_API_KEY") if isinstance(data, dict) and set(data) == {"TAVILY_API_KEY"} else None
                if not isinstance(key, str) or not key.strip() or len(key.strip()) > 500:
                    self.send_json(400, {"error": "Tavily API Key अवैध आहे"})
                    return
                credentials = load_tool_credentials()
                if not isinstance(credentials.get("web_search"), dict):
                    credentials["web_search"] = {}
                credentials["web_search"]["TAVILY_API_KEY"] = key.strip()
                save_tool_credentials(credentials)
                self.send_json(200, {"success": True})
            except Exception:
                self.send_json(400, {"error": "Tavily Credential सेव्ह करता आली नाही"})
            return

        if self.path == "/v1/site-visits":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 25000:
                    self.send_json(400, {"error": "साइट व्हिजिट नोंदीचा आकार अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError("नोंद अवैध आहे.")
                title = data.get("title", "")
                site = data.get("site", "")
                visit_date = data.get("visit_date", "")
                observations = data.get("observations", "")
                next_action = data.get("next_action", "")
                if not all(isinstance(v, str) for v in (title, site, visit_date, observations, next_action)):
                    raise ValueError("सर्व माहिती मजकूर स्वरूपात द्या.")
                if not title.strip() or not observations.strip():
                    raise ValueError("भेटीचे शीर्षक आणि निरीक्षणे आवश्यक आहेत.")
                if len(title) > 180 or len(site) > 160 or len(visit_date) > 20 or len(observations) > 12000 or len(next_action) > 2000:
                    raise ValueError("नोंदीतील काही मजकूर खूप मोठा आहे.")
                if visit_date.strip():
                    date.fromisoformat(visit_date.strip())
                now = datetime.now(timezone.utc).isoformat()
                visit = {
                    "id": str(uuid.uuid4()), "title": title.strip(),
                    "site": site.strip(), "visit_date": visit_date.strip(),
                    "observations": observations.strip(), "next_action": next_action.strip(),
                    "created_at": now, "updated_at": now
                }
                visits = load_json(SITE_VISITS_FILE, [])
                if not isinstance(visits, list):
                    visits = []
                visits.append(visit)
                save_json(SITE_VISITS_FILE, visits)
                try:
                    os.chmod(SITE_VISITS_FILE, 0o600)
                except OSError:
                    pass
                self.send_json(201, {"visit": visit})
            except Exception as exc:
                self.send_json(400, {"error": "साइट व्हिजिट नोंद जतन करता आली नाही: " + str(exc)[:160]})
            return

        if self.path == "/v1/government-schemes/search":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 5000:
                    self.send_json(400, {"error": "शोध प्रश्नाचा आकार अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length))
                query = data.get("query", "") if isinstance(data, dict) else ""
                if not isinstance(query, str) or not query.strip() or len(query.strip()) > 500:
                    self.send_json(400, {"error": "योजनेबद्दलचा प्रश्न 1 ते 500 अक्षरांचा असावा."})
                    return
                result = tavily_web_search(
                    query.strip() + " India Maharashtra government scheme eligibility benefits documents application official source",
                    max_results=6
                )
                sources = []
                for item in result.get("results", []):
                    if not isinstance(item, dict):
                        continue
                    url = item.get("url", "")
                    if isinstance(url, str) and url.startswith(("https://", "http://")):
                        sources.append({
                            "title": str(item.get("title", ""))[:300],
                            "url": url[:1000],
                            "content": str(item.get("content", ""))[:1800]
                        })
                self.send_json(200, {
                    "query": query.strip(),
                    "answer": str(result.get("answer", ""))[:3000],
                    "sources": sources,
                    "notice": "पात्रता, लाभ, कागदपत्रे आणि अंतिम तारखा अधिकृत सरकारी पोर्टलवरून तपासा."
                })
            except Exception as exc:
                self.send_json(400, {"error": str(exc)[:220]})
            return

        if self.path.split("?")[0] == "/v1/smart-reply":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 12000:
                    self.send_json(400, {"error": "संदेशाचा आकार अवैध आहे."})
                    return
                data = json.loads(self.rfile.read(length))
                message = data.get("message", "") if isinstance(data, dict) else ""
                tone = data.get("tone", "polite") if isinstance(data, dict) else "polite"
                if not isinstance(message, str) or not message.strip() or len(message) > 5000:
                    self.send_json(400, {"error": "संदेश 1 ते 5000 अक्षरांचा असावा."})
                    return
                api_key = get_openrouter_api_key()
                if not api_key:
                    self.send_json(503, {"error": "OpenRouter API key उपलब्ध नाही."})
                    return
                response = httpx.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": "openrouter/free",
                        "messages": [
                            {"role": "system", "content": "तू SHIVAM आहेस. दिलेल्या संदेशाला उत्तराचा मसुदा साध्या, नैसर्गिक मराठीत तयार कर. मूळ संदेशातील माहितीच वापर. कोणताही संदेश पाठवू नकोस. फक्त उत्तराचा मसुदा दे."},
                            {"role": "user", "content": "उत्तराचा सूर: " + str(tone)[:30] + "\nमूळ संदेश:\n" + message.strip()}
                        ],
                        "temperature": 0.5,
                        "max_tokens": 500
                    },
                    timeout=60
                )
                response.raise_for_status()
                result = response.json()
                draft = str(result["choices"][0]["message"]["content"]).strip()
                self.send_json(200, {"success": True, "draft": draft, "sent": False})
            except Exception:
                self.send_json(502, {"success": False, "error": "उत्तराचा मसुदा तयार करता आला नाही."})
            return

        if self.path == "/v1/notes":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 25000:
                    self.send_json(400, {"error": "नोंदीचा आकार अवैध आहे"})
                    return
                data = json.loads(self.rfile.read(length))
                title, content = data.get("title", ""), data.get("content", "")
                if not isinstance(title, str) or not isinstance(content, str) or not title.strip() or not content.strip():
                    self.send_json(400, {"error": "शीर्षक आणि मजकूर आवश्यक आहे"})
                    return
                if len(title) > 200 or len(content) > 20000:
                    self.send_json(400, {"error": "नोंद खूप मोठी आहे"})
                    return
                now = datetime.datetime.now(datetime.timezone.utc).isoformat()
                note = {"id": str(uuid.uuid4()), "title": title.strip(), "content": content.strip(), "created_at": now, "updated_at": now}
                notes = load_json(NOTES_FILE, [])
                if not isinstance(notes, list):
                    notes = []
                notes.append(note)
                save_json(NOTES_FILE, notes)
                self.send_json(201, {"note": note})
            except Exception as exc:
                self.send_json(400, {"error": "नोंद जतन करता आली नाही: " + str(exc)[:180]})
            return
        if self.path == "/v1/speech/synthesize":
            temp_path = None
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 20000:
                    self.send_json(400, {"detail": "अवैध मजकूर आकार"})
                    return

                request = json.loads(self.rfile.read(length))
                text = request.get("text", "")
                voice = request.get("voice_id") or "mr-IN-ManoharNeural"
                speed = float(request.get("speed") or 1.0)

                if not isinstance(text, str) or not text.strip():
                    self.send_json(400, {"detail": "मजकूर आवश्यक आहे"})
                    return
                if len(text) > 5000:
                    self.send_json(400, {"detail": "मजकूर खूप मोठा आहे"})
                    return
                if voice not in ("mr-IN-ManoharNeural", "mr-IN-ManoharNeural"):
                    self.send_json(400, {"detail": "अवैध Marathi voice"})
                    return

                speed = max(0.5, min(speed, 2.0))
                rate = f"{round((speed - 1) * 100):+d}%"

                import edge_tts
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                    temp_path = f.name

                async def generate_audio():
                    communicate = edge_tts.Communicate(
                        text.strip(), voice, rate=rate
                    )
                    await communicate.save(temp_path)

                asyncio.run(generate_audio())

                with open(temp_path, "rb") as f:
                    audio_data = f.read()

                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(audio_data)))
                self.send_cors_headers()
                self.end_headers()
                self.wfile.write(audio_data)

            except Exception as e:
                self.send_json(502, {"detail": "Marathi TTS त्रुटी: " + str(e)[:300]})
            finally:
                if temp_path and os.path.exists(temp_path):
                    os.unlink(temp_path)
            return

        if self.path.startswith("/v1/approvals/"):
            import re

            match = re.fullmatch(
                r"/v1/approvals/([a-f0-9-]+)/(approve|deny)",
                self.path
            )
            if not match:
                self.send_json(404, {"error": "Invalid approval endpoint"})
                return

            action_id, decision = match.groups()
            # Atomically claim the approval so duplicate requests cannot execute it twice.
            with APPROVAL_LOCK:
                approvals = load_approvals()
                action = next((a for a in approvals if a.get("id") == action_id), None)
                if not action or action.get("status") != "pending":
                    self.send_json(404, {"error": "Pending approval not found or already used"})
                    return
                action["status"] = "processing"
                action["processing_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                save_approvals(approvals)

            try:
                expires = datetime.datetime.fromisoformat(
                    action["expires_at"].replace("Z", "+00:00")
                )
                if expires <= datetime.datetime.now(datetime.timezone.utc):
                    action["status"] = "expired"
                    set_approval_status(action_id, action.get("status"), action.get("execution_result"))
                    self.send_json(410, {"error": "Approval ची मुदत संपली"})
                    return
            except Exception:
                action["status"] = "expired"
                set_approval_status(action_id, action.get("status"), action.get("execution_result"))
                self.send_json(410, {"error": "Invalid approval expiry"})
                return

            if decision == "deny":
                action["status"] = "denied"
                set_approval_status(action_id, action.get("status"), action.get("execution_result"))
                self.send_json(200, {"success": True, "status": "denied"})
                return

            payload = action.get("payload", {})
            if action.get("action_type") == "tool_execution":
                allowed_mutations = {"save_memory_item", "update_memory_item", "forget_memory_item", "add_note", "delete_note"}
                tool_name = payload.get("tool_name") if isinstance(payload, dict) else None
                arguments = payload.get("arguments") if isinstance(payload, dict) else None
                if tool_name not in allowed_mutations or not isinstance(arguments, dict):
                    action["status"] = "failed"
                    action["execution_result"] = {"error": "Invalid tool approval payload"}
                    set_approval_status(action_id, action.get("status"), action.get("execution_result"))
                    self.send_json(400, {"error": "Invalid tool approval payload"})
                    return
                try:
                    if tool_name == "save_memory_item":
                        result = save_memory_item(arguments["key"], arguments["value"], arguments.get("category", "auto"))
                    elif tool_name == "update_memory_item":
                        result = update_memory_item(arguments["key"], arguments["value"])
                    elif tool_name == "forget_memory_item":
                        result = forget_memory_item(arguments["key"])
                    elif tool_name == "add_note":
                        result = add_note(arguments["text"], arguments.get("title", ""))
                    else:
                        result = delete_note(arguments["note_id"])
                    succeeded = (
                        isinstance(result, dict)
                        and result.get("success") is not False
                        and not result.get("error")
                        and ("success" in result or "result" in result)
                    )
                    action["status"] = "approved" if succeeded else "failed"
                    action["execution_result"] = result
                    set_approval_status(action_id, action.get("status"), action.get("execution_result"))
                    self.send_json(200, {"success": succeeded, "status": action["status"], "result": result})
                except Exception:
                    action["status"] = "failed"
                    action["execution_result"] = {"error": "मंजूर केलेली कृती पूर्ण करता आली नाही."}
                    set_approval_status(action_id, action.get("status"), action.get("execution_result"))
                    self.send_json(500, {"error": "Approved action failed"})
                return

            allowed_apps = {"chrome", "youtube", "gmail", "whatsapp", "camera", "settings", "phone", "maps", "calendar", "contacts", "messages", "clock", "files"}
            if (
                not isinstance(payload, dict)
                or set(payload) != {"app_name"}
                or not isinstance(payload.get("app_name"), str)
                or payload["app_name"].strip().lower() not in allowed_apps
            ):
                action["status"] = "failed"
                action["execution_result"] = {"error": "Invalid approval payload"}
                set_approval_status(action_id, action.get("status"), action.get("execution_result"))
                self.send_json(400, {"error": "Invalid approval payload"})
                return

            payload["app_name"] = payload["app_name"].strip().lower()
            result = execute_tool("open_android_app", payload)
            execution = result.get("result") if isinstance(result, dict) else None
            succeeded = isinstance(execution, dict) and execution.get("success") is True
            action["status"] = "approved" if succeeded else "failed"
            action["execution_result"] = result
            set_approval_status(action_id, action.get("status"), action.get("execution_result"))
            self.send_json(200, {
                "success": succeeded,
                "status": action["status"],
                "result": result
            })
            return

        if self.path == "/v1/tools/execute":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 10000:
                    self.send_json(400, {"error": "Invalid request size"})
                    return

                request = json.loads(self.rfile.read(length))
                tool_name = request.get("name")

                if not isinstance(tool_name, str):
                    self.send_json(400, {"error": "Tool name आवश्यक आहे"})
                    return

                arguments = request.get("arguments", {})
                if not isinstance(arguments, dict):
                    self.send_json(400, {"error": "Invalid tool arguments"})
                    return
                if tool_name == "web_search":
                    result = tavily_web_search(
                        arguments.get("query", ""),
                        arguments.get("max_results", 5)
                    )
                elif tool_name == "get_weather":
                    result = get_badnera_weather(arguments)
                elif tool_name == "open_android_app":
                    app_name = arguments.get("app_name")
                    if not isinstance(app_name, str):
                        self.send_json(400, {"error": "App नाव अवैध आहे"})
                        return
                    action = create_approval(app_name)
                    result = {
                        "pending_approval": True,
                        "approval_id": action["id"],
                        "message": "App उघडण्यासाठी मंजुरी मागितली आहे."
                    }
                else:
                    if tool_name == "add_note":
                        result = add_note(arguments["text"], arguments.get("title", ""))
                    elif tool_name == "list_notes":
                        result = list_notes()
                    elif tool_name == "search_notes":
                        result = search_notes(arguments["query"])
                    elif tool_name == "delete_note":
                        result = delete_note(arguments["note_id"])
                    else:
                        result = execute_tool(tool_name, arguments)

                self.send_json(200, result)
            except Exception:
                self.send_json(400, {"error": "Invalid tool request"})
            return

        if self.path != "/v1/chat/completions":
            self.send_json(404, {"error": "API endpoint not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > 2_000_000:
                self.send_json(400, {"error": "Invalid request size"})
                return

            request = json.loads(self.rfile.read(length))
            api_key = get_openrouter_api_key()

            if not api_key:
                self.send_json(500, {"error": "OPENROUTER_API_KEY सेट केलेली नाही"})
                return

            incoming = []
            vision_message = None
            for item in request.get("messages", []):
                if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
                    continue
                raw_content = item.get("content")
                if isinstance(raw_content, str):
                    incoming.append({"role": item["role"], "content": raw_content})
                elif item.get("role") == "user" and isinstance(raw_content, list):
                    text_parts = []
                    valid_parts = []
                    for part in raw_content:
                        if not isinstance(part, dict):
                            continue
                        if part.get("type") == "text" and isinstance(part.get("text"), str):
                            text_parts.append(part["text"])
                            valid_parts.append(part)
                        elif part.get("type") == "image_url" and isinstance(part.get("image_url"), dict):
                            image_url = part["image_url"].get("url")
                            if isinstance(image_url, str) and image_url.startswith("data:image/"):
                                valid_parts.append(part)
                    if text_parts and any(part.get("type") == "image_url" for part in valid_parts):
                        incoming.append({"role": "user", "content": "\n".join(text_parts)})
                        vision_message = {"role": "user", "content": valid_parts}

            if len(incoming) == 1 and incoming[0]["role"] == "user":
                history = load_history()
                if not history or history[-1] != incoming[0]:
                    history.append(incoming[0])
                conversation = history[-20:]
            elif incoming:
                conversation = incoming[-20:]
            else:
                conversation = load_history()[-20:]

            if not conversation or conversation[-1]["role"] != "user":
                self.send_json(400, {"error": "User message आवश्यक आहे"})
                return

            save_history(conversation)
            voice_memory_approval = auto_save_explicit_preference(conversation[-1]["content"])
            conversation = protect_conversation_context(conversation)
            messages = [{"role": "system", "content": build_system_prompt()}]
            detected_intent = classify_user_intent(conversation[-1]["content"])
            messages.insert(1, {
                "role": "system",
                "content": "ओळखलेला प्राथमिक हेतू: " + detected_intent + ". " + intent_guidance(detected_intent)
            })
            messages.insert(2, {
                "role": "system",
                "content": build_adaptive_conversation_guidance(conversation[-1]["content"], conversation)
            })
            personal_guidance = build_personal_context_guidance(conversation[-1]["content"])
            if personal_guidance:
                messages.insert(3, {"role": "system", "content": personal_guidance})
            context_summary = build_context_summary(conversation)
            if context_summary:
                messages.append({
                    "role": "system",
                    "content": "मागील संभाषणाचा संक्षिप्त संदर्भ:\n" + context_summary
                })
            messages.extend(conversation)
            if vision_message and messages and messages[-1].get("role") == "user":
                messages[-1] = vision_message
            model_id = request.get("model") or os.getenv("JARVIS_MODEL", "openrouter/auto")
            model_id = {"anthropic/claude-sonnet-4": "anthropic/claude-sonnet-4.6", "openrouter/anthropic/claude-sonnet-4": "anthropic/claude-sonnet-4.6", "openrouter/anthropic/claude-sonnet-4.6": "anthropic/claude-sonnet-4.6", "openrouter/deepseek/deepseek-r1": "deepseek/deepseek-r1"}.get(model_id, model_id)

            model_labels = {
                "anthropic/claude-sonnet-4.6": "Claude Sonnet 4.6 via OpenRouter",
                "deepseek/deepseek-r1": "DeepSeek R1 via OpenRouter",
                "openrouter/free": "OpenRouter Free Model",
                "openrouter/auto": "OpenRouter Auto",
            }
            selected_model = model_labels.get(model_id, model_id)
            messages[0]["content"] += (
                "\\n\\nमराठी उत्तर गुणवत्ता नियम: वापरकर्त्याने मराठीत विचारल्यास "
                "नैसर्गिक, शुद्ध आणि सहज समजणाऱ्या मराठीत उत्तर दे. "
                "हिंदी शब्दरचना आणि अनावश्यक इंग्रजी टाळ. "
                "व्याकरण, काळ, लिंग, वचन आणि आदरार्थी संबोधन योग्य ठेव. "
                "तांत्रिक संज्ञा आवश्यक असल्यास त्यांचा मराठी अर्थ स्पष्ट कर. "
                "प्रश्नाचा अर्थ न बदलता थेट उत्तर दे. "
                "खात्री नसल्यास स्पष्ट सांग; तथ्ये बनवू नकोस. "
                "उत्तर संक्षिप्त पण पूर्ण ठेव."
            )
            messages[0]["content"] += (
                "\n\nनिवडलेले AI मॉडेल: " + selected_model + ". "
                "वापरकर्त्याने मॉडेलबद्दल विचारल्यास ही माहिती सांग. "
                "OpenRouter Auto असल्यास प्रत्यक्ष मॉडेलची खात्रीशीर माहिती उपलब्ध नाही असे सांग."
            )


            messages[0]["content"] += (
                "\\n\\nअचूकता आणि स्वायत्त कार्यप्रवाह नियम: आवश्यक तेव्हा उपलब्ध Tool वापर. "
                "अनेक टप्प्यांचे काम असल्यास आधी मनात क्रमवार योजना तयार कर आणि प्रत्येक टप्प्याची अवलंबित्वे ओळख. "
                "स्वतंत्र, सुरक्षित आणि केवळ माहिती-वाचणारी कामे एकाच Tool टप्प्यात एकत्र कर; उपलब्ध असल्यास जास्तीत जास्त 5 योग्य Tool Calls वापर. "
                "एखाद्या पुढील टप्प्यासाठी आधीच्या Tool चा निकाल आवश्यक असल्यास तो निकाल मिळाल्यानंतरच पुढील कृती ठरव; अंदाजाने Arguments तयार करू नकोस. "
                "वापरकर्त्याने Excel किंवा Word फाइल मागितल्यास create_document_file Tool वापरून प्रत्यक्ष डाउनलोड करता येणारी फाइल तयार कर. माहिती अपुरी असल्यास आधी एकच आवश्यक प्रश्न विचार; माहिती स्वतःहून बनवू नकोस. "
                "प्रत्येक Tool चा प्रत्यक्ष निकाल तपासूनच पुढे जा आणि अपयश आल्यास कारण स्पष्ट कर. "
                "App उघडणे, बाह्य संदेश पाठवणे, प्रकाशित करणे, Memory किंवा Notes जतन/अपडेट/हटवणे, खरेदी करणे किंवा सेटिंग बदलणे यांसारख्या बदल करणाऱ्या कृतींसाठी आवश्यक स्पष्ट मंजुरीशिवाय कृती करू नकोस. "
                "Tool चा निकाल मिळेपर्यंत कृती यशस्वी झाल्याचा दावा करू नकोस. "
                "Tool Error किंवा अपूर्ण माहिती स्पष्ट सांग. "
                "बनावट आकडे, Memory किंवा न केलेली कृती खरी म्हणून सांगू नकोस. "
                "उत्तर सोप्या, शुद्ध आणि नैसर्गिक मराठीत दे."
            )

            tool_specs = [
                {
                    "type": "function",
                    "function": {
                        "name": "open_android_app",
                        "description": "Android App उघडण्यासाठी वापरकर्त्याची मंजुरी मागा. मंजुरी मिळेपर्यंत App उघडू नका.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "app_name": {
                                    "type": "string",
                                    "enum": ["chrome", "youtube", "gmail", "whatsapp", "camera", "settings", "phone", "maps", "calendar", "contacts", "messages", "clock", "files"]
                                }
                            },
                            "required": ["app_name"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "web_search",
                        "description": "इंटरनेटवरील ताजी माहिती, बातम्या आणि संशोधन शोधा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string"},
                                "max_results": {"type": "integer", "minimum": 1, "maximum": 10}
                            },
                            "required": ["query"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "get_current_time",
                        "description": "सध्याची तारीख आणि वेळ मिळवा.",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "smart_calculate",
                        "description": "बेरीज, वजाबाकी, गुणाकार, भागाकार, टक्केवारी, वर्गमूळ आणि इतर गणिती उदाहरणे अचूक सोडवा. गणिती प्रश्न आल्यास हे Tool वापरा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "expression": {"type": "string", "description": "गणिती उदाहरण; उदा. २५०*१८/१००"}
                            },
                            "required": ["expression"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "smart_unit_convert",
                        "description": "लांबी, वजन, द्रव, वेळ आणि तापमान यांचे एकक रूपांतर करा. उदा. 5 km to m किंवा 100 c to f.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "value": {"type": "number", "description": "रूपांतर करायचे संख्यात्मक मूल्य"},
                                "from_unit": {"type": "string", "description": "मूळ एकक"},
                                "to_unit": {"type": "string", "description": "लक्ष्य एकक"}
                            },
                            "required": ["value", "from_unit", "to_unit"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "get_system_info",
                        "description": "Android डिव्हाइस आणि Python ची माहिती मिळवा.",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "get_weather",
                        "description": "बदनेरा, अमरावतीचे प्रत्यक्ष हवामान, आज/उद्याची पावसाची शक्यता किंवा सात दिवसांचा अंदाज मिळवा. हवामानाविषयी प्रश्न आल्यास हे Tool वापरा; अंदाज स्वतः बनवू नका.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "forecast_type": {
                                    "type": "string",
                                    "enum": ["current", "tomorrow", "7day", "rain_today", "rain_tomorrow"]
                                }
                            },
                            "required": ["forecast_type"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "search_memory",
                        "description": "जतन केलेली Memory Query किंवा Category नुसार शोधा. Update किंवा Forget करण्यापूर्वी अचूक Key शोधण्यासाठी वापरा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "description": "Key किंवा माहितीतील शब्द"},
                                "category": {"type": "string", "enum": ["preference", "project", "personal_context", "general"], "description": "Memory Category"},
                                "limit": {"type": "integer", "description": "जास्तीत जास्त 10 नोंदी"}
                            },
                            "required": [],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "save_memory_item",
                        "description": "वापरकर्त्याने स्पष्टपणे जतन करण्यास सांगितलेली दीर्घकाळ उपयोगी माहिती जतन करा. यात नाव, कुटुंबातील सदस्यांची नावे व नाती, वैयक्तिक संदर्भ, पसंती आणि प्रोजेक्टची माहिती समाविष्ट आहे. अनेक संबंधित तपशील दिल्यास ते एका स्पष्ट, संक्षिप्त नोंदीत एकत्र करा. पासवर्ड, API keys, OTP किंवा सुरक्षिततेच्या नियमांनुसार निषिद्ध संवेदनशील माहिती जतन करू नका. जतन करण्यापूर्वी मंजुरी आवश्यक आहे.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "key": {"type": "string", "description": "माहितीचा विषय"},
                                "value": {"type": "string", "description": "जतन करायची माहिती"},
                                "category": {"type": "string", "enum": ["auto", "preference", "project", "personal_context", "general"], "description": "auto दिल्यास माहितीच्या स्वरूपानुसार Category निवडली जाईल"}
                            },
                            "required": ["key", "value"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "update_memory_item",
                        "description": "आधीपासून जतन केलेली Memory वापरकर्त्याच्या स्पष्ट विनंतीनुसार अपडेट करा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "key": {"type": "string", "description": "अपडेट करायच्या Memory ची अचूक Key"},
                                "value": {"type": "string", "description": "नवीन माहिती"}
                            },
                            "required": ["key", "value"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "forget_memory_item",
                        "description": "वापरकर्त्याने स्पष्टपणे सांगितलेली विशिष्ट Memory अचूक Key वापरून हटवा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "key": {"type": "string", "description": "हटवायच्या Memory ची अचूक Key"}
                            },
                            "required": ["key"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "memory_dashboard",
                        "description": "SHIVAM Memory ची Category नुसार आकडेवारी आणि सुरक्षित नोंदींची संख्या दाखवा.",
                        "parameters": {"type": "object", "properties": {}, "additionalProperties": False}
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "detect_memory_conflicts",
                        "description": "समान Key असलेल्या संभाव्य विरोधी Memory नोंदी शोधा. कोणतीही नोंद बदलू नका.",
                        "parameters": {"type": "object", "properties": {}, "additionalProperties": False}
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "recall_conversation_context",
                        "description": "जुन्या संभाषणातून दिलेल्या प्रश्नाशी संबंधित संदर्भ शोधा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string"},
                                "limit": {"type": "integer", "minimum": 1, "maximum": 12}
                            },
                            "required": ["query"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "preview_memory_backup",
                        "description": "Memory Backup पुनर्संचयित करण्यापूर्वी त्याची वैधता तपासा. ही फक्त Preview सुविधा आहे; Restore करत नाही.",
                        "parameters": {
                            "type": "object",
                            "properties": {"filename": {"type": "string"}},
                            "required": ["filename"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "memory_integrity_check",
                        "description": "SHIVAM Memory आणि Category फाइलची सुसंगतता तपासा. कोणतीही नोंद बदलू नका.",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "list_memory_backups",
                        "description": "उपलब्ध Memory Backup ची यादी, तारीख, आकार आणि JSON वैधता तपासा. कोणतीही फाइल बदलू नका.",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "add_note",
                        "description": "नवीन वैयक्तिक नोंद जतन करा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "text": {"type": "string", "description": "नोंदीचा मजकूर"},
                                "title": {"type": "string", "description": "नोंदीचे शीर्षक"}
                            },
                            "required": ["text"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "list_notes",
                        "description": "जतन केलेल्या सर्व नोंदी दाखवा.",
                        "parameters": {"type": "object", "properties": {}}
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "search_notes",
                        "description": "जतन केलेल्या नोंदींमध्ये शब्द शोधा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "description": "शोधायचा शब्द किंवा मजकूर"}
                            },
                            "required": ["query"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "delete_note",
                        "description": "नोंदीच्या अचूक ID द्वारे ती नोंद हटवा.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "note_id": {"type": "string", "description": "नोंदीचा ID"}
                            },
                            "required": ["note_id"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "create_document_file",
                        "description": "वापरकर्त्याने Excel किंवा Word फाइल मागितल्यास दिलेल्या माहितीनुसार नीट मांडलेली फाइल तयार करा. Excel साठी headers आणि rows द्या; Word साठी content मध्ये संपूर्ण मजकूर, विभाग आणि यादी newline ने द्या. माहिती अपुरी असल्यास आधी आवश्यक प्रश्न विचारा; माहिती बनवू नका. फाइल तयार झाल्यावर download_url वापरकर्त्याला द्या.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "format": {"type": "string", "enum": ["word", "excel"]},
                                "filename": {"type": "string"},
                                "title": {"type": "string"},
                                "content": {"type": "string"},
                                "headers": {"type": "array", "items": {"type": "string"}},
                                "rows": {"type": "array", "items": {"type": "array", "items": {"type": ["string", "number"]}}}
                            },
                            "required": ["format", "filename", "title", "content"],
                            "additionalProperties": False
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "get_available_tools",
                        "description": "JARVIS ची उपलब्ध Tools यादी मिळवा.",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "additionalProperties": False
                        }
                    }
                }
            ]

            allowed_tool_names = {item["function"]["name"] for item in tool_specs}

            payload = {
                "model": model_id,
                "messages": messages,
                "stream": True,
                "temperature": request.get("temperature", 0.7),
                "tools": tool_specs,
                "tool_choice": "auto",
                "max_tokens": 8192,
                "reasoning": {"effort": "low"}
            }

            headers = {
                "Authorization": "Bearer " + api_key,
                "Content-Type": "application/json"
            }

            with httpx.Client(timeout=90) as client:
                with openrouter_stream(client, headers, payload) as upstream:

                    if upstream.status_code != 200:
                        error_text = upstream.read().decode("utf-8", "replace")
                        print("[OPENROUTER ERROR]", upstream.status_code, error_text[:1000])
                        self.send_json(502, {
                            "error": friendly_provider_error(
                                upstream.status_code, error_text,
                                upstream.extensions.get("jarvis_model", "AI")
                            )
                        })
                        return

                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "close")
                    self.send_cors_headers()
                    self.end_headers()

                    model_info = {
                        "selected_model": payload.get("model", ""),
                        "actual_model": upstream.extensions.get("jarvis_model", "")
                    }
                    self.wfile.write(
                        ("event: inference_start\ndata: " +
                         json.dumps(model_info) + "\n\n").encode("utf-8")
                    )
                    self.wfile.flush()

                    answer = ""
                    pending_calls = {}
                    last_chunk = None

                    for line in safe_stream_lines(upstream, 'MAIN'):
                        if not line.startswith("data:"):
                            continue

                        data = line[5:].strip()
                        if data == "[DONE]":
                            break

                        try:
                            chunk = json.loads(data)
                            last_chunk = chunk
                            if chunk.get("model"):
                                provider_model = chunk["model"]
                                upstream.extensions["jarvis_provider_model"] = provider_model
                                self.wfile.write(
                                    ("event: inference_model\ndata: " +
                                     json.dumps({"actual_model": provider_model}) + "\n\n").encode("utf-8")
                                )
                                self.wfile.flush()
                            choices = chunk.get("choices", [])
                            if choices:
                                delta = choices[0].get("delta", {})
                                content = delta.get("content")

                                if isinstance(content, str):
                                    answer += content

                                executed_tool_ids = set()
                                for call in delta.get("tool_calls", []):
                                    tool_call_id = getattr(call, 'id', None)
                                    if tool_call_id:
                                        if tool_call_id in executed_tool_ids:
                                            print('[SHIVAM] Duplicate Tool Action रोखली.')
                                            continue
                                        executed_tool_ids.add(tool_call_id)
                                    index = call.get("index", 0)
                                    item = pending_calls.setdefault(index, {
                                        "id": "",
                                        "type": "function",
                                        "function": {
                                            "name": "",
                                            "arguments": ""
                                        }
                                    })

                                    if call.get("id"):
                                        item["id"] = call["id"]

                                    function = call.get("function", {})
                                    if function.get("name"):
                                        item["function"]["name"] += function["name"]
                                    if function.get("arguments"):
                                        item["function"]["arguments"] += function["arguments"]
                        except Exception as stream_error:
                            print("[SHIVAM STREAM PARSE ERROR]", repr(stream_error))
                            print("[SHIVAM STREAM DATA]", data[:1500])

                        try:
                            outgoing = json.loads(data)
                            outgoing_choices = outgoing.get('choices', [])
                            for outgoing_choice in outgoing_choices:
                                outgoing_delta = outgoing_choice.get('delta', {})
                                if isinstance(outgoing_delta, dict):
                                    outgoing_delta.pop('content', None)
                                    outgoing_delta.pop('reasoning', None)
                                    outgoing_delta.pop('reasoning_details', None)
                                outgoing.pop('reasoning', None)
                                outgoing.pop('reasoning_details', None)
                            has_payload = (not outgoing_choices) or any(
                                bool(c.get('delta')) or c.get('finish_reason') is not None
                                for c in outgoing_choices
                            )
                            if has_payload:
                                self.wfile.write(('data: ' + json.dumps(outgoing, ensure_ascii=False) + '\n\n').encode('utf-8'))
                                self.wfile.flush()
                        except Exception:
                            self.wfile.write(('data: ' + data + '\n\n').encode('utf-8'))
                            self.wfile.flush()

                    answer = correct_marathi(answer)
                    if answer:
                        corrected_chunk = {'choices': [{'delta': {'content': answer}}]}
                        self.wfile.write(('data: ' + json.dumps(corrected_chunk, ensure_ascii=False) + '\n\n').encode('utf-8'))
                        self.wfile.flush()

                    calls = [
                        pending_calls[index]
                        for index in sorted(pending_calls)
                    ][:5]

                    print("[SHIVAM] निवडलेले मॉडेल:", model_id)
                    print("[SHIVAM] मिळालेले Tool Calls:", json.dumps(calls, ensure_ascii=False))
                    if not answer and not calls:
                        print("[SHIVAM EMPTY RESPONSE DETAILS]", json.dumps(last_chunk, ensure_ascii=False)[:3000])

                    final_answer_start = len(answer)

                    if calls:
                        messages.append({
                            "role": "assistant",
                            "content": answer or None,
                            "tool_calls": calls
                        })

                        for index, call in enumerate(calls):
                            function = call.get("function", {})
                            tool_name = function.get("name", "")

                            try:
                                arguments = json.loads(
                                    function.get("arguments") or "{}"
                                )
                                if not isinstance(arguments, dict):
                                    raise ValueError("Invalid tool arguments")
                            except Exception:
                                arguments = None

                            start_event = {
                                "tool": tool_name,
                                "arguments": arguments or {}
                            }
                            self.wfile.write(
                                ("event: tool_call_start\ndata: " +
                                 json.dumps(start_event, ensure_ascii=False) +
                                 "\n\n").encode("utf-8")
                            )
                            self.wfile.flush()

                            started = __import__("time").time()
                            argument_error = None
                            if arguments is not None:
                                if tool_name not in allowed_tool_names:
                                    argument_error = "हे Tool उपलब्ध किंवा अनुमत नाही."
                                else:
                                    argument_error = validate_tool_arguments(tool_name, arguments, tool_specs)

                            try:
                                if arguments is None or argument_error:
                                    result = {"error": argument_error or "Tool arguments अवैध आहेत."}
                                elif tool_name == "web_search":
                                    result = retry_read_operation(
                                        lambda: tavily_web_search(arguments["query"], arguments.get("max_results", 5)),
                                        "INITIAL_WEB_SEARCH"
                                    )
                                elif tool_name == "smart_calculate":
                                    result = {
                                        "expression": arguments["expression"],
                                        "answer": smart_calculate(arguments["expression"])
                                    }
                                elif tool_name == "smart_unit_convert":
                                    result = smart_unit_convert(
                                        arguments["value"], arguments["from_unit"], arguments["to_unit"]
                                    )
                                elif tool_name == "get_weather":
                                    result = retry_read_operation(
                                        lambda: get_badnera_weather(arguments),
                                        "INITIAL_WEATHER"
                                    )
                                elif tool_name == "open_android_app":
                                    app_name = arguments["app_name"].strip().lower()
                                    action = create_approval(app_name)
                                    result = {"result": {
                                        "pending_approval": True,
                                        "approval_id": action["id"],
                                        "message": app_name + " उघडण्यासाठी मंजुरी मागितली आहे. अजून App उघडलेले नाही."
                                    }}
                                elif tool_name == "search_memory":
                                    result = search_memory(arguments.get("query", ""), arguments.get("category", ""), arguments.get("limit", 10))
                                elif tool_name == "save_memory_item":
                                    action = create_tool_approval("save_memory_item", arguments)
                                    result = {"result": {"pending_approval": True, "approval_id": action["id"], "message": "ही कृती करण्यासाठी तुमची मंजुरी आवश्यक आहे. अजून कोणताही बदल केलेला नाही."}}

                                elif tool_name == "update_memory_item":
                                    action = create_tool_approval("update_memory_item", arguments)
                                    result = {"result": {"pending_approval": True, "approval_id": action["id"], "message": "ही कृती करण्यासाठी तुमची मंजुरी आवश्यक आहे. अजून कोणताही बदल केलेला नाही."}}

                                elif tool_name == "forget_memory_item":
                                    action = create_tool_approval("forget_memory_item", arguments)
                                    result = {"result": {"pending_approval": True, "approval_id": action["id"], "message": "ही कृती करण्यासाठी तुमची मंजुरी आवश्यक आहे. अजून कोणताही बदल केलेला नाही."}}

                                elif tool_name == "memory_dashboard":
                                    result = memory_dashboard()
                                elif tool_name == "detect_memory_conflicts":
                                    result = detect_memory_conflicts()
                                elif tool_name == "recall_conversation_context":
                                    result = recall_conversation_context(arguments["query"], arguments.get("limit", 8))
                                elif tool_name == "preview_memory_backup":
                                    result = preview_memory_backup(arguments["filename"])
                                elif tool_name == "memory_integrity_check":
                                    result = memory_integrity_check()
                                elif tool_name == "list_memory_backups":
                                    result = list_memory_backups()
                                elif tool_name == "add_note":
                                    action = create_tool_approval("add_note", arguments)
                                    result = {"result": {"pending_approval": True, "approval_id": action["id"], "message": "ही कृती करण्यासाठी तुमची मंजुरी आवश्यक आहे. अजून कोणताही बदल केलेला नाही."}}

                                elif tool_name == "list_notes":
                                    result = list_notes()
                                elif tool_name == "search_notes":
                                    result = search_notes(arguments["query"])
                                elif tool_name == "delete_note":
                                    action = create_tool_approval("delete_note", arguments)
                                    result = {"result": {"pending_approval": True, "approval_id": action["id"], "message": "ही कृती करण्यासाठी तुमची मंजुरी आवश्यक आहे. अजून कोणताही बदल केलेला नाही."}}
                                elif tool_name == "create_document_file":
                                    result = create_document_file(arguments)
                                elif tool_name in ("get_current_time", "get_system_info", "get_available_tools"):
                                    result = execute_tool(tool_name, arguments)
                                else:
                                    result = {"error": "हे Tool उपलब्ध किंवा अनुमत नाही."}
                                if not isinstance(result, dict):
                                    result = {"result": result}
                            except Exception as exc:
                                print("[SHIVAM TOOL ERROR]", tool_name, type(exc).__name__)
                                try:
                                    record_recovery_diagnostic("tool:" + str(tool_name), exc)
                                except Exception:
                                    pass
                                result = {"error": "Tool चालवताना त्रुटी आली. कृपया पुन्हा प्रयत्न करा."}

                            latency = int((__import__("time").time() - started) * 1000)
                            verification = verify_tool_result(result)
                            pending = verification["status"] == "pending_approval"

                            end_event = {
                                "tool": tool_name,
                                "success": verification["success"],
                                "status": verification["status"],
                                "result": result.get("result", result.get("answer", result.get("error", result))),
                                "latency": latency
                            }
                            self.wfile.write(
                                ("event: tool_call_end\ndata: " +
                                 json.dumps(end_event, ensure_ascii=False) +
                                 "\n\n").encode("utf-8")
                            )
                            self.wfile.flush()

                            messages.append({
                                "role": "tool",
                                "tool_call_id": call.get("id") or ("call_" + str(index)),
                                "content": json.dumps(result, ensure_ascii=False)
                            })

                        final_payload = {
                            "model": model_id,
                            "messages": messages,
                            "stream": True,
                            "temperature": request.get("temperature", 0.7),
                            "max_tokens": 2048,
                            "tools": tool_specs,
                            "tool_choice": "auto"
                        }

                        followup_calls = {}
                        final_answer_start = len(answer)
                        try:
                            with openrouter_stream(client, headers, final_payload) as final_upstream:
    
                                if final_upstream.status_code != 200:
                                    error_text = final_upstream.read().decode("utf-8", "replace")
                                    print("[OPENROUTER FINAL ERROR]", final_upstream.status_code, error_text[:1000])
                                    fallback = friendly_provider_error(
                                        final_upstream.status_code, error_text,
                                        final_upstream.extensions.get("jarvis_model", "AI")
                                    )
                                    answer += fallback
                                    error_chunk = {
                                        "choices": [{
                                            "delta": {"content": fallback},
                                            "finish_reason": "stop"
                                        }]
                                    }
                                else:
                                    for line in safe_stream_lines(final_upstream, 'FINAL'):
                                        if not line.startswith("data:"):
                                            continue
    
                                        data = line[5:].strip()
                                        if data == "[DONE]":
                                            break
    
                                        try:
                                            chunk = json.loads(data)
                                            choices = chunk.get("choices", [])
                                            if choices:
                                                delta = choices[0].get("delta", {})
                                                content = delta.get("content")
                                                if isinstance(content, str):
                                                    answer += content
                                                for tool_delta in delta.get("tool_calls", []):
                                                    tool_index = tool_delta.get("index", 0)
                                                    item = followup_calls.setdefault(tool_index, {
                                                        "id": "", "type": "function",
                                                        "function": {"name": "", "arguments": ""}
                                                    })
                                                    if tool_delta.get("id"):
                                                        item["id"] = tool_delta["id"]
                                                    function_delta = tool_delta.get("function", {})
                                                    if function_delta.get("name"):
                                                        item["function"]["name"] += function_delta["name"]
                                                    if function_delta.get("arguments"):
                                                        item["function"]["arguments"] += function_delta["arguments"]
                                        except Exception as stream_error:
                                            record_recovery_diagnostic("FINAL_STREAM_PARSE", stream_error)
                                            print("[SHIVAM FINAL STREAM PARSE ERROR]", repr(stream_error))
                                            print("[SHIVAM FINAL STREAM DATA]", data[:1500])
    
                        except Exception as final_stream_error:
                            print("[SHIVAM FINAL STREAM ERROR]", type(final_stream_error).__name__)
                            record_recovery_diagnostic("FINAL_STREAM", final_stream_error)

                        # Bounded dependent follow-up: execute one additional round of
                        # read-only tools using the results from the previous round.
                        next_calls = [followup_calls[i] for i in sorted(followup_calls)][:5]
                        if next_calls:
                            messages.append({
                                "role": "assistant",
                                "content": None,
                                "tool_calls": next_calls
                            })
                            readonly_tools = {
                                "web_search", "get_current_time", "smart_calculate",
                                "smart_unit_convert", "get_system_info", "get_weather",
                                "search_memory", "memory_dashboard", "detect_memory_conflicts",
                                "recall_conversation_context", "memory_integrity_check",
                                "list_memory_backups", "list_notes", "search_notes"
                            }
                            for follow_index, follow_call in enumerate(next_calls):
                                follow_args = {}
                                follow_name = follow_call.get("function", {}).get("name", "")
                                try:
                                    follow_args = json.loads(follow_call.get("function", {}).get("arguments") or "{}")
                                    if not isinstance(follow_args, dict):
                                        raise ValueError("Invalid tool arguments")
                                    validation_error = validate_tool_arguments(follow_name, follow_args, tool_specs)
                                    if follow_name not in readonly_tools or validation_error:
                                        follow_result = {"error": validation_error or "या पुढील टप्प्यात फक्त सुरक्षित माहिती-वाचणारी Tools अनुमत आहेत."}
                                    elif follow_name == "web_search":
                                        follow_result = retry_read_operation(
                                            lambda: tavily_web_search(follow_args["query"], follow_args.get("max_results", 5)),
                                            "FOLLOWUP_WEB_SEARCH"
                                        )
                                    elif follow_name == "get_current_time":
                                        follow_result = execute_tool(follow_name, follow_args)
                                    elif follow_name == "smart_calculate":
                                        follow_result = {"expression": follow_args["expression"], "answer": smart_calculate(follow_args["expression"])}
                                    elif follow_name == "smart_unit_convert":
                                        follow_result = smart_unit_convert(follow_args["value"], follow_args["from_unit"], follow_args["to_unit"])
                                    elif follow_name == "get_system_info":
                                        follow_result = execute_tool(follow_name, follow_args)
                                    elif follow_name == "get_weather":
                                        follow_result = retry_read_operation(
                                            lambda: get_badnera_weather(follow_args),
                                            "FOLLOWUP_WEATHER"
                                        )
                                    elif follow_name == "search_memory":
                                        follow_result = search_memory(follow_args.get("query", ""), follow_args.get("category", ""), follow_args.get("limit", 10))
                                    elif follow_name == "memory_dashboard":
                                        follow_result = memory_dashboard()
                                    elif follow_name == "detect_memory_conflicts":
                                        follow_result = detect_memory_conflicts()
                                    elif follow_name == "recall_conversation_context":
                                        follow_result = recall_conversation_context(follow_args["query"], follow_args.get("limit", 8))
                                    elif follow_name == "memory_integrity_check":
                                        follow_result = memory_integrity_check()
                                    elif follow_name == "list_memory_backups":
                                        follow_result = list_memory_backups()
                                    elif follow_name == "list_notes":
                                        follow_result = list_notes()
                                    elif follow_name == "search_notes":
                                        follow_result = search_notes(follow_args["query"])
                                    else:
                                        follow_result = {"error": "हे Tool उपलब्ध नाही."}
                                    if not isinstance(follow_result, dict):
                                        follow_result = {"result": follow_result}
                                except Exception as follow_error:
                                    print("[SHIVAM FOLLOW-UP TOOL ERROR]", follow_name, type(follow_error).__name__)
                                    record_recovery_diagnostic("FOLLOWUP_" + str(follow_name), follow_error)
                                    follow_result = {"error": "पुढील Tool टप्पा एक पुनर्प्रयत्न करूनही पूर्ण करता आला नाही."}

                                verification = verify_tool_result(follow_result)
                                self.wfile.write(("event: tool_call_start\ndata: " + json.dumps({
                                    "tool": follow_name, "arguments": follow_args
                                }, ensure_ascii=False) + "\n\n").encode("utf-8"))
                                self.wfile.flush()
                                self.wfile.write(("event: tool_call_end\ndata: " + json.dumps({
                                    "tool": follow_name,
                                    "success": verification["success"],
                                    "status": verification["status"],
                                    "result": follow_result
                                }, ensure_ascii=False) + "\n\n").encode("utf-8"))
                                self.wfile.flush()
                                messages.append({
                                    "role": "tool",
                                    "tool_call_id": follow_call.get("id") or ("follow_" + str(follow_index)),
                                    "content": json.dumps(follow_result, ensure_ascii=False)
                                })

                            # Ask the model to synthesize the dependent results; no further
                            # tool execution is allowed in this final synthesis call.
                            synthesis_payload = {
                                "model": model_id,
                                "messages": messages,
                                "stream": True,
                                "temperature": request.get("temperature", 0.7),
                                "max_tokens": 2048
                            }
                            try:
                                with openrouter_stream(client, headers, synthesis_payload) as synthesis_upstream:
                                    if synthesis_upstream.status_code == 200:
                                        for synthesis_line in safe_stream_lines(synthesis_upstream, "SYNTHESIS"):
                                            if not synthesis_line.startswith("data:"):
                                                continue
                                            synthesis_data = synthesis_line[5:].strip()
                                            if synthesis_data == "[DONE]":
                                                break
                                            try:
                                                synthesis_chunk = json.loads(synthesis_data)
                                                synthesis_choices = synthesis_chunk.get("choices", [])
                                                if synthesis_choices:
                                                    synthesis_text = synthesis_choices[0].get("delta", {}).get("content")
                                                    if isinstance(synthesis_text, str):
                                                        answer += synthesis_text
                                            except Exception:
                                                continue
                                    else:
                                        print("[SHIVAM SYNTHESIS ERROR]", synthesis_upstream.status_code)
                            except Exception as synthesis_error:
                                print("[SHIVAM SYNTHESIS FAILED]", type(synthesis_error).__name__)

                    final_part = correct_marathi(answer[final_answer_start:])
                    answer = answer[:final_answer_start] + final_part
                    if final_part:
                        corrected_chunk = {"choices": [{"delta": {"content": final_part}}]}
                        self.wfile.write(("data: " + json.dumps(corrected_chunk, ensure_ascii=False) + "\n\n").encode("utf-8"))
                        self.wfile.flush()

                    final_response_missing = bool(calls) and not answer[final_answer_start:].strip()
                    if not answer.strip() or final_response_missing:
                        fallback = "माफ करा, यावेळी पूर्ण उत्तर मिळाले नाही."
                        tool_result = locals().get("result")
                        if isinstance(tool_result, dict):
                            detail = tool_result.get("answer")
                            if not detail:
                                detail = tool_result.get("result")
                            if isinstance(detail, dict):
                                detail = detail.get("message")
                            if isinstance(detail, (str, int, float)) and not isinstance(detail, bool):
                                if str(detail).strip():
                                    fallback = str(detail)
                        fallback = correct_marathi(str(fallback))
                        if answer.strip():
                            answer = answer.rstrip() + "\n" + fallback
                        else:
                            answer = fallback
                        error_chunk = {
                            "choices": [{
                                "delta": {"content": answer},
                                "finish_reason": "stop"
                            }]
                        }
                        self.wfile.write(
                            ("data: " + json.dumps(error_chunk, ensure_ascii=False) + "\n\n").encode("utf-8")
                        )
                        self.wfile.flush()

                    if answer and voice_memory_approval:
                        approval_notice = "\nही माहिती जतन करण्यासाठी मंजुरीची विनंती तयार केली आहे. मंजुरी विभागात तपासा."
                        answer = answer.rstrip() + approval_notice
                        approval_chunk = {"choices": [{"delta": {"content": approval_notice}}]}
                        self.wfile.write(("data: " + json.dumps(approval_chunk, ensure_ascii=False) + "\n\n").encode("utf-8"))
                        self.wfile.flush()
                    if answer:
                        save_history(conversation + [
                            {"role": "assistant", "content": answer}
                        ])
                    self.wfile.write(b"data: [DONE]\n\n")
                    self.wfile.flush()



        except (BrokenPipeError, ConnectionResetError):
            print("[JARVIS API] Client disconnected")
        except Exception as e:
            print("[SHIVAM API] Error:", type(e).__name__)
            record_recovery_diagnostic("API_HANDLER", e)
            try:
                self.send_json(500, {"error": "SHIVAM API मध्ये अनपेक्षित अडचण आली. कृपया पुन्हा प्रयत्न करा."})
            except Exception:
                pass

    def do_PUT(self):
        match = re.fullmatch(r"/v1/notes/([0-9a-fA-F-]{36})", self.path.split("?", 1)[0])
        if not match:
            self.send_json(404, {"error": "नोंद सापडली नाही"})
            return
        try:
            note_id = str(uuid.UUID(match.group(1)))
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > 25000:
                self.send_json(400, {"error": "नोंदीचा आकार अवैध आहे"})
                return
            data = json.loads(self.rfile.read(length))
            title, content = data.get("title", ""), data.get("content", "")
            if not isinstance(title, str) or not isinstance(content, str) or not title.strip() or not content.strip():
                self.send_json(400, {"error": "शीर्षक आणि मजकूर आवश्यक आहे"})
                return
            if len(title) > 200 or len(content) > 20000:
                self.send_json(400, {"error": "नोंद खूप मोठी आहे"})
                return
            notes = load_json(NOTES_FILE, [])
            if not isinstance(notes, list):
                notes = []
            note = next((n for n in notes if isinstance(n, dict) and n.get("id") == note_id), None)
            if note is None:
                self.send_json(404, {"error": "नोंद सापडली नाही"})
                return
            import datetime
            note.update({"title": title.strip(), "content": content.strip(), "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()})
            save_json(NOTES_FILE, notes)
            self.send_json(200, {"note": note})
        except Exception as exc:
            self.send_json(400, {"error": "नोंद बदलता आली नाही: " + str(exc)[:180]})

    def do_DELETE(self):
        route = self.path.split("?", 1)[0]
        if route == "/v1/tools/openrouter/credentials/OPENROUTER_API_KEY":
            try:
                credentials = load_tool_credentials()
                saved = credentials.get("openrouter", {})
                if isinstance(saved, dict):
                    saved.pop("OPENROUTER_API_KEY", None)
                    if not saved:
                        credentials.pop("openrouter", None)
                save_tool_credentials(credentials)
                self.send_json(200, {"success": True})
            except Exception:
                self.send_json(500, {"error": "OpenRouter Credential हटवता आली नाही"})
            return
        if route == "/v1/tools/web_search/credentials/TAVILY_API_KEY":
            try:
                credentials = load_tool_credentials()
                web = credentials.get("web_search", {})
                if isinstance(web, dict):
                    web.pop("TAVILY_API_KEY", None)
                    if not web:
                        credentials.pop("web_search", None)
                save_tool_credentials(credentials)
                self.send_json(200, {"success": True})
            except Exception:
                self.send_json(500, {"error": "Credential हटवता आली नाही"})
            return
        match = re.fullmatch(r"/v1/notes/([0-9a-fA-F-]{36})", self.path.split("?", 1)[0])
        if not match:
            self.send_json(404, {"error": "नोंद सापडली नाही"})
            return
        try:
            note_id = str(uuid.UUID(match.group(1)))
            notes = load_json(NOTES_FILE, [])
            if not isinstance(notes, list):
                notes = []
            remaining = [n for n in notes if not isinstance(n, dict) or n.get("id") != note_id]
            if len(remaining) == len(notes):
                self.send_json(404, {"error": "नोंद सापडली नाही"})
                return
            save_json(NOTES_FILE, remaining)
            self.send_json(200, {"success": True, "deleted_id": note_id})
        except Exception as exc:
            self.send_json(400, {"error": "नोंद हटवता आली नाही: " + str(exc)[:180]})

    def log_message(self, format, *args):
        print("[JARVIS API]", format % args)



# SHIVAM GROUP 1: Advanced Marathi Response Quality
_original_build_system_prompt = build_system_prompt

def _shivam_marathi_quality_wrapper():
    prompt = _original_build_system_prompt()
    extra_rules = """SHIVAM मराठी भाषा गुणवत्ता नियम:
1. नेहमी सहज, शुद्ध, व्याकरणदृष्ट्या योग्य आणि नैसर्गिक मराठी वापर.
2. वापरकर्त्याला नेहमी आदरार्थी 'तुम्ही, तुमचे, आपले' असे संबोध. 'तू, तुझे, तुला' वापरू नको.
3. व्यक्तींचा उल्लेख करताना योग्य आदरार्थी क्रियापदे वापर. उदाहरण: 'वडील आहेत', 'सासू होत्या', 'त्यांनी सांगितले'.
4. हिंदी वाक्यरचना, चुकीचे भाषांतर, बनावट किंवा अर्थहीन शब्द वापरू नको.
5. प्रत्येक उत्तर पाठवण्यापूर्वी शब्द, वाक्यरचना, व्याकरण आणि अर्थ तपासून घे.
6. 'ओर' ऐवजी संदर्भानुसार 'आणखी', 'अधिक' किंवा योग्य मराठी शब्द वापर.
7. 'वडीर' ऐवजी 'वडील' यांसारखे योग्य शब्द वापर; चुकीचे किंवा अपूर्ण शब्द उत्तरात ठेवू नको.
8. 'मी ती माहिती लक्षात ठेवली आहे' आणि 'आणखी काही सांगायचे आहे का?' यांसारखी नैसर्गिक वाक्यरचना वापर.
9. वापरकर्त्याची नावे, नाती, ठिकाणे, तारखा आणि आकडे अचूक ठेव.
10. Speech-to-Text मधील चुका संदर्भावरून समजून घे; चुकीचे शब्द उत्तरात पुन्हा वापरू नको.
11. अनावश्यक इंग्रजी किंवा हिंदी शब्द टाळ; तांत्रिक संज्ञांसाठीच आवश्यक इंग्रजी वापर.
12. उत्तर थेट, स्पष्ट, नम्र आणि पुनरुक्तीविरहित ठेव.
13. माहिती माहीत नसल्यास अंदाज लावू नको; स्पष्टपणे सांग.
14. प्रत्यक्ष कृती पूर्ण झाली नसेल तर ती पूर्ण झाल्याचा दावा करू नको.
15. उत्तरात अर्धवट वाक्य, चुकीचा शब्द किंवा विसंगत अर्थ आढळल्यास उत्तर पाठवण्यापूर्वी ते दुरुस्त कर.
"""
    if extra_rules not in prompt:
        prompt += "\n" + extra_rules
    return prompt

build_system_prompt = _shivam_marathi_quality_wrapper

if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), JarvisAPI)
    print(f"SHIVAM API Server: http://{HOST}:{PORT}")
    print("Health Check: http://127.0.0.1:8000/health")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSHIVAM API Server बंद झाला.")
        server.server_close()
