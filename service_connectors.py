"""Unified OAuth/API-key connector registry for SHIVAM service integrations.

Secrets and OAuth tokens are stored in the local protected credentials file.
Provider client secrets belong in server environment variables, never in Git.
"""
import json
from google_sheets_connector import read_values as read_google_sheet_values, append_row as append_google_sheet_row
from home_assistant_tv import list_media_players as list_home_assistant_media_players, control_media_player as control_home_assistant_media_player
from github_connector import list_repositories as list_github_repositories, list_issues as list_github_issues, list_pull_requests as list_github_pull_requests, list_workflow_runs as list_github_workflow_runs, create_issue as create_github_issue
from evernote_enex import import_enex, search_notes
import os
import secrets
import tempfile
import time
from urllib.parse import urlencode, urlsplit, parse_qs, quote

CONNECTORS = {
    "google_gmail": {"name": "Gmail", "auth": "google", "scopes": ["https://www.googleapis.com/auth/gmail.modify"], "test_url": "https://gmail.googleapis.com/gmail/v1/users/me/profile"},
    "google_calendar": {"name": "Google Calendar", "auth": "google", "scopes": ["https://www.googleapis.com/auth/calendar"], "test_url": "https://www.googleapis.com/calendar/v3/users/me/calendarList?maxResults=1"},
    "google_meet": {"name": "Google Meet", "auth": "google", "scopes": ["https://www.googleapis.com/auth/calendar.events"], "test_url": "https://www.googleapis.com/calendar/v3/users/me/calendarList?maxResults=1"},
    "google_drive": {"name": "Google Drive", "auth": "google", "scopes": ["https://www.googleapis.com/auth/drive.file"], "test_url": "https://www.googleapis.com/drive/v3/about?fields=user"},
    "google_contacts": {"name": "Google Contacts", "auth": "google", "scopes": ["https://www.googleapis.com/auth/contacts.readonly"], "test_url": "https://people.googleapis.com/v1/people/me?personFields=names"},
    "google_tasks": {"name": "Google Tasks", "auth": "google", "scopes": ["https://www.googleapis.com/auth/tasks"], "test_url": "https://tasks.googleapis.com/tasks/v1/users/@me/lists?maxResults=1"},
    "google_sheets": {"name": "Google Sheets", "auth": "google", "scopes": ["https://www.googleapis.com/auth/spreadsheets"], "test_url": "https://sheets.googleapis.com/v4/spreadsheets"},
    "google_keep": {"name": "Google Keep", "auth": "google", "scopes": ["https://www.googleapis.com/auth/keep.readonly"], "test_url": "https://keep.googleapis.com/v1/notes?pageSize=1"},
    "google_photos": {"name": "Google Photos", "auth": "google", "scopes": ["https://www.googleapis.com/auth/photospicker.mediaitems.readonly"], "test_url": "https://photospicker.googleapis.com/v1/sessions"},
    "youtube": {"name": "YouTube", "auth": "google", "scopes": ["https://www.googleapis.com/auth/youtube.readonly"], "test_url": "https://www.googleapis.com/youtube/v3/channels?part=id&mine=true"},
    "google_maps": {"name": "Google Maps", "auth": "api_key", "credential_fields": ["api_key"], "test_url": "https://maps.googleapis.com/maps/api/geocode/json?address=Nagpur"},
    "microsoft_outlook": {"name": "Microsoft Outlook", "auth": "microsoft", "scopes": ["User.Read", "Mail.Read"], "test_url": "https://graph.microsoft.com/v1.0/me"},
    "microsoft_onedrive": {"name": "OneDrive", "auth": "microsoft", "scopes": ["User.Read", "Files.ReadWrite"], "test_url": "https://graph.microsoft.com/v1.0/me/drive"},
    "microsoft_todo": {"name": "Microsoft To Do", "auth": "microsoft", "scopes": ["User.Read", "Tasks.Read"], "test_url": "https://graph.microsoft.com/v1.0/me/todo/lists"},
    "slack": {"name": "Slack", "auth": "slack", "scopes": ["chat:write", "channels:read", "groups:read", "im:history"], "test_url": "https://slack.com/api/auth.test"},
    "discord": {"name": "Discord", "auth": "discord", "scopes": ["identify", "guilds"], "test_url": "https://discord.com/api/users/@me"},
    "notion": {"name": "Notion", "auth": "notion", "scopes": [], "test_url": "https://api.notion.com/v1/users/me"},
    "github": {"name": "GitHub", "auth": "github", "scopes": ["repo", "read:user"], "test_url": "https://api.github.com/user"},
    "zoom": {"name": "Zoom", "auth": "zoom", "scopes": ["user:read:user", "meeting:read:meeting", "meeting:write:meeting"], "test_url": "https://api.zoom.us/v2/users/me"},
    "home_assistant": {"name": "Home Assistant", "auth": "personal_token", "credential_fields": ["base_url", "token"], "test_url": "/api/"},
    "whatsapp": {"name": "WhatsApp Cloud API", "auth": "personal_token", "credential_fields": ["access_token", "phone_number_id"], "test_url": "https://graph.facebook.com/v21.0/{phone_number_id}"},
    "facebook_pages": {"name": "Facebook Pages", "auth": "meta", "scopes": ["pages_show_list", "pages_read_engagement", "pages_manage_posts"], "test_url": "https://graph.facebook.com/v21.0/me/accounts?fields=id,name"},
    "instagram_business": {"name": "Instagram Professional", "auth": "meta", "scopes": ["pages_show_list", "pages_read_engagement", "instagram_basic", "instagram_content_publish", "instagram_manage_comments"], "test_url": "https://graph.facebook.com/v21.0/me/accounts?fields=id,name,instagram_business_account{id,username}"},
    "dropbox": {"name": "Dropbox", "auth": "dropbox", "scopes": ["account_info.read", "files.metadata.read", "files.content.read", "files.content.write"], "test_url": "https://api.dropboxapi.com/2/users/get_current_account"},
    "asana": {"name": "Asana", "auth": "asana", "scopes": ["default"], "test_url": "https://app.asana.com/api/1.0/users/me"},
    "todoist": {"name": "Todoist", "auth": "personal_token", "credential_fields": ["api_token"], "test_url": "https://api.todoist.com/api/v1/tasks?limit=1"},
    "spotify": {"name": "Spotify", "auth": "spotify", "scopes": ["user-read-private", "user-read-email", "playlist-read-private"], "test_url": "https://api.spotify.com/v1/me"},
    "jira": {"name": "Jira", "auth": "jira", "scopes": ["read:me", "read:jira-work", "offline_access"], "test_url": "https://api.atlassian.com/me"},
    "gitlab": {"name": "GitLab", "auth": "gitlab", "scopes": ["read_user", "api"], "test_url": "https://gitlab.com/api/v4/user"},
    "linear": {"name": "Linear", "auth": "linear", "scopes": ["read"], "test_url": "https://api.linear.app/graphql"},
    "twilio": {"name": "Twilio", "auth": "personal_token", "credential_fields": ["account_sid", "auth_token"], "test_url": "https://api.twilio.com/2010-04-01/Accounts/{account_sid}.json"},
    "icloud": {"name": "iCloud (CalDAV)", "auth": "personal_token", "credential_fields": ["apple_id", "app_specific_password"], "test_url": "https://caldav.icloud.com/"},
    "zapier": {"name": "Zapier Webhooks", "auth": "personal_token", "credential_fields": ["webhook_url"], "test_url": ""},
    "trello": {"name": "Trello", "auth": "trello_oauth1", "scopes": ["read", "write"], "test_url": "https://api.trello.com/1/members/me?fields=id,username,fullName"},
}

