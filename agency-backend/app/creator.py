"""YouTube-first Creator Lab queue.

This module records production requests and exposes their state. It deliberately
has no AI provider, renderer, YouTube OAuth client, or publishing worker yet.
"""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import DateTime, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base, get_db
from .auth import require_token
from .models import AuditEvent

router = APIRouter(prefix="/api/v1/creator", tags=["creator"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CreatorJob(Base):
    __tablename__ = "creator_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    topic: Mapped[str] = mapped_column(String(500))
    content_lane: Mapped[str] = mapped_column(String(120), default="general")
    format: Mapped[str] = mapped_column(String(40), default="Short")
    audience: Mapped[str] = mapped_column(String(240), default="general audience")
    target_duration_seconds: Mapped[int] = mapped_column(default=60)
    vegapunk_review: Mapped[str] = mapped_column(String(40), default="not_reviewed")
    vegapunk_recommendation: Mapped[str] = mapped_column(String(40), default="pending")
    owner_decision: Mapped[str] = mapped_column(String(40), default="pending")
    state: Mapped[str] = mapped_column(String(30), default="queued", index=True)
    stage: Mapped[str] = mapped_column(String(40), default="idea")
    idempotency_key: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    script_text: Mapped[str] = mapped_column(Text, default="")
    output_uri: Mapped[str] = mapped_column(String(1000), default="")
    publish_approved: Mapped[bool] = mapped_column(default=False)
    provider_result: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class CreatorJobCreate(BaseModel):
    topic: str = Field(min_length=3, max_length=500)
    content_lane: str = Field(default="general", max_length=120)
    format: str = Field(default="Short", pattern="^(Short|Long-form)$")
    audience: str = Field(default="general audience", max_length=240)
    target_duration_seconds: int = Field(default=60, ge=15, le=7200)
    idempotency_key: str | None = Field(default=None, max_length=120)


class CreatorJobRead(BaseModel):
    id: str
    topic: str
    content_lane: str
    format: str
    audience: str
    state: str
    stage: str
    idempotency_key: str | None
    script_text: str
    output_uri: str
    publish_approved: bool
    provider_result: str
    created_at: datetime

    class Config:
        from_attributes = True


@router.post("/jobs", response_model=CreatorJobRead, status_code=202, dependencies=[Depends(require_token)])
def enqueue_creator_job(payload: CreatorJobCreate, db: Session = Depends(get_db)):
    if payload.idempotency_key:
        existing = db.scalars(select(CreatorJob).where(CreatorJob.idempotency_key == payload.idempotency_key)).first()
        if existing:
            return existing
    job = CreatorJob(**payload.model_dump())
    db.add(job)
    db.add(AuditEvent(action="creator.job.queued", target_id=job.id,
                      details="YouTube-first creator request queued; no AI generation, rendering, or publishing executed."))
    db.commit()
    db.refresh(job)
    return job


@router.get("/jobs", response_model=list[CreatorJobRead], dependencies=[Depends(require_token)])
def list_creator_jobs(state: str | None = None, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(CreatorJob).order_by(CreatorJob.created_at.desc()).limit(limit)
    if state:
        stmt = stmt.where(CreatorJob.state == state)
    return list(db.scalars(stmt).all())
