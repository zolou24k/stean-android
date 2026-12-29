"""Authenticated offer/invoice/payment ledger. No provider balance or payment API is implied."""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, Float, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .db import Base, get_db
from .models import AuditEvent, Prospect

router = APIRouter(prefix="/api/v1/revenue", tags=["revenue"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RevenueRecord(Base):
    __tablename__ = "revenue_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    prospect_id: Mapped[str] = mapped_column(String(36), index=True)
    business_name: Mapped[str] = mapped_column(String(200))
    offer_title: Mapped[str] = mapped_column(String(240))
    scope_summary: Mapped[str] = mapped_column(Text, default="")
    amount_expected: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    payment_method: Mapped[str] = mapped_column(String(30), default="manual")
    payment_instruction: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(40), default="draft", index=True)
    amount_received: Mapped[float] = mapped_column(Float, default=0.0)
    transaction_reference: Mapped[str] = mapped_column(String(240), default="")
    owner_payment_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class RevenueCreate(BaseModel):
    prospect_id: str
    offer_title: str = Field(min_length=3, max_length=240)
    scope_summary: str = Field(default="", max_length=6000)
    amount_expected: float = Field(gt=0, le=1000000)
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    payment_method: str = Field(default="manual", pattern="^(manual|venmo|cash_app)$")
    payment_instruction: str = Field(default="", max_length=2000)


class RevenueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    prospect_id: str
    business_name: str
    offer_title: str
    scope_summary: str
    amount_expected: float
    currency: str
    payment_method: str
    payment_instruction: str
    status: str
    amount_received: float
    transaction_reference: str
    owner_payment_confirmed_at: datetime | None
    delivery_note: str
    created_at: datetime


class IssueRequest(BaseModel):
    accepted_scope: str = Field(min_length=3, max_length=6000)


class PaymentConfirmRequest(BaseModel):
    amount_received: float = Field(gt=0, le=1000000)
    transaction_reference: str = Field(min_length=3, max_length=240)
    owner_checked_provider: bool = True


class DeliveryRequest(BaseModel):
    delivery_note: str = Field(min_length=3, max_length=4000)


@router.post("/records", response_model=RevenueRead, status_code=201, dependencies=[Depends(require_token)])
def create_revenue_record(payload: RevenueCreate, db: Session = Depends(get_db)):
    prospect = db.get(Prospect, payload.prospect_id)
    if prospect is None:
        raise HTTPException(status_code=404, detail="Prospect not found.")
    record = RevenueRecord(**payload.model_dump(), business_name=prospect.business_name)
    db.add(record)
    db.add(AuditEvent(action="revenue.offer.created", target_id=record.id,
                      details="Offer/invoice draft created; no client communication or payment action executed."))
    db.commit()
    db.refresh(record)
    return record


@router.get("/records", response_model=list[RevenueRead], dependencies=[Depends(require_token)])
def list_revenue_records(status: str | None = None, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(RevenueRecord).order_by(RevenueRecord.created_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(RevenueRecord.status == status)
    return list(db.scalars(stmt).all())


@router.post("/records/{record_id}/issue", response_model=RevenueRead, dependencies=[Depends(require_token)])
def issue_record(record_id: str, payload: IssueRequest, db: Session = Depends(get_db)):
    record = db.get(RevenueRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Revenue record not found.")
    if record.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft can be issued.")
    record.scope_summary = payload.accepted_scope
    record.status = "awaiting_payment"
    db.add(AuditEvent(action="revenue.invoice.issued", target_id=record.id,
                      details="Authenticated owner issued invoice; sending it externally is not automated."))
    db.commit()
    db.refresh(record)
    return record


@router.post("/records/{record_id}/confirm-payment", response_model=RevenueRead, dependencies=[Depends(require_token)])
def confirm_payment(record_id: str, payload: PaymentConfirmRequest, db: Session = Depends(get_db)):
    record = db.get(RevenueRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Revenue record not found.")
    if record.status != "awaiting_payment":
        raise HTTPException(status_code=409, detail="Payment can only be confirmed while awaiting payment.")
    if not payload.owner_checked_provider:
        raise HTTPException(status_code=409, detail="Owner must verify payment directly in the provider app or official statement.")
    if payload.amount_received < record.amount_expected:
        raise HTTPException(status_code=409, detail="Received amount is below the agreed invoice total; keep record awaiting payment.")
    record.amount_received = payload.amount_received
    record.transaction_reference = payload.transaction_reference
    record.owner_payment_confirmed_at = utc_now()
    record.status = "payment_confirmed"
    db.add(AuditEvent(action="revenue.payment.owner_confirmed", target_id=record.id,
                      details="Owner asserted provider-side verification; this API does not independently verify transactions."))
    db.commit()
    db.refresh(record)
    return record


@router.post("/records/{record_id}/mark-delivered", response_model=RevenueRead, dependencies=[Depends(require_token)])
def mark_delivered(record_id: str, payload: DeliveryRequest, db: Session = Depends(get_db)):
    record = db.get(RevenueRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Revenue record not found.")
    if record.status != "payment_confirmed":
        raise HTTPException(status_code=409, detail="Delivery is blocked until owner-confirmed payment.")
    record.delivery_note = payload.delivery_note
    record.status = "delivered"
    db.add(AuditEvent(action="revenue.delivery.recorded", target_id=record.id,
                      details="Delivery status recorded; no file transfer or client handoff executed."))
    db.commit()
    db.refresh(record)
    return record
