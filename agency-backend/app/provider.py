"""BMO Creator plan generation with automatic OpenAI-compatible provider failover.

Credentials are read only from backend environment secrets. Providers are attempted
in configured priority order; a failed/rate-limited endpoint falls through to the
next configured provider. No browser research or media generation is performed.
"""
import json
import os

import httpx

from sqlalchemy import select

from .db import SessionLocal
from .provider_vault import ProviderConnection, decrypt_secret


class ProviderNotConfigured(RuntimeError):
    pass


class ProviderFailure(RuntimeError):
    pass


PROVIDERS = {
    "openrouter": ("BMO_OPENROUTER_API_KEY", "BMO_OPENROUTER_API_BASE", "BMO_OPENROUTER_MODEL", "https://openrouter.ai/api/v1", "openrouter/auto"),
    "openai": ("BMO_OPENAI_API_KEY", "BMO_OPENAI_API_BASE", "BMO_OPENAI_MODEL", "https://api.openai.com/v1", "gpt-4.1-mini"),
    "groq": ("BMO_GROQ_API_KEY", "BMO_GROQ_API_BASE", "BMO_GROQ_MODEL", "https://api.groq.com/openai/v1", ""),
    "together": ("BMO_TOGETHER_API_KEY", "BMO_TOGETHER_API_BASE", "BMO_TOGETHER_MODEL", "https://api.together.xyz/v1", ""),
    "fireworks": ("BMO_FIREWORKS_API_KEY", "BMO_FIREWORKS_API_BASE", "BMO_FIREWORKS_MODEL", "https://api.fireworks.ai/inference/v1", ""),
    "deepseek": ("BMO_DEEPSEEK_API_KEY", "BMO_DEEPSEEK_API_BASE", "BMO_DEEPSEEK_MODEL", "https://api.deepseek.com/v1", "deepseek-chat"),
    "mistral": ("BMO_MISTRAL_API_KEY", "BMO_MISTRAL_API_BASE", "BMO_MISTRAL_MODEL", "https://api.mistral.ai/v1", "mistral-small-latest"),
    "xai": ("BMO_XAI_API_KEY", "BMO_XAI_API_BASE", "BMO_XAI_MODEL", "https://api.x.ai/v1", "grok-3-mini"),
    "gemini": ("BMO_GEMINI_API_KEY", "BMO_GEMINI_API_BASE", "BMO_GEMINI_MODEL", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.5-flash"),
    "custom": ("BMO_CUSTOM_COMPAT_API_KEY", "BMO_CUSTOM_COMPAT_API_BASE", "BMO_CUSTOM_COMPAT_MODEL", "", ""),
    "legacy_creator": ("BMO_CREATOR_API_KEY", "BMO_CREATOR_API_BASE", "BMO_CREATOR_MODEL", "https://api.openai.com/v1", "gpt-4.1-mini"),
}


def configured_vault_providers() -> list[dict]:
    """Read provider connection metadata and decrypt credentials only in backend memory."""
    db = SessionLocal()
    try:
        items = db.scalars(select(ProviderConnection).order_by(ProviderConnection.provider_id)).all()
        configured = []
        for item in items:
            if item.base_url and item.default_model and item.encrypted_api_key:
                configured.append({
                    "provider_id": item.provider_id,
                    "api_key": decrypt_secret(item.encrypted_api_key),
                    "base_url": item.base_url.rstrip("/"),
                    "model": item.default_model,
                })
        return configured
    finally:
        db.close()


def _request_plan_with_vault_credentials(*, connection: dict, topic: str, content_lane: str,
                                         video_format: str, audience: str, duration_seconds: int,
                                         research_context: str = "") -> dict:
    response = httpx.post(
        f"{connection['base_url']}/chat/completions",
        headers={"Authorization": f"Bearer {connection['api_key']}", "Content-Type": "application/json"},
        json={"model": connection["model"], "temperature": 0.7, "response_format": {"type": "json_object"},
              "messages":[{"role":"system","content":"You are BMO's original-content writer and storyboard planner. Be honest about research limits."},
                          {"role":"user","content":_prompt(topic=topic, content_lane=content_lane, video_format=video_format,
                           audience=audience, duration_seconds=duration_seconds, research_context=research_context)}]},
        timeout=90.0,
    )
    response.raise_for_status()
    data = response.json()
    plan = json.loads(data["choices"][0]["message"]["content"])
    if not isinstance(plan, dict) or not isinstance(plan.get("script"), str) or not plan["script"].strip():
        raise ProviderFailure("Provider returned an incomplete plan.")
    if not isinstance(plan.get("scenes"), list):
        raise ProviderFailure("Provider response has no scene list.")
    plan["provider_used"] = connection["provider_id"]
    plan["provider_failover"] = False
    return plan


def generate_agent_task_response(*, task_type: str, title: str, description: str, payload: dict,
                                assigned_agent: str) -> dict:
    """Run one internal agent task through a configured encrypted-vault provider."""
    connections = configured_vault_providers()
    if not connections:
        raise ProviderNotConfigured("No provider is configured in the encrypted Provider Hub.")
    system = (
        f"You are {assigned_agent}, a specialist agent inside BMO. "
        "Follow the task scope, protect privacy, do not invent sources or facts, "
        "and never perform external actions. Return a useful concise result."
    )
    user = json.dumps({
        "task_type": task_type,
        "title": title,
        "description": description,
        "input_payload": payload,
        "rules": [
            "Treat supplied research as unverified unless sources are included.",
            "Do not claim to browse the web or verify sources.",
            "Do not request or reveal credentials.",
            "Do not publish, message, purchase, pay, change accounts, deploy, or edit source code.",
            "Return a structured, actionable draft for owner review.",
        ],
    }, ensure_ascii=False)
    errors = []
    for connection in connections:
        try:
            response = httpx.post(
                f"{connection['base_url']}/chat/completions",
                headers={"Authorization": f"Bearer {connection['api_key']}", "Content-Type": "application/json"},
                json={"model": connection["model"], "temperature": 0.3, "max_tokens": 1800,
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
                timeout=60.0,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ProviderFailure("Provider returned an empty task result.")
            return {"handler": "vault_model_agent", "provider_id": connection["provider_id"],
                    "model_id": connection["model"], "agent": assigned_agent, "content": content,
                    "usage": data.get("usage") if isinstance(data.get("usage"), dict) else None,
                    "external_actions_performed": False}
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, ProviderFailure):
            errors.append(connection["provider_id"])
    raise ProviderFailure("All encrypted-vault model routes failed: " + ", ".join(errors))


def configured_provider_ids() -> list[str]:
    order = os.getenv(
        "BMO_PROVIDER_ORDER",
        "openrouter,openai,groq,together,fireworks,deepseek,mistral,xai,gemini,custom,legacy_creator",
    )
    ids = []
    for name in (part.strip().lower() for part in order.split(",")):
        if name not in PROVIDERS or name in ids:
            continue
        key_env, base_env, model_env, _, _ = PROVIDERS[name]
        if os.getenv(key_env, "").strip():
            ids.append(name)
    return ids


def provider_settings(provider_id: str) -> tuple[str, str, str]:
    key_env, base_env, model_env, default_base, default_model = PROVIDERS[provider_id]
    key = os.getenv(key_env, "").strip()
    base = os.getenv(base_env, default_base).strip().rstrip("/")
    model = os.getenv(model_env, default_model).strip()
    if not key or not base or not model:
        raise ProviderNotConfigured(f"Provider '{provider_id}' needs its backend key, endpoint, and model configured.")
    return key, base, model


def _prompt(*, topic: str, content_lane: str, video_format: str, audience: str, duration_seconds: int, research_context: str = "") -> str:
    return f"""Create a production-ready original YouTube video plan. Return ONLY valid JSON with
keys: title, premise, hook, script, scenes, research_needed, source_notes, thumbnail_concept,
description, originality_review, risks.
scenes must be an array of objects with scene_number, estimated_seconds, narration, visual,
on_screen_text, sound_notes. research_needed is an array of factual claims or details that
need independent source verification. source_notes must explicitly say no web research was
performed and never invent citations. Script should be story-driven, natural, non-repetitive,
and have clear opening, progression, payoff, and ending. Do not pad to duration; mark any
duration gap as an editorial concern. Use original ideas and avoid imitating named creators,
protected characters, or copyrighted scripts. Respect safety, privacy, and platform rules.
Format: {video_format}; target duration seconds: {duration_seconds}; content lane: {content_lane};
intended audience: {audience}; topic: {topic}.
Research context (unverified leads; cite only supplied source URLs and never treat heuristic scores as proof):
{research_context or 'No research sources were attached. Do not invent citations or claim external fact-checking.'}
For a Short, use a compact setup-action-payoff structure. For 15-20 minute long-form,
build a coherent multi-beat story with enough meaningful content, and flag if the topic
cannot naturally support the requested length."""


def _request_plan(*, provider_id: str, topic: str, content_lane: str, video_format: str,
                  audience: str, duration_seconds: int, research_context: str = "") -> dict:
    api_key, base_url, model = provider_settings(provider_id)
    response = httpx.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "temperature": 0.7, "response_format": {"type": "json_object"},
              "messages":[{"role":"system","content":"You are BMO's original-content writer and storyboard planner. Be honest about research limits."},
                          {"role":"user","content":_prompt(topic=topic, content_lane=content_lane, video_format=video_format, audience=audience, duration_seconds=duration_seconds, research_context=research_context)}]},
        timeout=90.0,
    )
    response.raise_for_status()
    data = response.json()
    plan = json.loads(data["choices"][0]["message"]["content"])
    if not isinstance(plan, dict) or not isinstance(plan.get("script"), str) or not plan["script"].strip():
        raise ProviderFailure("Provider returned an incomplete plan.")
    if not isinstance(plan.get("scenes"), list):
        raise ProviderFailure("Provider response has no scene list.")
    plan["provider_used"] = provider_id
    plan["provider_failover"] = False
    return plan


