"""Official-source search for Indian and Maharashtra government schemes."""
from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request as UrlRequest, urlopen

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/government-schemes", tags=["government-schemes"])


class SchemeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)


def _call_tavily(query: str, api_key: str) -> dict:
    payload = {
        "api_key": api_key,
        "query": (
            f"{query}. Focus on current eligibility, benefits, required documents, "
            "application process and deadlines for India and Maharashtra. "
            "Prefer official government sources."
        ),
        "search_depth": "advanced",
        "topic": "general",
        "max_results": 6,
        "include_answer": "advanced",
        "include_domains": [
            "myscheme.gov.in", "mahadbt.maharashtra.gov.in", "maharashtra.gov.in",
            "pmkisan.gov.in", "scholarships.gov.in", "pmay-urban.gov.in",
            "pmayg.nic.in", "pmjay.gov.in", "eshram.gov.in", "ncs.gov.in",
            "standupmitra.in", "nsap.nic.in", "india.gov.in", "gov.in", "nic.in",
        ],
    }
    request = UrlRequest(
        "https://api.tavily.com/search",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def _is_official_url(url: str) -> bool:
    from urllib.parse import urlparse

    host = (urlparse(url).hostname or "").lower().rstrip(".")
    return urlparse(url).scheme == "https" and (
        host.endswith(".gov.in") or host == "gov.in"
        or host.endswith(".nic.in") or host == "nic.in"
        or host in {"myscheme.gov.in", "standupmitra.in"}
    )


@router.post("/search")
def search_government_schemes(body: SchemeSearchRequest):
    query = body.query.strip()
    if not query:
        raise HTTPException(status_code=422, detail="कृपया योजना किंवा प्रश्न लिहा.")
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Tavily API key उपलब्ध नाही. TAVILY_API_KEY सेट केल्यानंतर शोध सुरू होईल.",
        )
    try:
        data = _call_tavily(query, api_key)
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise HTTPException(status_code=503, detail="Tavily API key अमान्य किंवा परवानगी नसलेली आहे.") from exc
        raise HTTPException(status_code=502, detail=f"सरकारी योजना शोध सेवा उपलब्ध नाही (HTTP {exc.code}).") from exc
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="सरकारी योजना शोध सेवा सध्या उपलब्ध नाही. कृपया पुन्हा प्रयत्न करा.") from exc

    sources = []
    for item in data.get("results", [])[:6]:
        url = str(item.get("url", "")).strip()
        if not url.startswith("https://"):
            continue
        sources.append({
            "title": str(item.get("title", "अधिकृत माहिती"))[:240],
            "url": url,
            "snippet": str(item.get("content", ""))[:1200],
            "is_official": _is_official_url(url),
        })
    answer = data.get("answer")
    if not isinstance(answer, str):
        answer = ""
    return {
        "query": query,
        "answer": answer[:12000],
        "sources": sources,
        "notice": "योजना, पात्रता, लाभ आणि अंतिम तारखा बदलू शकतात. अर्ज करण्यापूर्वी संबंधित अधिकृत पोर्टलवरील ताजी माहिती तपासा.",
    }


__all__ = ["router", "search_government_schemes"]
