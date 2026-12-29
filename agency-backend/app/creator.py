"""YouTube-first Creator Lab queue with explicit review gates.

AI plan generation requires a separately configured server-side provider.
Plans are drafts; no factual web research, video rendering, OAuth, or publishing
is performed by this API.
"""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import DateTime, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base, get_db
from .auth import require_token
from .models import AuditEvent
from . import provider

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
    vegapunk_report: Mapped[str] = mapped_column(Text, default="")
    owner_decision: Mapped[str] = mapped_column(String(40), default="pending")
    owner_note: Mapped[str] = mapped_column(Text, default="")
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

    @model_validator(mode="after")
    def validate_duration(self):
        if self.format == "Long-form" and self.target_duration_seconds < 900:
            raise ValueError("Long-form videos must be at least 15 minutes.")
        if self.format == "Short" and self.target_duration_seconds > 180:
            raise ValueError("Shorts must be 180 seconds or less.")
        return self


class VegapunkReviewRequest(BaseModel):
    recommendation: str = Field(pattern="^(publish_recommended|revise|reject)$")
    report: str = Field(min_length=10, max_length=12000)


class OwnerDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject|revise)$")
    note: str = Field(default="", max_length=4000)


class CreatorJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    topic: str
    content_lane: str
    format: str
    audience: str
    target_duration_seconds: int
    vegapunk_review: str
    vegapunk_recommendation: str
    vegapunk_report: str
    owner_decision: str
    owner_note: str
    state: str
    stage: str
    idempotency_key: str | None
    script_text: str
    output_uri: str
    publish_approved: bool
    provider_result: str
    created_at: datetime


@router.post("/jobs", response_model=CreatorJobRead, status_code=202, dependencies=[Depends(require_token)])
def enqueue_creator_job(payload: CreatorJobCreate, db: Session = Depends(get_db)):
    if payload.idempotency_key:
        existing = db.scalars(select(CreatorJob).where(CreatorJob.idempotency_key == payload.idempotency_key)).first()
        if existing:
            return existing
    job = CreatorJob(**payload.model_dump())
    db.add(job)
    db.add(AuditEvent(action="creator.job.queued", target_id=job.id,
                      details="Queued only; AI plan generation, rendering, and publishing are separate actions."))
    db.commit()
    db.refresh(job)
    return job


@router.get("/jobs", response_model=list[CreatorJobRead], dependencies=[Depends(require_token)])
def list_creator_jobs(state: str | None = None, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(CreatorJob).order_by(CreatorJob.created_at.desc()).limit(limit)
    if state:
        stmt = stmt.where(CreatorJob.state == state)
    return list(db.scalars(stmt).all())


@router.post("/jobs/{job_id}/generate-plan", response_model=CreatorJobRead, dependencies=[Depends(require_token)])
def generate_creator_plan(job_id: str, db: Session = Depends(get_db)):
    job = db.get(CreatorJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    if job.owner_decision in {"approved", "rejected"} or job.publish_approved:
        raise HTTPException(status_code=409, detail="This job is locked after owner decision.")
    # Attach a bounded, ranked research brief when sources exist. These remain leads,
    # not verified facts; the plan prompt is instructed not to overstate their status.
    from .research_sources import ResearchSource
    from .research_quality import score_source
    sources = list(db.scalars(select(ResearchSource).where(ResearchSource.job_id == job.id)).all())
    ranked = sorted((score_source(source) for source in sources),
                    key=lambda item: item["quality_score"], reverse=True)[:12]
    by_id = {source.id: source for source in sources}
    research_context = "\\n".join(
        f"- {item['title']} | {item['source_url']} | type={item['source_type']} | "
        f"heuristic_score={item['quality_score']} | summary={by_id[item['source_id']].summary[:500]}"
        for item in ranked
    )
    try:
        plan = provider.generate_plan(
            topic=job.topic, content_lane=job.content_lane, video_format=job.format,
            audience=job.audience, duration_seconds=job.target_duration_seconds,
            research_context=research_context,
        )
    except provider.ProviderNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except provider.ProviderFailure as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    job.script_text = plan["script"]
    job.provider_result = __import__("json").dumps(plan, ensure_ascii=False)
    job.state = "plan_ready"
    job.stage = "script_storyboard_plan"
    job.vegapunk_review = "not_reviewed"
    job.vegapunk_recommendation = "pending"
    job.owner_decision = "pending"
    job.publish_approved = False
    db.add(AuditEvent(action="creator.plan.generated", target_id=job.id,
                      details=f"AI-generated script/storyboard draft saved with {len(ranked)} ranked research leads; leads are unverified. Media creation, rendering, and upload not performed."))
    db.commit()
    db.refresh(job)
    return job


@router.post("/jobs/{job_id}/vegapunk-review", response_model=CreatorJobRead, dependencies=[Depends(require_token)])
def submit_vegapunk_review(job_id: str, payload: VegapunkReviewRequest, db: Session = Depends(get_db)):
    job = db.get(CreatorJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    if job.format != "Long-form":
        raise HTTPException(status_code=409, detail="Vegapunk finished-video review is reserved for long-form; Shorts go to owner review.")
    if not job.output_uri:
        raise HTTPException(status_code=409, detail="A rendered video must exist before finished-video review.")
    job.vegapunk_review = "completed"
    job.vegapunk_recommendation = payload.recommendation
    job.vegapunk_report = payload.report
    job.publish_approved = False
    job.owner_decision = "pending"
    job.state = "ready_for_owner" if payload.recommendation == "publish_recommended" else "needs_revision"
    job.stage = "vegapunk_review_complete"
    db.add(AuditEvent(action="creator.vegapunk.reviewed", target_id=job.id,
                      details=f"Recommendation={payload.recommendation}; owner approval still required."))
    db.commit()
    db.refresh(job)
    return job


@router.post("/jobs/{job_id}/owner-decision", response_model=CreatorJobRead, dependencies=[Depends(require_token)])
def submit_owner_decision(job_id: str, payload: OwnerDecisionRequest, db: Session = Depends(get_db)):
    job = db.get(CreatorJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    if payload.decision == "approve":
        if not job.output_uri:
            raise HTTPException(status_code=409, detail="A finished video output must exist before owner approval.")
        if job.format == "Long-form" and (
            job.vegapunk_review != "completed" or job.vegapunk_recommendation != "publish_recommended"
        ):
            raise HTTPException(status_code=409, detail="Long-form approval requires a completed positive Vegapunk review.")
        job.owner_decision = "approved"
        job.publish_approved = True
        job.state = "owner_approved"
        job.stage = "owner_approval_complete"
    elif payload.decision == "reject":
        job.owner_decision = "rejected"
        job.publish_approved = False
        job.state = "rejected"
        job.stage = "owner_review_complete"
    else:
        job.owner_decision = "revision_requested"
        job.publish_approved = False
        job.state = "needs_revision"
        job.stage = "revision_requested"
    job.owner_note = payload.note
    db.add(AuditEvent(action="creator.owner.decision", target_id=job.id,
                      details=f"Decision={payload.decision}; publishing remains a separate integration/action."))
    db.commit()
    db.refresh(job)
    return job
