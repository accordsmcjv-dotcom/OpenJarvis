"""Tests for the bounded multimodal PDF analysis helpers."""

from __future__ import annotations

import base64
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from openjarvis.server.upload_router import _render_pdf_for_analysis


class _FakeRenderedImage:
    width = 640
    height = 800

    def save(self, target, format, optimize=False):
        assert format == "PNG"
        target.write(b"fake-png-page")


def _mock_pdfplumber(monkeypatch, pages):
    pdf = MagicMock()
    pdf.pages = pages
    pdf.__enter__ = MagicMock(return_value=pdf)
    pdf.__exit__ = MagicMock(return_value=False)
    module = SimpleNamespace(open=MagicMock(return_value=pdf))
    monkeypatch.setitem(sys.modules, "pdfplumber", module)


def _page(text):
    page = MagicMock()
    page.extract_text.return_value = text
    page.to_image.return_value = SimpleNamespace(original=_FakeRenderedImage())
    return page


def test_render_pdf_extracts_text_and_page_images(monkeypatch):
    _mock_pdfplumber(
        monkeypatch, [_page("Invoice total: 1200"), _page("Signature page")]
    )

    result = _render_pdf_for_analysis(b"%PDF-test")

    assert result["total_pages"] == 2
    assert "पान 1:" in result["extracted_text"]
    assert "Invoice total: 1200" in result["extracted_text"]
    assert [page["page"] for page in result["pages"]] == [1, 2]
    assert result["pages"][0]["text"] == "Invoice total: 1200"
    encoded = result["pages"][0]["image_url"].split(",", 1)[1]
    assert base64.b64decode(encoded) == b"fake-png-page"


def test_render_pdf_rejects_more_than_eight_pages(monkeypatch):
    _mock_pdfplumber(monkeypatch, [_page("page") for _ in range(9)])

    with pytest.raises(HTTPException) as exc:
        _render_pdf_for_analysis(b"%PDF-test")

    assert exc.value.status_code == 413
    assert "8" in exc.value.detail


def test_render_pdf_handles_empty_document(monkeypatch):
    _mock_pdfplumber(monkeypatch, [])

    with pytest.raises(HTTPException) as exc:
        _render_pdf_for_analysis(b"%PDF-test")

    assert exc.value.status_code == 400


def test_render_pdf_rejects_oversized_page_image(monkeypatch):
    oversized = _FakeRenderedImage()
    oversized.save = lambda target, format, optimize=False: target.write(
        b"x" * (2 * 1024 * 1024 + 1)
    )
    page = _page("large page")
    page.to_image.return_value = SimpleNamespace(original=oversized)
    _mock_pdfplumber(monkeypatch, [page])

    with pytest.raises(HTTPException) as exc:
        _render_pdf_for_analysis(b"%PDF-test")

    assert exc.value.status_code == 413
