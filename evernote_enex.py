"""Safe, local, read-only Evernote ENEX import and search."""
import hashlib
import json
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

MAX_ARCHIVE_BYTES = 5 * 1024 * 1024
MAX_NOTES_PER_ARCHIVE = 500
MAX_NOTE_TEXT = 100000
MAX_SEARCH_RESULTS = 100
MAX_INDEX_NOTES = 10000


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        value = re.sub(r"\s+", " ", data or "").strip()
        if value:
            self.parts.append(value)


def _plain_text(value):
    parser = _TextExtractor()
    parser.feed(value or "")
    parser.close()
    return " ".join(parser.parts)[:MAX_NOTE_TEXT]


def _load_index(path):
    """Return [] only when the index is absent; never erase a corrupt index."""
    try:
        with open(path, "r", encoding="utf-8") as stream:
            saved = json.load(stream)
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Evernote स्थानिक Index वाचता आला नाही; मूळ फाइल सुरक्षित ठेवली आहे.") from exc
    if not isinstance(saved, list):
        raise RuntimeError("Evernote स्थानिक Index ची रचना चुकीची आहे; मूळ फाइल सुरक्षित ठेवली आहे.")
    for item in saved:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise RuntimeError("Evernote स्थानिक Index मधील नोंद अवैध आहे; मूळ फाइल सुरक्षित ठेवली आहे.")
        if not isinstance(item.get("tags", []), list) or any(not isinstance(tag, str) for tag in item.get("tags", [])):
            raise RuntimeError("Evernote स्थानिक Index मधील Tags अवैध आहेत; मूळ फाइल सुरक्षित ठेवली आहे.")
    return saved


def _save_index(path, notes):
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".evernote-index-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(notes, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def import_enex(directory, filename, content):
    filename = str(filename or "").strip()
    if not filename.lower().endswith(".enex"):
        raise ValueError("फक्त Evernote .enex फाइल स्वीकारली जाते.")
    if not isinstance(content, str) or not content:
        raise ValueError("ENEX फाइल रिकामी आहे.")
    if len(content.encode("utf-8")) > MAX_ARCHIVE_BYTES:
        raise ValueError("ENEX फाइल 5 MB पेक्षा मोठी आहे.")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise ValueError("ENEX XML format वैध नाही.") from exc
    if root.tag != "en-export":
        raise ValueError("ही वैध Evernote ENEX फाइल नाही.")
    nodes = root.findall("note")
    if len(nodes) > MAX_NOTES_PER_ARCHIVE:
        raise ValueError("एका ENEX फाइलमध्ये जास्तीत जास्त 500 नोट्स स्वीकारल्या जातात.")
    notes = []
    for node in nodes:
        title = (node.findtext("title") or "Untitled").strip()[:500]
        body = _plain_text(node.findtext("content") or "")
        guid = (node.findtext("guid") or "").strip()
        created = (node.findtext("created") or "").strip()
        updated = (node.findtext("updated") or "").strip()
        tags = [item.text.strip()[:100] for item in node.findall("tag") if item.text and item.text.strip()]
        if guid:
            note_id = guid
        else:
            identity = json.dumps([title, created, body, tags], ensure_ascii=False, separators=(",", ":"))
            note_id = "sha256:" + hashlib.sha256(identity.encode("utf-8")).hexdigest()
        notes.append({"id": note_id, "title": title, "content": body,
                      "created": created, "updated": updated, "tags": tags})

    path = os.path.join(directory, "evernote_notes.json")
    saved = _load_index(path)
    indexed = {item["id"]: item for item in saved}
    for note in notes:
        indexed[note["id"]] = note
    if len(indexed) > MAX_INDEX_NOTES:
        raise ValueError("स्थानिक Index मध्ये जास्तीत जास्त 10000 नोट्स ठेवता येतात; कोणतीही जुनी नोट वगळलेली नाही.")
    result = list(indexed.values())
    _save_index(path, result)
    return {"success": True, "imported": len(notes), "total": len(result),
            "message": str(len(notes)) + " Evernote notes SHIVAM मध्ये आयात झाल्या."}


def search_notes(directory, query="", limit=50):
    try:
        limit = int(limit)
    except (TypeError, ValueError) as exc:
        raise ValueError("शोध मर्यादा अवैध आहे.") from exc
    if limit < 1 or limit > MAX_SEARCH_RESULTS:
        raise ValueError("एका शोधात 1 ते 100 नोंदी दाखवा.")
    query = str(query or "").strip()
    if len(query) > 200:
        raise ValueError("शोध 200 अक्षरांपेक्षा मोठा असू नये.")
    notes = _load_index(os.path.join(directory, "evernote_notes.json"))
    needle = query.casefold()
    found = []
    for item in notes:
        tags = item.get("tags", [])
        if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
            raise RuntimeError("Evernote स्थानिक Index मधील Tags अवैध आहेत.")
        searchable = " ".join([str(item.get("title", "")), str(item.get("content", "")), *tags])
        if not needle or needle in searchable.casefold():
            found.append(item)
    return {"success": True, "notes": list(reversed(found))[:limit],
            "total": min(len(found), limit)}
