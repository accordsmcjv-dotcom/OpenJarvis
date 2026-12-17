"""Telegram Bot API transport for SHIVAM managed agents.

The bot token is read from the process environment or local tool_credentials.json.
Inbound messages use long polling, so no public webhook URL is required.
"""
import json
import os
import tempfile
import threading
import time

import httpx

_POLL_LOCK = threading.Lock()
_POLL_STARTED = False
_MAX_TELEGRAM_TEXT = 4096


def _credentials_path(directory):
    return os.path.join(directory, "tool_credentials.json")


def load_bot_token(directory):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if token:
        return token
    try:
        with open(_credentials_path(directory), "r", encoding="utf-8") as stream:
            data = json.load(stream)
        if not isinstance(data, dict):
            return ""
        telegram = data.get("telegram", {})
        if isinstance(telegram, dict):
            token = telegram.get("bot_token") or telegram.get("TELEGRAM_BOT_TOKEN")
            if isinstance(token, str) and token.strip():
                return token.strip()
        token = data.get("TELEGRAM_BOT_TOKEN")
        return token.strip() if isinstance(token, str) else ""
    except (OSError, ValueError, TypeError):
        return ""


def save_bot_token(directory, token):
    if not isinstance(token, str) or not token.strip() or len(token.strip()) > 256:
        raise ValueError("Telegram Bot Token अवैध आहे.")
    path = _credentials_path(directory)
    os.makedirs(directory, exist_ok=True)
    try:
        with open(path, "r", encoding="utf-8") as stream:
            data = json.load(stream)
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    telegram = data.get("telegram")
    if not isinstance(telegram, dict):
        telegram = {}
    telegram["bot_token"] = token.strip()
    data["telegram"] = telegram
    fd, temp_path = tempfile.mkstemp(prefix=".tool_credentials.", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        try:
            os.chmod(temp_path, 0o600)
        except OSError:
            pass
        os.replace(temp_path, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def delete_bot_token(directory):
    path = _credentials_path(directory)
    try:
        with open(path, "r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, ValueError):
        return
    if not isinstance(data, dict):
        return
    data.pop("TELEGRAM_BOT_TOKEN", None)
    telegram = data.get("telegram")
    if isinstance(telegram, dict):
        telegram.pop("bot_token", None)
        telegram.pop("TELEGRAM_BOT_TOKEN", None)
        if not telegram:
            data.pop("telegram", None)
    fd, temp_path = tempfile.mkstemp(prefix=".tool_credentials.", suffix=".tmp", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.chmod(temp_path, 0o600)
        os.replace(temp_path, path)
        os.chmod(path, 0o600)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def telegram_api(directory, method, payload):
    token = load_bot_token(directory)
    if not token:
        raise RuntimeError("Telegram Bot Token सेट केलेला नाही.")
    try:
        response = httpx.post(
            "https://api.telegram.org/bot" + token + "/" + method,
            json=payload,
            timeout=40.0 if method == "getUpdates" else 20.0,
        )
    except httpx.HTTPError:
        # HTTPX exceptions can include the request URL, which contains the bot token.
        raise RuntimeError("Telegram सेवेशी सुरक्षित संपर्क होऊ शकला नाही.") from None
    if response.status_code >= 400:
        raise RuntimeError("Telegram API त्रुटी (" + str(response.status_code) + ").")
    result = response.json()
    if not isinstance(result, dict) or not result.get("ok"):
        description = result.get("description", "Telegram API request अयशस्वी.") if isinstance(result, dict) else "Telegram API response अवैध आहे."
        raise RuntimeError(str(description)[:240])
    return result.get("result")


def send_message(directory, chat_id, text):
    if isinstance(chat_id, bool) or not str(chat_id).strip() or len(str(chat_id)) > 80:
        raise ValueError("Telegram chat_id आवश्यक आहे.")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Telegram संदेश रिकामा आहे.")
    sent = []
    message = text.strip()
    for start in range(0, len(message), _MAX_TELEGRAM_TEXT):
        part = message[start:start + _MAX_TELEGRAM_TEXT]
        sent.append(telegram_api(directory, "sendMessage", {"chat_id": str(chat_id), "text": part}))
    return sent


def _poll_state_path(directory):
    return os.path.join(directory, ".telegram_poll_state.json")


def _load_poll_offset(directory):
    try:
        with open(_poll_state_path(directory), "r", encoding="utf-8") as stream:
            state = json.load(stream)
        return max(0, int(state.get("offset", 0))) if isinstance(state, dict) else 0
    except (OSError, ValueError, TypeError):
        return 0


def _save_poll_offset(directory, offset):
    os.makedirs(directory, exist_ok=True)
    path = _poll_state_path(directory)
    fd, temp_path = tempfile.mkstemp(prefix=".telegram_poll.", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"offset": int(offset)}, stream)
            stream.write("\\n")
        try:
            os.chmod(temp_path, 0o600)
        except OSError:
            pass
        os.replace(temp_path, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def _poll_loop(directory, on_message):
    offset = _load_poll_offset(directory)
    while True:
        if not load_bot_token(directory):
            time.sleep(10)
            continue
        try:
            updates = telegram_api(directory, "getUpdates", {
                "offset": offset, "timeout": 25,
                "allowed_updates": ["message"]
            }) or []
            for update in updates:
                if not isinstance(update, dict):
                    continue
                try:
                    next_offset = max(offset, int(update.get("update_id", 0)) + 1)
                except (TypeError, ValueError):
                    next_offset = offset
                message = update.get("message")
                try:
                    if isinstance(message, dict) and isinstance(message.get("text"), str):
                        on_message(directory, message)
                except Exception as exc:
                    # Do not advance the offset: Telegram will redeliver this update.
                    print("[SHIVAM Telegram] inbound processing failed:", type(exc).__name__)
                    time.sleep(5)
                    break
                offset = next_offset
                _save_poll_offset(directory, offset)
        except Exception as exc:
            # Never print exception text: some HTTP clients include the token-bearing URL.
            print("[SHIVAM Telegram] polling error:", type(exc).__name__)
            time.sleep(5)


def start_polling(directory, on_message):
    global _POLL_STARTED
    with _POLL_LOCK:
        if _POLL_STARTED:
            return
        _POLL_STARTED = True
    threading.Thread(
        target=_poll_loop, args=(directory, on_message),
        name="shivam-telegram-poller", daemon=True
    ).start()


def handle_telegram_request(handler, method, directory):
    route = handler.path.split("?", 1)[0]
    if route == "/v1/telegram/status" and method == "GET":
        handler.send_json(200, {
            "configured": bool(load_bot_token(directory)),
            "transport": "long_polling",
            "public_webhook_required": False
        })
        return True
    if route == "/v1/telegram/credentials" and method == "POST":
        try:
            length = int(handler.headers.get("Content-Length", 0))
            if length <= 0 or length > 4096:
                raise ValueError("Request आकार अवैध आहे.")
            body = json.loads(handler.rfile.read(length).decode("utf-8"))
            save_bot_token(directory, body.get("bot_token") if isinstance(body, dict) else None)
            handler.send_json(200, {"success": True, "configured": True})
        except (ValueError, TypeError, AttributeError, json.JSONDecodeError) as exc:
            handler.send_json(400, {"detail": str(exc)[:180]})
        return True
    if route == "/v1/telegram/credentials" and method == "DELETE":
        delete_bot_token(directory)
        handler.send_json(200, {"success": True, "configured": False})
        return True
    if route == "/v1/telegram/send" and method == "POST":
        try:
            length = int(handler.headers.get("Content-Length", 0))
            if length <= 0 or length > 16000:
                raise ValueError("Request आकार अवैध आहे.")
            body = json.loads(handler.rfile.read(length).decode("utf-8"))
            if not isinstance(body, dict):
                raise ValueError("Request body अवैध आहे.")
            result = send_message(directory, body.get("chat_id"), body.get("text"))
            handler.send_json(200, {"success": True, "sent_messages": len(result)})
        except (ValueError, TypeError, AttributeError, json.JSONDecodeError) as exc:
            handler.send_json(400, {"detail": str(exc)[:180]})
        except RuntimeError as exc:
            handler.send_json(502, {"detail": str(exc)[:180]})
        return True
    return False