OAUTH = {
    "google": ("https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "openid email profile"),
    "microsoft": ("https://login.microsoftonline.com/common/oauth2/v2.0/authorize", "https://login.microsoftonline.com/common/oauth2/v2.0/token", "MICROSOFT_CLIENT_ID", "MICROSOFT_CLIENT_SECRET", "offline_access"),
    "slack": ("https://slack.com/oauth/v2/authorize", "https://slack.com/api/oauth.v2.access", "SLACK_CLIENT_ID", "SLACK_CLIENT_SECRET", ""),
    "discord": ("https://discord.com/oauth2/authorize", "https://discord.com/api/oauth2/token", "DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET", ""),
    "notion": ("https://api.notion.com/v1/oauth/authorize", "https://api.notion.com/v1/oauth/token", "NOTION_CLIENT_ID", "NOTION_CLIENT_SECRET", ""),
    "github": ("https://github.com/login/oauth/authorize", "https://github.com/login/oauth/access_token", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", ""),
    "zoom": ("https://zoom.us/oauth/authorize", "https://zoom.us/oauth/token", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET", ""),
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
        "oauth_token": request_token, "name": "SHIVAM", "scope": "read", "expiration": "never"})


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


def _is_valid_zapier_webhook_url(value):
    """Accept only standard HTTPS Zapier Catch Hook URLs on port 443."""
    import re
    from urllib.parse import urlsplit
    if not isinstance(value, str) or len(value) > 4096:
        return False
    try:
        parsed = urlsplit(value.strip())
        return (parsed.scheme == "https" and parsed.hostname == "hooks.zapier.com"
                and parsed.port in (None, 443) and parsed.username is None
                and parsed.password is None and not parsed.query and not parsed.fragment
                and re.fullmatch(r"/hooks/catch/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+/?", parsed.path) is not None)
    except ValueError:
        return False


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
    if connector_id == "zapier" and not _is_valid_zapier_webhook_url(payload["webhook_url"]):
        raise ValueError("फक्त HTTPS hooks.zapier.com वरील मानक Catch Hook URL (port 443) स्वीकारला जातो.")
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
    refresh_data = {"grant_type": "refresh_token", "refresh_token": saved["refresh_token"]}
    refresh_headers = {"Accept": "application/json"}
    if connector_id == "spotify":
        import base64
        raw = (client_id + ":" + client_secret).encode()
        refresh_headers["Authorization"] = "Basic " + base64.b64encode(raw).decode()
    else:
        refresh_data.update({"client_id": client_id, "client_secret": client_secret})
    response = httpx.post(token_url, data=refresh_data, headers=refresh_headers, timeout=20)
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
    if connector_id == "zapier":
        webhook = saved.get("webhook_url", "")
        if not _is_valid_zapier_webhook_url(webhook):
            raise RuntimeError("वैध Zapier Catch Hook URL जोडा.")
        return {"success": True, "connector": connector_id, "mode": "webhook_url_validated"}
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
    if connector_id == "linear":
        url = item["test_url"]
        if not saved.get("access_token"):
            raise RuntimeError("Linear खाते आधी authorize करा.")
        saved = _refresh_access_token(directory, connector_id, saved)
        response = httpx.post(url, headers={"Authorization": "Bearer " + saved["access_token"],
            "Content-Type": "application/json"}, json={"query": "query { viewer { id name } }"}, timeout=20)
        if response.status_code >= 400 or response.json().get("errors"):
            raise RuntimeError("Linear connection तपासणी अयशस्वी.")
        return {"success": True, "connector": connector_id,
                "account": response.json().get("data", {}).get("viewer", {})}
    if connector_id == "google_sheets":
        if not saved.get("access_token"):
            raise RuntimeError("Google Sheets खाते आधी authorize करा.")
        return {"success": True, "connector": connector_id, "mode": "oauth_token_present"}
    if connector_id == "google_photos":
        if not saved.get("access_token"):
            raise RuntimeError("Google Photos खाते आधी authorize करा.")
        session = create_google_photos_picker_session(directory, 1)
        if not session.get("success"):
            raise RuntimeError(session.get("detail", "Google Photos connection तपासणी अयशस्वी."))
        cleanup = delete_google_photos_picker_session(directory, session["session_id"])
        return {"success": True, "connector": connector_id,
                "account": {"picker_api": "available", "session_cleanup": bool(cleanup.get("success"))}}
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




def get_google_maps_directions(directory, payload):
    """Return a bounded route summary using the Google Directions API."""
    import httpx
    if not isinstance(payload, dict):
        raise ValueError("मार्गासाठी origin, destination आणि mode द्या.")
    saved = _credentials(directory)
    account = saved.get("google_maps", {}) if isinstance(saved, dict) else {}
    api_key = account.get("api_key") if isinstance(account, dict) else None
    if not isinstance(api_key, str) or not api_key.strip():
        raise RuntimeError("Google Maps API key आधी जतन करा.")
    origin = str(payload.get("origin", "")).strip()
    destination = str(payload.get("destination", "")).strip()
    mode = str(payload.get("mode", "driving")).strip().lower()
    if not origin or len(origin) > 500 or not destination or len(destination) > 500:
        raise ValueError("सुरुवातीचे आणि अंतिम ठिकाण 1 ते 500 अक्षरांचे असावे.")
    if mode not in ("driving", "walking", "bicycling", "transit"):
        raise ValueError("प्रवासाचा प्रकार driving, walking, bicycling किंवा transit असावा.")
    try:
        response = httpx.get("https://maps.googleapis.com/maps/api/directions/json",
            params={"origin": origin, "destination": destination, "mode": mode, "key": api_key},
            headers={"Accept": "application/json"}, timeout=25,
            follow_redirects=False, trust_env=False)
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Google Maps शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Google Maps मार्ग मिळवू शकले नाही."}
    try:
        data = response.json()
    except (ValueError, TypeError):
        return {"success": False, "status_code": 502, "detail": "Google Maps कडून अवैध प्रतिसाद मिळाला."}
    if not isinstance(data, dict):
        return {"success": False, "status_code": 502, "detail": "Google Maps प्रतिसादाचा नमुना अवैध आहे."}
    status = data.get("status")
    if status == "ZERO_RESULTS":
        return {"success": False, "status_code": 404, "detail": "या दोन ठिकाणांमध्ये मार्ग सापडला नाही."}
    routes = data.get("routes")
    if status != "OK" or not isinstance(routes, list) or not routes or not isinstance(routes[0], dict):
        return {"success": False, "status_code": 502, "detail": "Google Maps Directions API, API key आणि billing तपासा."}
    route = routes[0]
    legs = route.get("legs")
    if not isinstance(legs, list) or not legs or not isinstance(legs[0], dict):
        return {"success": False, "status_code": 502, "detail": "Google Maps कडून मार्गाची माहिती अपूर्ण मिळाली."}
    leg = legs[0]
    steps_data = leg.get("steps", [])
    if not isinstance(steps_data, list):
        return {"success": False, "status_code": 502, "detail": "Google Maps मार्गातील पायऱ्या अवैध आहेत."}
    steps = []
    for step in steps_data[:20]:
        if not isinstance(step, dict):
            continue
        distance = step.get("distance") if isinstance(step.get("distance"), dict) else {}
        duration = step.get("duration") if isinstance(step.get("duration"), dict) else {}
        steps.append({"instruction": str(step.get("html_instructions", ""))[:500],
                      "distance": str(distance.get("text", ""))[:80],
                      "duration": str(duration.get("text", ""))[:80]})
    from urllib.parse import urlencode
    maps_url = "https://www.google.com/maps/dir/?" + urlencode(
        {"api": "1", "origin": origin, "destination": destination, "travelmode": mode})
    distance = leg.get("distance") if isinstance(leg.get("distance"), dict) else {}
    duration = leg.get("duration") if isinstance(leg.get("duration"), dict) else {}
    return {"success": True, "origin": str(leg.get("start_address", origin)),
            "destination": str(leg.get("end_address", destination)),
            "distance": str(distance.get("text", "")), "duration": str(duration.get("text", "")),
            "summary": str(route.get("summary", ""))[:300], "steps": steps,
            "maps_url": maps_url, "mode": mode}

def search_google_maps_nearby(directory, payload):
    """Search a small, bounded set of nearby places around supplied coordinates."""
    import httpx
    if not isinstance(payload, dict):
        raise ValueError("ठिकाण शोधासाठी coordinates द्या.")
    saved = _credentials(directory)
    account = saved.get("google_maps", {}) if isinstance(saved, dict) else {}
    api_key = account.get("api_key") if isinstance(account, dict) else None
    if not isinstance(api_key, str) or not api_key.strip():
        raise RuntimeError("Google Maps API key आधी जतन करा.")
    try:
        latitude, longitude = float(payload.get("latitude")), float(payload.get("longitude"))
        radius = int(payload.get("radius", 1500))
    except (TypeError, ValueError):
        raise ValueError("Latitude, longitude आणि radius वैध संख्यांमध्ये द्या.")
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("Latitude किंवा longitude मर्यादेबाहेर आहे.")
    if radius < 1 or radius > 50000:
        raise ValueError("शोधाचा radius 1 ते 50000 मीटर असावा.")
    place_type = str(payload.get("type", "")).strip().lower()
    allowed_types = {"restaurant", "cafe", "hospital", "pharmacy", "gas_station",
                     "atm", "bank", "hotel", "supermarket", "parking", "bus_station",
                     "train_station", "tourist_attraction"}
    if place_type and place_type not in allowed_types:
        raise ValueError("या प्रकारचा जवळचा ठिकाण शोध समर्थित नाही.")
    params = {"location": str(latitude) + "," + str(longitude), "radius": radius, "key": api_key}
    if place_type:
        params["type"] = place_type
    try:
        response = httpx.get("https://maps.googleapis.com/maps/api/place/nearbysearch/json",
            params=params, headers={"Accept": "application/json"}, timeout=25,
            follow_redirects=False, trust_env=False)
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Google Maps शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code, "detail": "Google Maps जवळची ठिकाणे शोधू शकले नाही."}
    try:
        data = response.json()
    except (ValueError, TypeError):
        return {"success": False, "status_code": 502, "detail": "Google Maps कडून अवैध प्रतिसाद मिळाला."}
    if not isinstance(data, dict):
        return {"success": False, "status_code": 502, "detail": "Google Places प्रतिसादाचा नमुना अवैध आहे."}
    status = data.get("status")
    if status == "ZERO_RESULTS":
        return {"success": True, "places": []}
    if status != "OK":
        return {"success": False, "status_code": 502, "detail": "Google Places API, API key आणि billing तपासा."}
    rows = data.get("results")
    if not isinstance(rows, list):
        return {"success": False, "status_code": 502, "detail": "Google Places results यादी अवैध आहे."}
    from urllib.parse import urlencode
    places = []
    for item in rows[:20]:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        geometry = item.get("geometry") if isinstance(item.get("geometry"), dict) else {}
        location = geometry.get("location") if isinstance(geometry.get("location"), dict) else {}
        types = item.get("types") if isinstance(item.get("types"), list) else []
        place_id = item.get("place_id") if isinstance(item.get("place_id"), str) else ""
        name = item.get("name", "")
        places.append({"name": name[:200], "address": str(item.get("vicinity", ""))[:300],
            "rating": item.get("rating") if isinstance(item.get("rating"), (int, float)) else None,
            "user_ratings_total": item.get("user_ratings_total") if isinstance(item.get("user_ratings_total"), int) else None,
            "place_id": place_id, "latitude": location.get("lat") if isinstance(location.get("lat"), (int, float)) else None,
            "longitude": location.get("lng") if isinstance(location.get("lng"), (int, float)) else None,
            "types": [str(value) for value in types[:8] if isinstance(value, str)],
            "maps_url": "https://www.google.com/maps/search/?" + urlencode(
                {"api": "1", "query": name, "query_place_id": place_id})})
    next_token = data.get("next_page_token")
    return {"success": True, "places": places,
            "next_page_token": next_token if isinstance(next_token, str) else None}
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



def create_google_photos_picker_session(directory, max_item_count=200):
    """Create a user-controlled Google Photos Picker session."""
    import httpx
    access_token = _credentials(directory).get("google_photos", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Photos खाते आधी authorize करा.")
    try:
        limit = int(max_item_count)
    except (TypeError, ValueError):
        raise ValueError("फोटो निवड मर्यादा अवैध आहे.")
    if limit < 1 or limit > 2000:
        raise ValueError("एका सत्रात 1 ते 2000 फोटो किंवा व्हिडिओ निवडता येतात.")
    response = httpx.post(
        "https://photospicker.googleapis.com/v1/sessions",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json={"pickingConfig": {"maxItemCount": str(limit)}}, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Photos निवड सत्र तयार करू शकले नाही. API enable आणि OAuth consent तपासा."}
    data = response.json()
    if not data.get("id") or not data.get("pickerUri"):
        return {"success": False, "status_code": 502, "detail": "Google Photos कडून सत्र माहिती अपूर्ण मिळाली."}
    return {"success": True, "session_id": data["id"], "picker_uri": data["pickerUri"],
            "expire_time": data.get("expireTime"), "polling_config": data.get("pollingConfig", {})}


def get_google_photos_picker_session(directory, session_id):
    """Check whether the user has completed a Google Photos Picker session."""
    import httpx
    access_token = _credentials(directory).get("google_photos", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Photos खाते आधी authorize करा.")
    session_id = str(session_id or "").strip()
    if not session_id or len(session_id) > 256 or not all(ch.isalnum() or ch in "_-" for ch in session_id):
        raise ValueError("Google Photos session ID अवैध आहे.")
    response = httpx.get(
        "https://photospicker.googleapis.com/v1/sessions/" + session_id,
        headers={"Authorization": "Bearer " + access_token}, timeout=20,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Photos सत्राची स्थिती मिळाली नाही."}
    data = response.json()
    return {"success": True, "session_id": data.get("id", session_id),
            "media_items_set": bool(data.get("mediaItemsSet")),
            "polling_config": data.get("pollingConfig", {}),
            "expire_time": data.get("expireTime")}


def list_google_photos_picker_items(directory, session_id, page_size=100, page_token=""):
    """List only the photos/videos explicitly selected in a Picker session."""
    import httpx
    access_token = _credentials(directory).get("google_photos", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Photos खाते आधी authorize करा.")
    session_id = str(session_id or "").strip()
    if not session_id or len(session_id) > 256 or "/" in session_id:
        raise ValueError("Google Photos session ID अवैध आहे.")
    try:
        limit = int(page_size)
    except (TypeError, ValueError):
        raise ValueError("Media page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 निवडलेले मीडिया आयटम मागवा.")
    params = {"sessionId": session_id, "pageSize": limit}
    if page_token:
        if not isinstance(page_token, str) or len(page_token) > 2048:
            raise ValueError("Page token अवैध आहे.")
        params["pageToken"] = page_token
    response = httpx.get(
        "https://photospicker.googleapis.com/v1/mediaItems",
        headers={"Authorization": "Bearer " + access_token}, params=params, timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "निवडलेले Google Photos मिळाले नाहीत. निवड पूर्ण झाली आहे का ते तपासा."}
    payload = response.json()
    items = []
    for item in payload.get("mediaItems", []):
        if not isinstance(item, dict):
            continue
        media = item.get("mediaFile") or {}
        metadata = media.get("mediaFileMetadata") or {}
        items.append({
            "id": item.get("id", ""),
            "create_time": item.get("createTime"),
            "type": item.get("type", ""),
            "filename": media.get("filename", ""),
            "mime_type": media.get("mimeType", ""),
            "width": metadata.get("width"),
            "height": metadata.get("height"),
            "base_url": media.get("baseUrl"),
        })
    return {"success": True, "media_items": items, "next_page_token": payload.get("nextPageToken")}


def delete_google_photos_picker_session(directory, session_id):
    """Delete a Picker session after selected media have been handled."""
    import httpx
    access_token = _credentials(directory).get("google_photos", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Photos खाते आधी authorize करा.")
    session_id = str(session_id or "").strip()
    if not session_id or len(session_id) > 256 or "/" in session_id:
        raise ValueError("Google Photos session ID अवैध आहे.")
    response = httpx.delete(
        "https://photospicker.googleapis.com/v1/sessions/" + session_id,
        headers={"Authorization": "Bearer " + access_token}, timeout=20,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Photos सत्र हटवता आले नाही."}
    return {"success": True}



def list_onedrive_files(directory, max_results=50):
    """List a bounded page of metadata from the signed-in user's OneDrive root."""
    import httpx
    access_token = _credentials(directory).get("microsoft_onedrive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("OneDrive खाते आधी authorize करा.")
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("OneDrive page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 OneDrive फाइल्स मागवा.")
    response = httpx.get(
        "https://graph.microsoft.com/v1.0/me/drive/root/children",
        headers={"Authorization": "Bearer " + access_token},
        params={"$top": limit, "$orderby": "lastModifiedDateTime desc",
                "$select": "id,name,size,file,folder,lastModifiedDateTime,webUrl"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "OneDrive फाइल्स मिळाल्या नाहीत."}
    payload = response.json()
    files = []
    for item in payload.get("value", []):
        if not isinstance(item, dict):
            continue
        files.append({
            "id": item.get("id", ""),
            "name": item.get("name", ""),
            "size": item.get("size", 0),
            "is_folder": isinstance(item.get("folder"), dict),
            "mime_type": (item.get("file") or {}).get("mimeType", ""),
            "modified_at": item.get("lastModifiedDateTime"),
            "web_url": item.get("webUrl", ""),
        })
    return {"success": True, "files": files, "next_link": payload.get("@odata.nextLink")}


def upload_onedrive_text_file(directory, payload):
    """Upload a user-confirmed UTF-8 text file to the OneDrive root."""
    import httpx
    from urllib.parse import quote
    access_token = _credentials(directory).get("microsoft_onedrive", {}).get("access_token")
    if not access_token:
        raise RuntimeError("OneDrive खाते आधी authorize करा.")
    if not isinstance(payload, dict):
        raise ValueError("फाइल माहिती अवैध आहे.")
    name, content = payload.get("name"), payload.get("content")
    if not isinstance(name, str) or not name.strip() or len(name) > 180:
        raise ValueError("फाइलचे नाव 1 ते 180 अक्षरांचे असावे.")
    name = name.strip()
    if name in (".", "..") or "/" in name or "\\" in name or any(ord(ch) < 32 for ch in name):
        raise ValueError("फाइलच्या नावात path किंवा अवैध अक्षरे वापरू नका.")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("अपलोड करण्यासाठी मजकूर आवश्यक आहे.")
    body = content.encode("utf-8")
    if len(body) > 1_000_000:
        raise ValueError("मजकूर फाइल 1 MB पेक्षा लहान असावी.")
    endpoint = "https://graph.microsoft.com/v1.0/me/drive/root:/" + quote(name, safe="") + ":/content"
    response = httpx.put(endpoint, headers={"Authorization": "Bearer " + access_token,
        "Content-Type": "text/plain; charset=utf-8"}, content=body, timeout=30)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "OneDrive फाइल अपलोड झाली नाही."}
    item = response.json()
    return {"success": True, "file": {"id": item.get("id", ""), "name": item.get("name", name),
        "size": item.get("size", len(body)), "web_url": item.get("webUrl", "")}}



def _asana_workspace(directory):
    """Resolve the first workspace belonging to the authorized Asana user."""
    import httpx
    access_token = _credentials(directory).get("asana", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Asana खाते आधी authorize करा.")
    response = httpx.get("https://app.asana.com/api/1.0/users/me",
        headers={"Authorization": "Bearer " + access_token},
        params={"opt_fields": "gid,name,workspaces.gid,workspaces.name"}, timeout=25)
    if response.status_code >= 400:
        return None, {"success": False, "status_code": response.status_code,
                      "detail": "Asana workspace माहिती मिळाली नाही."}
    data = response.json().get("data") or {}
    workspaces = data.get("workspaces") or []
    workspace = next((w for w in workspaces if isinstance(w, dict) and w.get("gid")), None)
    if not workspace:
        return None, {"success": False, "status_code": 422,
                      "detail": "या Asana खात्यावर workspace उपलब्ध नाही."}
    return (access_token, workspace), None


def list_asana_tasks(directory, limit=50):
    """List the signed-in user's incomplete Asana tasks in their first workspace."""
    import httpx
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Asana page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Asana tasks मागवा.")
    resolved, error = _asana_workspace(directory)
    if error:
        return error
    access_token, workspace = resolved
    response = httpx.get("https://app.asana.com/api/1.0/tasks",
        headers={"Authorization": "Bearer " + access_token},
        params={"assignee": "me", "workspace": workspace["gid"], "completed_since": "now",
                "limit": limit, "opt_fields": "gid,name,notes,due_on,completed,modified_at,permalink_url"},
        timeout=25)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Asana tasks मिळाले नाहीत."}
    tasks = []
    for task in (response.json().get("data") or []):
        if not isinstance(task, dict):
            continue
        tasks.append({"id": task.get("gid", ""), "title": task.get("name", ""),
            "notes": task.get("notes", ""), "due_on": task.get("due_on"),
            "completed": bool(task.get("completed")), "modified_at": task.get("modified_at"),
            "url": task.get("permalink_url", "")})
    return {"success": True, "workspace": {"id": workspace["gid"], "name": workspace.get("name", "")},
            "tasks": tasks}


def create_asana_task(directory, payload):
    """Create an Asana task only after an explicit user action in SHIVAM."""
    import datetime
    import httpx
    if not isinstance(payload, dict):
        raise ValueError("Asana task माहिती अवैध आहे.")
    title, notes, due_on = payload.get("title"), payload.get("notes", ""), payload.get("due_on")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 1024:
        raise ValueError("Task चे नाव 1 ते 1024 अक्षरांचे असावे.")
    if not isinstance(notes, str) or len(notes) > 10000:
        raise ValueError("Task notes 10000 अक्षरांपेक्षा कमी असाव्यात.")
    if due_on is not None and due_on != "":
        if not isinstance(due_on, str):
            raise ValueError("Due date YYYY-MM-DD स्वरूपात द्या.")
        try:
            datetime.date.fromisoformat(due_on)
        except ValueError:
            raise ValueError("Due date YYYY-MM-DD स्वरूपात द्या.")
    else:
        due_on = None
    resolved, error = _asana_workspace(directory)
    if error:
        return error
    access_token, workspace = resolved
    data = {"name": title.strip(), "workspace": workspace["gid"], "notes": notes.strip()}
    if due_on:
        data["due_on"] = due_on
    response = httpx.post("https://app.asana.com/api/1.0/tasks",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json={"data": data}, timeout=25)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Asana task तयार झाले नाही."}
    task = response.json().get("data") or {}
    return {"success": True, "task": {"id": task.get("gid", ""), "title": task.get("name", title.strip()),
        "notes": task.get("notes", notes), "due_on": task.get("due_on"),
        "completed": bool(task.get("completed")), "url": task.get("permalink_url", "")}}




def list_jira_issues(directory, limit=50):
    """List recent Jira issues assigned to the authorized user (read-only)."""
    import httpx
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Jira page size अवैध आहे.")
    if limit < 1 or limit > 50:
        raise ValueError("एका विनंतीत 1 ते 50 Jira issues मागवा.")
    saved = _credentials(directory).get("jira", {})
    if not saved.get("access_token"):
        raise RuntimeError("Jira खाते आधी authorize करा.")
    saved = _refresh_access_token(directory, "jira", saved)
    headers = {"Authorization": "Bearer " + saved["access_token"], "Accept": "application/json"}
    sites = httpx.get("https://api.atlassian.com/oauth/token/accessible-resources",
        headers=headers, timeout=25)
    if sites.status_code >= 400:
        return {"success": False, "status_code": sites.status_code,
                "detail": "Jira site माहिती मिळाली नाही."}
    resources = sites.json()
    site = next((item for item in resources if isinstance(item, dict) and item.get("id")), None)
    if not site:
        return {"success": False, "status_code": 422,
                "detail": "या खात्याला Jira Cloud site उपलब्ध नाही."}
    response = httpx.get("https://api.atlassian.com/ex/jira/" + site["id"] + "/rest/api/3/search/jql",
        headers=headers,
        params={"jql": "assignee = currentUser() ORDER BY updated DESC", "maxResults": limit,
                "fields": "summary,status,issuetype,priority,project,updated,created,duedate"},
        timeout=25)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Jira issues मिळाले नाहीत."}
    payload = response.json()
    issues = []
    for item in payload.get("issues", []):
        if not isinstance(item, dict):
            continue
        fields = item.get("fields") or {}
        project = fields.get("project") or {}
        status = fields.get("status") or {}
        issue_type = fields.get("issuetype") or {}
        priority = fields.get("priority") or {}
        issues.append({"id": item.get("id", ""), "key": item.get("key", ""),
            "summary": fields.get("summary", ""), "project": project.get("name", ""),
            "status": status.get("name", ""), "issue_type": issue_type.get("name", ""),
            "priority": priority.get("name", ""), "updated": fields.get("updated"),
            "created": fields.get("created"), "due_date": fields.get("duedate"),
            "url": "https://" + site.get("url", "").split("://")[-1].rstrip("/") + "/browse/" + item.get("key", "")})
    return {"success": True, "site": {"id": site["id"], "name": site.get("name", ""),
            "url": site.get("url", "")}, "issues": issues,
            "total": payload.get("total"), "next_page_token": payload.get("nextPageToken")}


def list_notion_pages(directory, limit=50, query=""):
    """Search the first bounded page of pages shared with the Notion integration."""
    import httpx
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Notion page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Notion pages मागवा.")
    query = str(query or "").strip()
    if len(query) > 200:
        raise ValueError("Notion शोध 200 अक्षरांपेक्षा मोठा असू नये.")
    saved = _credentials(directory).get("notion", {})
    if not isinstance(saved, dict) or not saved.get("access_token"):
        raise RuntimeError("Notion खाते आधी authorize करा.")
    headers = {"Authorization": "Bearer " + saved["access_token"],
               "Notion-Version": "2022-06-28", "Content-Type": "application/json"}
    try:
        response = httpx.post("https://api.notion.com/v1/search", headers=headers,
            json={"page_size": limit, **({"query": query} if query else {}),
                  "sort": {"direction": "descending", "timestamp": "last_edited_time"}},
            timeout=25, follow_redirects=False)
        if response.status_code >= 400:
            return {"success": False, "status_code": response.status_code,
                    "detail": "Notion pages मिळवता आल्या नाहीत. Integration access तपासा."}
        try:
            payload = response.json()
        except (ValueError, TypeError):
            return {"success": False, "status_code": 502, "detail": "Notion कडून अवैध JSON प्रतिसाद मिळाला."}
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Notion शी संपर्क होऊ शकला नाही. पुन्हा प्रयत्न करा."}
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        return {"success": False, "status_code": 502, "detail": "Notion प्रतिसादाची रचना अवैध आहे."}
    pages = []
    for item in payload["results"]:
        if not isinstance(item, dict) or item.get("object") != "page":
            continue
        page_id, page_url = item.get("id"), item.get("url")
        if not isinstance(page_id, str) or not page_id.strip():
            continue
        if not isinstance(page_url, str) or not page_url.startswith("https://www.notion.so/"):
            continue
        props = item.get("properties", {})
        parent = item.get("parent", {})
        if not isinstance(props, dict) or not isinstance(parent, dict):
            continue
        title = ""
        for prop in props.values():
            if not isinstance(prop, dict) or prop.get("type") != "title":
                continue
            parts = prop.get("title", [])
            if not isinstance(parts, list):
                continue
            title = "".join(part.get("plain_text", "") for part in parts
                            if isinstance(part, dict) and isinstance(part.get("plain_text", ""), str))
            break
        pages.append({"id": page_id, "title": title or "Untitled", "url": page_url,
            "last_edited_time": item.get("last_edited_time") if isinstance(item.get("last_edited_time"), str) else None,
            "created_time": item.get("created_time") if isinstance(item.get("created_time"), str) else None,
            "parent_type": parent.get("type", "") if isinstance(parent.get("type", ""), str) else ""})
    return {"success": True, "pages": pages, "total": len(pages),
            "has_more": bool(payload.get("has_more")), "next_cursor": payload.get("next_cursor")}


def list_linear_issues(directory, limit=50):
    """List recent issues assigned to the authorized Linear user (read-only)."""
    import httpx
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Linear page size अवैध आहे.")
    if limit < 1 or limit > 50:
        raise ValueError("एका विनंतीत 1 ते 50 Linear issues मागवा.")
    saved = _credentials(directory).get("linear", {})
    if not saved.get("access_token"):
        raise RuntimeError("Linear खाते आधी authorize करा.")
    saved = _refresh_access_token(directory, "linear", saved)
    headers = {"Authorization": "Bearer " + saved["access_token"],
               "Content-Type": "application/json", "Accept": "application/json"}
    query = """query AssignedIssues($limit: Int!) {
      viewer { id name }
      issues(filter: { assignee: { isMe: { eq: true } } },
             first: $limit, orderBy: updatedAt) {
        nodes { id identifier title description url priority dueDate createdAt updatedAt
          state { name } team { name key } project { name } }
        pageInfo { hasNextPage endCursor }
      }
    }"""
    response = httpx.post("https://api.linear.app/graphql", headers=headers,
        json={"query": query, "variables": {"limit": limit}}, timeout=25)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Linear issues मिळाले नाहीत."}
    payload = response.json()
    if payload.get("errors"):
        return {"success": False, "status_code": 502,
                "detail": "Linear GraphQL विनंती अयशस्वी झाली."}
    data = payload.get("data") or {}
    connection = data.get("issues") or {}
    issues = []
    for item in connection.get("nodes", []):
        if not isinstance(item, dict):
            continue
        state, team, project = item.get("state") or {}, item.get("team") or {}, item.get("project") or {}
        issues.append({"id": item.get("id", ""), "identifier": item.get("identifier", ""),
            "title": item.get("title", ""), "description": item.get("description", ""),
            "url": item.get("url", ""), "priority": item.get("priority"),
            "status": state.get("name", ""), "team": team.get("name", ""),
            "team_key": team.get("key", ""), "project": project.get("name", ""),
            "due_date": item.get("dueDate"), "created_at": item.get("createdAt"),
            "updated_at": item.get("updatedAt")})
    page = connection.get("pageInfo") or {}
    return {"success": True, "viewer": data.get("viewer") or {}, "issues": issues,
            "total": len(issues), "has_more": bool(page.get("hasNextPage")),
            "next_cursor": page.get("endCursor")}


def list_spotify_playlists(directory, limit=50):
    """List the authorized user's private and public Spotify playlists (read-only)."""
    import httpx
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Spotify page size अवैध आहे.")
    if limit < 1 or limit > 50:
        raise ValueError("एका विनंतीत 1 ते 50 Spotify playlists मागवा.")
    saved = _credentials(directory).get("spotify", {})
    if not saved.get("access_token"):
        raise RuntimeError("Spotify खाते आधी authorize करा.")
    saved = _refresh_access_token(directory, "spotify", saved)
    response = httpx.get("https://api.spotify.com/v1/me/playlists",
        headers={"Authorization": "Bearer " + saved["access_token"]},
        params={"limit": limit, "offset": 0}, timeout=25)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Spotify playlists मिळाल्या नाहीत."}
    payload = response.json()
    playlists = []
    for item in payload.get("items", []):
        if not isinstance(item, dict):
            continue
        owner = item.get("owner") or {}
        playlists.append({"id": item.get("id", ""), "name": item.get("name", ""),
            "description": item.get("description", ""), "track_count": (item.get("tracks") or {}).get("total", 0),
            "public": item.get("public"), "owner": owner.get("display_name", ""),
            "url": (item.get("external_urls") or {}).get("spotify", "")})
    return {"success": True, "playlists": playlists, "total": payload.get("total", len(playlists)),
            "next": bool(payload.get("next"))}


def list_dropbox_files(directory, max_results=50):
    """List a bounded page of Dropbox root entries (metadata only)."""
    import httpx
    access_token = _credentials(directory).get("dropbox", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Dropbox खाते आधी authorize करा.")
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("Dropbox page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Dropbox फाइल्स मागवा.")
    response = httpx.post("https://api.dropboxapi.com/2/files/list_folder",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/json"},
        json={"path": "", "recursive": False, "include_deleted": False, "limit": limit}, timeout=25)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Dropbox फाइल्स मिळाल्या नाहीत."}
    payload = response.json()
    entries = []
    for item in payload.get("entries", []):
        if not isinstance(item, dict):
            continue
        entries.append({"id": item.get("id", ""), "name": item.get("name", ""),
            "path": item.get("path_display", ""), "size": item.get("size", 0),
            "is_folder": item.get(".tag") == "folder",
            "modified_at": item.get("server_modified") or item.get("client_modified")})
    return {"success": True, "files": entries, "has_more": bool(payload.get("has_more")),
            "cursor": payload.get("cursor")}


def upload_dropbox_text_file(directory, payload):
    """Upload a user-confirmed UTF-8 text file to Dropbox root."""
    import httpx
    access_token = _credentials(directory).get("dropbox", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Dropbox खाते आधी authorize करा.")
    if not isinstance(payload, dict):
        raise ValueError("फाइल माहिती अवैध आहे.")
    name, content = payload.get("name"), payload.get("content")
    if not isinstance(name, str) or not name.strip() or len(name) > 180:
        raise ValueError("फाइलचे नाव 1 ते 180 अक्षरांचे असावे.")
    name = name.strip()
    if name in (".", "..") or "/" in name or chr(92) in name or any(ord(ch) < 32 for ch in name):
        raise ValueError("फाइलच्या नावात path किंवा अवैध अक्षरे वापरू नका.")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("अपलोड करण्यासाठी मजकूर आवश्यक आहे.")
    body = content.encode("utf-8")
    if len(body) > 1_000_000:
        raise ValueError("मजकूर फाइल 1 MB पेक्षा लहान असावी.")
    response = httpx.post("https://content.dropboxapi.com/2/files/upload",
        headers={"Authorization": "Bearer " + access_token, "Content-Type": "application/octet-stream",
            "Dropbox-API-Arg": json.dumps({"path": "/" + name, "mode": "add",
                "autorename": True, "mute": False, "strict_conflict": False})},
        content=body, timeout=30)
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Dropbox फाइल अपलोड झाली नाही."}
    item = response.json()
    return {"success": True, "file": {"id": item.get("id", ""), "name": item.get("name", name),
        "size": item.get("size", len(body)), "path": item.get("path_display", "")}}

def list_outlook_messages(directory, max_results=25):
    """Read a bounded page of messages from the signed-in Microsoft mailbox."""
    import httpx
    access_token = _credentials(directory).get("microsoft_outlook", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Microsoft Outlook खाते आधी authorize करा.")
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("Outlook page size अवैध आहे.")
    if limit < 1 or limit > 50:
        raise ValueError("एका विनंतीत 1 ते 50 ईमेल मागवा.")
    response = httpx.get(
        "https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages",
        headers={"Authorization": "Bearer " + access_token},
        params={"$top": limit, "$orderby": "receivedDateTime desc",
                "$select": "id,subject,from,receivedDateTime,isRead,bodyPreview,webLink,hasAttachments"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Outlook inbox मधील ईमेल मिळाले नाहीत."}
    payload = response.json()
    messages = []
    for item in payload.get("value", []):
        if not isinstance(item, dict):
            continue
        sender = ((item.get("from") or {}).get("emailAddress") or {})
        messages.append({
            "id": item.get("id", ""),
            "subject": item.get("subject") or "(विषय नाही)",
            "from_name": sender.get("name", ""),
            "from_address": sender.get("address", ""),
            "received_at": item.get("receivedDateTime"),
            "is_read": bool(item.get("isRead", False)),
            "preview": item.get("bodyPreview", ""),
            "web_link": item.get("webLink", ""),
            "has_attachments": bool(item.get("hasAttachments", False)),
        })
    return {"success": True, "messages": messages,
            "next_link": payload.get("@odata.nextLink")}



def get_youtube_channel(directory):
    """Return the authorized user's YouTube channel and upload playlist metadata."""
    import httpx
    access_token = _credentials(directory).get("youtube", {}).get("access_token")
    if not access_token:
        raise RuntimeError("YouTube खाते आधी authorize करा.")
    response = httpx.get(
        "https://www.googleapis.com/youtube/v3/channels",
        headers={"Authorization": "Bearer " + access_token},
        params={"part": "snippet,statistics,contentDetails", "mine": "true"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "YouTube channel माहिती मिळाली नाही."}
    items = response.json().get("items") or []
    if not items:
        return {"success": True, "channel": None}
    channel = items[0]
    snippet = channel.get("snippet") or {}
    statistics = channel.get("statistics") or {}
    related = channel.get("contentDetails") or {}
    uploads = ((related.get("relatedPlaylists") or {}).get("uploads") or "")
    return {"success": True, "channel": {
        "id": channel.get("id", ""), "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
        "custom_url": snippet.get("customUrl", ""),
        "published_at": snippet.get("publishedAt"),
        "thumbnail_url": ((snippet.get("thumbnails") or {}).get("default") or {}).get("url", ""),
        "view_count": statistics.get("viewCount", "0"),
        "subscriber_count": statistics.get("subscriberCount"),
        "video_count": statistics.get("videoCount", "0"),
        "uploads_playlist_id": uploads,
    }}


def list_youtube_uploads(directory, max_results=25, page_token=""):
    """List videos from the authenticated user's uploads playlist (read-only)."""
    import httpx
    access_token = _credentials(directory).get("youtube", {}).get("access_token")
    if not access_token:
        raise RuntimeError("YouTube खाते आधी authorize करा.")
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("YouTube video page size अवैध आहे.")
    if limit < 1 or limit > 50:
        raise ValueError("एका विनंतीत 1 ते 50 व्हिडिओ मागवा.")
    if not isinstance(page_token, str) or len(page_token) > 2048:
        raise ValueError("YouTube page token अवैध आहे.")
    channel_result = get_youtube_channel(directory)
    if not channel_result["success"]:
        return channel_result
    channel = channel_result.get("channel")
    if not channel or not channel.get("uploads_playlist_id"):
        return {"success": True, "videos": [], "next_page_token": None}
    response = httpx.get(
        "https://www.googleapis.com/youtube/v3/playlistItems",
        headers={"Authorization": "Bearer " + access_token},
        params={"part": "snippet,contentDetails", "playlistId": channel["uploads_playlist_id"],
                "maxResults": limit, **({"pageToken": page_token} if page_token else {})},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "YouTube व्हिडिओ यादी मिळाली नाही."}
    payload = response.json()
    videos = []
    for item in payload.get("items", []):
        if not isinstance(item, dict):
            continue
        snippet = item.get("snippet") or {}
        details = item.get("contentDetails") or {}
        resource = snippet.get("resourceId") or {}
        video_id = details.get("videoId") or resource.get("videoId") or ""
        thumbnails = snippet.get("thumbnails") or {}
        thumb = thumbnails.get("medium") or thumbnails.get("default") or {}
        videos.append({"id": video_id, "title": snippet.get("title", ""),
                       "description": snippet.get("description", ""),
                       "published_at": details.get("videoPublishedAt") or snippet.get("publishedAt"),
                       "thumbnail_url": thumb.get("url", ""),
                       "url": "https://www.youtube.com/watch?v=" + video_id if video_id else ""})
    return {"success": True, "videos": videos, "next_page_token": payload.get("nextPageToken")}



def list_google_tasks(directory, max_results=100):
    """List a bounded page of tasks from the user's default Google Tasks list."""
    import httpx
    access_token = _credentials(directory).get("google_tasks", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Tasks खाते आधी authorize करा.")
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("Tasks page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 tasks मागवा.")
    response = httpx.get(
        "https://tasks.googleapis.com/tasks/v1/lists/@default/tasks",
        headers={"Authorization": "Bearer " + access_token},
        params={"maxResults": limit, "showCompleted": "true", "showHidden": "true"},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Tasks कडून कामांची यादी मिळाली नाही."}
    payload = response.json()
    tasks = []
    for task in payload.get("items", []):
        if not isinstance(task, dict):
            continue
        tasks.append({
            "id": task.get("id", ""),
            "title": task.get("title", ""),
            "notes": task.get("notes", ""),
            "status": task.get("status", "needsAction"),
            "due": task.get("due"),
            "updated": task.get("updated"),
            "completed": task.get("completed"),
        })
    return {"success": True, "tasks": tasks, "nextPageToken": payload.get("nextPageToken")}


def create_google_task(directory, payload):
    """Create a task only after an explicit user action in SHIVAM."""
    import datetime
    import httpx
    access_token = _credentials(directory).get("google_tasks", {}).get("access_token")
    if not access_token:
        raise RuntimeError("Google Tasks खाते आधी authorize करा.")
    if not isinstance(payload, dict):
        raise ValueError("Task माहिती अवैध आहे.")
    title = payload.get("title")
    notes = payload.get("notes", "")
    due = payload.get("due")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 1024:
        raise ValueError("Task चे नाव 1 ते 1024 अक्षरे असावे.")
    if not isinstance(notes, str) or len(notes) > 8192:
        raise ValueError("Task notes जास्तीत जास्त 8192 अक्षरे असू शकतात.")
    task = {"title": title.strip()}
    if notes.strip():
        task["notes"] = notes.strip()
    if due:
        if not isinstance(due, str) or len(due) > 40:
            raise ValueError("Due date अवैध आहे.")
        try:
            parsed = datetime.datetime.fromisoformat(due.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError()
        except ValueError:
            raise ValueError("Due date timezone सहित ISO 8601 स्वरूपात द्या.")
        task["due"] = parsed.astimezone(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    response = httpx.post(
        "https://tasks.googleapis.com/tasks/v1/lists/@default/tasks",
        headers={"Authorization": "Bearer " + access_token},
        json=task,
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Tasks मध्ये काम तयार झाले नाही."}
    created = response.json()
    return {"success": True, "task": {
        "id": created.get("id", ""), "title": created.get("title", ""),
        "status": created.get("status", "needsAction"), "due": created.get("due")}}



def list_google_drive_files(directory, query="", folder_id="", page_token=""):
    """Search/list a bounded Drive page, optionally inside a selected folder."""
    import httpx
    saved = _credentials(directory)
    account = saved.get("google_drive", {}) if isinstance(saved, dict) else {}
    access_token = account.get("access_token") if isinstance(account, dict) else None
    if not isinstance(access_token, str) or not access_token.strip():
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    query, folder_id, page_token = str(query or "").strip(), str(folder_id or "").strip(), str(page_token or "").strip()
    if len(query) > 120 or len(folder_id) > 200 or len(page_token) > 2048:
        raise ValueError("Google Drive शोध किंवा folder माहिती खूप मोठी आहे.")
    clauses = ["trashed = false"]
    if folder_id:
        if not all(c.isalnum() or c in "_-" for c in folder_id):
            raise ValueError("Google Drive folder ID अवैध आहे.")
        clauses.append("'" + folder_id + "' in parents")
    if query:
        safe_query = query.replace("\\", "\\\\").replace("'", "\\'")
        clauses.append("name contains '" + safe_query + "'")
    params = {"pageSize": 50, "orderBy": "folder,name", "q": " and ".join(clauses),
              "fields": "nextPageToken,files(id,name,mimeType,modifiedTime,webViewLink,size,parents)"}
    if page_token:
        params["pageToken"] = page_token
    try:
        response = httpx.get("https://www.googleapis.com/drive/v3/files",
            headers={"Authorization": "Bearer " + access_token}, params=params, timeout=25,
            follow_redirects=False, trust_env=False)
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Google Drive शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Drive कडून फाइल यादी मिळाली नाही."}
    try:
        payload = response.json()
    except (ValueError, TypeError):
        return {"success": False, "status_code": 502, "detail": "Google Drive कडून अवैध प्रतिसाद मिळाला."}
    if not isinstance(payload, dict) or not isinstance(payload.get("files", []), list):
        return {"success": False, "status_code": 502, "detail": "Google Drive फाइल यादीचा नमुना अवैध आहे."}
    files = []
    for item in payload.get("files", []):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            continue
        files.append({key: item.get(key) for key in ("id", "name", "mimeType", "modifiedTime", "webViewLink", "size", "parents")})
    next_token = payload.get("nextPageToken")
    if next_token is not None and not isinstance(next_token, str):
        return {"success": False, "status_code": 502, "detail": "Google Drive pagination token अवैध आहे."}
    return {"success": True, "files": files, "next_page_token": next_token}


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

def list_todoist_tasks(directory, limit=50, query=""):
    """List a bounded number of tasks; scans at most ten provider pages."""
    import httpx
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Todoist page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Todoist tasks मागवा.")
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Todoist शोध 200 अक्षरांपेक्षा कमी असावा.")
    saved = _credentials(directory)
    credential = saved.get("todoist") if isinstance(saved, dict) else None
    token = credential.get("api_token") if isinstance(credential, dict) else None
    if not isinstance(token, str) or not token.strip() or len(token) > 4096:
        raise RuntimeError("Todoist API token आधी जोडा.")
    needle = query.strip().casefold()
    tasks = []
    cursor = None
    pages = 0
    page_size = min(100, limit)
    while pages < 10 and len(tasks) < limit:
        params = {"limit": page_size}
        if cursor:
            params["cursor"] = cursor
        try:
            response = httpx.get("https://api.todoist.com/api/v1/tasks",
                headers={"Authorization": "Bearer " + token.strip()},
                params=params, timeout=25, follow_redirects=False)
        except httpx.HTTPError:
            return {"success": False, "status_code": 502, "detail": "Todoist नेटवर्क विनंती अयशस्वी झाली."}
        if response.status_code >= 400:
            return {"success": False, "status_code": response.status_code,
                    "detail": "Todoist tasks मिळाले नाहीत."}
        try:
            payload = response.json()
        except (ValueError, TypeError):
            return {"success": False, "status_code": 502, "detail": "Todoist कडून अवैध JSON प्रतिसाद मिळाला."}
        if isinstance(payload, list):
            rows, next_cursor = payload, None
        elif isinstance(payload, dict) and isinstance(payload.get("results"), list):
            rows = payload["results"]
            next_cursor = payload.get("next_cursor")
            if next_cursor is not None and (not isinstance(next_cursor, str) or len(next_cursor) > 2048):
                return {"success": False, "status_code": 502, "detail": "Todoist pagination प्रतिसाद अवैध आहे."}
        else:
            return {"success": False, "status_code": 502, "detail": "Todoist कडून अपेक्षित tasks यादी मिळाली नाही."}
        pages += 1
        for item in rows:
            if not isinstance(item, dict):
                continue
            task_id = item.get("id")
            title = item.get("content")
            if task_id is None or not isinstance(title, str) or not title.strip():
                continue
            if needle and needle not in title.casefold():
                continue
            due_value = item.get("due")
            due = due_value.get("date") if isinstance(due_value, dict) else None
            try:
                priority = int(item.get("priority", 1))
            except (TypeError, ValueError):
                priority = 1
            if priority < 1 or priority > 4:
                priority = 1
            raw_url = item.get("url")
            safe_url = ""
            if isinstance(raw_url, str):
                parsed = urlsplit(raw_url)
                if parsed.scheme == "https" and parsed.hostname in ("todoist.com", "app.todoist.com") and not parsed.username and not parsed.password:
                    safe_url = raw_url
            description = item.get("description")
            tasks.append({"id": str(task_id), "title": title,
                "description": description if isinstance(description, str) else "",
                "due": due if isinstance(due, str) else None, "priority": priority,
                "is_completed": bool(item.get("is_completed", False)), "url": safe_url})
            if len(tasks) >= limit:
                break
        cursor = next_cursor if isinstance(next_cursor, str) and next_cursor else None
        if not cursor or len(tasks) >= limit or isinstance(payload, list) or not needle:
            break
    return {"success": True, "tasks": tasks[:limit], "has_more": bool(cursor), "pages_scanned": pages}



def list_microsoft_todo_tasks(directory, max_results=50, query=""):
    """Read bounded Microsoft To Do tasks, validating Graph pagination and payloads."""
    import httpx
    from urllib.parse import quote, urlsplit

    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("Microsoft To Do page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Microsoft To Do tasks मागवा.")
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Microsoft To Do शोध 200 अक्षरांपेक्षा कमी असावा.")
    token = _credentials(directory).get("microsoft_todo", {}).get("access_token")
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError("Microsoft To Do खाते आधी authorize करा.")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    base = "https://graph.microsoft.com/v1.0/me/todo"
    max_pages = 10

    def graph_page(url, params, expected_path):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.hostname != "graph.microsoft.com"
                or parsed.username or parsed.password or parsed.port not in (None, 443)
                or parsed.path != expected_path):
            return None, {"success": False, "status_code": 502,
                          "detail": "Microsoft Graph pagination link अवैध आहे."}
        try:
            response = httpx.get(url, headers=headers, params=params, timeout=25,
                                 follow_redirects=False)
            if response.status_code >= 400:
                return None, {"success": False, "status_code": response.status_code,
                              "detail": "Microsoft To Do माहिती मिळाली नाही."}
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            return None, {"success": False, "status_code": 502,
                          "detail": "Microsoft To Do कडून वैध प्रतिसाद मिळाला नाही."}
        if not isinstance(payload, dict) or not isinstance(payload.get("value"), list):
            return None, {"success": False, "status_code": 502,
                          "detail": "Microsoft To Do प्रतिसादाचा आकार अवैध आहे."}
        return payload, None

    lists, list_more, list_url, list_params = [], False, base + "/lists", {
        "$top": 100, "$select": "id,displayName"
    }
    for page in range(max_pages):
        payload, error = graph_page(list_url, list_params, "/v1.0/me/todo/lists")
        if error:
            return error
        lists.extend(payload["value"])
        next_link = payload.get("@odata.nextLink")
        if not next_link:
            break
        if page == max_pages - 1:
            list_more = True
            break
        list_url, list_params = next_link, None

    needle = query.strip().casefold()
    tasks, pages_scanned, has_more = [], 0, list_more
    for task_list in lists:
        if len(tasks) >= limit:
            has_more = True
            break
        if not isinstance(task_list, dict):
            continue
        list_id = task_list.get("id")
        if not isinstance(list_id, str) or not list_id or len(list_id) > 256:
            continue
        safe_id = quote(list_id, safe="")
        expected = "/v1.0/me/todo/lists/" + safe_id + "/tasks"
        task_url, params = base + "/lists/" + safe_id + "/tasks", {
            "$top": min(100, limit), "$select": "id,title,body,dueDateTime,importance,status,lastModifiedDateTime"
        }
        for page in range(max_pages):
            if pages_scanned >= max_pages:
                has_more = True
                break
            payload, error = graph_page(task_url, params, expected)
            if error:
                return error
            pages_scanned += 1
            for item in payload["value"]:
                if not isinstance(item, dict):
                    continue
                task_id, title = item.get("id"), item.get("title")
                if not isinstance(task_id, str) or not task_id or len(task_id) > 256:
                    continue
                if not isinstance(title, str) or len(title) > 1000:
                    continue
                if needle and needle not in title.casefold():
                    continue
                due = item.get("dueDateTime")
                body = item.get("body")
                due = due if isinstance(due, dict) else {}
                body = body if isinstance(body, dict) else {}
                description = body.get("content", "")
                tasks.append({
                    "id": task_id, "list_id": list_id,
                    "list_name": str(task_list.get("displayName", ""))[:120],
                    "title": title, "description": description[:5000] if isinstance(description, str) else "",
                    "due": due.get("dateTime") if isinstance(due.get("dateTime"), str) else None,
                    "importance": item.get("importance") if item.get("importance") in ("low", "normal", "high") else "normal",
                    "status": item.get("status") if item.get("status") in ("notStarted", "inProgress", "completed", "waitingOnOthers", "deferred") else "notStarted",
                    "is_completed": item.get("status") == "completed",
                    "modified_at": item.get("lastModifiedDateTime") if isinstance(item.get("lastModifiedDateTime"), str) else None,
                })
                if len(tasks) >= limit:
                    has_more = bool(payload.get("@odata.nextLink")) or len(lists) > 1
                    break
            next_link = payload.get("@odata.nextLink")
            if len(tasks) >= limit:
                has_more = bool(next_link) or len(lists) > 1
                break
            if not next_link:
                break
            has_more = True
            if pages_scanned >= max_pages:
                break
            task_url, params = next_link, None
    return {"success": True, "tasks": tasks[:limit], "has_more": has_more}
def download_google_drive_file(directory, file_id):
    """Download one selected Drive file, streaming no more than 8 MB into memory."""
    import base64
    import httpx
    from urllib.parse import quote
    saved = _credentials(directory)
    account = saved.get("google_drive", {}) if isinstance(saved, dict) else {}
    access_token = account.get("access_token") if isinstance(account, dict) else None
    if not isinstance(access_token, str) or not access_token.strip():
        raise RuntimeError("Google Drive खाते आधी authorize करा.")
    file_id = str(file_id or "").strip()
    if not file_id or len(file_id) > 200 or not all(c.isalnum() or c in "_-" for c in file_id):
        raise ValueError("Google Drive file ID अवैध आहे.")
    headers = {"Authorization": "Bearer " + access_token}
    file_url = "https://www.googleapis.com/drive/v3/files/" + quote(file_id, safe="")
    try:
        meta = httpx.get(file_url, headers=headers, params={"fields": "id,name,mimeType"},
                         timeout=20, follow_redirects=False, trust_env=False)
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Google Drive फाइलची माहिती मिळाली नाही."}
    if meta.status_code >= 400:
        return {"success": False, "status_code": meta.status_code, "detail": "फाइलची माहिती मिळाली नाही."}
    try:
        info = meta.json()
    except (ValueError, TypeError):
        return {"success": False, "status_code": 502, "detail": "Google Drive फाइल metadata अवैध आहे."}
    if not isinstance(info, dict):
        return {"success": False, "status_code": 502, "detail": "Google Drive फाइल metadata अवैध आहे."}
    mime = info.get("mimeType", "application/octet-stream")
    name = info.get("name") or "drive-file"
    if not isinstance(mime, str) or not isinstance(name, str):
        return {"success": False, "status_code": 502, "detail": "Google Drive फाइल metadata अवैध आहे."}
    if mime.startswith("application/vnd.google-apps."):
        url = file_url + "/export"
        params = {"mimeType": "application/pdf"}
        if not name.lower().endswith(".pdf"):
            name += ".pdf"
        mime = "application/pdf"
    else:
        url = file_url
        params = {"alt": "media"}
    chunks = []
    total = 0
    try:
        with httpx.stream("GET", url, headers=headers, params=params, timeout=40,
                          follow_redirects=False, trust_env=False) as response:
            if response.status_code >= 400:
                return {"success": False, "status_code": response.status_code,
                        "detail": "Google Drive फाइल डाउनलोड करू शकले नाही."}
            for chunk in response.iter_bytes():
                if not chunk:
                    continue
                total += len(chunk)
                if total > 8_000_000:
                    return {"success": False, "status_code": 413,
                            "detail": "फाइल 8 MB पेक्षा मोठी आहे; डाउनलोड मर्यादा लागू आहे."}
                chunks.append(chunk)
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Google Drive डाउनलोडमध्ये नेटवर्क त्रुटी आली."}
    content = b"".join(chunks)
    return {"success": True, "name": name[:240], "mime_type": mime,
            "content_base64": base64.b64encode(content).decode("ascii")}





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
        elif action == "directions" and method == "POST" and connector_id == "google_maps":
            result = get_google_maps_directions(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "places" and method == "POST" and connector_id == "google_maps":
            result = search_google_maps_nearby(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "contacts" and method == "GET" and connector_id == "google_contacts":
            result = list_google_contacts(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "session" and method == "POST" and connector_id == "google_photos":
            body = _body(handler) if handler.headers.get("Content-Length", "0") != "0" else {}
            result = create_google_photos_picker_session(directory, body.get("max_item_count", 200))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "session" and method == "GET" and connector_id == "google_photos":
            query = parse_qs(urlsplit(handler.path).query)
            result = get_google_photos_picker_session(directory, query.get("session_id", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "session" and method == "DELETE" and connector_id == "google_photos":
            query = parse_qs(urlsplit(handler.path).query)
            result = delete_google_photos_picker_session(directory, query.get("session_id", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "media_items" and method == "GET" and connector_id == "google_photos":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_google_photos_picker_items(directory, query.get("session_id", [""])[0],
                query.get("page_size", ["100"])[0], query.get("page_token", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "microsoft_onedrive":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_onedrive_files(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "upload" and method == "POST" and connector_id == "microsoft_onedrive":
            result = upload_onedrive_text_file(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "GET" and connector_id == "asana":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_asana_tasks(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "GET" and connector_id == "todoist":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_todoist_tasks(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "POST" and connector_id == "asana":
            result = create_asana_task(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "issues" and method == "GET" and connector_id == "jira":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_jira_issues(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "pages" and method == "GET" and connector_id == "notion":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_notion_pages(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "issues" and method == "GET" and connector_id == "linear":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_linear_issues(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "playlists" and method == "GET" and connector_id == "spotify":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_spotify_playlists(directory, query.get("limit", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "dropbox":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_dropbox_files(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "upload" and method == "POST" and connector_id == "dropbox":
            result = upload_dropbox_text_file(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "messages" and method == "GET" and connector_id == "microsoft_outlook":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_outlook_messages(directory, query.get("max_results", ["25"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "channel" and method == "GET" and connector_id == "youtube":
            result = get_youtube_channel(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "videos" and method == "GET" and connector_id == "youtube":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_youtube_uploads(directory, query.get("max_results", ["25"])[0],
                query.get("page_token", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "GET" and connector_id == "google_tasks":
            result = list_google_tasks(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "POST" and connector_id == "google_tasks":
            result = create_google_task(directory, _body(handler))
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



def list_google_keep_notes(directory, page_size=50, query="", page_token=""):
    """Read one bounded Google Keep page and return a continuation token."""
    import httpx
    try:
        limit = int(page_size)
    except (TypeError, ValueError):
        raise ValueError("Google Keep page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Google Keep notes मागवा.")
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Google Keep शोध 200 अक्षरांपेक्षा कमी असावा.")
    saved = _credentials(directory)
    account = saved.get("google_keep", {}) if isinstance(saved, dict) else {}
    token = account.get("access_token") if isinstance(account, dict) else None
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError("Google Keep खाते आधी authorize करा.")

    needle = query.strip().casefold()
    if not isinstance(page_token, str) or len(page_token) > 4096:
        raise ValueError("Google Keep pagination token अवैध आहे.")
    page_token = page_token.strip()
    notes = []
    seen_tokens = {page_token} if page_token else set()
    max_pages = 10
    has_more = False
    next_page_token = None
    for page_number in range(max_pages):
        params = {"pageSize": limit}
        if page_token:
            params["pageToken"] = page_token
        try:
            response = httpx.get(
                "https://keep.googleapis.com/v1/notes",
                headers={"Authorization": "Bearer " + token},
                params=params, timeout=25, follow_redirects=False,
                trust_env=False)
        except httpx.HTTPError:
            return {"success": False, "status_code": 502,
                    "detail": "Google Keep शी संपर्क होऊ शकला नाही."}
        if response.status_code >= 400:
            return {"success": False, "status_code": response.status_code,
                    "detail": "Google Keep notes मिळाल्या नाहीत. Workspace खाते/API access तपासा."}
        try:
            payload = response.json()
        except (ValueError, TypeError):
            return {"success": False, "status_code": 502,
                    "detail": "Google Keep कडून अवैध प्रतिसाद मिळाला."}
        if not isinstance(payload, dict) or not isinstance(payload.get("notes", []), list):
            return {"success": False, "status_code": 502,
                    "detail": "Google Keep प्रतिसादाचा नमुना अवैध आहे."}

        for item in payload.get("notes", []):
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            if not isinstance(name, str) or not name.strip():
                continue
            if item.get("trashed") is True:
                continue
            title = item.get("title", "")
            title = title if isinstance(title, str) else ""
            body = item.get("body")
            text_part = body.get("text") if isinstance(body, dict) else None
            content = text_part.get("text", "") if isinstance(text_part, dict) else ""
            content = content if isinstance(content, str) else ""
            if needle and needle not in (title + "\n" + content).casefold():
                continue
            notes.append({"name": name, "title": title, "content": content,
                "created_at": item.get("createTime") if isinstance(item.get("createTime"), str) else None,
                "updated_at": item.get("updateTime") if isinstance(item.get("updateTime"), str) else None,
                "is_trashed": False})
            if len(notes) >= limit:
                break

        next_token = payload.get("nextPageToken", "")
        if not isinstance(next_token, str):
            return {"success": False, "status_code": 502,
                    "detail": "Google Keep pagination token अवैध आहे."}
        next_token = next_token.strip()
        if len(notes) >= limit:
            has_more = bool(next_token)
            next_page_token = next_token if has_more else None
            break
        if not next_token:
            break
        if next_token in seen_tokens or len(next_token) > 4096:
            return {"success": False, "status_code": 502,
                    "detail": "Google Keep pagination प्रतिसाद अवैध आहे."}
        seen_tokens.add(next_token)
        page_token = next_token
        if page_number == max_pages - 1:
            has_more = True
            next_page_token = next_token

    return {"success": True, "notes": notes[:limit], "has_more": has_more,
            "next_page_token": next_page_token, "pages_scanned": page_number + 1}


def list_trello_boards(directory, max_results=50, query=""):
    """List the authorized member's open Trello boards (read-only)."""
    import httpx
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("Trello board मर्यादा अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Trello boards मागवा.")
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Trello शोध 200 अक्षरांपेक्षा कमी असावा.")
    saved = _credentials(directory)
    saved = saved.get("trello", {}) if isinstance(saved, dict) else {}
    api_secret = os.getenv("TRELLO_API_SECRET", "").strip()
    if not isinstance(saved, dict) or not saved.get("access_token") or not saved.get("access_token_secret") or not api_secret:
        raise RuntimeError("Trello खाते आधी authorize करा आणि API secret configure करा.")
    url = "https://api.trello.com/1/members/me/boards?filter=open&fields=id,name,url,closed&lists=none"
    try:
        response = httpx.get(url, headers={"Authorization": _trello_oauth_header(
            "GET", url, api_secret, saved["access_token_secret"],
            {"oauth_token": saved["access_token"]})}, timeout=20,
            follow_redirects=False, trust_env=False)
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Trello शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Trello boards मिळाले नाहीत. खाते आणि परवानगी तपासा."}
    try:
        rows = response.json()
    except (ValueError, TypeError):
        return {"success": False, "status_code": 502, "detail": "Trello कडून अवैध प्रतिसाद मिळाला."}
    if not isinstance(rows, list):
        return {"success": False, "status_code": 502, "detail": "Trello boards प्रतिसादाचा नमुना अवैध आहे."}
    needle = query.strip().casefold()
    boards = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        board_id, name, board_url = item.get("id"), item.get("name"), item.get("url")
        if not isinstance(board_id, str) or not board_id or not isinstance(name, str):
            continue
        if needle and needle not in name.casefold():
            continue
        safe_url = board_url if isinstance(board_url, str) and board_url.startswith("https://trello.com/") else ""
        boards.append({"id": board_id, "name": name, "url": safe_url,
                       "closed": item.get("closed") is True})
        if len(boards) >= limit:
            break
    return {"success": True, "boards": boards}


def list_trello_cards(directory, board_id, max_results=100, query=""):
    """List cards on one authorized board; never mutate Trello data."""
    import httpx
    import re
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("Trello card मर्यादा अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Trello cards मागवा.")
    if not isinstance(board_id, str) or not re.fullmatch(r"[A-Za-z0-9]{8,32}", board_id):
        raise ValueError("Trello board ID अवैध आहे.")
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Trello शोध 200 अक्षरांपेक्षा कमी असावा.")
    saved = _credentials(directory)
    saved = saved.get("trello", {}) if isinstance(saved, dict) else {}
    api_secret = os.getenv("TRELLO_API_SECRET", "").strip()
    if not isinstance(saved, dict) or not saved.get("access_token") or not saved.get("access_token_secret") or not api_secret:
        raise RuntimeError("Trello खाते आधी authorize करा आणि API secret configure करा.")
    url = "https://api.trello.com/1/boards/" + board_id + "/cards?fields=id,name,desc,due,dueComplete,url,idList,closed&limit=" + str(limit)
    try:
        response = httpx.get(url, headers={"Authorization": _trello_oauth_header(
            "GET", url, api_secret, saved["access_token_secret"],
            {"oauth_token": saved["access_token"]})}, timeout=20,
            follow_redirects=False, trust_env=False)
    except httpx.HTTPError:
        return {"success": False, "status_code": 502, "detail": "Trello शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Trello cards मिळाले नाहीत. बोर्ड access तपासा."}
    try:
        rows = response.json()
    except (ValueError, TypeError):
        return {"success": False, "status_code": 502, "detail": "Trello कडून अवैध प्रतिसाद मिळाला."}
    if not isinstance(rows, list):
        return {"success": False, "status_code": 502, "detail": "Trello cards प्रतिसादाचा नमुना अवैध आहे."}
    needle = query.strip().casefold()
    cards = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        card_id, name = item.get("id"), item.get("name")
        if not isinstance(card_id, str) or not card_id or not isinstance(name, str):
            continue
        desc = item.get("desc", "")
        desc = desc if isinstance(desc, str) else ""
        if needle and needle not in (name + "\n" + desc).casefold():
            continue
        card_url = item.get("url")
        safe_url = card_url if isinstance(card_url, str) and card_url.startswith("https://trello.com/") else ""
        cards.append({"id": card_id, "name": name, "description": desc,
                      "due": item.get("due") if isinstance(item.get("due"), str) else None,
                      "due_complete": item.get("dueComplete") is True,
                      "url": safe_url,
                      "list_id": item.get("idList") if isinstance(item.get("idList"), str) else "",
                      "closed": item.get("closed") is True})
        if len(cards) >= limit:
            break
    return {"success": True, "cards": cards}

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
        elif action == "directions" and method == "POST" and connector_id == "google_maps":
            result = get_google_maps_directions(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "places" and method == "POST" and connector_id == "google_maps":
            result = search_google_maps_nearby(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "contacts" and method == "GET" and connector_id == "google_contacts":
            result = list_google_contacts(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "session" and method == "POST" and connector_id == "google_photos":
            body = _body(handler) if handler.headers.get("Content-Length", "0") != "0" else {}
            result = create_google_photos_picker_session(directory, body.get("max_item_count", 200))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "session" and method == "GET" and connector_id == "google_photos":
            query = parse_qs(urlsplit(handler.path).query)
            result = get_google_photos_picker_session(directory, query.get("session_id", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "session" and method == "DELETE" and connector_id == "google_photos":
            query = parse_qs(urlsplit(handler.path).query)
            result = delete_google_photos_picker_session(directory, query.get("session_id", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "media_items" and method == "GET" and connector_id == "google_photos":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_google_photos_picker_items(directory, query.get("session_id", [""])[0],
                query.get("page_size", ["100"])[0], query.get("page_token", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "microsoft_onedrive":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_onedrive_files(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "upload" and method == "POST" and connector_id == "microsoft_onedrive":
            result = upload_onedrive_text_file(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "GET" and connector_id == "asana":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_asana_tasks(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "GET" and connector_id == "todoist":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_todoist_tasks(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "repositories" and method == "GET" and connector_id == "github":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_github_repositories(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "issues" and method == "GET" and connector_id == "github":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_github_issues(directory, query.get("repository", [""])[0],
                query.get("state", ["open"])[0], query.get("max_results", ["30"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "issues" and method == "POST" and connector_id == "github":
            result = create_github_issue(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "pulls" and method == "GET" and connector_id == "github":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_github_pull_requests(directory, query.get("repository", [""])[0],
                query.get("state", ["open"])[0], query.get("max_results", ["30"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "runs" and method == "GET" and connector_id == "github":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_github_workflow_runs(directory, query.get("repository", [""])[0],
                query.get("max_results", ["20"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "media_players" and method == "GET" and connector_id == "home_assistant":
            result = list_home_assistant_media_players(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tv_control" and method == "POST" and connector_id == "home_assistant":
            result = control_home_assistant_media_player(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "trigger" and method == "POST" and connector_id == "zapier":
            result = trigger_zapier_webhook(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "values" and method == "GET" and connector_id == "google_sheets":
            query = parse_qs(urlsplit(handler.path).query)
            result = read_google_sheet_values(directory, query.get("spreadsheet_id", [""])[0], query.get("range", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "append" and method == "POST" and connector_id == "google_sheets":
            body = _body(handler)
            result = append_google_sheet_row(directory, body.get("spreadsheet_id", ""), body.get("range", ""), body.get("values"))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "trigger" and method == "POST" and connector_id == "zapier":
            result = trigger_zapier_webhook(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "boards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_boards(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "cards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_cards(directory, query.get("board_id", [""])[0],
                query.get("max_results", ["100"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "boards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_boards(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "cards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_cards(directory, query.get("board_id", [""])[0],
                query.get("max_results", ["100"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "boards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_boards(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "cards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_cards(directory, query.get("board_id", [""])[0],
                query.get("max_results", ["100"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "boards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_boards(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "cards" and method == "GET" and connector_id == "trello":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_trello_cards(directory, query.get("board_id", [""])[0],
                query.get("max_results", ["100"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "notes" and method == "GET" and connector_id == "google_keep":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_google_keep_notes(directory,
                query.get("page_size", ["50"])[0],
                query.get("query", [""])[0],
                query.get("page_token", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "GET" and connector_id == "microsoft_todo":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_microsoft_todo_tasks(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "POST" and connector_id == "asana":
            result = create_asana_task(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "issues" and method == "GET" and connector_id == "jira":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_jira_issues(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "pages" and method == "GET" and connector_id == "notion":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_notion_pages(directory, query.get("max_results", ["50"])[0], query.get("query", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "issues" and method == "GET" and connector_id == "linear":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_linear_issues(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "playlists" and method == "GET" and connector_id == "spotify":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_spotify_playlists(directory, query.get("limit", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "dropbox":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_dropbox_files(directory, query.get("max_results", ["50"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "upload" and method == "POST" and connector_id == "dropbox":
            result = upload_dropbox_text_file(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "messages" and method == "GET" and connector_id == "microsoft_outlook":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_outlook_messages(directory, query.get("max_results", ["25"])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "channel" and method == "GET" and connector_id == "youtube":
            result = get_youtube_channel(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "videos" and method == "GET" and connector_id == "youtube":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_youtube_uploads(directory, query.get("max_results", ["25"])[0],
                query.get("page_token", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "GET" and connector_id == "google_tasks":
            result = list_google_tasks(directory)
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "tasks" and method == "POST" and connector_id == "google_tasks":
            result = create_google_task(directory, _body(handler))
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "files" and method == "GET" and connector_id == "google_drive":
            query = parse_qs(urlsplit(handler.path).query)
            result = list_google_drive_files(directory, query.get("query", [""])[0],
                query.get("folder_id", [""])[0], query.get("page_token", [""])[0])
            handler.send_json(200 if result["success"] else result.get("status_code", 502), result)
        elif action == "download" and method == "GET" and connector_id == "google_drive":
            query = parse_qs(urlsplit(handler.path).query)
            result = download_google_drive_file(directory, query.get("file_id", [""])[0])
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



def trigger_zapier_webhook(directory, payload):
    """Send an explicitly requested event to a user-configured Zapier Catch Hook."""
    import httpx
    import json
    if not isinstance(payload, dict):
        raise ValueError("Webhook body अवैध आहे.")
    event, data = payload.get("event"), payload.get("data", {})
    if not isinstance(event, str) or not event.strip() or len(event.strip()) > 100:
        raise ValueError("Event नाव 1 ते 100 अक्षरांचे असावे.")
    if not isinstance(data, dict) or len(data) > 20:
        raise ValueError("Event data मध्ये कमाल 20 fields असावेत.")
    if any(not isinstance(k, str) or not k.strip() or len(k) > 80 for k in data):
        raise ValueError("Event data field नाव अवैध आहे.")
    try:
        encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        raise ValueError("Event data JSON स्वरूपात असणे आवश्यक आहे.")
    if len(encoded.encode("utf-8")) > 12000:
        raise ValueError("Event data 12 KB पेक्षा मोठा असू शकत नाही.")
    webhook = _credentials(directory).get("zapier", {}).get("webhook_url", "")
    if not _is_valid_zapier_webhook_url(webhook):
        raise RuntimeError("वैध Zapier Catch Hook URL आधी जोडा.")
    try:
        response = httpx.post(webhook, json={"source": "SHIVAM", "event": event.strip(), "data": data},
                              timeout=15, follow_redirects=False, trust_env=False)
    except httpx.HTTPError:
        return {"success": False, "detail": "Zapier webhook पर्यंत पोहोचता आले नाही."}
    if response.status_code >= 300:
        return {"success": False, "status_code": response.status_code, "detail": "Zapier ने webhook स्वीकारला नाही."}
    return {"success": True, "status_code": response.status_code, "event": event.strip()}
def _body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0 or length > 16384:
        raise ValueError("Request body size invalid.")
    value = json.loads(handler.rfile.read(length).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Request body must be an object.")
    return value

def list_microsoft_todo_tasks(directory, max_results=50, query=""):
    """Read bounded Microsoft To Do tasks, validating Graph pagination and payloads."""
    import httpx
    from urllib.parse import quote, urlsplit

    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        raise ValueError("Microsoft To Do page size अवैध आहे.")
    if limit < 1 or limit > 100:
        raise ValueError("एका विनंतीत 1 ते 100 Microsoft To Do tasks मागवा.")
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Microsoft To Do शोध 200 अक्षरांपेक्षा कमी असावा.")
    token = _credentials(directory).get("microsoft_todo", {}).get("access_token")
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError("Microsoft To Do खाते आधी authorize करा.")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    base = "https://graph.microsoft.com/v1.0/me/todo"
    max_pages = 10

    def graph_page(url, params, expected_path):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.hostname != "graph.microsoft.com"
                or parsed.username or parsed.password or parsed.port not in (None, 443)
                or parsed.path != expected_path):
            return None, {"success": False, "status_code": 502,
                          "detail": "Microsoft Graph pagination link अवैध आहे."}
        try:
            response = httpx.get(url, headers=headers, params=params, timeout=25,
                                 follow_redirects=False)
            if response.status_code >= 400:
                return None, {"success": False, "status_code": response.status_code,
                              "detail": "Microsoft To Do माहिती मिळाली नाही."}
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            return None, {"success": False, "status_code": 502,
                          "detail": "Microsoft To Do कडून वैध प्रतिसाद मिळाला नाही."}
        if not isinstance(payload, dict) or not isinstance(payload.get("value"), list):
            return None, {"success": False, "status_code": 502,
                          "detail": "Microsoft To Do प्रतिसादाचा आकार अवैध आहे."}
        return payload, None

    lists, list_more, list_url, list_params = [], False, base + "/lists", {
        "$top": 100, "$select": "id,displayName"
    }
    for page in range(max_pages):
        payload, error = graph_page(list_url, list_params, "/v1.0/me/todo/lists")
        if error:
            return error
        lists.extend(payload["value"])
        next_link = payload.get("@odata.nextLink")
        if not next_link:
            break
        if page == max_pages - 1:
            list_more = True
            break
        list_url, list_params = next_link, None

    needle = query.strip().casefold()
    tasks, pages_scanned, has_more = [], 0, list_more
    for task_list in lists:
        if len(tasks) >= limit:
            has_more = True
            break
        if not isinstance(task_list, dict):
            continue
        list_id = task_list.get("id")
        if not isinstance(list_id, str) or not list_id or len(list_id) > 256:
            continue
        safe_id = quote(list_id, safe="")
        expected = "/v1.0/me/todo/lists/" + safe_id + "/tasks"
        task_url, params = base + "/lists/" + safe_id + "/tasks", {
            "$top": min(100, limit), "$select": "id,title,body,dueDateTime,importance,status,lastModifiedDateTime"
        }
        for page in range(max_pages):
            if pages_scanned >= max_pages:
                has_more = True
                break
            payload, error = graph_page(task_url, params, expected)
            if error:
                return error
            pages_scanned += 1
            for item in payload["value"]:
                if not isinstance(item, dict):
                    continue
                task_id, title = item.get("id"), item.get("title")
                if not isinstance(task_id, str) or not task_id or len(task_id) > 256:
                    continue
                if not isinstance(title, str) or len(title) > 1000:
                    continue
                if needle and needle not in title.casefold():
                    continue
                due = item.get("dueDateTime")
                body = item.get("body")
                due = due if isinstance(due, dict) else {}
                body = body if isinstance(body, dict) else {}
                description = body.get("content", "")
                tasks.append({
                    "id": task_id, "list_id": list_id,
                    "list_name": str(task_list.get("displayName", ""))[:120],
                    "title": title, "description": description[:5000] if isinstance(description, str) else "",
                    "due": due.get("dateTime") if isinstance(due.get("dateTime"), str) else None,
                    "importance": item.get("importance") if item.get("importance") in ("low", "normal", "high") else "normal",
                    "status": item.get("status") if item.get("status") in ("notStarted", "inProgress", "completed", "waitingOnOthers", "deferred") else "notStarted",
                    "is_completed": item.get("status") == "completed",
                    "modified_at": item.get("lastModifiedDateTime") if isinstance(item.get("lastModifiedDateTime"), str) else None,
                })
                if len(tasks) >= limit:
                    has_more = bool(payload.get("@odata.nextLink")) or len(lists) > 1
                    break
            next_link = payload.get("@odata.nextLink")
            if len(tasks) >= limit:
                has_more = bool(next_link) or len(lists) > 1
                break
            if not next_link:
                break
            has_more = True
            if pages_scanned >= max_pages:
                break
            task_url, params = next_link, None
    return {"success": True, "tasks": tasks[:limit], "has_more": has_more}

def _body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0 or length > 16384:
        raise ValueError("Request body size invalid.")
    value = json.loads(handler.rfile.read(length).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Request body must be an object.")
    return value
