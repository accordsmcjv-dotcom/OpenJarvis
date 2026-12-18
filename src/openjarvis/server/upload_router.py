"""Upload / Paste router for ingesting documents into the knowledge store."""

from __future__ import annotations

import base64
import io
import logging
import uuid
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from openjarvis.connectors.store import KnowledgeStore
from openjarvis.core.config import DEFAULT_CONFIG_DIR

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/connectors/upload", tags=["upload"])

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ALLOWED_EXTENSIONS = {".txt", ".md", ".csv", ".pdf", ".docx"}


def _chunk_text(text: str, max_chars: int = 1000) -> List[str]:
    """Split *text* into ~max_chars pieces at paragraph boundaries."""
    paragraphs = text.split("\n\n")
    chunks: List[str] = []
    current = ""
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if current and len(current) + len(para) + 2 > max_chars:
            chunks.append(current.strip())
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current.strip():
        chunks.append(current.strip())
    # Guard against very large paragraphs that exceed max_chars
    final: List[str] = []
    for chunk in chunks:
        while len(chunk) > max_chars:
            # Find last space within limit
            split_at = chunk.rfind(" ", 0, max_chars)
            if split_at == -1:
                split_at = max_chars
            final.append(chunk[:split_at].strip())
            chunk = chunk[split_at:].strip()
        if chunk:
            final.append(chunk)
    return final


def _extract_text_from_pdf(data: bytes) -> str:
    """Extract text from a PDF using pdfplumber or PyPDF2."""
    # Try pdfplumber first
    try:
        import pdfplumber  # type: ignore[import-untyped]

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = [p.extract_text() or "" for p in pdf.pages]
        return "\n\n".join(pages)
    except ImportError:
        pass

    # Fall back to PyPDF2
    try:
        from PyPDF2 import PdfReader  # type: ignore[import-untyped]

        reader = PdfReader(io.BytesIO(data))
        pages = [p.extract_text() or "" for p in reader.pages]
        return "\n\n".join(pages)
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail=(
                "PDF parsing requires pdfplumber or PyPDF2. "
                "Install one with: pip install pdfplumber"
            ),
        )


def _extract_text_from_docx(data: bytes) -> str:
    """Extract text from a .docx file using python-docx."""
    try:
        from docx import Document  # type: ignore[import-untyped]

        doc = Document(io.BytesIO(data))
        return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail=(
                "DOCX parsing requires python-docx. "
                "Install with: pip install python-docx"
            ),
        )


def _get_store() -> KnowledgeStore:
    """Return a KnowledgeStore pointing at the default knowledge DB."""
    db_path = DEFAULT_CONFIG_DIR / "knowledge.db"
    return KnowledgeStore(db_path=db_path)


# PDF analysis is deliberately bounded: render at most eight pages and keep
# each image small enough for a single multimodal chat request.
_PDF_ANALYSIS_MAX_BYTES = 12 * 1024 * 1024
_PDF_ANALYSIS_MAX_PAGES = 8
_PDF_ANALYSIS_MAX_IMAGE_BYTES = 2 * 1024 * 1024


def _render_pdf_for_analysis(data: bytes) -> dict:
    """Extract PDF text and render each page as a PNG data URL for vision models."""
    try:
        import pdfplumber  # type: ignore[import-untyped]
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "PDF analysis needs pdfplumber. Install OpenJarvis with the "
                "server or desktop extra."
            ),
        ) from exc

    pages_out = []
    text_parts = []
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            total_pages = len(pdf.pages)
            if total_pages == 0:
                raise HTTPException(status_code=400, detail="PDF मध्ये कोणतेही पान नाही.")
            if total_pages > _PDF_ANALYSIS_MAX_PAGES:
                raise HTTPException(
                    status_code=413,
                    detail=(
                        f"PDF मध्ये {total_pages} पाने आहेत. एका वेळी जास्तीत "
                        f"जास्त {_PDF_ANALYSIS_MAX_PAGES} पाने विश्लेषित करता येतील."
                    ),
                )

            for index, page in enumerate(pdf.pages):
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    text_parts.append(f"पान {index + 1}:\n{page_text[:8000]}")

                rendered = page.to_image(resolution=100).original
                # Bound pixel dimensions before encoding to protect memory and
                # avoid oversized multimodal requests.
                max_width = 1280
                if rendered.width > max_width:
                    ratio = max_width / rendered.width
                    rendered = rendered.resize(
                        (max_width, max(1, int(rendered.height * ratio)))
                    )
                image_buffer = io.BytesIO()
                rendered.save(image_buffer, format="PNG", optimize=True)
                image_bytes = image_buffer.getvalue()
                if len(image_bytes) > _PDF_ANALYSIS_MAX_IMAGE_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            f"PDF पान {index + 1} ची प्रतिमा खूप मोठी आहे. "
                            "कमी आकाराचा PDF वापरा."
                        ),
                    )
                pages_out.append(
                    {
                        "page": index + 1,
                        "text": page_text[:8000],
                        "image_url": "data:image/png;base64,"
                        + base64.b64encode(image_bytes).decode("ascii"),
                    }
                )
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("PDF analysis rendering failed: %s", exc)
        raise HTTPException(
            status_code=400,
            detail="PDF वाचता किंवा render करता आला नाही.",
        ) from exc

    return {
        "total_pages": len(pages_out),
        "extracted_text": "\n\n".join(text_parts)[:50_000],
        "pages": pages_out,
    }


