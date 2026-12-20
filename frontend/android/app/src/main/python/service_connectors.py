"""Unified OAuth/API-key connector registry for SHIVAM service integrations.

Secrets and OAuth tokens are stored in the local protected credentials file.
Provider client secrets belong in server environment variables, never in Git.
"""
import json
import os
import secrets
import tempfile
import time
from urllib.parse import urlencode, urlsplit, parse_qs

CONNECTORS = {
    "google_gmail": {"name": "Gmail", "auth": "google", "scopes": ["https://www.googleapis.com/auth/gmail.modify"], "test_url": "https://gmail.googleapis.com/gmail/v1/users/me/profile"},
    "google_calendar": {"name": "Google Calendar", "auth": "google", "scopes": ["https://www.googleapis.com/auth/calendar"], "test_url": "https://www.googleapis.com/calendar/v3/users/me/calendarList?maxResults=1"},
    "google_drive": {"name": "Google Drive", "auth": "google", "scopes": ["https://www.googleapis.com/auth/drive.file"], "test_url": "https://www.googleapis.com/drive/v3/about?fields=user"},
    "google_contacts": {"name": "Google Contacts", "auth": "google", "scopes": ["https://www.googleapis.com/auth/contacts.readonly"], "test_url": "https://people.googleapis.com/v1/people/me?personFields=names"},
    "google_sheets": {"name": "Google Sheets", "auth": "google", "scopes": ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive.file"], "test_url": "https://www.googleapis.com/oauth2/v3/userinfo"},
    "google_tasks": {"name": "Google Tasks", "auth": "google", "scopes": ["https://www.googleapis.com/auth/tasks"], "test_url": "https://tasks.googleapis.com/tasks/v1/users/@me/lists?maxResults=1"},
    "google_photos": {"name": "Google Photos", "auth": "google", "scopes": ["https://www.googleapis.com/auth/photospicker.mediaitems.readonly"], "test_url": "https://photospicker.googleapis.com/v1/sessions"},
    "youtube": {"name": "YouTube", "auth": "google", "scopes": ["https://www.googleapis.com/auth/youtube.readonly"], "test_url": "https://www.googleapis.com/youtube/v3/channels?part=id&mine=true"},
    "google_maps": {"name": "Google Maps", "auth": "api_key", "credential_fields": ["api_key"], "test_url": "https://maps.googleapis.com/maps/api/geocode/json?address=Nagpur"},
    "microsoft_outlook": {"name": "Microsoft Outlook Mail", "auth": "microsoft", "scopes": ["User.Read", "Mail.ReadWrite", "Mail.Send"], "test_url": "https://graph.microsoft.com/v1.0/me"},
    "microsoft_onedrive": {"name": "OneDrive", "auth": "microsoft", "scopes": ["User.Read", "Files.ReadWrite"], "test_url": "https://graph.microsoft.com/v1.0/me/drive"},
    "notion": {"name": "Notion", "auth": "notion", "scopes": [], "test_url": "https://api.notion.com/v1/users/me"},
    "zapier_webhook": {"name": "Zapier Webhook", "auth": "personal_token", "credential_fields": ["webhook_url"], "test_url": ""},
    "github": {"name": "GitHub", "auth": "github", "scopes": ["repo", "read:user"], "test_url": "https://api.github.com/user"},
    "home_assistant": {"name": "Home Assistant", "auth": "personal_token", "credential_fields": ["base_url", "token"], "test_url": "/api/"},
    "whatsapp": {"name": "WhatsApp Cloud API", "auth": "personal_token", "credential_fields": ["access_token", "phone_number_id"], "test_url": "https://graph.facebook.com/v21.0/{phone_number_id}"},
    "facebook_pages": {"name": "Facebook Pages", "auth": "meta", "scopes": ["pages_show_list", "pages_read_engagement", "pages_manage_posts"], "test_url": "https://graph.facebook.com/v21.0/me/accounts?fields=id,name"},
    "instagram_business": {"name": "Instagram Professional", "auth": "meta", "scopes": ["pages_show_list", "pages_read_engagement", "instagram_basic", "instagram_content_publish", "instagram_manage_comments"], "test_url": "https://graph.facebook.com/v21.0/me/accounts?fields=id,name,instagram_business_account{id,username}"},
    "dropbox": {"name": "Dropbox", "auth": "dropbox", "scopes": ["account_info.read", "files.metadata.read", "files.content.read", "files.content.write"], "test_url": "https://api.dropboxapi.com/2/users/get_current_account"},
    "asana": {"name": "Asana", "auth": "asana", "scopes": ["default"], "test_url": "https://app.asana.com/api/1.0/users/me"},
    "spotify": {"name": "Spotify", "auth": "spotify", "scopes": ["user-read-private", "user-read-email", "user-read-playback-state", "user-modify-playback-state", "playlist-read-private", "playlist-modify-private", "playlist-modify-public"], "test_url": "https://api.spotify.com/v1/me"},
    "jira": {"name": "Jira", "auth": "jira", "scopes": ["read:me", "read:jira-work", "write:jira-work", "offline_access"], "test_url": "https://api.atlassian.com/me"},
    "gitlab": {"name": "GitLab", "auth": "gitlab", "scopes": ["read_user", "api"], "test_url": "https://gitlab.com/api/v4/user"},
    "linear": {"name": "Linear", "auth": "linear", "scopes": ["read", "write", "issues:create", "comments:create"], "test_url": "https://api.linear.app/graphql"},
    "trello": {"name": "Trello", "auth": "trello_oauth1", "scopes": ["read", "write"], "test_url": "https://api.trello.com/1/members/me?fields=id,username,fullName"},
}

OAUTH = {
    "google": ("https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "openid email profile"),
    "microsoft": ("https://login.microsoftonline.com/common/oauth2/v2.0/authorize", "https://login.microsoftonline.com/common/oauth2/v2.0/token", "MICROSOFT_CLIENT_ID", "MICROSOFT_CLIENT_SECRET", "offline_access"),
    "notion": ("https://api.notion.com/v1/oauth/authorize", "https://api.notion.com/v1/oauth/token", "NOTION_CLIENT_ID", "NOTION_CLIENT_SECRET", ""),
    "github": ("https://github.com/login/oauth/authorize", "https://github.com/login/oauth/access_token", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", ""),
    "dropbox": ("https://www.dropbox.com/oauth2/authorize", "https://api.dropboxapi.com/oauth2/token", "DROPBOX_CLIENT_ID", "DROPBOX_CLIENT_SECRET", ""),
    "asana": ("https://app.asana.com/-/oauth_authorize", "https://app.asana.com/-/oauth_token", "ASANA_CLIENT_ID", "ASANA_CLIENT_SECRET", ""),
    "spotify": ("https://accounts.spotify.com/authorize", "https://accounts.spotify.com/api/token", "SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", ""),
    "jira": ("https://auth.atlassian.com/authorize", "https://auth.atlassian.com/oauth/token", "JIRA_CLIENT_ID", "JIRA_CLIENT_SECRET", ""),
    "gitlab": ("https://gitlab.com/oauth/authorize", "https://gitlab.com/oauth/token", "GITLAB_CLIENT_ID", "GITLAB_CLIENT_SECRET", ""),
    "linear": ("https://linear.app/oauth/authorize", "https://api.linear.app/oauth/token", "LINEAR_CLIENT_ID", "LINEAR_CLIENT_SECRET", ""),
    "meta": ("https://www.facebook.com/v21.0/dialog/oauth", "https://graph.facebook.com/v21.0/oauth/access_token", "META_APP_ID", "META_APP_SECRET", ""),
}


def _path(directory):
    return os.path.join(directory, "tool_credentials.json")


def _read(directory):
    try:
        with open(_path(directory), "r", encoding="utf-8") as stream:
            value = json.load(stream)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(directory, value):
    os.makedirs(directory, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".connector-creds-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.chmod(temp, 0o600)
        os.replace(temp, _path(directory))
        os.chmod(_path(directory), 0o600)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def _credentials(directory):
    data = _read(directory)
    value = data.get("service_connectors")
    return value if isinstance(value, dict) else {}


def catalog(directory):
    saved = _credentials(directory)
    return [{"id": key, "name": item["name"], "auth": item["auth"],
             "configured": bool(saved.get(key) and any(saved.get(key).values())),
             "setup_required": (item["auth"] in OAUTH and not all(os.getenv(k) for k in OAUTH[item["auth"]][2:4])) or (item["auth"] == "trello_oauth1" and not (os.getenv("TRELLO_API_KEY", "").strip() and os.getenv("TRELLO_API_SECRET", "").strip()))}
            for key, item in CONNECTORS.items()]


def _trello_oauth_header(method, url, consumer_secret, token_secret="", extra=None):
    """Build an OAuth 1.0a HMAC-SHA1 Authorization header for Trello."""
    import base64
    import hashlib
    import hmac
    from urllib.parse import quote, urlsplit, parse_qsl

    params = dict(extra or {})
    params.update({
        "oauth_consumer_key": os.getenv("TRELLO_API_KEY", "").strip(),
        "oauth_nonce": secrets.token_urlsafe(18),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_version": "1.0",
    })
    parsed = urlsplit(url)
    params.update(dict(parse_qsl(parsed.query, keep_blank_values=True)))
    base_url = parsed.scheme + "://" + parsed.netloc + parsed.path
    normalized = "&".join(quote(str(k), safe="~") + "=" + quote(str(v), safe="~")
                          for k, v in sorted(params.items()))
    base = "&".join((method.upper(), quote(base_url, safe="~"), quote(normalized, safe="~")))
    key = quote(consumer_secret, safe="~") + "&" + quote(token_secret or "", safe="~")
    signature = base64.b64encode(hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()).decode()
    params["oauth_signature"] = signature
    fields = ["oauth_consumer_key", "oauth_nonce", "oauth_signature", "oauth_signature_method",
              "oauth_timestamp", "oauth_version"]
    if "oauth_token" in params:
        fields.append("oauth_token")
    if "oauth_callback" in params:
        fields.append("oauth_callback")
    if "oauth_verifier" in params:
        fields.append("oauth_verifier")
    return "OAuth " + ", ".join(quote(k, safe="~") + '="' + quote(str(params[k]), safe="~") + '"'
                                for k in fields if k in params)


def begin_trello_oauth(directory, redirect_uri):
    import httpx
    from urllib.parse import parse_qs
    api_key = os.getenv("TRELLO_API_KEY", "").strip()
    api_secret = os.getenv("TRELLO_API_SECRET", "").strip()
    base = os.getenv("SHIVAM_CONNECTOR_REDIRECT_BASE", "").rstrip("/")
    expected = base + "/v1/connectors/trello/oauth/callback"
    if not api_key or not api_secret:
        raise RuntimeError("TRELLO_API_KEY आणि TRELLO_API_SECRET server वर configure करा.")
    if not base or redirect_uri != expected:
        raise ValueError("Trello OAuth callback URI configured URI शी जुळत नाही.")
    endpoint = "https://trello.com/1/OAuthGetRequestToken"
    callback = redirect_uri
    response = httpx.post(endpoint, headers={"Authorization": _trello_oauth_header(
        "POST", endpoint, api_secret, extra={"oauth_callback": callback})}, timeout=20)
    if response.status_code >= 400:
        raise RuntimeError("Trello request-token विनंती अयशस्वी (" + str(response.status_code) + ").")
    token_data = parse_qs(response.text)
    request_token = token_data.get("oauth_token", [""])[0]
    request_secret = token_data.get("oauth_token_secret", [""])[0]
    if not request_token or not request_secret or token_data.get("oauth_callback_confirmed", ["false"])[0] != "true":
        raise RuntimeError("Trello कडून वैध OAuth request token मिळाला नाही.")
    data = _read(directory)
    data.setdefault("service_connectors", {})["_trello_oauth_pending"] = {
        "oauth_token": request_token, "oauth_token_secret": request_secret,
        "redirect_uri": redirect_uri, "expires_at": time.time() + 600}
    _write(directory, data)
    return "https://trello.com/1/OAuthAuthorizeToken?" + urlencode({
        "oauth_token": request_token, "name": "SHIVAM", "scope": "read,write", "expiration": "never"})


def finish_trello_oauth(directory, oauth_token, oauth_verifier):
    import httpx
    from urllib.parse import parse_qs
    if not oauth_token or not oauth_verifier:
        raise ValueError("Trello OAuth token किंवा verifier उपलब्ध नाही.")
    data = _read(directory)
    saved = data.get("service_connectors", {})
    pending = saved.get("_trello_oauth_pending") if isinstance(saved, dict) else None
    if not isinstance(pending, dict) or not secrets.compare_digest(
            str(pending.get("oauth_token", "")), str(oauth_token)):
        raise ValueError("Trello OAuth token जुळत नाही.")
    if float(pending.get("expires_at", 0)) < time.time():
        saved.pop("_trello_oauth_pending", None)
        _write(directory, data)
        raise ValueError("Trello OAuth विनंतीची मुदत संपली. पुन्हा प्रयत्न करा.")
    api_secret = os.getenv("TRELLO_API_SECRET", "").strip()
    if not api_secret:
        raise RuntimeError("TRELLO_API_SECRET server वर configure केलेले नाही.")
    endpoint = "https://trello.com/1/OAuthGetAccessToken"
    header = _trello_oauth_header("POST", endpoint, api_secret, pending["oauth_token_secret"],
                                  {"oauth_token": oauth_token, "oauth_verifier": oauth_verifier})
    response = httpx.post(endpoint, headers={"Authorization": header}, timeout=20)
    if response.status_code >= 400:
        raise RuntimeError("Trello access-token exchange अयशस्वी (" + str(response.status_code) + ").")
    values = parse_qs(response.text)
    access_token = values.get("oauth_token", [""])[0]
    access_secret = values.get("oauth_token_secret", [""])[0]
    if not access_token or not access_secret:
        raise RuntimeError("Trello कडून वैध access token मिळाला नाही.")
    saved["trello"] = {"access_token": access_token, "access_token_secret": access_secret}
    saved.pop("_trello_oauth_pending", None)
    data["service_connectors"] = saved
    _write(directory, data)
    return {"success": True, "connector": "trello"}


def begin_oauth(directory, connector_id, redirect_uri):
    import hashlib
    import base64
    import urllib.parse
    if connector_id == "trello":
        return begin_trello_oauth(directory, redirect_uri)
    item = CONNECTORS.get(connector_id)
    if not item or item["auth"] not in OAUTH:
        raise ValueError("हा connector OAuth वापरत नाही.")
    auth, _token, client_env, _secret_env, extra = OAUTH[item["auth"]]
    client_id = os.getenv(client_env, "").strip()
    if not client_id:
        raise RuntimeError("OAuth client configuration server वर उपलब्ध नाही: " + client_env)
    expected_redirect = os.getenv("SHIVAM_CONNECTOR_REDIRECT_BASE", "").rstrip("/") + "/v1/connectors/" + connector_id + "/oauth/callback"
    if not os.getenv("SHIVAM_CONNECTOR_REDIRECT_BASE", "").strip():
        raise RuntimeError("SHIVAM_CONNECTOR_REDIRECT_BASE server वर configure करा.")
    if not redirect_uri or len(redirect_uri) > 1000 or redirect_uri != expected_redirect:
        raise ValueError("OAuth redirect URI configured callback शी जुळत नाही.")
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    data = _read(directory)
    saved = data.setdefault("service_connectors", {})
    saved["_oauth_pending"] = {"state": state, "verifier": verifier, "connector_id": connector_id,
                               "redirect_uri": redirect_uri, "expires_at": time.time() + 600}
    _write(directory, data)
    params = {"client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code",
              "scope": " ".join(item["scopes"] + ([extra] if extra else [])), "state": state}
    if item["auth"] not in ("asana", "meta"):
        params.update({"code_challenge": challenge, "code_challenge_method": "S256"})
    if item["auth"] == "asana":
        params.pop("scope", None)
    if item["auth"] == "dropbox":
        params["token_access_type"] = "offline"
    if item["auth"] == "google":
        params["access_type"] = "offline"
        params["prompt"] = "consent"
    elif item["auth"] == "jira":
        params["audience"] = "api.atlassian.com"
        params["prompt"] = "consent"
    return auth + "?" + urlencode(params)


def finish_oauth(directory, code, state):
    import base64
    import httpx
    if not isinstance(code, str) or not code.strip():
        raise ValueError("OAuth authorization code उपलब्ध नाही.")
    data = _read(directory)
    saved = data.get("service_connectors", {})
    pending = saved.get("_oauth_pending") if isinstance(saved, dict) else None
    if not isinstance(pending, dict) or not secrets.compare_digest(str(pending.get("state", "")), str(state or "")):
        raise ValueError("OAuth state जुळत नाही.")
    if float(pending.get("expires_at", 0)) < time.time():
        saved.pop("_oauth_pending", None)
        _write(directory, data)
        raise ValueError("OAuth विनंतीची मुदत संपली. पुन्हा प्रयत्न करा.")
    connector_id = pending.get("connector_id")
    item = CONNECTORS.get(connector_id)
    if not item or item["auth"] not in OAUTH:
        raise ValueError("अवैध connector OAuth state.")
    _auth, token_url, client_env, secret_env, extra = OAUTH[item["auth"]]
    client_id, client_secret = os.getenv(client_env, "").strip(), os.getenv(secret_env, "").strip()
    if not client_id or not client_secret:
        raise RuntimeError("OAuth client secret server वर configure केलेले नाही.")
    token_data = {"grant_type": "authorization_code", "code": code,
                  "redirect_uri": pending["redirect_uri"]}
    if item["auth"] not in ("asana", "meta"):
        token_data["code_verifier"] = pending["verifier"]
    token_headers = {"Accept": "application/json"}
    if item["auth"] == "meta":
        response = httpx.get(token_url, params={"client_id": client_id, "client_secret": client_secret,
            "redirect_uri": pending["redirect_uri"], "code": code}, headers=token_headers, timeout=20)
        if response.status_code < 400:
            short_token = response.json().get("access_token")
            if short_token:
                long_response = httpx.get("https://graph.facebook.com/v21.0/oauth/access_token",
                    params={"grant_type": "fb_exchange_token", "client_id": client_id,
                            "client_secret": client_secret, "fb_exchange_token": short_token},
                    headers=token_headers, timeout=20)
                if long_response.status_code < 400 and long_response.json().get("access_token"):
                    response = long_response
    elif item["auth"] == "notion":
        token_headers["Authorization"] = "Basic " + base64.b64encode((client_id + ":" + client_secret).encode()).decode()
        response = httpx.post(token_url, json=token_data, headers=token_headers, timeout=20)
    elif item["auth"] in ("zoom", "spotify"):
        token_headers["Authorization"] = "Basic " + base64.b64encode((client_id + ":" + client_secret).encode()).decode()
        response = httpx.post(token_url, data=token_data, headers=token_headers, timeout=20)
    else:
        token_data.update({"client_id": client_id, "client_secret": client_secret})
        response = httpx.post(token_url, data=token_data, headers=token_headers, timeout=20)
    if response.status_code >= 400:
        raise RuntimeError("OAuth token exchange अयशस्वी (" + str(response.status_code) + ").")
    token = response.json()
    if not isinstance(token, dict) or not token.get("access_token"):
        raise RuntimeError("OAuth provider कडून access token मिळाला नाही.")
    saved[connector_id] = {"access_token": token["access_token"],
        "refresh_token": token.get("refresh_token"), "token_type": token.get("token_type", "Bearer"),
        "expires_at": time.time() + int(token.get("expires_in", 3600)),
        "scope": token.get("scope", "")}
    saved.pop("_oauth_pending", None)
    data["service_connectors"] = saved
    _write(directory, data)
    return {"success": True, "connector": connector_id}


def save_credentials(directory, connector_id, payload):
    item = CONNECTORS.get(connector_id)
    if not item or item["auth"] not in ("api_key", "personal_token"):
        raise ValueError("हा connector manual credential स्वीकारत नाही.")
    if not isinstance(payload, dict):
        raise ValueError("Credential body अवैध आहे.")
    required = item["credential_fields"]
    if set(payload) != set(required) or any(not isinstance(payload[k], str) or not payload[k].strip() for k in required):
        raise ValueError("आवश्यक credential fields अपूर्ण किंवा अवैध आहेत.")
    if any(len(payload[k]) > 4096 for k in required):
        raise ValueError("Credential खूप मोठे आहे.")
    if connector_id == "zapier_webhook":
        parsed = urlsplit(payload["webhook_url"].strip())
        if parsed.scheme != "https" or parsed.hostname != "hooks.zapier.com" or parsed.username or parsed.password or not parsed.path.startswith("/hooks/catch/"):
            raise ValueError("Zapier Webhook URL अधिकृत https://hooks.zapier.com/hooks/catch/ पत्त्याचा असावा.")
    if connector_id == "home_assistant" and not payload["base_url"].startswith(("http://", "https://")):
        raise ValueError("Home Assistant URL http किंवा https असणे आवश्यक आहे.")
    if connector_id == "twilio" and not payload["account_sid"].startswith("AC"):
        raise ValueError("Twilio Account SID AC ने सुरू होणे आवश्यक आहे.")
    data = _read(directory)
    saved = data.setdefault("service_connectors", {})
    saved[connector_id] = {k: v.strip() for k, v in payload.items()}
    _write(directory, data)
    return {"success": True, "connector": connector_id}


def disconnect(directory, connector_id):
    if connector_id not in CONNECTORS:
        raise ValueError("अज्ञात connector.")
    data = _read(directory)
    saved = data.get("service_connectors", {})
    if isinstance(saved, dict):
        saved.pop(connector_id, None)
        _write(directory, data)
    return {"success": True, "connector": connector_id}


def status(directory, connector_id):
    if connector_id not in CONNECTORS:
        raise ValueError("अज्ञात connector.")
    item = CONNECTORS[connector_id]
    saved = _credentials(directory).get(connector_id, {})
    connected = bool(saved and any(saved.values()))
    return {"id": connector_id, "name": item["name"], "connected": connected,
            "credential_fields": item.get("credential_fields", []),
            "capabilities": item.get("scopes", []), "auth": item["auth"]}


def _refresh_access_token(directory, connector_id, saved):
    import httpx
    item = CONNECTORS[connector_id]
    if item["auth"] not in OAUTH or not saved.get("refresh_token"):
        return saved
    if float(saved.get("expires_at", 0) or 0) > time.time() + 60:
        return saved
    _auth, token_url, client_env, secret_env, _extra = OAUTH[item["auth"]]
    client_id, client_secret = os.getenv(client_env, "").strip(), os.getenv(secret_env, "").strip()
    if not client_id or not client_secret:
        return saved
    response = httpx.post(token_url, data={"grant_type": "refresh_token",
        "refresh_token": saved["refresh_token"], "client_id": client_id,
        "client_secret": client_secret}, headers={"Accept": "application/json"}, timeout=20)
    if response.status_code >= 400:
        raise RuntimeError("OAuth token refresh अयशस्वी (" + str(response.status_code) + ").")
    token = response.json()
    if not isinstance(token, dict) or not token.get("access_token"):
        raise RuntimeError("OAuth refresh कडून access token मिळाला नाही.")
    saved["access_token"] = token["access_token"]
    saved["expires_at"] = time.time() + int(token.get("expires_in", 3600))
    if token.get("refresh_token"):
        saved["refresh_token"] = token["refresh_token"]
    data = _read(directory)
    data.setdefault("service_connectors", {})[connector_id] = saved
    _write(directory, data)
    return saved


def test_connection(directory, connector_id):
    import httpx
    item = CONNECTORS.get(connector_id)
    if not item:
        raise ValueError("अज्ञात connector.")
    saved = _credentials(directory).get(connector_id, {})
    if connector_id == "zapier_webhook":
        url = saved.get("webhook_url", "")
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname != "hooks.zapier.com" or not parsed.path.startswith("/hooks/catch/"):
            raise RuntimeError("वैध Zapier Webhook URL सेव्ह केलेला नाही.")
        return {"success": True, "connector": connector_id,
                "detail": "Webhook URL वैध आहे. चाचणीसाठी कोणताही Zap चालवलेला नाही."}
    if connector_id == "trello":
        api_secret = os.getenv("TRELLO_API_SECRET", "").strip()
        if not saved.get("access_token") or not saved.get("access_token_secret") or not api_secret:
            raise RuntimeError("Trello खाते आधी authorize करा आणि API secret configure करा.")
        response = httpx.get(item["test_url"], headers={"Authorization": _trello_oauth_header(
            "GET", item["test_url"], api_secret, saved["access_token_secret"],
            {"oauth_token": saved["access_token"]})}, timeout=20)
        if response.status_code >= 400:
            raise RuntimeError("Trello connection तपासणी अयशस्वी (" + str(response.status_code) + ").")
        return {"success": True, "connector": connector_id, "account": response.json()}
    if item["auth"] in OAUTH and saved.get("access_token"):
        saved = _refresh_access_token(directory, connector_id, saved)
    headers = {"Accept": "application/json"}
    url = item["test_url"]
    if item["auth"] in OAUTH:
        token = saved.get("access_token")
        if not token:
            raise RuntimeError("हा connector अजून authorize केलेला नाही.")
        headers["Authorization"] = "Bearer " + token
        if connector_id == "github":
            headers["Accept"] = "application/vnd.github+json"
        if connector_id == "notion":
            headers["Notion-Version"] = "2022-06-28"
    elif connector_id == "google_maps":
        if not saved.get("api_key"):
            raise RuntimeError("Google Maps API key आवश्यक आहे.")
        url += "&key=" + saved["api_key"]
    elif connector_id == "home_assistant":
        if not saved.get("token"):
            raise RuntimeError("Home Assistant token आवश्यक आहे.")
        url = saved["base_url"].rstrip("/") + item["test_url"]
        headers["Authorization"] = "Bearer " + saved["token"]
    elif connector_id == "whatsapp":
        if not saved.get("access_token") or not saved.get("phone_number_id"):
            raise RuntimeError("WhatsApp access token आणि phone number ID आवश्यक आहेत.")
        url = url.format(phone_number_id=saved["phone_number_id"])
        headers["Authorization"] = "Bearer " + saved["access_token"]
    elif connector_id == "twilio":
        if not saved.get("account_sid") or not saved.get("auth_token"):
            raise RuntimeError("Twilio Account SID आणि Auth Token आवश्यक आहेत.")
        url = url.format(account_sid=saved["account_sid"])
    elif connector_id == "icloud":
        if not saved.get("apple_id") or not saved.get("app_specific_password"):
            raise RuntimeError("Apple ID आणि app-specific password आवश्यक आहे.")
        import base64
        raw = (saved["apple_id"] + ":" + saved["app_specific_password"]).encode()
        headers["Authorization"] = "Basic " + base64.b64encode(raw).decode()
        headers["Depth"] = "0"
    if connector_id == "google_photos":
        response = httpx.post(url, headers=headers, json={"mediaItemsSet": True}, timeout=15)
    elif connector_id == "dropbox":
        response = httpx.post(url, headers=headers, timeout=15)
    elif connector_id == "linear":
        response = httpx.post(url, headers=headers, json={"query": "{ viewer { id name } }"}, timeout=15)
    elif connector_id == "icloud":
        response = httpx.request("PROPFIND", url, headers=headers, timeout=15)
    elif connector_id == "twilio":
        response = httpx.get(url, headers=headers, auth=(saved["account_sid"], saved["auth_token"]), timeout=15)
    else:
        response = httpx.get(url, headers=headers, timeout=15)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Provider ने connection नाकारले."}
    if connector_id in ("facebook_pages", "instagram_business"):
        try:
            accounts = response.json().get("data", [])
            if connector_id == "facebook_pages" and not accounts:
                return {"success": False, "status_code": response.status_code, "detail": "या Facebook खात्याला व्यवस्थापनासाठी Page उपलब्ध नाही."}
            if connector_id == "instagram_business" and not any(x.get("instagram_business_account") for x in accounts):
                return {"success": False, "status_code": response.status_code, "detail": "Facebook Page शी जोडलेले Instagram Professional खाते सापडले नाही."}
        except (ValueError, AttributeError):
            return {"success": False, "status_code": response.status_code, "detail": "Meta कडून अवैध प्रतिसाद."}
    if connector_id == "google_maps":
        try:
            if response.json().get("status") != "OK":
                return {"success": False, "status_code": response.status_code, "detail": "Google Maps API key किंवा API billing तपासा."}
        except (ValueError, AttributeError):
            return {"success": False, "status_code": response.status_code, "detail": "Google Maps कडून अवैध प्रतिसाद."}
    return {"success": True, "status_code": response.status_code}



def _meta_pages(access_token):
    import httpx
    response = httpx.get("https://graph.facebook.com/v21.0/me/accounts",
        params={"fields": "id,name,access_token,instagram_business_account{id,username}"},
        headers={"Authorization": "Bearer " + access_token}, timeout=20)
    if response.status_code >= 400:
        raise RuntimeError("Meta Pages माहिती मिळाली नाही (" + str(response.status_code) + ").")
    payload = response.json()
    pages = payload.get("data", []) if isinstance(payload, dict) else []
    if not isinstance(pages, list):
        raise RuntimeError("Meta Pages प्रतिसाद अवैध आहे.")
    return pages


def send_whatsapp_message(directory, payload):
    import httpx
    saved = _credentials(directory).get("whatsapp", {})
    token, phone_id = saved.get("access_token"), saved.get("phone_number_id")
    recipient = str(payload.get("to", "")).strip()
    message = str(payload.get("text", "")).strip()
    if not token or not phone_id:
        raise RuntimeError("WhatsApp Cloud API आधी configure करा.")
    if not str(phone_id).isdigit():
        raise ValueError("WhatsApp Phone Number ID अवैध आहे.")
    if not recipient or len(recipient) > 32 or recipient.count("+") > 1 or ("+" in recipient and not recipient.startswith("+")) or not recipient.lstrip("+").isdigit():
        raise ValueError("प्राप्तकर्त्याचा फोन क्रमांक country code सहित द्या.")
    if not message or len(message) > 4096:
        raise ValueError("WhatsApp मजकूर 1 ते 4096 अक्षरांचा असावा.")
    response = httpx.post("https://graph.facebook.com/v21.0/" + phone_id + "/messages",
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        json={"messaging_product": "whatsapp", "recipient_type": "individual", "to": recipient,
              "type": "text", "text": {"preview_url": False, "body": message}}, timeout=20)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "WhatsApp ने संदेश नाकारला."}
    data = response.json()
    messages = data.get("messages", []) if isinstance(data, dict) else []
    return {"success": bool(messages), "status_code": response.status_code,
            "message_id": messages[0].get("id") if messages and isinstance(messages[0], dict) else None}




def read_google_sheet(directory, payload):
    """Read a bounded A1 range from an authorized Google spreadsheet."""
    import re
    import httpx
    token = _credentials(directory).get("google_sheets", {}).get("access_token")
    if not token:
        raise RuntimeError("Google Sheets खाते आधी authorize करा.")
    spreadsheet_id = str(payload.get("spreadsheet_id", "")).strip()
    cell_range = str(payload.get("range", "A1:Z50")).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,200}", spreadsheet_id):
        raise ValueError("Google Spreadsheet ID अवैध आहे.")
    if not cell_range or len(cell_range) > 120 or not re.fullmatch(r"[A-Za-z0-9_ '!:$-]+", cell_range):
        raise ValueError("Sheet range अवैध आहे.")
    from urllib.parse import quote
    url = "https://sheets.googleapis.com/v4/spreadsheets/" + spreadsheet_id + "/values/" + quote(cell_range, safe="!:
    """Send one user-composed plain-text email through the authorized Gmail account."""
    import base64
    import re
    import httpx
    from email.message import EmailMessage

    access_token = _credentials(directory).get("google_gmail", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Gmail खाते आधी authorize करा.")

    recipient = str(payload.get("to", "")).strip()
    subject = str(payload.get("subject", "")).strip()
    body = str(payload.get("body", "")).strip()
    if not recipient or len(recipient) > 254 or not re.fullmatch(r"[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+", recipient):
        raise ValueError("वैध प्राप्तकर्ता ईमेल पत्ता आवश्यक आहे.")
    if not subject or len(subject) > 200 or "\r" in subject or "\n" in subject:
        raise ValueError("ईमेल विषय 1 ते 200 अक्षरांचा असावा; नवीन ओळ वापरू नका.")
    if not body or len(body) > 20000:
        raise ValueError("ईमेल मजकूर 1 ते 20000 अक्षरांचा असावा.")

    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")
    response = httpx.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json={"raw": raw}, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Gmail ने ईमेल पाठवण्याची विनंती नाकारली. खाते परवानग्या तपासा."}
    result = response.json()
    return {"success": bool(result.get("id")), "status_code": response.status_code,
            "message_id": result.get("id")}



def create_google_calendar_event(directory, payload):
    """Create a single event in the user's primary Google Calendar."""
    import httpx
    from datetime import datetime

    access_token = _credentials(directory).get("google_calendar", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Calendar खाते आधी authorize करा.")

    summary = str(payload.get("summary", "")).strip()
    description = str(payload.get("description", "")).strip()
    start = str(payload.get("start", "")).strip()
    end = str(payload.get("end", "")).strip()
    if not summary or len(summary) > 200:
        raise ValueError("कार्यक्रमाचे नाव 1 ते 200 अक्षरांचे असावे.")
    if len(description) > 8000:
        raise ValueError("वर्णन 8000 अक्षरांपेक्षा मोठे नसावे.")
    try:
        start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Start आणि End वेळ ISO 8601 timezone सहित द्या.")
    if start_dt.tzinfo is None or end_dt.tzinfo is None or end_dt <= start_dt:
        raise ValueError("वेळ timezone सहित असावी आणि End वेळ Start नंतरची असावी.")

    event = {"summary": summary, "start": {"dateTime": start}, "end": {"dateTime": end}}
    if description:
        event["description"] = description
    response = httpx.post(
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json=event, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Calendar ने कार्यक्रम तयार करण्याची विनंती नाकारली."}
    result = response.json()
    return {"success": bool(result.get("id")), "status_code": response.status_code,
            "event_id": result.get("id"), "html_link": result.get("htmlLink")}


def geocode_google_maps_address(directory, payload):
    """Resolve one user-entered address with the Google Geocoding API."""
    import httpx
    saved = _credentials(directory).get("google_maps", {})
    api_key = saved.get("api_key")
    if not api_key:
        raise RuntimeError("Google Maps API key आधी जतन करा.")
    address = str(payload.get("address", "")).strip()
    if not address or len(address) > 500:
        raise ValueError("पत्ता 1 ते 500 अक्षरांचा असावा.")
    response = httpx.get(
        "https://maps.googleapis.com/maps/api/geocode/json",
        params={"address": address, "key": api_key},
        headers={"Accept": "application/json"},
        timeout=20,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Maps पत्ता शोधू शकले नाही."}
    try:
        data = response.json()
    except ValueError:
        return {"success": False, "status_code": 502,
                "detail": "Google Maps कडून अवैध प्रतिसाद मिळाला."}
    status = data.get("status") if isinstance(data, dict) else None
    if status == "ZERO_RESULTS":
        return {"success": False, "status_code": 404, "detail": "हा पत्ता सापडला नाही."}
    if status != "OK" or not data.get("results"):
        return {"success": False, "status_code": 502,
                "detail": "Google Maps API key, Geocoding API आणि billing तपासा."}
    result = data["results"][0]
    location = result.get("geometry", {}).get("location", {})
    try:
        latitude, longitude = float(location["lat"]), float(location["lng"])
    except (KeyError, TypeError, ValueError):
        return {"success": False, "status_code": 502,
                "detail": "Google Maps स्थान निर्देशांक अवैध आहेत."}
    return {"success": True, "formatted_address": result.get("formatted_address", address),
            "latitude": latitude, "longitude": longitude, "place_id": result.get("place_id"),
            "maps_url": "https://www.google.com/maps/search/?api=1&query=" +
                        str(latitude) + "," + str(longitude)}


def list_google_contacts(directory, page_size=100):
    """List a bounded page of contacts from the authorized Google People API account."""
    import httpx
    access_token = _credentials(directory).get("google_contacts", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Contacts खाते आधी authorize करा.")
    try:
        limit = int(page_size)
    except (TypeError, ValueError):
        raise ValueError("Contacts page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 contacts मागवा.")
    response = httpx.get(
        "https://people.googleapis.com/v1/people/me/connections",
        headers={"Authorization": "Bearer " + access_token},
        params={"pageSize": limit, "personFields": "names,emailAddresses,phoneNumbers,organizations"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Contacts कडून संपर्क यादी मिळाली नाही."}
    payload = response.json()
    contacts = []
    for person in payload.get("connections", []):
        if not isinstance(person, dict):
            continue
        names = person.get("names") or []
        emails = person.get("emailAddresses") or []
        phones = person.get("phoneNumbers") or []
        organizations = person.get("organizations") or []
        contacts.append({
            "resourceName": person.get("resourceName"),
            "name": next((item.get("displayName") for item in names if isinstance(item, dict) and item.get("displayName")), ""),
            "emails": [item.get("value") for item in emails if isinstance(item, dict) and item.get("value")][:5],
            "phones": [item.get("value") for item in phones if isinstance(item, dict) and item.get("value")][:5],
            "organization": next((item.get("name") for item in organizations if isinstance(item, dict) and item.get("name")), ""),
        })
    return {"success": True, "contacts": contacts, "nextPageToken": payload.get("nextPageToken")}



def list_google_drive_files(directory):
    """List a bounded set of non-trashed files visible to the authorized Drive app."""
    import httpx
    access_token = _credentials(directory).get("google_drive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    response = httpx.get(
        "https://www.googleapis.com/drive/v3/files",
        headers={"Authorization": "Bearer " + access_token},
        params={"pageSize": 20, "orderBy": "modifiedTime desc", "q": "trashed = false",
                "fields": "files(id,name,mimeType,modifiedTime,webViewLink)"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Drive कडून फाइल यादी मिळाली नाही."}
    files = response.json().get("files", [])
    return {"success": True, "files": [
        {key: item.get(key) for key in ("id", "name", "mimeType", "modifiedTime", "webViewLink")}
        for item in files if isinstance(item, dict) and item.get("id")
    ]}


def create_google_drive_text_file(directory, payload):
    """Create a user-requested plain-text file in the authorized user's Drive."""
    import httpx
    import uuid
    access_token = _credentials(directory).get("google_drive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    name = str(payload.get("name", "")).strip()
    content = str(payload.get("content", ""))
    if not name or len(name) > 180 or any(ch in name for ch in ("/", "\\\\", "\r", "\n")):
        raise ValueError("फाइलचे वैध नाव (1 ते 180 अक्षरे) आवश्यक आहे.")
    if not content or len(content.encode("utf-8")) > 1_000_000:
        raise ValueError("फाइल मजकूर 1 ते 1,000,000 bytes असावा.")
    boundary = "shivam_" + uuid.uuid4().hex
    metadata = json.dumps({"name": name, "mimeType": "text/plain"}, ensure_ascii=False)
    body = (
        "--" + boundary + "\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" +
        metadata + "\r\n--" + boundary +
        "\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n" +
        content + "\r\n--" + boundary + "--"
    ).encode("utf-8")
    response = httpx.post(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name,mimeType,webViewLink",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "multipart/related; boundary=" + boundary},
        content=body, timeout=30,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Drive मध्ये फाइल तयार झाली नाही."}
    result = response.json()
    return {"success": bool(result.get("id")), "file": {
        key: result.get(key) for key in ("id", "name", "mimeType", "webViewLink")
    }}


def publish_facebook_post(directory, payload):
    import httpx
    access_token = _credentials(directory).get("facebook_pages", {}).get("access_token")
    page_id = str(payload.get("page_id", "")).strip()
    message = str(payload.get("message", "")).strip()
    if not access_token:
        raise RuntimeError("Facebook Page आधी authorize करा.")
    if not page_id.isdigit() or not message or len(message) > 63206:
        raise ValueError("Facebook Page ID आणि 1 ते 63206 अक्षरांचा मजकूर आवश्यक आहे.")
    page = next((p for p in _meta_pages(access_token) if str(p.get("id")) == page_id), None)
    if not page or not page.get("access_token"):
        raise ValueError("या Facebook खात्यात निवडलेला Page किंवा publish परवानगी उपलब्ध नाही.")
    response = httpx.post("https://graph.facebook.com/v21.0/" + page_id + "/feed",
        headers={"Authorization": "Bearer " + page["access_token"]}, data={"message": message}, timeout=20)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Facebook ने पोस्ट नाकारली."}
    return {"success": True, "status_code": response.status_code, "post_id": response.json().get("id")}


def publish_instagram_image(directory, payload):
    import httpx
    access_token = _credentials(directory).get("instagram_business", {}).get("access_token")
    page_id = str(payload.get("page_id", "")).strip()
    image_url = str(payload.get("image_url", "")).strip()
    caption = str(payload.get("caption", "")).strip()
    if not access_token:
        raise RuntimeError("Instagram Professional खाते आधी authorize करा.")
    parsed_image_url = urlsplit(image_url)
    if not page_id.isdigit() or parsed_image_url.scheme != "https" or not parsed_image_url.hostname or parsed_image_url.username or parsed_image_url.password or len(image_url) > 4096:
        raise ValueError("Facebook Page ID आणि सार्वजनिक HTTPS image URL आवश्यक आहे.")
    if len(caption) > 2200:
        raise ValueError("Instagram caption 2200 अक्षरांपेक्षा मोठे असू नये.")
    page = next((p for p in _meta_pages(access_token) if str(p.get("id")) == page_id), None)
    account = page.get("instagram_business_account") if page else None
    page_token = page.get("access_token") if page else None
    if not account or not account.get("id") or not page_token:
        raise ValueError("या Facebook Page शी जोडलेले Instagram Professional खाते उपलब्ध नाही.")
    headers = {"Authorization": "Bearer " + page_token}
    base = "https://graph.facebook.com/v21.0/" + str(account["id"])
    created = httpx.post(base + "/media", headers=headers, data={"image_url": image_url, "caption": caption}, timeout=30)
    if created.status_code >= 400 or not created.json().get("id"):
        return {"success": False, "status_code": created.status_code, "detail": "Instagram media container तयार झाले नाही."}
    published = httpx.post(base + "/media_publish", headers=headers, data={"creation_id": created.json()["id"]}, timeout=30)
    if published.status_code >= 400:
        return {"success": False, "status_code": published.status_code, "detail": "Instagram पोस्ट प्रकाशित झाली नाही."}
    return {"success": True, "status_code": published.status_code, "media_id": published.json().get("id")}

def handle_request(handler, method, directory):
    route = urlsplit(handler.path).path
    prefix = "/v1/connectors"
    if route == prefix and method == "GET":
        handler.send_json(200, {"connectors": catalog(directory)})
        return True
    if not route.startswith(prefix + "/"):
        return False
    parts = route[len(prefix) + 1:].split("/")
    if not parts or parts[0] not in CONNECTORS:
        handler.send_json(404, {"detail": "Connector not found"})
        return True
    connector_id = parts[0]
    action = parts[1] if len(parts) > 1 else "status"
    try:
        if action == "status" and method == "GET":
            handler.send_json(200, status(directory, connector_id))
        elif action == "oauth/start" and method == "POST":
            body = _body(handler)
            handler.send_json(200, {"authorization_url": begin_oauth(directory, connector_id, body.get("redirect_uri", ""))})
        elif action == "oauth/callback" and method == "GET":
            query = parse_qs(urlsplit(handler.path).query)
            if connector_id == "trello":
                result = finish_trello_oauth(directory, query.get("oauth_token", [""])[0], query.get("oauth_verifier", [""])[0])
            else:
                result = finish_oauth(directory, query.get("code", [""])[0], query.get("state", [""])[0])
            handler.send_json(200, result)
        elif action == "credentials" and method == "POST":
            handler.send_json(200, save_credentials(directory, connector_id, _body(handler)))
        elif action == "disconnect" and method == "POST":
            handler.send_json(200, disconnect(directory, connector_id))
        elif action == "test" and method == "POST":
            handler.send_json(200, test_connection(directory, connector_id))
        elif action == "geocode" and method == "POST" and connector_id == "google_maps":
            result = geocode_google_maps_address(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "values" and method == "GET" and connector_id == "google_sheets":
            query = parse_qs(urlsplit(handler.path).query)
            result = read_google_sheet(directory, {"spreadsheet_id": query.get("spreadsheet_id", [""])[0], "range": query.get("range", ["A1:Z50"])[0]})
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "append" and method == "POST" and connector_id == "google_sheets":
            result = append_google_sheet_rows(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "send" and method == "POST" and connector_id == "zapier_webhook":
            result = send_zapier_webhook(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "contacts" and method == "GET" and connector_id == "google_contacts":
            result = list_google_contacts(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "google_drive":
            result = list_google_drive_files(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "upload" and method == "POST" and connector_id == "google_drive":
            result = create_google_drive_text_file(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "create" and method == "POST" and connector_id == "google_calendar":
            result = create_google_calendar_event(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "send" and method == "POST" and connector_id == "google_gmail":
            result = send_gmail_message(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "send" and method == "POST" and connector_id == "whatsapp":
            result = send_whatsapp_message(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "publish" and method == "POST" and connector_id == "facebook_pages":
            result = publish_facebook_post(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "publish" and method == "POST" and connector_id == "instagram_business":
            result = publish_instagram_image(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        else:
            handler.send_json(405, {"detail": "Method not allowed"})
        return True
    except (ValueError, json.JSONDecodeError) as exc:
        handler.send_json(400, {"detail": str(exc)})
        return True
    except RuntimeError as exc:
        handler.send_json(503, {"detail": str(exc)})
        return True
    except Exception:
        handler.send_json(502, {"detail": "Connector provider request failed; credentials were not returned."})
        return True


def _body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0 or length > 16384:
        raise ValueError("Request body size invalid.")
    value = json.loads(handler.rfile.read(length).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Request body must be an object.")
    return value
")
    response = httpx.get(url, headers={"Authorization": "Bearer " + token},
                         params={"valueRenderOption": "FORMATTED_VALUE"}, timeout=20)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Google Sheets range वाचता आला नाही."}
    data = response.json()
    values = data.get("values", []) if isinstance(data, dict) else []
    return {"success": True, "range": data.get("range", cell_range), "values": values[:100]}


def append_google_sheet_rows(directory, payload):
    """Append user-confirmed bounded rows to a Google spreadsheet."""
    import re
    import httpx
    token = _credentials(directory).get("google_sheets", {}).get("access_token")
    if not token:
        raise RuntimeError("Google Sheets खाते आधी authorize करा.")
    spreadsheet_id = str(payload.get("spreadsheet_id", "")).strip()
    cell_range = str(payload.get("range", "A1")).strip()
    rows = payload.get("values")
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,200}", spreadsheet_id):
        raise ValueError("Google Spreadsheet ID अवैध आहे.")
    if not cell_range or len(cell_range) > 120 or not re.fullmatch(r"[A-Za-z0-9_ '!:$-]+", cell_range):
        raise ValueError("Sheet range अवैध आहे.")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100 or any(
        not isinstance(row, list) or not 1 <= len(row) <= 50 or any(
            not isinstance(value, (str, int, float, bool)) and value is not None for value in row
        ) for row in rows
    ):
        raise ValueError("1 ते 100 वैध rows द्या; प्रत्येक row मध्ये 1 ते 50 cells असावेत.")
    from urllib.parse import quote
    url = "https://sheets.googleapis.com/v4/spreadsheets/" + spreadsheet_id + "/values/" + quote(cell_range, safe="!:
    """Send one user-composed plain-text email through the authorized Gmail account."""
    import base64
    import re
    import httpx
    from email.message import EmailMessage

    access_token = _credentials(directory).get("google_gmail", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Gmail खाते आधी authorize करा.")

    recipient = str(payload.get("to", "")).strip()
    subject = str(payload.get("subject", "")).strip()
    body = str(payload.get("body", "")).strip()
    if not recipient or len(recipient) > 254 or not re.fullmatch(r"[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+", recipient):
        raise ValueError("वैध प्राप्तकर्ता ईमेल पत्ता आवश्यक आहे.")
    if not subject or len(subject) > 200 or "\r" in subject or "\n" in subject:
        raise ValueError("ईमेल विषय 1 ते 200 अक्षरांचा असावा; नवीन ओळ वापरू नका.")
    if not body or len(body) > 20000:
        raise ValueError("ईमेल मजकूर 1 ते 20000 अक्षरांचा असावा.")

    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")
    response = httpx.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json={"raw": raw}, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Gmail ने ईमेल पाठवण्याची विनंती नाकारली. खाते परवानग्या तपासा."}
    result = response.json()
    return {"success": bool(result.get("id")), "status_code": response.status_code,
            "message_id": result.get("id")}



def create_google_calendar_event(directory, payload):
    """Create a single event in the user's primary Google Calendar."""
    import httpx
    from datetime import datetime

    access_token = _credentials(directory).get("google_calendar", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Calendar खाते आधी authorize करा.")

    summary = str(payload.get("summary", "")).strip()
    description = str(payload.get("description", "")).strip()
    start = str(payload.get("start", "")).strip()
    end = str(payload.get("end", "")).strip()
    if not summary or len(summary) > 200:
        raise ValueError("कार्यक्रमाचे नाव 1 ते 200 अक्षरांचे असावे.")
    if len(description) > 8000:
        raise ValueError("वर्णन 8000 अक्षरांपेक्षा मोठे नसावे.")
    try:
        start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Start आणि End वेळ ISO 8601 timezone सहित द्या.")
    if start_dt.tzinfo is None or end_dt.tzinfo is None or end_dt <= start_dt:
        raise ValueError("वेळ timezone सहित असावी आणि End वेळ Start नंतरची असावी.")

    event = {"summary": summary, "start": {"dateTime": start}, "end": {"dateTime": end}}
    if description:
        event["description"] = description
    response = httpx.post(
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json=event, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Calendar ने कार्यक्रम तयार करण्याची विनंती नाकारली."}
    result = response.json()
    return {"success": bool(result.get("id")), "status_code": response.status_code,
            "event_id": result.get("id"), "html_link": result.get("htmlLink")}


def geocode_google_maps_address(directory, payload):
    """Resolve one user-entered address with the Google Geocoding API."""
    import httpx
    saved = _credentials(directory).get("google_maps", {})
    api_key = saved.get("api_key")
    if not api_key:
        raise RuntimeError("Google Maps API key आधी जतन करा.")
    address = str(payload.get("address", "")).strip()
    if not address or len(address) > 500:
        raise ValueError("पत्ता 1 ते 500 अक्षरांचा असावा.")
    response = httpx.get(
        "https://maps.googleapis.com/maps/api/geocode/json",
        params={"address": address, "key": api_key},
        headers={"Accept": "application/json"},
        timeout=20,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Maps पत्ता शोधू शकले नाही."}
    try:
        data = response.json()
    except ValueError:
        return {"success": False, "status_code": 502,
                "detail": "Google Maps कडून अवैध प्रतिसाद मिळाला."}
    status = data.get("status") if isinstance(data, dict) else None
    if status == "ZERO_RESULTS":
        return {"success": False, "status_code": 404, "detail": "हा पत्ता सापडला नाही."}
    if status != "OK" or not data.get("results"):
        return {"success": False, "status_code": 502,
                "detail": "Google Maps API key, Geocoding API आणि billing तपासा."}
    result = data["results"][0]
    location = result.get("geometry", {}).get("location", {})
    try:
        latitude, longitude = float(location["lat"]), float(location["lng"])
    except (KeyError, TypeError, ValueError):
        return {"success": False, "status_code": 502,
                "detail": "Google Maps स्थान निर्देशांक अवैध आहेत."}
    return {"success": True, "formatted_address": result.get("formatted_address", address),
            "latitude": latitude, "longitude": longitude, "place_id": result.get("place_id"),
            "maps_url": "https://www.google.com/maps/search/?api=1&query=" +
                        str(latitude) + "," + str(longitude)}


def list_google_contacts(directory, page_size=100):
    """List a bounded page of contacts from the authorized Google People API account."""
    import httpx
    access_token = _credentials(directory).get("google_contacts", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Contacts खाते आधी authorize करा.")
    try:
        limit = int(page_size)
    except (TypeError, ValueError):
        raise ValueError("Contacts page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 contacts मागवा.")
    response = httpx.get(
        "https://people.googleapis.com/v1/people/me/connections",
        headers={"Authorization": "Bearer " + access_token},
        params={"pageSize": limit, "personFields": "names,emailAddresses,phoneNumbers,organizations"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Contacts कडून संपर्क यादी मिळाली नाही."}
    payload = response.json()
    contacts = []
    for person in payload.get("connections", []):
        if not isinstance(person, dict):
            continue
        names = person.get("names") or []
        emails = person.get("emailAddresses") or []
        phones = person.get("phoneNumbers") or []
        organizations = person.get("organizations") or []
        contacts.append({
            "resourceName": person.get("resourceName"),
            "name": next((item.get("displayName") for item in names if isinstance(item, dict) and item.get("displayName")), ""),
            "emails": [item.get("value") for item in emails if isinstance(item, dict) and item.get("value")][:5],
            "phones": [item.get("value") for item in phones if isinstance(item, dict) and item.get("value")][:5],
            "organization": next((item.get("name") for item in organizations if isinstance(item, dict) and item.get("name")), ""),
        })
    return {"success": True, "contacts": contacts, "nextPageToken": payload.get("nextPageToken")}



def list_google_drive_files(directory):
    """List a bounded set of non-trashed files visible to the authorized Drive app."""
    import httpx
    access_token = _credentials(directory).get("google_drive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    response = httpx.get(
        "https://www.googleapis.com/drive/v3/files",
        headers={"Authorization": "Bearer " + access_token},
        params={"pageSize": 20, "orderBy": "modifiedTime desc", "q": "trashed = false",
                "fields": "files(id,name,mimeType,modifiedTime,webViewLink)"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Drive कडून फाइल यादी मिळाली नाही."}
    files = response.json().get("files", [])
    return {"success": True, "files": [
        {key: item.get(key) for key in ("id", "name", "mimeType", "modifiedTime", "webViewLink")}
        for item in files if isinstance(item, dict) and item.get("id")
    ]}


def create_google_drive_text_file(directory, payload):
    """Create a user-requested plain-text file in the authorized user's Drive."""
    import httpx
    import uuid
    access_token = _credentials(directory).get("google_drive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    name = str(payload.get("name", "")).strip()
    content = str(payload.get("content", ""))
    if not name or len(name) > 180 or any(ch in name for ch in ("/", "\\\\", "\r", "\n")):
        raise ValueError("फाइलचे वैध नाव (1 ते 180 अक्षरे) आवश्यक आहे.")
    if not content or len(content.encode("utf-8")) > 1_000_000:
        raise ValueError("फाइल मजकूर 1 ते 1,000,000 bytes असावा.")
    boundary = "shivam_" + uuid.uuid4().hex
    metadata = json.dumps({"name": name, "mimeType": "text/plain"}, ensure_ascii=False)
    body = (
        "--" + boundary + "\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" +
        metadata + "\r\n--" + boundary +
        "\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n" +
        content + "\r\n--" + boundary + "--"
    ).encode("utf-8")
    response = httpx.post(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name,mimeType,webViewLink",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "multipart/related; boundary=" + boundary},
        content=body, timeout=30,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Drive मध्ये फाइल तयार झाली नाही."}
    result = response.json()
    return {"success": bool(result.get("id")), "file": {
        key: result.get(key) for key in ("id", "name", "mimeType", "webViewLink")
    }}


def publish_facebook_post(directory, payload):
    import httpx
    access_token = _credentials(directory).get("facebook_pages", {}).get("access_token")
    page_id = str(payload.get("page_id", "")).strip()
    message = str(payload.get("message", "")).strip()
    if not access_token:
        raise RuntimeError("Facebook Page आधी authorize करा.")
    if not page_id.isdigit() or not message or len(message) > 63206:
        raise ValueError("Facebook Page ID आणि 1 ते 63206 अक्षरांचा मजकूर आवश्यक आहे.")
    page = next((p for p in _meta_pages(access_token) if str(p.get("id")) == page_id), None)
    if not page or not page.get("access_token"):
        raise ValueError("या Facebook खात्यात निवडलेला Page किंवा publish परवानगी उपलब्ध नाही.")
    response = httpx.post("https://graph.facebook.com/v21.0/" + page_id + "/feed",
        headers={"Authorization": "Bearer " + page["access_token"]}, data={"message": message}, timeout=20)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Facebook ने पोस्ट नाकारली."}
    return {"success": True, "status_code": response.status_code, "post_id": response.json().get("id")}


def publish_instagram_image(directory, payload):
    import httpx
    access_token = _credentials(directory).get("instagram_business", {}).get("access_token")
    page_id = str(payload.get("page_id", "")).strip()
    image_url = str(payload.get("image_url", "")).strip()
    caption = str(payload.get("caption", "")).strip()
    if not access_token:
        raise RuntimeError("Instagram Professional खाते आधी authorize करा.")
    parsed_image_url = urlsplit(image_url)
    if not page_id.isdigit() or parsed_image_url.scheme != "https" or not parsed_image_url.hostname or parsed_image_url.username or parsed_image_url.password or len(image_url) > 4096:
        raise ValueError("Facebook Page ID आणि सार्वजनिक HTTPS image URL आवश्यक आहे.")
    if len(caption) > 2200:
        raise ValueError("Instagram caption 2200 अक्षरांपेक्षा मोठे असू नये.")
    page = next((p for p in _meta_pages(access_token) if str(p.get("id")) == page_id), None)
    account = page.get("instagram_business_account") if page else None
    page_token = page.get("access_token") if page else None
    if not account or not account.get("id") or not page_token:
        raise ValueError("या Facebook Page शी जोडलेले Instagram Professional खाते उपलब्ध नाही.")
    headers = {"Authorization": "Bearer " + page_token}
    base = "https://graph.facebook.com/v21.0/" + str(account["id"])
    created = httpx.post(base + "/media", headers=headers, data={"image_url": image_url, "caption": caption}, timeout=30)
    if created.status_code >= 400 or not created.json().get("id"):
        return {"success": False, "status_code": created.status_code, "detail": "Instagram media container तयार झाले नाही."}
    published = httpx.post(base + "/media_publish", headers=headers, data={"creation_id": created.json()["id"]}, timeout=30)
    if published.status_code >= 400:
        return {"success": False, "status_code": published.status_code, "detail": "Instagram पोस्ट प्रकाशित झाली नाही."}
    return {"success": True, "status_code": published.status_code, "media_id": published.json().get("id")}

def handle_request(handler, method, directory):
    route = urlsplit(handler.path).path
    prefix = "/v1/connectors"
    if route == prefix and method == "GET":
        handler.send_json(200, {"connectors": catalog(directory)})
        return True
    if not route.startswith(prefix + "/"):
        return False
    parts = route[len(prefix) + 1:].split("/")
    if not parts or parts[0] not in CONNECTORS:
        handler.send_json(404, {"detail": "Connector not found"})
        return True
    connector_id = parts[0]
    action = parts[1] if len(parts) > 1 else "status"
    try:
        if action == "status" and method == "GET":
            handler.send_json(200, status(directory, connector_id))
        elif action == "oauth/start" and method == "POST":
            body = _body(handler)
            handler.send_json(200, {"authorization_url": begin_oauth(directory, connector_id, body.get("redirect_uri", ""))})
        elif action == "oauth/callback" and method == "GET":
            query = parse_qs(urlsplit(handler.path).query)
            if connector_id == "trello":
                result = finish_trello_oauth(directory, query.get("oauth_token", [""])[0], query.get("oauth_verifier", [""])[0])
            else:
                result = finish_oauth(directory, query.get("code", [""])[0], query.get("state", [""])[0])
            handler.send_json(200, result)
        elif action == "credentials" and method == "POST":
            handler.send_json(200, save_credentials(directory, connector_id, _body(handler)))
        elif action == "disconnect" and method == "POST":
            handler.send_json(200, disconnect(directory, connector_id))
        elif action == "test" and method == "POST":
            handler.send_json(200, test_connection(directory, connector_id))
        elif action == "geocode" and method == "POST" and connector_id == "google_maps":
            result = geocode_google_maps_address(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "contacts" and method == "GET" and connector_id == "google_contacts":
            result = list_google_contacts(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "google_drive":
            result = list_google_drive_files(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "upload" and method == "POST" and connector_id == "google_drive":
            result = create_google_drive_text_file(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "create" and method == "POST" and connector_id == "google_calendar":
            result = create_google_calendar_event(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "send" and method == "POST" and connector_id == "google_gmail":
            result = send_gmail_message(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "send" and method == "POST" and connector_id == "whatsapp":
            result = send_whatsapp_message(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "publish" and method == "POST" and connector_id == "facebook_pages":
            result = publish_facebook_post(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "publish" and method == "POST" and connector_id == "instagram_business":
            result = publish_instagram_image(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        else:
            handler.send_json(405, {"detail": "Method not allowed"})
        return True
    except (ValueError, json.JSONDecodeError) as exc:
        handler.send_json(400, {"detail": str(exc)})
        return True
    except RuntimeError as exc:
        handler.send_json(503, {"detail": str(exc)})
        return True
    except Exception:
        handler.send_json(502, {"detail": "Connector provider request failed; credentials were not returned."})
        return True


def _body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0 or length > 16384:
        raise ValueError("Request body size invalid.")
    value = json.loads(handler.rfile.read(length).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Request body must be an object.")
    return value
") + ":append"
    response = httpx.post(url, headers={"Authorization": "Bearer " + token},
                          params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
                          json={"values": rows}, timeout=25)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Google Sheets मध्ये rows जोडता आल्या नाहीत."}
    data = response.json()
    return {"success": True, "updated_range": data.get("updates", {}).get("updatedRange", "")}


def send_zapier_webhook(directory, payload):
    """Send one explicit user-approved JSON payload to a configured Zapier hook."""
    import httpx
    saved = _credentials(directory).get("zapier_webhook", {})
    url = saved.get("webhook_url", "")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != "hooks.zapier.com" or not parsed.path.startswith("/hooks/catch/"):
        raise RuntimeError("Zapier Webhook URL आधी configure करा.")
    if not isinstance(payload, dict) or not payload or len(json.dumps(payload, ensure_ascii=False)) > 12000:
        raise ValueError("Zapier साठी 1 ते 12000 अक्षरांचा JSON object द्या.")
    response = httpx.post(url, json=payload, timeout=20)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Zapier Webhook ने विनंती नाकारली."}
    return {"success": True, "status_code": response.status_code, "detail": "Zapier Webhook ने payload स्वीकारला."}

def send_gmail_message(directory, payload):
    """Send one user-composed plain-text email through the authorized Gmail account."""
    import base64
    import re
    import httpx
    from email.message import EmailMessage

    access_token = _credentials(directory).get("google_gmail", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Gmail खाते आधी authorize करा.")

    recipient = str(payload.get("to", "")).strip()
    subject = str(payload.get("subject", "")).strip()
    body = str(payload.get("body", "")).strip()
    if not recipient or len(recipient) > 254 or not re.fullmatch(r"[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+", recipient):
        raise ValueError("वैध प्राप्तकर्ता ईमेल पत्ता आवश्यक आहे.")
    if not subject or len(subject) > 200 or "\r" in subject or "\n" in subject:
        raise ValueError("ईमेल विषय 1 ते 200 अक्षरांचा असावा; नवीन ओळ वापरू नका.")
    if not body or len(body) > 20000:
        raise ValueError("ईमेल मजकूर 1 ते 20000 अक्षरांचा असावा.")

    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")
    response = httpx.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json={"raw": raw}, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Gmail ने ईमेल पाठवण्याची विनंती नाकारली. खाते परवानग्या तपासा."}
    result = response.json()
    return {"success": bool(result.get("id")), "status_code": response.status_code,
            "message_id": result.get("id")}



def create_google_calendar_event(directory, payload):
    """Create a single event in the user's primary Google Calendar."""
    import httpx
    from datetime import datetime

    access_token = _credentials(directory).get("google_calendar", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Calendar खाते आधी authorize करा.")

    summary = str(payload.get("summary", "")).strip()
    description = str(payload.get("description", "")).strip()
    start = str(payload.get("start", "")).strip()
    end = str(payload.get("end", "")).strip()
    if not summary or len(summary) > 200:
        raise ValueError("कार्यक्रमाचे नाव 1 ते 200 अक्षरांचे असावे.")
    if len(description) > 8000:
        raise ValueError("वर्णन 8000 अक्षरांपेक्षा मोठे नसावे.")
    try:
        start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Start आणि End वेळ ISO 8601 timezone सहित द्या.")
    if start_dt.tzinfo is None or end_dt.tzinfo is None or end_dt <= start_dt:
        raise ValueError("वेळ timezone सहित असावी आणि End वेळ Start नंतरची असावी.")

    event = {"summary": summary, "start": {"dateTime": start}, "end": {"dateTime": end}}
    if description:
        event["description"] = description
    response = httpx.post(
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json=event, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Calendar ने कार्यक्रम तयार करण्याची विनंती नाकारली."}
    result = response.json()
    return {"success": bool(result.get("id")), "status_code": response.status_code,
            "event_id": result.get("id"), "html_link": result.get("htmlLink")}


def geocode_google_maps_address(directory, payload):
    """Resolve one user-entered address with the Google Geocoding API."""
    import httpx
    saved = _credentials(directory).get("google_maps", {})
    api_key = saved.get("api_key")
    if not api_key:
        raise RuntimeError("Google Maps API key आधी जतन करा.")
    address = str(payload.get("address", "")).strip()
    if not address or len(address) > 500:
        raise ValueError("पत्ता 1 ते 500 अक्षरांचा असावा.")
    response = httpx.get(
        "https://maps.googleapis.com/maps/api/geocode/json",
        params={"address": address, "key": api_key},
        headers={"Accept": "application/json"},
        timeout=20,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Maps पत्ता शोधू शकले नाही."}
    try:
        data = response.json()
    except ValueError:
        return {"success": False, "status_code": 502,
                "detail": "Google Maps कडून अवैध प्रतिसाद मिळाला."}
    status = data.get("status") if isinstance(data, dict) else None
    if status == "ZERO_RESULTS":
        return {"success": False, "status_code": 404, "detail": "हा पत्ता सापडला नाही."}
    if status != "OK" or not data.get("results"):
        return {"success": False, "status_code": 502,
                "detail": "Google Maps API key, Geocoding API आणि billing तपासा."}
    result = data["results"][0]
    location = result.get("geometry", {}).get("location", {})
    try:
        latitude, longitude = float(location["lat"]), float(location["lng"])
    except (KeyError, TypeError, ValueError):
        return {"success": False, "status_code": 502,
                "detail": "Google Maps स्थान निर्देशांक अवैध आहेत."}
    return {"success": True, "formatted_address": result.get("formatted_address", address),
            "latitude": latitude, "longitude": longitude, "place_id": result.get("place_id"),
            "maps_url": "https://www.google.com/maps/search/?api=1&query=" +
                        str(latitude) + "," + str(longitude)}


def list_google_contacts(directory, page_size=100):
    """List a bounded page of contacts from the authorized Google People API account."""
    import httpx
    access_token = _credentials(directory).get("google_contacts", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Contacts खाते आधी authorize करा.")
    try:
        limit = int(page_size)
    except (TypeError, ValueError):
        raise ValueError("Contacts page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 contacts मागवा.")
    response = httpx.get(
        "https://people.googleapis.com/v1/people/me/connections",
        headers={"Authorization": "Bearer " + access_token},
        params={"pageSize": limit, "personFields": "names,emailAddresses,phoneNumbers,organizations"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Contacts कडून संपर्क यादी मिळाली नाही."}
    payload = response.json()
    contacts = []
    for person in payload.get("connections", []):
        if not isinstance(person, dict):
            continue
        names = person.get("names") or []
        emails = person.get("emailAddresses") or []
        phones = person.get("phoneNumbers") or []
        organizations = person.get("organizations") or []
        contacts.append({
            "resourceName": person.get("resourceName"),
            "name": next((item.get("displayName") for item in names if isinstance(item, dict) and item.get("displayName")), ""),
            "emails": [item.get("value") for item in emails if isinstance(item, dict) and item.get("value")][:5],
            "phones": [item.get("value") for item in phones if isinstance(item, dict) and item.get("value")][:5],
            "organization": next((item.get("name") for item in organizations if isinstance(item, dict) and item.get("name")), ""),
        })
    return {"success": True, "contacts": contacts, "nextPageToken": payload.get("nextPageToken")}



def list_google_drive_files(directory):
    """List a bounded set of non-trashed files visible to the authorized Drive app."""
    import httpx
    access_token = _credentials(directory).get("google_drive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    response = httpx.get(
        "https://www.googleapis.com/drive/v3/files",
        headers={"Authorization": "Bearer " + access_token},
        params={"pageSize": 20, "orderBy": "modifiedTime desc", "q": "trashed = false",
                "fields": "files(id,name,mimeType,modifiedTime,webViewLink)"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Drive कडून फाइल यादी मिळाली नाही."}
    files = response.json().get("files", [])
    return {"success": True, "files": [
        {key: item.get(key) for key in ("id", "name", "mimeType", "modifiedTime", "webViewLink")}
        for item in files if isinstance(item, dict) and item.get("id")
    ]}


def create_google_drive_text_file(directory, payload):
    """Create a user-requested plain-text file in the authorized user's Drive."""
    import httpx
    import uuid
    access_token = _credentials(directory).get("google_drive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    name = str(payload.get("name", "")).strip()
    content = str(payload.get("content", ""))
    if not name or len(name) > 180 or any(ch in name for ch in ("/", "\\\\", "\r", "\n")):
        raise ValueError("फाइलचे वैध नाव (1 ते 180 अक्षरे) आवश्यक आहे.")
    if not content or len(content.encode("utf-8")) > 1_000_000:
        raise ValueError("फाइल मजकूर 1 ते 1,000,000 bytes असावा.")
    boundary = "shivam_" + uuid.uuid4().hex
    metadata = json.dumps({"name": name, "mimeType": "text/plain"}, ensure_ascii=False)
    body = (
        "--" + boundary + "\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" +
        metadata + "\r\n--" + boundary +
        "\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n" +
        content + "\r\n--" + boundary + "--"
    ).encode("utf-8")
    response = httpx.post(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name,mimeType,webViewLink",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "multipart/related; boundary=" + boundary},
        content=body, timeout=30,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Drive मध्ये फाइल तयार झाली नाही."}
    result = response.json()
    return {"success": bool(result.get("id")), "file": {
        key: result.get(key) for key in ("id", "name", "mimeType", "webViewLink")
    }}


def publish_facebook_post(directory, payload):
    import httpx
    access_token = _credentials(directory).get("facebook_pages", {}).get("access_token")
    page_id = str(payload.get("page_id", "")).strip()
    message = str(payload.get("message", "")).strip()
    if not access_token:
        raise RuntimeError("Facebook Page आधी authorize करा.")
    if not page_id.isdigit() or not message or len(message) > 63206:
        raise ValueError("Facebook Page ID आणि 1 ते 63206 अक्षरांचा मजकूर आवश्यक आहे.")
    page = next((p for p in _meta_pages(access_token) if str(p.get("id")) == page_id), None)
    if not page or not page.get("access_token"):
        raise ValueError("या Facebook खात्यात निवडलेला Page किंवा publish परवानगी उपलब्ध नाही.")
    response = httpx.post("https://graph.facebook.com/v21.0/" + page_id + "/feed",
        headers={"Authorization": "Bearer " + page["access_token"]}, data={"message": message}, timeout=20)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Facebook ने पोस्ट नाकारली."}
    return {"success": True, "status_code": response.status_code, "post_id": response.json().get("id")}


def publish_instagram_image(directory, payload):
    import httpx
    access_token = _credentials(directory).get("instagram_business", {}).get("access_token")
    page_id = str(payload.get("page_id", "")).strip()
    image_url = str(payload.get("image_url", "")).strip()
    caption = str(payload.get("caption", "")).strip()
    if not access_token:
        raise RuntimeError("Instagram Professional खाते आधी authorize करा.")
    parsed_image_url = urlsplit(image_url)
    if not page_id.isdigit() or parsed_image_url.scheme != "https" or not parsed_image_url.hostname or parsed_image_url.username or parsed_image_url.password or len(image_url) > 4096:
        raise ValueError("Facebook Page ID आणि सार्वजनिक HTTPS image URL आवश्यक आहे.")
    if len(caption) > 2200:
        raise ValueError("Instagram caption 2200 अक्षरांपेक्षा मोठे असू नये.")
    page = next((p for p in _meta_pages(access_token) if str(p.get("id")) == page_id), None)
    account = page.get("instagram_business_account") if page else None
    page_token = page.get("access_token") if page else None
    if not account or not account.get("id") or not page_token:
        raise ValueError("या Facebook Page शी जोडलेले Instagram Professional खाते उपलब्ध नाही.")
    headers = {"Authorization": "Bearer " + page_token}
    base = "https://graph.facebook.com/v21.0/" + str(account["id"])
    created = httpx.post(base + "/media", headers=headers, data={"image_url": image_url, "caption": caption}, timeout=30)
    if created.status_code >= 400 or not created.json().get("id"):
        return {"success": False, "status_code": created.status_code, "detail": "Instagram media container तयार झाले नाही."}
    published = httpx.post(base + "/media_publish", headers=headers, data={"creation_id": created.json()["id"]}, timeout=30)
    if published.status_code >= 400:
        return {"success": False, "status_code": published.status_code, "detail": "Instagram पोस्ट प्रकाशित झाली नाही."}
    return {"success": True, "status_code": published.status_code, "media_id": published.json().get("id")}

def handle_request(handler, method, directory):
    route = urlsplit(handler.path).path
    prefix = "/v1/connectors"
    if route == prefix and method == "GET":
        handler.send_json(200, {"connectors": catalog(directory)})
        return True
    if not route.startswith(prefix + "/"):
        return False
    parts = route[len(prefix) + 1:].split("/")
    if not parts or parts[0] not in CONNECTORS:
        handler.send_json(404, {"detail": "Connector not found"})
        return True
    connector_id = parts[0]
    action = parts[1] if len(parts) > 1 else "status"
    try:
        if action == "status" and method == "GET":
            handler.send_json(200, status(directory, connector_id))
        elif action == "oauth/start" and method == "POST":
            body = _body(handler)
            handler.send_json(200, {"authorization_url": begin_oauth(directory, connector_id, body.get("redirect_uri", ""))})
        elif action == "oauth/callback" and method == "GET":
            query = parse_qs(urlsplit(handler.path).query)
            if connector_id == "trello":
                result = finish_trello_oauth(directory, query.get("oauth_token", [""])[0], query.get("oauth_verifier", [""])[0])
            else:
                result = finish_oauth(directory, query.get("code", [""])[0], query.get("state", [""])[0])
            handler.send_json(200, result)
        elif action == "credentials" and method == "POST":
            handler.send_json(200, save_credentials(directory, connector_id, _body(handler)))
        elif action == "disconnect" and method == "POST":
            handler.send_json(200, disconnect(directory, connector_id))
        elif action == "test" and method == "POST":
            handler.send_json(200, test_connection(directory, connector_id))
        elif action == "geocode" and method == "POST" and connector_id == "google_maps":
            result = geocode_google_maps_address(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "contacts" and method == "GET" and connector_id == "google_contacts":
            result = list_google_contacts(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "google_drive":
            result = list_google_drive_files(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "upload" and method == "POST" and connector_id == "google_drive":
            result = create_google_drive_text_file(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "create" and method == "POST" and connector_id == "google_calendar":
            result = create_google_calendar_event(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "send" and method == "POST" and connector_id == "google_gmail":
            result = send_gmail_message(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "send" and method == "POST" and connector_id == "whatsapp":
            result = send_whatsapp_message(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "publish" and method == "POST" and connector_id == "facebook_pages":
            result = publish_facebook_post(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "publish" and method == "POST" and connector_id == "instagram_business":
            result = publish_instagram_image(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        else:
            handler.send_json(405, {"detail": "Method not allowed"})
        return True
    except (ValueError, json.JSONDecodeError) as exc:
        handler.send_json(400, {"detail": str(exc)})
        return True
    except RuntimeError as exc:
        handler.send_json(503, {"detail": str(exc)})
        return True
    except Exception:
        handler.send_json(502, {"detail": "Connector provider request failed; credentials were not returned."})
        return True


def _body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0 or length > 16384:
        raise ValueError("Request body size invalid.")
    value = json.loads(handler.rfile.read(length).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Request body must be an object.")
    return value
