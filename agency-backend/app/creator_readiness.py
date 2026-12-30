"""Honest readiness report for BMO's video-to-YouTube workflow.

This module reports configuration presence only. It never exposes secret values and
does not claim that integrations are implemented merely because credentials exist.
"""
import os
import shutil

from . import provider


def _present(name: str) -> bool:
    return bool(os.getenv(name, "").strip())


def creator_readiness() -> dict:
    provider_ready = bool(provider.configured_provider_ids())
    media_key = _present("BMO_VIDEO_API_KEY")
    media_base = _present("BMO_VIDEO_API_BASE")
    image_key = _present("BMO_IMAGE_API_KEY")
    speech_key = _present("BMO_TTS_API_KEY")
    storage = _present("BMO_MEDIA_STORAGE_URL")
    oauth_client = _present("BMO_YOUTUBE_CLIENT_ID")
    oauth_secret = _present("BMO_YOUTUBE_CLIENT_SECRET")
    ffmpeg = shutil.which("ffmpeg") is not None

    checks = [
        {"id": "text_ai", "label": "AI script and storyboard provider", "configured": provider_ready,
         "status": "configured" if provider_ready else "needs_configuration"},
        {"id": "image_generation", "label": "Image/visual generation provider", "configured": image_key,
         "status": "configured" if image_key else "needs_provider"},
        {"id": "video_generation", "label": "Video generation provider", "configured": media_key and media_base,
         "status": "configured" if media_key and media_base else "needs_provider"},
        {"id": "voice", "label": "Narration / text-to-speech provider", "configured": speech_key,
         "status": "configured" if speech_key else "needs_provider"},
        {"id": "render", "label": "FFmpeg rendering runtime", "configured": ffmpeg,
         "status": "configured" if ffmpeg else "needs_runtime"},
        {"id": "storage", "label": "Persistent media storage", "configured": storage,
         "status": "configured" if storage else "needs_storage"},
        {"id": "youtube_oauth_app", "label": "YouTube OAuth application credentials", "configured": oauth_client and oauth_secret,
         "status": "configured" if oauth_client and oauth_secret else "needs_app_setup"},
    ]
    # These are deliberately false until their actual integrations and tests are shipped.
    implementation = [
        {"id": "trend_signals", "label": "On-demand Google Trends US daily RSS signals", "implemented": True,
         "limitations": "Ideation signal only; not multi-source UGC collection or fact verification."},
        {"id": "configured_public_feeds", "label": "Configured public YouTube channel and Reddit community RSS discovery", "implemented": True,
         "limitations": "Only explicitly configured public RSS feeds; not platform-wide search or comments ingestion."},
        {"id": "source_quality_scoring", "label": "Heuristic research source quality scoring", "implemented": True,
         "limitations": "Metadata heuristic only; does not authenticate issuers or determine truth."},
        {"id": "claim_support_screening", "label": "Cross-domain claim support screening", "implemented": True,
         "limitations": "Lexical overlap and domain diversity, optionally using retrieved HTML snapshots; no semantic contradiction detection or truth determination. Human review is required."},
        {"id": "local_slideshow_render", "label": "Local vertical MP4 assembly from owner-supplied images and optional narration", "implemented": True,
         "limitations": "Requires FFmpeg and persistent BMO_MEDIA_ROOT storage; supports owner-supplied SRT subtitle tracks, but not automatic caption generation, AI image generation, text-to-speech, or YouTube upload."},
        {"id": "owner_supplied_srt_captions", "label": "SRT caption upload, validation, and MP4 subtitle-track muxing", "implemented": True,
         "limitations": "Owner can also draft SRT from a script using rough non-audio-synced timing; no speech transcription or audio alignment."},
        {"id": "scheduled_research", "label": "Scheduled research discovery workflow", "implemented": True,
         "limitations": "GitHub Actions schedule requires BMO_BACKEND_URL and BMO_AGENCY_API_TOKEN secrets; it calls the on-demand discovery endpoint."},
        {"id": "bounded_page_retrieval", "label": "Safe public HTML retrieval, text extraction, and SHA-256 evidence snapshots", "implemented": True,
         "limitations": "Public HTML only, 1 MB cap, eight-second timeout, no redirects or JavaScript; DNS is prechecked but production egress isolation is still required."},
        {"id": "web_research", "label": "Full multi-source web/video/UGC research with factual verification", "implemented": False},
        {"id": "youtube_comments", "label": "YouTube comments and replies ingestion", "implemented": False},
        {"id": "youtube_analytics", "label": "YouTube analytics history and performance diagnosis", "implemented": False},
        {"id": "media_generation", "label": "End-to-end media generation and rendering orchestration", "implemented": False},
        {"id": "youtube_upload", "label": "YouTube OAuth, private upload, and upload verification", "implemented": False},
        {"id": "approval_ui", "label": "In-app finished-video preview and explicit upload approval", "implemented": False},
    ]
    configured = sum(1 for item in checks if item["configured"])
    total = len(checks)
    return {
        "mode": "readiness_preflight",
        "ready_to_generate_and_publish": False,
        "configuration": checks,
        "implementation": implementation,
        "configuration_score": {"configured": configured, "total": total},
        "next_step": "Implement and test the missing integrations before asking the channel owner to connect YouTube.",
        "security": "Secret values are never returned. YouTube channel authorization is a separate user-consent step.",
    }