@router.post("/analyze-pdf")
async def analyze_pdf(file: UploadFile = File(...)) -> dict:
    """Return bounded page text and rendered images for multimodal PDF analysis."""
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="फक्त PDF फाइल निवडा.")
    data = await file.read(_PDF_ANALYSIS_MAX_BYTES + 1)
    if len(data) > _PDF_ANALYSIS_MAX_BYTES:
        raise HTTPException(status_code=413, detail="PDF फाइल 12 MB पेक्षा लहान असावी.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="ही वैध PDF फाइल नाही.")
    result = _render_pdf_for_analysis(data)
    return {"filename": filename, **result}


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class PasteRequest(BaseModel):
    title: str = ""
    content: str


class IngestResponse(BaseModel):
    chunks_added: int
    source: str = "upload"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post("/ingest", response_model=IngestResponse)
async def ingest_paste(body: PasteRequest) -> IngestResponse:
    """Ingest pasted text into the knowledge store."""
    text = body.content.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Content is empty")

    store = _get_store()
    doc_id = str(uuid.uuid4())
    chunks = _chunk_text(text)

    for idx, chunk in enumerate(chunks):
        store.store(
            chunk,
            source="upload",
            doc_type="paste",
            doc_id=doc_id,
            title=body.title or "Pasted text",
            chunk_index=idx,
        )

    logger.info("Ingested %d chunks from pasted text (doc_id=%s)", len(chunks), doc_id)
    return IngestResponse(chunks_added=len(chunks))


@router.post("/ingest/files", response_model=IngestResponse)
async def ingest_files(
    files: List[UploadFile] = File(...),
    title: Optional[str] = Form(None),
) -> IngestResponse:
    """Ingest uploaded files into the knowledge store."""
    store = _get_store()
    total_chunks = 0

    for upload in files:
        filename = upload.filename or "untitled"
        ext = ""
        if "." in filename:
            ext = "." + filename.rsplit(".", 1)[-1].lower()

        if ext not in _ALLOWED_EXTENSIONS:
            allowed = ", ".join(sorted(_ALLOWED_EXTENSIONS))
            raise HTTPException(
                status_code=400,
                detail=(f"Unsupported file type: {ext}. Allowed: {allowed}"),
            )

        data = await upload.read()

        # Parse content based on extension
        if ext in (".txt", ".md", ".csv"):
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                text = data.decode("latin-1")
        elif ext == ".pdf":
            text = _extract_text_from_pdf(data)
        elif ext == ".docx":
            text = _extract_text_from_docx(data)
        else:
            continue

        text = text.strip()
        if not text:
            continue

        doc_id = str(uuid.uuid4())
        doc_title = title or filename
        chunks = _chunk_text(text)

        for idx, chunk in enumerate(chunks):
            store.store(
                chunk,
                source="upload",
                doc_type=ext.lstrip("."),
                doc_id=doc_id,
                title=doc_title,
                chunk_index=idx,
            )

        total_chunks += len(chunks)
        logger.info(
            "Ingested %d chunks from file %s (doc_id=%s)",
            len(chunks),
            filename,
            doc_id,
        )

    return IngestResponse(chunks_added=total_chunks)
