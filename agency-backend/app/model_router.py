"""Capability-aware provider selection; this stage resolves routes but does not call models."""
from enum import Enum

import httpx

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import require_token
from .db import get_db
from .provider_vault import ProviderConnection, decrypt_secret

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
    # These are the task families supported by the current chat-completions adapter.
    # Multimodal APIs are intentionally not advertised until their own adapters exist.
    "openai": {"text", "reasoning", "coding", "research"},
    "openrouter": {"text", "reasoning", "coding", "research"},
    "google_gemini": {"text", "reasoning", "coding", "research"},
    "groq": {"text", "reasoning", "coding"},
    "together": {"text", "reasoning", "coding"},
    "fireworks": {"text", "reasoning", "coding"},
    "deepseek": {"text", "reasoning", "coding"},
    "mistral": {"text", "reasoning", "coding"},
    "xai": {"text", "reasoning", "coding"},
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


class ModelMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(min_length=1, max_length=30000)


class ModelInvokeRequest(BaseModel):
    task: TaskFamily
    messages: list[ModelMessage] = Field(min_length=1, max_length=30)
    preferred_provider: str | None = Field(default=None, max_length=60)
    temperature: float = Field(default=0.4, ge=0, le=1.5)
    max_output_tokens: int = Field(default=1200, ge=64, le=4096)


@router.post("/invoke", dependencies=[Depends(require_token)])
async def invoke_model(payload: ModelInvokeRequest, db: Session = Depends(get_db)):
    """Invoke a configured OpenAI-compatible provider using a server-decrypted credential."""
    connections = db.scalars(select(ProviderConnection).order_by(ProviderConnection.provider_id)).all()
    by_id = {item.provider_id: item for item in connections}
    if payload.preferred_provider:
        candidates = [payload.preferred_provider.strip().lower()]
    else:
        candidates = ["openai", "google_gemini", "openrouter", "groq", "together", "fireworks",
                      "deepseek", "mistral", "xai", "custom_openai_compatible"]
    selected = next((by_id[p] for p in candidates
                     if p in by_id and payload.task.value in CAPABILITIES.get(p, set())
                     and by_id[p].encrypted_api_key and by_id[p].base_url
                     and by_id[p].default_model), None)
    if selected is None:
        raise HTTPException(status_code=409, detail="No configured provider has a compatible task capability, endpoint, model, and credential.")
    if not selected.base_url.startswith("https://") and not selected.base_url.startswith("http://localhost") and not selected.base_url.startswith("http://127.0.0.1"):
        raise HTTPException(status_code=422, detail="Provider endpoint must use HTTPS.")
    secret = decrypt_secret(selected.encrypted_api_key)
    url = selected.base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {secret}", "Content-Type": "application/json"}
    body = {
        "model": selected.default_model,
        "messages": [message.model_dump() for message in payload.messages],
        "temperature": payload.temperature,
        "max_tokens": payload.max_output_tokens,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0), follow_redirects=False) as client:
            response = await client.post(url, headers=headers, json=body)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("empty model response")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="The configured model provider timed out.")
    except httpx.HTTPStatusError as exc:
        # Never forward provider response bodies; they may contain sensitive metadata.
        status = exc.response.status_code
        raise HTTPException(status_code=502, detail=f"Configured provider returned HTTP {status}. Check provider model, quota, and credentials.")
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        raise HTTPException(status_code=502, detail="Configured provider returned an invalid or unavailable response.")
    return {
        "status": "model_response_received",
        "provider_id": selected.provider_id,
        "model_id": selected.default_model,
        "task": payload.task.value,
        "content": content,
        "usage": data.get("usage") if isinstance(data.get("usage"), dict) else None,
        "credential_exposed": False,
        "note": "A live provider call completed. No external publishing, messaging, or account action was performed.",
    }
