"""Bounded public HTML retrieval for Creator research; snapshots remain unverified evidence."""
from __future__ import annotations

import hashlib
import ipaddress
import socket
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .db import Base, get_db
from .creator import CreatorJob
from .research_sources import ResearchSource, validate_public_https_url

router = APIRouter(prefix="/api/v1/creator/research", tags=["creator-research-evidence"])
MAX_PAGE_BYTES = 1_000_000
MAX_TEXT_CHARS = 30_000
FETCH_TIMEOUT = 8.0
BLOCKED_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}


class PageTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.parts: list[str] = []
        self.title_parts: list[str] = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in BLOCKED_TAGS:
            self.skip_depth += 1
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in BLOCKED_TAGS and self.skip_depth:
            self.skip_depth -= 1
        if tag == "title":
            self.in_title = False
        if tag in {"p", "div", "br", "li", "h1", "h2", "h3", "article", "section"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if not self.skip_depth:
            clean = " ".join(data.split())
            if clean:
                self.parts.append(clean)


def _assert_public_host(host: str) -> None:
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError("The source hostname could not be resolved.") from exc
    if not addresses:
        raise ValueError("The source hostname has no public address.")
    for value in addresses:
        address = ipaddress.ip_address(value)
        if not address.is_global:
            raise ValueError("The source hostname resolves to a non-public network address.")


def retrieve_page(url: str) -> dict:
    safe_url = validate_public_https_url(url)
    parsed = urlsplit(safe_url)
    _assert_public_host(parsed.hostname or "")
    try:
        with httpx.Client(timeout=FETCH_TIMEOUT, follow_redirects=False, trust_env=False,
                          headers={"User-Agent": "BMO-CreatorResearch/1.0 (+bounded public page reader)",
                                   "Accept": "text/html,application/xhtml+xml"}) as client:
            with client.stream("GET", safe_url) as response:
                if 300 <= response.status_code < 400:
                    raise ValueError("Redirects are not followed; record the final public URL directly.")
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").lower()
                if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                    raise ValueError("Only HTML pages can be retrieved in this research step.")
                chunks = []
                total = 0
                for chunk in response.iter_bytes():
                    total += len(chunk)
                    if total > MAX_PAGE_BYTES:
                        raise ValueError("The source page exceeds the 1 MB retrieval limit.")
                    chunks.append(chunk)
                raw = b"".join(chunks)
                encoding = response.encoding or "utf-8"
    except ValueError:
        raise
    except httpx.HTTPError as exc:
        raise RuntimeError("The public source page could not be retrieved.") from exc
    parser = PageTextParser()
    parser.feed(raw.decode(encoding, errors="replace"))
    text = " ".join(" ".join(parser.parts).split())[:MAX_TEXT_CHARS]
    title = " ".join(" ".join(parser.title_parts).split())[:500]
    if not text:
        raise ValueError("No readable page text was extracted.")
    return {"title": title, "extracted_text": text, "content_sha256": hashlib.sha256(raw).hexdigest(),
            "content_type": content_type.split(";")[0], "byte_length": len(raw)}


class ResearchSnapshot(Base):
    __tablename__ = "creator_research_snapshots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("creator_research_sources.id"), index=True)
    job_id: Mapped[str] = mapped_column(String(36), index=True)
    source_url: Mapped[str] = mapped_column(String(2000))
    page_title: Mapped[str] = mapped_column(String(500), default="")
    extracted_text: Mapped[str] = mapped_column(Text)
    content_sha256: Mapped[str] = mapped_column(String(64))
    content_type: Mapped[str] = mapped_column(String(100))
    byte_length: Mapped[int]
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class FetchSourceRequest(BaseModel):
    source_id: str = Field(min_length=1, max_length=36)


@router.post("/fetch-source", dependencies=[Depends(require_token)])
def fetch_research_source(payload: FetchSourceRequest, db: Session = Depends(get_db)):
    source = db.get(ResearchSource, payload.source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Research source not found.")
    try:
        page = retrieve_page(source.source_url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    from uuid import uuid4
    snapshot = ResearchSnapshot(
        id=str(uuid4()), source_id=source.id, job_id=source.job_id, source_url=source.source_url,
        page_title=page["title"], extracted_text=page["extracted_text"],
        content_sha256=page["content_sha256"], content_type=page["content_type"],
        byte_length=page["byte_length"],
    )
    db.add(snapshot)
    db.commit()
    return {"snapshot_id": snapshot.id, "source_id": source.id, "job_id": source.job_id,
            "page_title": snapshot.page_title, "content_sha256": snapshot.content_sha256,
            "byte_length": snapshot.byte_length, "retrieved_at": snapshot.retrieved_at,
            "extracted_characters": len(snapshot.extracted_text), "fact_verified": False,
            "status": "retrieved_unverified",
            "notice": "Page text is untrusted source material. Retrieval and hashing do not verify accuracy, authorship, context, or claim truth."}


@router.get("/snapshots", dependencies=[Depends(require_token)])
def list_research_snapshots(job_id: str, db: Session = Depends(get_db)):
    if db.get(CreatorJob, job_id) is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    rows = list(db.scalars(select(ResearchSnapshot).where(
        ResearchSnapshot.job_id == job_id).order_by(ResearchSnapshot.retrieved_at.desc())).all())
    return {"job_id": job_id, "items": [
        {"snapshot_id": row.id, "source_id": row.source_id, "source_url": row.source_url,
         "page_title": row.page_title, "content_sha256": row.content_sha256,
         "retrieved_at": row.retrieved_at, "extracted_characters": len(row.extracted_text),
         "fact_verified": False} for row in rows
    ]}
