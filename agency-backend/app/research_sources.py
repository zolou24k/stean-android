"""Provenance ledger for Creator research.

This API records sources supplied by a trusted research step. It does not scrape,
fetch, or assert that a source is accurate; those capabilities require a separate,
reviewed research adapter.
"""
from datetime import datetime, timezone
from ipaddress import ip_address
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import DateTime, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .db import Base, get_db
from .models import AuditEvent
from .creator import CreatorJob

router = APIRouter(prefix="/api/v1/creator/research", tags=["creator-research"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def validate_public_https_url(value: str) -> str:
    parsed = urlsplit(value.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Source URL must be an HTTPS URL with a public hostname and no embedded credentials.")
    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("Local and private network hosts are not accepted.")
    try:
        address = ip_address(host)
    except ValueError:
        address = None
    if address is not None and (not address.is_global):
        raise ValueError("Private, loopback, and reserved IP addresses are not accepted.")
    return value.strip()


class ResearchSource(Base):
    __tablename__ = "creator_research_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id: Mapped[str] = mapped_column(String(36), index=True)
    source_url: Mapped[str] = mapped_column(String(2000))
    title: Mapped[str] = mapped_column(String(500))
    source_type: Mapped[str] = mapped_column(String(60), default="web")
    published_at: Mapped[str] = mapped_column(String(80), default="")
    accessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    summary: Mapped[str] = mapped_column(Text, default="")
    relevance_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ResearchSourceCreate(BaseModel):
    job_id: str = Field(min_length=1, max_length=36)
    source_url: str = Field(min_length=12, max_length=2000)
    title: str = Field(min_length=2, max_length=500)
    source_type: str = Field(default="web", pattern="^(web|video|paper|official|community)$")
    published_at: str = Field(default="", max_length=80)
    summary: str = Field(default="", max_length=6000)
    relevance_note: str = Field(default="", max_length=2000)

    @field_validator("source_url")
    @classmethod
    def public_https_only(cls, value: str) -> str:
        return validate_public_https_url(value)


class ResearchSourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: str
    source_url: str
    title: str
    source_type: str
    published_at: str
    accessed_at: datetime
    summary: str
    relevance_note: str
    created_at: datetime


@router.post("/sources", response_model=ResearchSourceRead, status_code=201, dependencies=[Depends(require_token)])
def record_research_source(payload: ResearchSourceCreate, db: Session = Depends(get_db)):
    if db.get(CreatorJob, payload.job_id) is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    source = db.scalars(
        select(ResearchSource).where(
            ResearchSource.job_id == payload.job_id,
            ResearchSource.source_url == payload.source_url,
        )
    ).first()
    if source:
        raise HTTPException(status_code=409, detail="This source URL is already recorded for the Creator job.")
    source = ResearchSource(**payload.model_dump())
    db.add(source)
    db.add(AuditEvent(action="creator.research.source_recorded", target_id=source.id,
                      details="Source provenance recorded; no external fetch or accuracy verification was performed."))
    db.commit()
    db.refresh(source)
    return source


@router.get("/sources", response_model=list[ResearchSourceRead], dependencies=[Depends(require_token)])
def list_research_sources(job_id: str, limit: int = Query(default=100, ge=1, le=300), db: Session = Depends(get_db)):
    stmt = (
        select(ResearchSource)
        .where(ResearchSource.job_id == job_id)
        .order_by(ResearchSource.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())
