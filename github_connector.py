"""Bounded GitHub project actions for SHIVAM."""
import re

import httpx

API = "https://api.github.com"
HEADERS = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}


def _token(directory):
    from service_connectors import _credentials
    token = _credentials(directory).get("github", {}).get("access_token")
    if not token:
        raise RuntimeError("GitHub खाते आधी authorize करा.")
    return token


def _repo_name(value):
    value = str(value or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", value) or value.endswith(".git"):
        raise ValueError("Repository नाव owner/repository स्वरूपात द्या.")
    return value


def _limit(value, default=30):
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValueError("निकालांची मर्यादा अवैध आहे.")
    if value < 1 or value > 100:
        raise ValueError("एका विनंतीत 1 ते 100 निकाल मागवा.")
    return value


def _request(directory, method, path, *, params=None, json=None):
    try:
        response = httpx.request(
            method, API + path,
            headers={**HEADERS, "Authorization": "Bearer " + _token(directory)},
            params=params, json=json, timeout=20,
        )
    except httpx.HTTPError:
        return None, {"success": False, "detail": "GitHub शी संपर्क होऊ शकला नाही."}
    if response.status_code >= 400:
        return None, {"success": False, "status_code": response.status_code,
                      "detail": "GitHub ने विनंती नाकारली. खाते, repository आणि परवानगी तपासा."}
    try:
        return response.json(), None
    except ValueError:
        return None, {"success": False, "status_code": 502, "detail": "GitHub कडून अवैध प्रतिसाद मिळाला."}


def list_repositories(directory, max_results=50):
    limit = _limit(max_results)
    data, error = _request(directory, "GET", "/user/repos", params={
        "sort": "updated", "direction": "desc", "per_page": limit,
        "affiliation": "owner,collaborator,organization_member",
    })
    if error:
        return error
    repos = []
    for item in data if isinstance(data, list) else []:
        repos.append({
            "full_name": str(item.get("full_name", "")),
            "description": str(item.get("description") or "")[:300],
            "private": bool(item.get("private", False)),
            "default_branch": str(item.get("default_branch", "")),
            "updated_at": item.get("updated_at"),
            "url": str(item.get("html_url", "")),
        })
    return {"success": True, "repositories": repos}


def list_issues(directory, repository, state="open", max_results=30):
    repo = _repo_name(repository)
    state = str(state or "open")
    if state not in ("open", "closed", "all"):
        raise ValueError("Issue state open, closed किंवा all असावा.")
    data, error = _request(directory, "GET", f"/repos/{repo}/issues", params={
        "state": state, "per_page": _limit(max_results), "sort": "updated", "direction": "desc",
    })
    if error:
        return error
    issues = []
    for item in data if isinstance(data, list) else []:
        if "pull_request" in item:
            continue
        issues.append({
            "number": item.get("number"), "title": str(item.get("title", ""))[:200],
            "state": str(item.get("state", "")), "body": str(item.get("body") or "")[:500],
            "url": str(item.get("html_url", "")),
            "updated_at": item.get("updated_at"),
            "labels": [str(label.get("name", "")) for label in item.get("labels", [])[:10]],
        })
    return {"success": True, "issues": issues}


def list_pull_requests(directory, repository, state="open", max_results=30):
    repo = _repo_name(repository)
    state = str(state or "open")
    if state not in ("open", "closed", "all"):
        raise ValueError("Pull Request state open, closed किंवा all असावा.")
    data, error = _request(directory, "GET", f"/repos/{repo}/pulls", params={
        "state": state, "per_page": _limit(max_results), "sort": "updated", "direction": "desc",
    })
    if error:
        return error
    pulls = []
    for item in data if isinstance(data, list) else []:
        pulls.append({
            "number": item.get("number"), "title": str(item.get("title", ""))[:200],
            "state": str(item.get("state", "")), "draft": bool(item.get("draft", False)),
            "head": str(item.get("head", {}).get("ref", "")),
            "base": str(item.get("base", {}).get("ref", "")),
            "url": str(item.get("html_url", "")), "updated_at": item.get("updated_at"),
        })
    return {"success": True, "pull_requests": pulls}


def list_workflow_runs(directory, repository, max_results=20):
    repo = _repo_name(repository)
    data, error = _request(directory, "GET", f"/repos/{repo}/actions/runs", params={
        "per_page": _limit(max_results),
    })
    if error:
        return error
    runs = []
    for item in (data or {}).get("workflow_runs", []):
        runs.append({
            "id": item.get("id"), "name": str(item.get("name", ""))[:120],
            "event": str(item.get("event", "")), "status": str(item.get("status", "")),
            "conclusion": item.get("conclusion"), "run_number": item.get("run_number"),
            "branch": str(item.get("head_branch", "")), "url": str(item.get("html_url", "")),
            "created_at": item.get("created_at"),
        })
    return {"success": True, "workflow_runs": runs}


def create_issue(directory, payload):
    if not isinstance(payload, dict):
        raise ValueError("Issue माहिती अवैध आहे.")
    repo = _repo_name(payload.get("repository"))
    title = str(payload.get("title") or "").strip()
    body = str(payload.get("body") or "")
    if not title or len(title) > 200:
        raise ValueError("Issue शीर्षक 1 ते 200 अक्षरांचे असावे.")
    if len(body) > 10000:
        raise ValueError("Issue वर्णन 10,000 अक्षरांपेक्षा मोठे असू शकत नाही.")
    labels = payload.get("labels", [])
    if not isinstance(labels, list) or len(labels) > 10 or any(not isinstance(x, str) or not x.strip() or len(x) > 50 for x in labels):
        raise ValueError("कमाल 10 वैध labels द्या.")
    data, error = _request(directory, "POST", f"/repos/{repo}/issues", json={
        "title": title, "body": body, "labels": labels,
    })
    if error:
        return error
    return {"success": True, "issue": {
        "number": data.get("number"), "title": data.get("title"),
        "state": data.get("state"), "url": data.get("html_url"),
    }}
