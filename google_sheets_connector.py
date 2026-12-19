"""Bounded Google Sheets value access for SHIVAM."""
import re
from urllib.parse import quote

import httpx

API = "https://sheets.googleapis.com/v4/spreadsheets"


def _token(directory):
    from service_connectors import _credentials
    token = _credentials(directory).get("google_sheets", {}).get("access_token")
    if not token:
        raise RuntimeError("Google Sheets खाते आधी authorize करा.")
    return token


def _validate(spreadsheet_id, range_a1):
    spreadsheet_id = str(spreadsheet_id or "").strip()
    range_a1 = str(range_a1 or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,200}", spreadsheet_id):
        raise ValueError("Google Sheet ID अवैध आहे.")
    if not range_a1 or len(range_a1) > 200 or any(c in range_a1 for c in "\r\n"):
        raise ValueError("Sheet range आवश्यक आहे (उदा. Sheet1!A1:D20).")
    return spreadsheet_id, range_a1


def read_values(directory, spreadsheet_id, range_a1):
    spreadsheet_id, range_a1 = _validate(spreadsheet_id, range_a1)
    response = httpx.get(
        f"{API}/{spreadsheet_id}/values/{quote(range_a1, safe='!:$')}",
        headers={"Authorization": "Bearer " + _token(directory)},
        timeout=25,
    )
    if response.status_code >= 400:
        return {"success": False, "status_code": response.status_code,
                "detail": "Google Sheet मधील माहिती वाचता आली नाही. Sheet ID, range आणि access तपासा."}
    payload = response.json()
    values = payload.get("values", [])
    if not isinstance(values, list):
        values = []
    values = [row[:20] for row in values[:100] if isinstance(row, list)]
    return {"success": True, "range": payload.get("range", range_a1), "values": values}


def append_row(directory, spreadsheet_id, range_a1, values):
    spreadsheet_id, range_a1 = _validate(spreadsheet_id, range_a1)
    if not isinstance(values, list) or not 1 <= len(values) <= 20:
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
