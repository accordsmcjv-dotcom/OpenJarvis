"""Persistence, template rendering, export, validation, and API tests."""

import zipfile
from io import BytesIO

import httpx
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.document_creator import DocumentStore
from openjarvis.server.document_creator_routes import router


def _client(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.document_creator_store = DocumentStore(str(tmp_path / "api.sqlite3"))
    return TestClient(app)


def test_templates_render_markdown_and_text():
    from openjarvis.document_creator.store import render_document

    result = render_document("Project", "project_plan", "Ship feature", "markdown")
    assert result.startswith("# Project")
    assert "## टप्पे" in result
    assert "## अतिरिक्त माहिती" in result
    text = render_document("Letter", "letter", "Hello", "text")
    assert "विषय" in text
    assert "Hello" in text


def test_store_crud_search_and_isolation(tmp_path):
    first = DocumentStore(str(tmp_path / "first.sqlite3"))
    second = DocumentStore(str(tmp_path / "second.sqlite3"))
    item = first.create("Quarterly report", "report", "markdown", "Revenue grew")
    assert first.get(item["id"]) == item
    assert first.list(query="quarterly")[0]["id"] == item["id"]
    assert second.list() == []
    updated = first.update(
        item["id"], "Updated report", "report", "text", "New figures"
    )
    assert updated is not None
    assert updated["format"] == "text"
    assert first.delete(item["id"]) is True
    assert first.get(item["id"]) is None
    assert first.delete(item["id"]) is False


def test_store_rejects_invalid_inputs_and_limits(tmp_path):
    store = DocumentStore(str(tmp_path / "documents.sqlite3"))
    for args in [
        ("", "blank", "markdown", ""),
        ("Title", "unknown", "markdown", ""),
        ("Title", "blank", "pdf", ""),
    ]:
        try:
            store.create(*args)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid document input must be rejected")
    try:
        store.list(limit=0)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid list limit must be rejected")


def test_document_creator_api_end_to_end(tmp_path):
    client = _client(tmp_path)
    templates = client.get("/v1/document-creator/templates")
    assert templates.status_code == 200
    assert "proposal" in {item["id"] for item in templates.json()["items"]}

    created = client.post(
        "/v1/document-creator/documents",
        json={
            "title": "Site proposal",
            "template": "proposal",
            "format": "markdown",
            "content": "Build a safe site",
        },
    )
    assert created.status_code == 201
    item = created.json()["item"]
    doc_id = item["id"]
    assert "प्रस्तावित उपाय" in item["content"]
    assert client.get("/v1/document-creator/documents?q=proposal").json()["count"] == 1
    assert client.get(f"/v1/document-creator/documents/{doc_id}").status_code == 200
    exported = client.get(f"/v1/document-creator/documents/{doc_id}/export")
    assert exported.json()["filename"] == "Site_proposal.md"
    assert (
        client.put(
            f"/v1/document-creator/documents/{doc_id}",
            json={
                "title": "Revised",
                "template": "blank",
                "format": "text",
                "content": "Changed",
            },
        ).status_code
        == 200
    )
    assert client.delete(f"/v1/document-creator/documents/{doc_id}").status_code == 200
    assert client.get(f"/v1/document-creator/documents/{doc_id}").status_code == 404


def test_docx_export_is_valid_unicode_word_document(tmp_path):
    client = _client(tmp_path)
    created = client.post(
        "/v1/document-creator/documents",
        json={
            "title": "मराठी अहवाल",
            "template": "report",
            "format": "markdown",
            "content": "मुख्य निरीक्षणे\nचाचणी यशस्वी",
        },
    )
    doc_id = created.json()["item"]["id"]
    response = client.get(f"/v1/document-creator/documents/{doc_id}/export/docx")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    with zipfile.ZipFile(BytesIO(response.content)) as archive:
        assert archive.testzip() is None
        xml = archive.read("word/document.xml").decode("utf-8")
        assert "मराठी अहवाल" in xml
        assert "चाचणी यशस्वी" in xml


def test_ai_generation_requires_gemini_key(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    response = _client(tmp_path).post(
        "/v1/document-creator/generate",
        json={"title": "अहवाल", "template": "report", "instructions": "मराठीत लिहा"},
    )
    assert response.status_code == 503


def test_ai_generation_uses_gemini_and_returns_editable_draft(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")
    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    )
    with respx.mock(assert_all_called=True) as router_mock:
        request = router_mock.post(endpoint).mock(
            return_value=httpx.Response(
                200,
                json={"choices": [{"message": {"content": "# अहवाल\n\nमसुदा"}}]},
            )
        )
        response = _client(tmp_path).post(
            "/v1/document-creator/generate",
            json={
                "title": "मासिक अहवाल",
                "template": "report",
                "instructions": "मराठीत एक संक्षिप्त अहवाल लिहा",
            },
        )
    assert response.status_code == 200
    assert response.json()["content"].startswith("# अहवाल")
    assert request.calls[0].request.headers["Authorization"] == "Bearer test-key"


def test_api_validation_and_missing_document(tmp_path):
    client = _client(tmp_path)
    assert (
        client.post("/v1/document-creator/documents", json={"title": ""}).status_code
        == 422
    )
    assert client.get("/v1/document-creator/documents?limit=0").status_code == 422
    assert client.get("/v1/document-creator/documents/missing").status_code == 404
    assert client.delete("/v1/document-creator/documents/missing").status_code == 404
