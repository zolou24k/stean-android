"""Local, review-gated media assembly for Creator jobs.

This renders owner-supplied image/audio assets and can embed owner-supplied SRT captions. It does not generate media,
fetch remote media, publish videos, or access YouTube. FFmpeg is invoked with a
fixed argument list and server-generated file paths.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Integer, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .creator import CreatorJob
from .db import Base, get_db
from .models import AuditEvent

router = APIRouter(prefix="/api/v1/creator/media", tags=["creator-media"])
MAX_ASSET_BYTES = 25 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
AUDIO_TYPES = {"audio/mpeg": ".mp3", "audio/mp4": ".m4a", "audio/wav": ".wav", "audio/x-wav": ".wav"}
SUBTITLE_TYPES = {"application/x-subrip": ".srt", "text/srt": ".srt", "text/plain": ".srt"}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def media_root() -> Path:
    root = Path(os.getenv("BMO_MEDIA_ROOT", "/tmp/bmo-media")).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


class CreatorMediaAsset(Base):
    __tablename__ = "creator_media_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id: Mapped[str] = mapped_column(String(36), index=True)
    asset_type: Mapped[str] = mapped_column(String(12))
    mime_type: Mapped[str] = mapped_column(String(80))
    storage_path: Mapped[str] = mapped_column(Text)
    byte_length: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class MediaRenderJob(Base):
    __tablename__ = "creator_media_render_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    creator_job_id: Mapped[str] = mapped_column(String(36), index=True)
    asset_ids: Mapped[str] = mapped_column(Text, default="[]")
    state: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    output_path: Mapped[str] = mapped_column(Text, default="")
    error_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CaptionDraftRequest(BaseModel):
    script: str = Field(min_length=1, max_length=5000)


def _script_to_srt(script: str) -> str:
    """Create rough owner-review captions from a script; timing is not audio-synced."""
    words = re.findall(r"\S+", script.strip())
    if not words:
        raise HTTPException(status_code=422, detail="Caption script must contain words.")
    cues = [" ".join(words[index:index + 8]) for index in range(0, len(words), 8)]
    lines = []
    cursor = 0.0
    for number, cue in enumerate(cues, start=1):
        duration = max(2.0, min(4.5, len(cue.split()) * 0.32))
        start = int(cursor * 1000)
        end = int((cursor + duration) * 1000)
        def stamp(ms: int) -> str:
            hours, remainder = divmod(ms, 3_600_000)
            minutes, remainder = divmod(remainder, 60_000)
            seconds, millis = divmod(remainder, 1000)
            return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"
        lines.extend([str(number), f"{stamp(start)} --> {stamp(end)}", cue, ""])
        cursor += duration
    return "\n".join(lines)


@router.post("/captions/draft", dependencies=[Depends(require_token)])
def draft_srt_captions(payload: CaptionDraftRequest):
    return {
        "format": "srt",
        "caption_text": _script_to_srt(payload.script),
        "review_required": True,
        "timing_note": "Rough script-based timing only; not synchronized to recorded speech. Review and adjust before use.",
        "audio_transcription": False,
    }


class RenderCreate(BaseModel):
    creator_job_id: str = Field(min_length=1, max_length=36)
    image_asset_ids: list[str] = Field(min_length=1, max_length=12)
    audio_asset_id: str | None = Field(default=None, max_length=36)
    caption_asset_id: str | None = Field(default=None, max_length=36)


class AssetRead(BaseModel):
    id: str
    job_id: str
    asset_type: str
    mime_type: str
    byte_length: int
    sha256: str
    created_at: datetime


class RenderRead(BaseModel):
    id: str
    creator_job_id: str
    asset_ids: list[str]
    state: str
    output_uri: str
    error_summary: str
    created_at: datetime
    completed_at: datetime | None


@router.post("/assets", response_model=AssetRead, status_code=201, dependencies=[Depends(require_token)])
async def upload_media_asset(
    creator_job_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if db.get(CreatorJob, creator_job_id) is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    mime = (file.content_type or "").lower().split(";")[0].strip()
    if mime in IMAGE_TYPES:
        asset_type = "image"
        extension = IMAGE_TYPES[mime]
    elif mime in AUDIO_TYPES:
        asset_type = "audio"
        extension = AUDIO_TYPES[mime]
    elif mime in SUBTITLE_TYPES:
        asset_type = "captions"
        extension = SUBTITLE_TYPES[mime]
    else:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, WebP images, MP3/M4A/WAV audio, and SRT captions are accepted.")
    data = await file.read(MAX_ASSET_BYTES + 1)
    if not data or len(data) > MAX_ASSET_BYTES:
        raise HTTPException(status_code=413, detail="Media asset is empty or exceeds the 25 MB limit.")
    if asset_type == "image" and not data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"RIFF")):
        raise HTTPException(status_code=415, detail="Image bytes do not match an accepted image signature.")
    if asset_type == "audio" and not (
        data.startswith(b"ID3") or data.startswith(b"\xff\xfb") or data.startswith(b"\xff\xf3")
        or data.startswith(b"RIFF") or data[4:8] == b"ftyp"
    ):
        raise HTTPException(status_code=415, detail="Audio bytes do not match an accepted audio signature.")
    if asset_type == "captions":
        try:
            subtitle_text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=415, detail="SRT captions must be UTF-8 text.") from exc
        timestamp = r"\d{2}:\d{2}:\d{2}[,.]\d{3}\s+-->\s+\d{2}:\d{2}:\d{2}[,.]\d{3}"
        if not re.search(timestamp, subtitle_text) or not re.search(r"(?m)^\s*1\s*$", subtitle_text):
            raise HTTPException(status_code=415, detail="Caption files must be valid SRT with numbered cues and timestamp ranges.")

    import hashlib
    asset_id = str(uuid4())
    folder = media_root() / creator_job_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{asset_id}{extension}"
    path.write_bytes(data)
    asset = CreatorMediaAsset(
        id=asset_id, job_id=creator_job_id, asset_type=asset_type, mime_type=mime,
        storage_path=str(path), byte_length=len(data), sha256=hashlib.sha256(data).hexdigest(),
    )
    db.add(asset)
    db.add(AuditEvent(action="creator.media.asset_uploaded", target_id=asset.id,
                      details=f"Owner-supplied {asset_type} asset stored locally; no remote media fetched."))
    db.commit()
    db.refresh(asset)
    return asset


@router.post("/render-jobs", response_model=RenderRead, status_code=202, dependencies=[Depends(require_token)])
def create_render_job(payload: RenderCreate, db: Session = Depends(get_db)):
    creator_job = db.get(CreatorJob, payload.creator_job_id)
    if creator_job is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    ids = list(dict.fromkeys(payload.image_asset_ids + ([payload.audio_asset_id] if payload.audio_asset_id else []) + ([payload.caption_asset_id] if payload.caption_asset_id else [])))
    assets = list(db.scalars(select(CreatorMediaAsset).where(CreatorMediaAsset.id.in_(ids))).all())
    by_id = {item.id: item for item in assets}
    if len(by_id) != len(ids) or any(item.job_id != creator_job.id for item in assets):
        raise HTTPException(status_code=422, detail="Every media asset must exist and belong to this Creator job.")
    if any(by_id[item_id].asset_type != "image" for item_id in payload.image_asset_ids):
        raise HTTPException(status_code=422, detail="The image asset list may contain only images.")
    if payload.audio_asset_id and by_id[payload.audio_asset_id].asset_type != "audio":
        raise HTTPException(status_code=422, detail="The optional audio asset must be an audio file.")
    if payload.caption_asset_id and by_id[payload.caption_asset_id].asset_type != "captions":
        raise HTTPException(status_code=422, detail="The optional caption asset must be an SRT captions file.")
    render = MediaRenderJob(creator_job_id=creator_job.id, asset_ids=json.dumps(ids), state="queued")
    db.add(render)
    db.add(AuditEvent(action="creator.media.render_queued", target_id=render.id,
                      details="Queued local slideshow render from owner-supplied assets; no external media provider used."))
    db.commit()
    db.refresh(render)
    return {
        "id": render.id, "creator_job_id": render.creator_job_id, "asset_ids": ids,
        "state": render.state, "output_uri": "", "error_summary": "",
        "created_at": render.created_at, "completed_at": render.completed_at,
    }


def _render_slideshow(render: MediaRenderJob, assets: list[CreatorMediaAsset]) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is not installed on this backend host.")
    root = media_root()
    work = root / "work" / render.id
    work.mkdir(parents=True, exist_ok=True)
    image_assets = [asset for asset in assets if asset.asset_type == "image"]
    audio_assets = [asset for asset in assets if asset.asset_type == "audio"]
    caption_assets = [asset for asset in assets if asset.asset_type == "captions"]
    for asset in assets:
        path = Path(asset.storage_path).resolve()
        if root not in path.parents or not path.is_file():
            raise RuntimeError("A stored media asset is missing or outside the configured media directory.")
    manifest = work / "images.txt"
    with manifest.open("w", encoding="utf-8") as handle:
        for asset in image_assets:
            relative_path = os.path.relpath(Path(asset.storage_path).resolve(), work).replace("\\", "/")
            handle.write(f"file '{relative_path}'\nduration 4\n")
        last_relative_path = os.path.relpath(Path(image_assets[-1].storage_path).resolve(), work).replace("\\", "/")
        handle.write(f"file '{last_relative_path}'\n")
    output = root / "renders" / f"{render.id}.mp4"
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        ffmpeg, "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", str(manifest),
    ]
    if audio_assets:
        command += ["-i", audio_assets[0].storage_path]
    if caption_assets:
        command += ["-i", caption_assets[0].storage_path]
    command += [
        "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
    ]
    command += ["-map", "0:v:0"]
    if audio_assets:
        command += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    else:
        command += ["-an"]
    if caption_assets:
        subtitle_input_index = 2 if audio_assets else 1
        command += ["-map", f"{subtitle_input_index}:s:0", "-c:s", "mov_text"]
    command += ["-movflags", "+faststart", str(output)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=180, check=False, cwd=str(work))
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("The local media renderer could not complete within its execution limits.") from exc
    if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("FFmpeg could not render the supplied assets into an MP4.")
    return output


@router.post("/render-jobs/{render_id}/run", response_model=RenderRead, dependencies=[Depends(require_token)])
def run_render_job(render_id: str, db: Session = Depends(get_db)):
    render = db.get(MediaRenderJob, render_id)
    if render is None:
        raise HTTPException(status_code=404, detail="Render job not found.")
    if render.state != "queued":
        raise HTTPException(status_code=409, detail="Only queued render jobs can be run.")
    ids = json.loads(render.asset_ids)
    assets = list(db.scalars(select(CreatorMediaAsset).where(CreatorMediaAsset.id.in_(ids))).all())
    render.state = "running"
    db.commit()
    try:
        output = _render_slideshow(render, assets)
    except RuntimeError as exc:
        render.state = "failed"
        render.error_summary = str(exc)[:500]
        db.add(AuditEvent(action="creator.media.render_failed", target_id=render.id,
                          details="Local media rendering failed; no external publication occurred."))
        db.commit()
        raise HTTPException(status_code=503, detail=str(exc))
    creator_job = db.get(CreatorJob, render.creator_job_id)
    render.state = "completed"
    render.output_path = str(output)
    render.completed_at = utc_now()
    creator_job.output_uri = f"media://renders/{render.id}.mp4"
    creator_job.state = "rendered"
    creator_job.stage = "rendered"
    creator_job.publish_approved = False
    db.add(AuditEvent(action="creator.media.render_completed", target_id=render.id,
                      details="Local MP4 rendered; owner publication approval remains false."))
    db.commit()
    db.refresh(render)
    return {
        "id": render.id, "creator_job_id": render.creator_job_id, "asset_ids": ids,
        "state": render.state, "output_uri": creator_job.output_uri,
        "error_summary": render.error_summary, "created_at": render.created_at,
        "completed_at": render.completed_at,
    }


@router.get("/render-jobs/{render_id}", response_model=RenderRead, dependencies=[Depends(require_token)])
def get_render_job(render_id: str, db: Session = Depends(get_db)):
    render = db.get(MediaRenderJob, render_id)
    if render is None:
        raise HTTPException(status_code=404, detail="Render job not found.")
    return {
        "id": render.id, "creator_job_id": render.creator_job_id, "asset_ids": json.loads(render.asset_ids),
        "state": render.state, "output_uri": f"media://renders/{render.id}.mp4" if render.output_path else "",
        "error_summary": render.error_summary, "created_at": render.created_at,
        "completed_at": render.completed_at,
    }


@router.get("/render-jobs/{render_id}/download", dependencies=[Depends(require_token)])
def download_render(render_id: str, db: Session = Depends(get_db)):
    render = db.get(MediaRenderJob, render_id)
    if render is None or render.state != "completed" or not render.output_path:
        raise HTTPException(status_code=404, detail="Rendered video is not available.")
    path = Path(render.output_path).resolve()
    if media_root() not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Rendered video file is missing.")
    return FileResponse(path, media_type="video/mp4", filename=f"bmo-render-{render.id}.mp4")


@router.get("/library", dependencies=[Depends(require_token)])
def list_private_media_library(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List private render records without exposing filesystem paths or publishing controls."""
    bounded_limit = max(1, min(limit, 100))
    renders = list(db.scalars(
        select(MediaRenderJob).order_by(MediaRenderJob.created_at.desc()).limit(bounded_limit)
    ).all())
    items = []
    for render in renders:
        output_available = bool(
            render.state == "completed"
            and render.output_path
            and Path(render.output_path).resolve().is_file()
            and media_root() in Path(render.output_path).resolve().parents
        )
        items.append({
            "id": render.id,
            "creator_job_id": render.creator_job_id,
            "state": render.state,
            "created_at": render.created_at,
            "completed_at": render.completed_at,
            "output_available": output_available,
            "download_path": f"/api/v1/creator/media/render-jobs/{render.id}/download" if output_available else "",
            "review_status": "ready_for_owner_review" if output_available else "not_ready",
            "publishing_approved": False,
            "error_summary": render.error_summary,
        })
    root = media_root()
    configured_root = Path(os.getenv("BMO_MEDIA_ROOT", "/tmp/bmo-media")).expanduser()
    persistent = os.getenv("BMO_MEDIA_PERSISTENT", "").strip().lower() == "true" and not str(configured_root).startswith("/tmp/")
    return {
        "items": items,
        "count": len(items),
        "limit": bounded_limit,
        "storage": {
            "kind": "local_filesystem",
            "persistent_claim": persistent,
            "root_configured": bool(os.getenv("BMO_MEDIA_ROOT", "").strip()),
            "warning": "" if persistent else "Storage is not verified as persistent. Configure BMO_MEDIA_ROOT on a durable mounted volume and set BMO_MEDIA_PERSISTENT=true only after verifying the mount survives restarts.",
        },
        "external_sending_enabled": False,
        "publishing_enabled": False,
    }


@router.get("/readiness", dependencies=[Depends(require_token)])
def media_pipeline_readiness():
    return {
        "asset_upload": True,
        "local_slideshow_render": bool(shutil.which("ffmpeg")),
        "supported_assets": {"images": sorted(IMAGE_TYPES), "audio": sorted(AUDIO_TYPES), "captions": sorted(SUBTITLE_TYPES)},
        "remote_image_generation": False,
        "remote_video_generation": False,
        "text_to_speech": False,
        "captions": True,
        "youtube_upload": False,
        "storage": "local filesystem",
        "storage_persistent": os.getenv("BMO_MEDIA_PERSISTENT", "").strip().lower() == "true" and not str(Path(os.getenv("BMO_MEDIA_ROOT", "/tmp/bmo-media")).expanduser()).startswith("/tmp/"),
        "storage_warning": "" if os.getenv("BMO_MEDIA_PERSISTENT", "").strip().lower() == "true" and not str(Path(os.getenv("BMO_MEDIA_ROOT", "/tmp/bmo-media")).expanduser()).startswith("/tmp/") else "Not verified as persistent; configure a durable mounted BMO_MEDIA_ROOT before relying on this library across restarts.",
        "publishing_requires_owner_approval": True,
    }
