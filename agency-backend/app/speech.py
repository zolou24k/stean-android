"""Secure ElevenLabs text-to-speech adapter for BMO.

The API key and voice ID are server configuration only. The Android client
receives generated audio bytes, never the provider credential.
"""
import os

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .auth import require_token

router = APIRouter(prefix="/api/v1/speech", tags=["speech"])


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    voice_id: str | None = Field(default=None, min_length=3, max_length=100)
    model_id: str = Field(default="eleven_multilingual_v2", max_length=100)


@router.get("/status", dependencies=[Depends(require_token)])
def speech_status():
    return {
        "provider": "elevenlabs",
        "configured": bool(os.getenv("BMO_ELEVENLABS_API_KEY", "").strip()
                          and os.getenv("BMO_ELEVENLABS_VOICE_ID", "").strip()),
        "api_key_server_side_only": True,
        "audio_generation_enabled": bool(os.getenv("BMO_ELEVENLABS_API_KEY", "").strip()
                                         and os.getenv("BMO_ELEVENLABS_VOICE_ID", "").strip()),
    }


@router.post("/elevenlabs/synthesize", dependencies=[Depends(require_token)])
async def synthesize_elevenlabs(payload: SpeechRequest):
    api_key = os.getenv("BMO_ELEVENLABS_API_KEY", "").strip()
    configured_voice = os.getenv("BMO_ELEVENLABS_VOICE_ID", "").strip()
    voice_id = (payload.voice_id or configured_voice).strip()
    if not api_key or not voice_id:
        raise HTTPException(status_code=503, detail="ElevenLabs is not configured. Set BMO_ELEVENLABS_API_KEY and BMO_ELEVENLABS_VOICE_ID in backend secrets.")
    if payload.voice_id and payload.voice_id != configured_voice:
        raise HTTPException(status_code=403, detail="Only the backend-configured voice ID is allowed.")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0), follow_redirects=False) as client:
            response = await client.post(
                url,
                headers={"xi-api-key": api_key, "Content-Type": "application/json",
                         "Accept": "audio/mpeg"},
                json={"text": payload.text, "model_id": payload.model_id,
                      "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}},
            )
        response.raise_for_status()
        audio = response.content
        if not audio or len(audio) > 12 * 1024 * 1024:
            raise ValueError("empty or oversized audio")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="ElevenLabs speech generation timed out.")
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"ElevenLabs returned HTTP {exc.response.status_code}. Check voice ID, account quota, and backend configuration.")
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=502, detail="ElevenLabs speech generation failed or returned invalid audio.")
    return Response(content=audio, media_type="audio/mpeg",
                    headers={"Cache-Control": "no-store", "X-BMO-Speech-Provider": "elevenlabs"})
