"""Safe Home Assistant media-player controls for SHIVAM."""
import ipaddress
from urllib.parse import urlsplit
import re
import httpx


def _config(directory):
    from service_connectors import _credentials
    saved = _credentials(directory).get("home_assistant", {})
    base_url = str(saved.get("base_url", "")).strip().rstrip("/")
    token = str(saved.get("token", "")).strip()
    try:
        parsed = urlsplit(base_url)
        host = parsed.hostname
        address = ipaddress.ip_address(host) if host else None
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError:
        address, parsed, port = None, None, None
    # The token is sent only to a literal private-LAN IP. Hostnames are rejected
    # to prevent DNS rebinding, and public/loopback/link-local/reserved targets
    # are never contacted. Home Assistant's standard ports are the only ports
    # accepted; redirects and environment proxies are disabled below.
    allowed_v4 = tuple(ipaddress.ip_network(x) for x in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
    allowed_v6 = (ipaddress.ip_network("fc00::/7"),)
    private_lan = bool(address and (
        (address.version == 4 and any(address in network for network in allowed_v4))
        or (address.version == 6 and any(address in network for network in allowed_v6))
    ))
    valid_scheme = bool(parsed and parsed.scheme in ("http", "https"))
    valid_port = bool(parsed and ((port == 8123) or (port == 443 and parsed.scheme == "https")))
    if (not valid_scheme or not private_lan or not valid_port or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        raise RuntimeError("Home Assistant साठी खाजगी LAN IP आणि सुरक्षित port 8123 किंवा HTTPS 443 वापरा.")
    if not token:
        raise RuntimeError("Home Assistant long-lived access token आवश्यक आहे.")
    return base_url, token


def _request(directory, method, path, payload=None):
    base_url, token = _config(directory)
    try:
        response = httpx.request(
            method, base_url + path,
            headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
            json=payload, timeout=15, follow_redirects=False, trust_env=False,
        )
    except httpx.HTTPError:
        return None, {"success": False, "detail": "Home Assistant शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return None, {"success": False, "status_code": response.status_code,
                      "detail": "Home Assistant ने विनंती नाकारली. URL, token आणि entity तपासा."}
    try:
        return response.json(), None
    except (ValueError, TypeError):
        return None, {"success": False, "status_code": 502, "detail": "Home Assistant कडून अवैध प्रतिसाद."}


def list_media_players(directory):
    data, error = _request(directory, "GET", "/api/states")
    if error:
        return error
    if not isinstance(data, list):
        return {"success": False, "status_code": 502, "detail": "Home Assistant states प्रतिसादाचा आकार अवैध आहे."}
    entities = []
    for item in data:
        if not isinstance(item, dict):
            continue
        entity_id = item.get("entity_id")
        if not isinstance(entity_id, str) or not entity_id.startswith("media_player."):
            continue
        attrs = item.get("attributes") if isinstance(item.get("attributes"), dict) else {}
        sources = attrs.get("source_list")
        sources = sources if isinstance(sources, list) else []
        entities.append({
            "entity_id": entity_id[:120],
            "name": str(attrs.get("friendly_name") or entity_id)[:120],
            "state": str(item.get("state", ""))[:40],
            "source_list": [x[:100] for x in sources[:30] if isinstance(x, str)],
            "volume_level": attrs.get("volume_level") if isinstance(attrs.get("volume_level"), (int, float)) else None,
        })
    return {"success": True, "media_players": entities[:100]}


def control_media_player(directory, payload):
    if not isinstance(payload, dict):
        raise ValueError("TV नियंत्रण माहिती अवैध आहे.")
    entity_id = str(payload.get("entity_id", "")).strip()
    if len(entity_id) > 120 or not re.fullmatch(r"media_player\.[A-Za-z0-9_]+", entity_id):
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
