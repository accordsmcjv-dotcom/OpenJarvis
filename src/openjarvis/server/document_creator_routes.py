"""Dedicated API for Smart Document Creator drafts."""

from __future__ import annotations

import os
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from openjarvis.document_creator import DocumentStore
from openjarvis.document_creator.store import TEMPLATE_LABELS, TEMPLATES

router = APIRouter(prefix="/v1/document-creator", tags=["document-creator"])


class DocumentWriteRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    template: str = "blank"
    format: str = "markdown"
    content: str = Field(default="", max_length=200_000)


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
