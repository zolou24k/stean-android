"""Capability-aware provider selection; this stage resolves routes but does not call models."""
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import require_token
from .db import get_db
from .provider_vault import ProviderConnection

router = APIRouter(prefix="/api/v1/model-router", tags=["model-router"])


class TaskFamily(str, Enum):
    text = "text"
    reasoning = "reasoning"
    coding = "coding"
    research = "research"
    image = "image"
    video = "video"
    audio = "audio"


CAPABILITIES = {
    "openai": {"text", "reasoning", "coding", "research", "image", "audio"},
    "openrouter": {"text", "reasoning", "coding", "research", "image", "audio"},
    "google_gemini": {"text", "reasoning", "coding", "research", "image", "audio", "video"},
    "groq": {"text", "reasoning", "coding", "audio"},
    "together": {"text", "reasoning", "coding", "image"},
    "fireworks": {"text", "reasoning", "coding", "image", "audio"},
    "deepseek": {"text", "reasoning", "coding"},
    "mistral": {"text", "reasoning", "coding"},
    "xai": {"text", "reasoning", "coding", "image"},
    "custom_openai_compatible": {"text", "reasoning", "coding"},
}


class RouteRequest(BaseModel):
    task: TaskFamily
    preferred_provider: str | None = Field(default=None, max_length=60)


@router.get("/capabilities", dependencies=[Depends(require_token)])
def model_capabilities():
    return {
        "mode": "capability_metadata",
        "execution_enabled": False,
        "providers": [
            {"provider_id": provider, "task_families": sorted(tasks)}
            for provider, tasks in CAPABILITIES.items()
        ],
    }


@router.post("/resolve", dependencies=[Depends(require_token)])
def resolve_model_route(payload: RouteRequest, db: Session = Depends(get_db)):
    connections = db.scalars(select(ProviderConnection).order_by(ProviderConnection.provider_id)).all()
    by_id = {item.provider_id: item for item in connections}
    if payload.preferred_provider:
        candidates = [payload.preferred_provider.strip().lower()]
    else:
        candidates = ["openai", "google_gemini", "openrouter", "groq", "together", "fireworks", "deepseek", "mistral", "xai", "custom_openai_compatible"]
    for provider_id in candidates:
        connection = by_id.get(provider_id)
        if connection and payload.task.value in CAPABILITIES.get(provider_id, set()):
            return {
                "status": "route_resolved",
                "provider_id": provider_id,
                "display_name": connection.display_name,
                "base_url": connection.base_url,
                "model_id": connection.default_model or None,
                "credential_available": bool(connection.encrypted_api_key),
                "task": payload.task.value,
                "execution_enabled": False,
                "note": "A compatible configured provider was selected. Live model invocation is not implemented in this stage.",
            }
    raise HTTPException(status_code=409, detail={
        "message": "No configured provider supports this task. Add a compatible provider connection first.",
        "task": payload.task.value,
        "available_provider_ids": [p for p, tasks in CAPABILITIES.items() if payload.task.value in tasks],
    })
