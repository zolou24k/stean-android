"""Trust-first business samples and simulation-only payment signal matching.

This module deliberately has no live payment, notification-listener, email, or
outbound messaging integration. Payment signals accepted here must be explicitly
marked as simulations and can never confirm a real revenue record.
"""
from datetime import datetime, timezone
from uuid import uuid4
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, Float, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .db import Base, get_db
from .models import AuditEvent, Prospect
from .revenue import RevenueRecord

router = APIRouter(prefix="/api/v1/business", tags=["business-trust"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class BusinessSample(Base):
    __tablename__ = "business_samples"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    prospect_id: Mapped[str] = mapped_column(String(36), index=True)
    business_name: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(240))
    sample_type: Mapped[str] = mapped_column(String(40), default="ad_concept")
    description: Mapped[str] = mapped_column(Text)
    ai_disclosure: Mapped[bool] = mapped_column(default=True)
    no_fee: Mapped[bool] = mapped_column(default=True)
    status: Mapped[str] = mapped_column(String(40), default="draft", index=True)
    owner_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class BusinessSampleCreate(BaseModel):
    prospect_id: str = Field(min_length=1, max_length=36)
    title: str = Field(min_length=3, max_length=240)
    sample_type: Literal["ad_concept", "script", "storyboard", "design_mockup"] = "ad_concept"
    description: str = Field(min_length=10, max_length=5000)
    ai_disclosure: Literal[True] = True
    no_fee: Literal[True] = True


class BusinessSampleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    prospect_id: str
    business_name: str
    title: str
    sample_type: str
    description: str
    ai_disclosure: bool
    no_fee: bool
    status: str
    owner_reviewed_at: datetime | None
    created_at: datetime


@router.post("/samples", response_model=BusinessSampleRead, status_code=201, dependencies=[Depends(require_token)])
def create_business_sample(payload: BusinessSampleCreate, db: Session = Depends(get_db)):
    prospect = db.get(Prospect, payload.prospect_id)
    if prospect is None:
        raise HTTPException(status_code=404, detail="Business prospect not found.")
    sample = BusinessSample(**payload.model_dump(), business_name=prospect.business_name)
    db.add(sample)
    db.add(AuditEvent(
        action="business.sample.created",
        target_id=sample.id,
        details="Free demonstration sample drafted with AI disclosure; no business was contacted.",
    ))
    db.commit()
    db.refresh(sample)
    return sample


@router.get("/samples", response_model=list[BusinessSampleRead], dependencies=[Depends(require_token)])
def list_business_samples(
    prospect_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(BusinessSample).order_by(BusinessSample.created_at.desc()).limit(limit)
    if prospect_id:
        stmt = stmt.where(BusinessSample.prospect_id == prospect_id)
    return list(db.scalars(stmt).all())


@router.post("/samples/{sample_id}/approve-for-manual-review", response_model=BusinessSampleRead, dependencies=[Depends(require_token)])
def approve_sample_for_manual_review(sample_id: str, db: Session = Depends(get_db)):
    sample = db.get(BusinessSample, sample_id)
    if sample is None:
        raise HTTPException(status_code=404, detail="Business sample not found.")
    if sample.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft sample can be reviewed.")
    sample.status = "owner_approved_for_manual_sharing"
    sample.owner_reviewed_at = utc_now()
    db.add(AuditEvent(
        action="business.sample.owner_approved",
        target_id=sample.id,
        details="Owner approved sample for manual review/sharing only; no message or publication was sent.",
    ))
    db.commit()
    db.refresh(sample)
    return sample


@router.get("/trust-policy", dependencies=[Depends(require_token)])
def business_trust_policy():
    return {
        "free_sample_first": True,
        "ai_disclosure_required": True,
        "no_guaranteed_results": True,
        "no_unsolicited_automated_messages": True,
        "no_sample_publication_without_business_permission": True,
        "pricing_and_scope_agreed_before_paid_work": True,
        "external_contact_enabled": False,
        "publishing_enabled": False,
    }


# Simulation-only payment signal ledger. No Android notification access, Gmail
# access, provider API, QR code, transfer, refund, or real-payment confirmation.
class SimulatedPaymentSignal(Base):
    __tablename__ = "simulated_payment_signals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source_event_id: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    revenue_record_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    provider: Mapped[str] = mapped_column(String(20))
    signal_source: Mapped[str] = mapped_column(String(24))
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    transaction_reference: Mapped[str] = mapped_column(String(120), default="")
    match_status: Mapped[str] = mapped_column(String(30), default="unmatched")
    verification_status: Mapped[str] = mapped_column(String(30), default="unconfirmed")
    simulation_only: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SimulatedSignalCreate(BaseModel):
    simulation_only: Literal[True]
    source_event_id: str = Field(min_length=3, max_length=120)
    revenue_record_id: str | None = Field(default=None, max_length=36)
    provider: Literal["venmo", "cash_app", "email"]
    signal_source: Literal["payment_notification", "email_receipt", "provider_record"]
    amount: float = Field(gt=0, le=1000000)
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    transaction_reference: str = Field(default="", max_length=120)


class SimulatedSignalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    source_event_id: str
    revenue_record_id: str | None
    provider: str
    signal_source: str
    amount: float
    currency: str
    transaction_reference: str
    match_status: str
    verification_status: str
    simulation_only: bool
    created_at: datetime


payments_router = APIRouter(prefix="/api/v1/payments", tags=["payment-monitor-simulation"])


@payments_router.post("/simulated-signals", response_model=SimulatedSignalRead, status_code=201, dependencies=[Depends(require_token)])
def record_simulated_payment_signal(payload: SimulatedSignalCreate, db: Session = Depends(get_db)):
    if db.scalars(select(SimulatedPaymentSignal).where(
        SimulatedPaymentSignal.source_event_id == payload.source_event_id
    )).first():
        raise HTTPException(status_code=409, detail="This simulated event was already recorded.")
    record = None
    if payload.revenue_record_id:
        record = db.get(RevenueRecord, payload.revenue_record_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Revenue record not found.")
    matched = bool(
        record
        and record.amount_expected == payload.amount
        and record.currency == payload.currency
        and record.payment_method == payload.provider
    )
    signal = SimulatedPaymentSignal(
        **payload.model_dump(),
        match_status="candidate_match" if matched else "unmatched",
        verification_status="unconfirmed",
    )
    db.add(signal)
    db.add(AuditEvent(
        action="payment.simulation.signal_recorded",
        target_id=signal.id,
        details="Simulation-only payment signal recorded; no real transaction verified and no revenue status changed.",
    ))
    db.commit()
    db.refresh(signal)
    return signal


@payments_router.get("/simulated-signals", response_model=list[SimulatedSignalRead], dependencies=[Depends(require_token)])
def list_simulated_payment_signals(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(SimulatedPaymentSignal).order_by(SimulatedPaymentSignal.created_at.desc()).limit(limit)
    return list(db.scalars(stmt).all())


@payments_router.get("/monitor-capabilities", dependencies=[Depends(require_token)])
def payment_monitor_capabilities():
    return {
        "mode": "simulation_only",
        "live_notification_access": False,
        "live_email_access": False,
        "provider_api_connected": False,
        "can_confirm_real_payment": False,
        "can_initiate_payment_or_refund": False,
        "supported_simulated_sources": ["payment_notification", "email_receipt", "provider_record"],
        "verification_rule": "A notification or email match remains unconfirmed; this simulator never marks a real invoice paid.",
    }
