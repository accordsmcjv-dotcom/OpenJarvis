"""Safe Home Assistant media-player controls for SHIVAM."""
from urllib.parse import urlsplit
import httpx


def _config(directory):
    from service_connectors import _credentials
    saved = _credentials(directory).get("home_assistant", {})
    base_url = str(saved.get("base_url", "")).strip().rstrip("/")
    token = str(saved.get("token", "")).strip()
    parsed = urlsplit(base_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise RuntimeError("Home Assistant URL आणि token आधी योग्य प्रकारे जतन करा.")
    if not token:
        raise RuntimeError("Home Assistant long-lived access token आवश्यक आहे.")
    return base_url, token


def _request(directory, method, path, payload=None):
    base_url, token = _config(directory)
    try:
        response = httpx.request(
            method, base_url + path,
            headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
            json=payload, timeout=15, follow_redirects=False,
        )
    except httpx.HTTPError:
        return None, {"success": False, "detail": "Home Assistant शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return None, {"success": False, "status_code": response.status_code,
                      "detail": "Home Assistant ने विनंती नाकारली. URL, token आणि entity तपासा."}
    try:
        return response.json(), None
    except ValueError:
        return None, {"success": False, "status_code": 502, "detail": "Home Assistant कडून अवैध प्रतिसाद."}


def list_media_players(directory):
    data, error = _request(directory, "GET", "/api/states")
    if error:
        return error
    entities = []
    for item in data if isinstance(data, list) else []:
        if not isinstance(item, dict) or item.get("entity_id", "").split(".", 1)[0] != "media_player":
            continue
        attrs = item.get("attributes") if isinstance(item.get("attributes"), dict) else {}
        entities.append({
            "entity_id": str(item.get("entity_id", "")),
            "name": str(attrs.get("friendly_name") or item.get("entity_id", ""))[:120],
            "state": str(item.get("state", ""))[:40],
            "source_list": [str(x)[:100] for x in attrs.get("source_list", [])[:30] if isinstance(x, str)],
            "volume_level": attrs.get("volume_level"),
        })
    return {"success": True, "media_players": entities[:100]}


def control_media_player(directory, payload):
    if not isinstance(payload, dict):
        raise ValueError("TV नियंत्रण माहिती अवैध आहे.")
    entity_id = str(payload.get("entity_id", "")).strip()
    if len(entity_id) > 120 or not entity_id.startswith("media_player.") or not entity_id.replace(".", "_").replace("-", "_").isalnum():
        raise ValueError("वैध media_player entity निवडा.")
    action = str(payload.get("action", "")).strip()
    allowed = {"turn_on", "turn_off", "media_play_pause", "volume_set", "select_source"}
    if action not in allowed:
        raise ValueError("ही TV क्रिया समर्थित नाही.")
    service_data = {"entity_id": entity_id}
    if action == "volume_set":
        try:
            level = float(payload.get("volume_level"))
        except (TypeError, ValueError):
            raise ValueError("आवाजाची पातळी 0 ते 1 दरम्यान द्या.")
        if not 0 <= level <= 1:
            raise ValueError("आवाजाची पातळी 0 ते 1 दरम्यान द्या.")
        service_data["volume_level"] = level
    if action == "select_source":
        source = str(payload.get("source", "")).strip()
        if not source or len(source) > 100 or any(ord(c) < 32 for c in source):
            raise ValueError("TV source नाव अवैध आहे.")
        service_data["source"] = source
    data, error = _request(directory, "POST", "/api/services/media_player/" + action, service_data)
    if error:
        return error
    return {"success": True, "action": action, "entity_id": entity_id}
