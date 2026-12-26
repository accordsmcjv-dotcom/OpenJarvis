"""Bounded Google Sheets value access for SHIVAM."""
import json
import re
from urllib.parse import quote

import httpx

API = "https://sheets.googleapis.com/v4/spreadsheets"
MAX_ROWS = 100
MAX_COLUMNS = 20
MAX_RESPONSE_BYTES = 2_000_000


def _token(directory):
    from service_connectors import _credentials
    token = _credentials(directory).get("google_sheets", {}).get("access_token")
    if not token:
        raise RuntimeError("Google Sheets खाते आधी authorize करा.")
    return token


def _column_number(value):
    number = 0
    for char in value.replace("$", ""):
        number = number * 26 + ord(char) - 64
    return number


def _column_name(number):
    chars = []
    while number:
        number, remainder = divmod(number - 1, 26)
        chars.append(chr(65 + remainder))
    return "".join(reversed(chars))


def _validate(spreadsheet_id, range_a1):
    spreadsheet_id = str(spreadsheet_id or "").strip()
    range_a1 = str(range_a1 or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,200}", spreadsheet_id):
        raise ValueError("Google Sheet ID अवैध आहे.")
    if not range_a1 or len(range_a1) > 200 or any(c in range_a1 for c in "\r\n"):
        raise ValueError("Sheet range आवश्यक आहे (उदा. Sheet1!A1:D20).")
    return spreadsheet_id, range_a1


def _bounded_range(range_a1):
    """Clamp A1 notation before the HTTP request to at most 100x20 cells."""
    pattern = re.compile(
        r"(?:(?P<sheet>'(?:[^']|'')+'|[^!]+)!)?"
        r"(?P<start_col>\$?[A-Z]{1,3})(?P<start_row>\$?\d+)?"
        r"(?::(?P<end_col>\$?[A-Z]{1,3})?(?P<end_row>\$?\d+)?)?"
    )
    match = pattern.fullmatch(range_a1)
    if not match:
        raise ValueError("फक्त स्पष्ट A1 cell range वापरा (उदा. Sheet1!A1:D20).")
    start_col = _column_number(match.group("start_col"))
    start_row = int((match.group("start_row") or "1").replace("$", ""))
    if start_col < 1 or start_row < 1:
        raise ValueError("Sheet range मधील सुरुवातीचा cell अवैध आहे.")
    has_end = ":" in range_a1.split("!", 1)[-1]
    end_col_raw = match.group("end_col")
    end_row_raw = match.group("end_row")
    requested_end_col = _column_number(end_col_raw) if end_col_raw else (start_col + MAX_COLUMNS - 1 if has_end else start_col)
    requested_end_row = int(end_row_raw.replace("$", "")) if end_row_raw else (start_row + MAX_ROWS - 1 if has_end else start_row)
    if requested_end_col < start_col or requested_end_row < start_row:
        raise ValueError("Sheet range उलट क्रमात आहे.")
    end_col = min(requested_end_col, start_col + MAX_COLUMNS - 1)
    end_row = min(requested_end_row, start_row + MAX_ROWS - 1)
    sheet = match.group("sheet")
    prefix = sheet + "!" if sheet else ""
    start = _column_name(start_col) + str(start_row)
    end = _column_name(end_col) + str(end_row)
    return prefix + start + (":" + end if has_end or end != start else "")


def read_values(directory, spreadsheet_id, range_a1):
    spreadsheet_id, range_a1 = _validate(spreadsheet_id, range_a1)
    bounded = _bounded_range(range_a1)
    url = f"{API}/{spreadsheet_id}/values/{quote(bounded, safe='!:$')}"
    chunks, size = [], 0
    try:
        with httpx.stream(
            "GET", url,
            headers={"Authorization": "Bearer " + _token(directory)},
            timeout=25, follow_redirects=False, trust_env=False,
        ) as response:
            if response.status_code >= 400:
                return {"success": False, "status_code": response.status_code,
                        "detail": "Google Sheet मधील माहिती वाचता आली नाही. Sheet ID, range आणि access तपासा."}
            for chunk in response.iter_bytes():
                size += len(chunk)
                if size > MAX_RESPONSE_BYTES:
                    return {"success": False, "status_code": 413,
                            "detail": "Google Sheet प्रतिसाद 2 MB मर्यादेपेक्षा मोठा आहे; लहान range निवडा."}
                chunks.append(chunk)
        payload = json.loads(b"".join(chunks).decode("utf-8"))
    except (httpx.HTTPError, UnicodeDecodeError, json.JSONDecodeError):
        return {"success": False, "status_code": 502,
                "detail": "Google Sheets कडून वैध प्रतिसाद मिळाला नाही."}
    if not isinstance(payload, dict) or not isinstance(payload.get("values", []), list):
        return {"success": False, "status_code": 502,
                "detail": "Google Sheets प्रतिसादाचा आकार अवैध आहे."}
    values = payload.get("values", [])
    values = [row[:MAX_COLUMNS] for row in values[:MAX_ROWS] if isinstance(row, list)]
    return {"success": True, "range": payload.get("range", bounded), "values": values}


def append_row(directory, spreadsheet_id, range_a1, values):
    spreadsheet_id, range_a1 = _validate(spreadsheet_id, range_a1)
    if not isinstance(values, list) or not 1 <= len(values) <= MAX_COLUMNS:
        raise ValueError("एका ओळीत 1 ते 20 मूल्ये द्या.")
    if any(not isinstance(value, (str, int, float, bool)) or len(str(value)) > 5000 for value in values):
        raise ValueError("प्रत्येक cell चे मूल्य 5000 अक्षरांपेक्षा कमी असावे.")
    response = httpx.post(
        f"{API}/{spreadsheet_id}/values/{quote(range_a1, safe='!:$')}:append",
        params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
        headers={"Authorization": "Bearer " + _token(directory)},
        json={"values": [values]},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Sheet मध्ये ओळ जोडता आली नाही. Sheet ID, range आणि edit access तपासा."}
    payload = response.json().get("updates", {})
    return {"success": True, "updated_range": payload.get("updatedRange", "")}