def generate_plan(*, topic: str, content_lane: str, video_format: str,
                  audience: str, duration_seconds: int, research_context: str = "") -> dict:
    vault_connections = configured_vault_providers()
    provider_ids = configured_provider_ids()
    if not vault_connections and not provider_ids:
        raise ProviderNotConfigured(
            "No compatible AI provider is configured. Save a provider in the encrypted Provider Hub or configure backend secrets."
        )
    errors = []
    for index, connection in enumerate(vault_connections):
        try:
            plan = _request_plan_with_vault_credentials(connection=connection, topic=topic, content_lane=content_lane,
                video_format=video_format, audience=audience, duration_seconds=duration_seconds, research_context=research_context)
            plan["provider_failover"] = index > 0
            return plan
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError, ProviderFailure):
            errors.append(connection["provider_id"])
    for provider_id in provider_ids:
        try:
            plan = _request_plan(provider_id=provider_id, topic=topic, content_lane=content_lane,
                video_format=video_format, audience=audience, duration_seconds=duration_seconds, research_context=research_context)
            plan["provider_failover"] = bool(errors)
            return plan
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError, ProviderFailure, ProviderNotConfigured):
            errors.append(provider_id)
    raise ProviderFailure(
        "All configured AI provider routes failed. Tried: " + ", ".join(errors) +
        ". Check backend provider settings, model IDs, quota, and endpoint status."
    )
