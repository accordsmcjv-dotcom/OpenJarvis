"""Dedicated API for Smart Document Creator drafts and exports."""

from __future__ import annotations

import os
import re
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from openjarvis.document_creator import DocumentStore
from openjarvis.document_creator.exporters import render_docx
from openjarvis.document_creator.store import TEMPLATE_LABELS, TEMPLATES

router = APIRouter(prefix="/v1/document-creator", tags=["document-creator"])


class DocumentWriteRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    template: str = "blank"
    format: str = "markdown"
    content: str = Field(default="", max_length=200_000)


class GenerateDocumentRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    template: str = "blank"
    instructions: str = Field(min_length=3, max_length=5_000)


def _store(request: Request) -> DocumentStore:
    store = getattr(request.app.state, "document_creator_store", None)
    if store is None:
        path = os.environ.get(
            "OPENJARVIS_DOCUMENT_CREATOR_DB",
            str(Path.home() / ".openjarvis" / "smart_document_creator.sqlite3"),
        )
        store = DocumentStore(path)
        request.app.state.document_creator_store = store
    return store


@router.get("/templates")
def list_templates():
    return {
        "items": [
            {"id": key, "label": TEMPLATE_LABELS[key], "sections": list(sections)}
            for key, sections in TEMPLATES.items()
        ]
    }


@router.get("/documents")
def list_documents(
    request: Request,
    q: str = Query(default="", max_length=200),
    limit: int = Query(default=100, ge=1, le=200),
):
    try:
        items = _store(request).list(query=q, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("/documents", status_code=201)
def create_document(body: DocumentWriteRequest, request: Request):
    try:
        item = _store(request).create(
            title=body.title,
            template=body.template,
            output_format=body.format,
            content=body.content,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.post("/generate")
async def generate_document(body: GenerateDocumentRequest):
    """Generate an editable first draft with the configured Gemini API key."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail=(
                "Gemini API key is not configured. Add GEMINI_API_KEY "
                "to enable AI drafting."
            ),
        )
    if body.template not in TEMPLATES:
        raise HTTPException(status_code=400, detail="Unsupported document template")

    sections = TEMPLATES[body.template]
    section_text = "\n".join(f"- {section}" for section in sections)
    section_text = section_text or "- Use a clear structure"
    prompt = (
        "Write a useful first draft for the document described below. "
        "Use the requested language from the instructions. Do not invent personal, "
        "financial, legal, or factual details; mark missing facts as [माहिती आवश्यक]. "
        "Return only the document body as plain paragraphs, without the title, "
        "section headings, Markdown headings, or code fences. The editor will "
        "add the chosen template structure.\n\n"
        f"Title: {body.title}\nTemplate sections:\n{section_text}\n"
        f"User instructions: {body.instructions}"
    )
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(45.0, connect=10.0)
        ) as client:
            response = await client.post(
                "https://generativelanguage.googleapis.com/v1beta/"
                "openai/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                },
            )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=504, detail="Gemini drafting request timed out"
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502, detail="Gemini drafting service is unavailable"
        ) from exc

    if response.status_code in {401, 403}:
        raise HTTPException(
            status_code=502, detail="Gemini rejected the configured API key"
        )
    if response.status_code == 429:
        raise HTTPException(
            status_code=503,
            detail="Gemini request quota is currently unavailable",
        )
    if response.is_error:
        raise HTTPException(
            status_code=502, detail="Gemini could not generate this document"
        )
    try:
        payload = response.json()
        generated = payload["choices"][0]["message"]["content"]
        if not isinstance(generated, str) or not generated.strip():
            raise ValueError("empty generated content")
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            status_code=502, detail="Gemini returned an invalid document draft"
        ) from exc
    return {
        "title": body.title,
        "template": body.template,
        "content": generated.strip(),
    }


@router.get("/documents/{document_id}")
def get_document(document_id: str, request: Request):
    item = _store(request).get(document_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"item": item}


@router.put("/documents/{document_id}")
def update_document(document_id: str, body: DocumentWriteRequest, request: Request):
    try:
        item = _store(request).update(
            document_id,
            title=body.title,
            template=body.template,
            output_format=body.format,
            content=body.content,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"item": item}


@router.delete("/documents/{document_id}")
def delete_document(document_id: str, request: Request):
    if not _store(request).delete(document_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"status": "deleted", "document_id": document_id}


@router.get("/documents/{document_id}/export")
def export_document(document_id: str, request: Request):
    item = _store(request).get(document_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Document not found")
    extension = "md" if item["format"] == "markdown" else "txt"
    media_type = (
        "text/markdown; charset=utf-8"
        if extension == "md"
        else "text/plain; charset=utf-8"
    )
    safe_title = re.sub(r"[^A-Za-z0-9._-]+", "_", item["title"]).strip("._")
    filename = f"{safe_title[:80] or 'document'}.{extension}"
    return {
        "filename": filename,
        "media_type": media_type,
        "content": item["content"],
    }


@router.get("/documents/{document_id}/export/docx")
def export_document_docx(document_id: str, request: Request):
    item = _store(request).get(document_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Document not found")
    safe_title = re.sub(r"[^A-Za-z0-9._-]+", "_", item["title"]).strip("._")
    filename = f"{safe_title[:80] or 'document'}.docx"
    content = render_docx(item["title"], item["content"])
    return Response(
        content=content,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
