"""Server-side AI plan generation for BMO Creator.

Uses an OpenAI-compatible Chat Completions endpoint configured via environment.
Secrets stay on the backend; this module does not perform web research, media
generation, rendering, YouTube OAuth, or publishing.
"""
import json
import os

import httpx


class ProviderNotConfigured(RuntimeError):
    pass


class ProviderFailure(RuntimeError):
    pass


def generate_plan(*, topic: str, content_lane: str, video_format: str,
                  audience: str, duration_seconds: int) -> dict:
    api_key = os.getenv("BMO_CREATOR_API_KEY", "").strip()
    if not api_key:
        raise ProviderNotConfigured("Set BMO_CREATOR_API_KEY in the backend secret environment.")
    base_url = os.getenv("BMO_CREATOR_API_BASE", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("BMO_CREATOR_MODEL", "gpt-4.1-mini").strip()
    prompt = f"""Create a production-ready original YouTube video plan. Return ONLY valid JSON with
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
For a Short, use a compact setup-action-payoff structure. For 15-20 minute long-form,
build a coherent multi-beat story with enough meaningful content, and flag if the topic
cannot naturally support the requested length."""
    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "temperature": 0.7,
                  "response_format": {"type": "json_object"},
                  "messages":[{"role":"system","content":"You are BMO's original-content writer and storyboard planner. Be honest about research limits."},
                              {"role":"user","content":prompt}]},
            timeout=90.0,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        plan = json.loads(content)
        if not isinstance(plan, dict) or not isinstance(plan.get("script"), str) or not plan["script"].strip():
            raise ProviderFailure("Provider returned an incomplete plan.")
        if not isinstance(plan.get("scenes"), list):
            raise ProviderFailure("Provider response has no scene list.")
        return plan
    except ProviderNotConfigured:
        raise
    except ProviderFailure:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ProviderFailure("AI provider request failed or returned invalid JSON; check backend logs/configuration.") from exc
