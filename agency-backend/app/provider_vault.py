"""Encrypted provider connection vault.

Only encrypted credentials are persisted. API responses never return secret values.
Set BMO_CREDENTIALS_ENCRYPTION_KEY to a Fernet key managed outside the repository.
Generate one with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
"""
import os
from datetime import datetime, timezone
from uuid import uuid4

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import DateTime, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .db import Base, get_db
from .models import AuditEvent

router = APIRouter(prefix="/api/v1/connections", tags=["connections"])

SUPPORTED_PROVIDERS = {
    "openai", "openrouter", "google_gemini", "groq", "together",
    "fireworks", "deepseek", "mistral", "xai", "custom_openai_compatible",
}


def _fernet() -> Fernet:
    key = os.getenv("BMO_CREDENTIALS_ENCRYPTION_KEY", "").strip()
    if not key:
        raise HTTPException(status_code=503, detail="Credential vault is locked: encryption key is not configured.")
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, TypeError):
        raise HTTPException(status_code=503, detail="Credential vault encryption key is invalid.")


def encrypt_secret(secret: str) -> str:
    return _fernet().encrypt(secret.encode("utf-8")).decode("ascii")


def decrypt_secret(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeError, ValueError):
        raise HTTPException(status_code=503, detail="Stored credential cannot be decrypted; check the vault key.")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProviderConnection(Base):
    __tablename__ = "bmo_provider_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    provider_id: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100))
    base_url: Mapped[str] = mapped_column(String(500), default="")
    default_model: Mapped[str] = mapped_column(String(200), default="")
    encrypted_api_key: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ConnectionCreate(BaseModel):
    provider_id: str = Field(min_length=2, max_length=60)
    display_name: str = Field(min_length=2, max_length=100)
    api_key: str = Field(min_length=8, max_length=4096, repr=False)
    base_url: str = Field(default="", max_length=500)
    default_model: str = Field(default="", max_length=200)

    @field_validator("provider_id")
    @classmethod
    def provider_is_supported(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in SUPPORTED_PROVIDERS:
            raise ValueError("Unsupported provider identifier.")
        return normalized

    @field_validator("base_url")
    @classmethod
    def base_url_is_safe(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if value and not (value.startswith("https://") or value.startswith("http://localhost") or value.startswith("http://127.0.0.1")):
            raise ValueError("Provider URL must use HTTPS; HTTP is allowed only for localhost.")
        return value


class ConnectionStatus(BaseModel):
    provider_id: str
    display_name: str
    base_url: str
    default_model: str
    credential_configured: bool
    created_at: datetime
    updated_at: datetime


def _status(item: ProviderConnection) -> dict:
    return {
        "provider_id": item.provider_id,
        "display_name": item.display_name,
        "base_url": item.base_url,
        "default_model": item.default_model,
        "credential_configured": bool(item.encrypted_api_key),
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


@router.get("", response_model=list[ConnectionStatus], dependencies=[Depends(require_token)])
def list_connections(db: Session = Depends(get_db)):
    return [_status(item) for item in db.scalars(select(ProviderConnection).order_by(ProviderConnection.provider_id)).all()]


@router.put("", response_model=ConnectionStatus, dependencies=[Depends(require_token)])
def save_connection(payload: ConnectionCreate, db: Session = Depends(get_db)):
    encrypted = encrypt_secret(payload.api_key)
    item = db.scalars(select(ProviderConnection).where(ProviderConnection.provider_id == payload.provider_id)).first()
    now = utc_now()
    if item is None:
        item = ProviderConnection(
            provider_id=payload.provider_id,
            display_name=payload.display_name.strip(),
            base_url=payload.base_url,
            default_model=payload.default_model.strip(),
            encrypted_api_key=encrypted,
            created_at=now,
            updated_at=now,
        )
        db.add(item)
    else:
        item.display_name = payload.display_name.strip()
        item.base_url = payload.base_url
        item.default_model = payload.default_model.strip()
        item.encrypted_api_key = encrypted
        item.updated_at = now
    db.add(AuditEvent(action="connection.saved", target_id=item.id, details=f"Encrypted provider credential saved for provider={payload.provider_id}; secret value omitted."))
    db.commit()
    db.refresh(item)
    return _status(item)


@router.delete("/{provider_id}", dependencies=[Depends(require_token)])
def delete_connection(provider_id: str, db: Session = Depends(get_db)):
    item = db.scalars(select(ProviderConnection).where(ProviderConnection.provider_id == provider_id)).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Provider connection not found.")
    db.add(AuditEvent(action="connection.deleted", target_id=item.id, details=f"Provider connection removed for provider={provider_id}; secret value omitted."))
    db.delete(item)
    db.commit()
    return {"deleted": True, "provider_id": provider_id, "secret_exposed": False}
