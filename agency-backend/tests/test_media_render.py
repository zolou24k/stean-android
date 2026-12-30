import os
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "media-render-test-token"

from app.auth import require_token
from app.db import Base, get_db
from app.main import app
from app.creator import CreatorJob
from app.media_render import MediaRenderJob

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
app.dependency_overrides[require_token] = lambda: None
client = TestClient(app)


@pytest.fixture(autouse=True)
def isolate_test_database_and_auth(tmp_path, monkeypatch):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    monkeypatch.setenv("BMO_MEDIA_ROOT", str(tmp_path / "media"))
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_token] = lambda: None
    yield


def create_job():
    response = client.post("/api/v1/creator/jobs", json={"topic": "A sample slideshow render"})
    assert response.status_code == 202
    return response.json()["id"]


def upload_png(job_id, filename="frame.png"):
    return client.post(
        "/api/v1/creator/media/assets",
        params={"creator_job_id": job_id},
        files={"file": (filename, b"\x89PNG\r\n\x1a\n" + b"fake-image-data", "image/png")},
    )


def upload_srt(job_id, content="1\n00:00:00,000 --> 00:00:03,000\nHello from BMO\n"):
    return client.post(
        "/api/v1/creator/media/assets",
        params={"creator_job_id": job_id},
        files={"file": ("captions.srt", content.encode("utf-8"), "application/x-subrip")},
    )


def test_script_caption_draft_returns_reviewable_srt():
    response = client.post("/api/v1/creator/media/captions/draft", json={
        "script": "Hello BMO. This is a sample short video script."
    })
    assert response.status_code == 200
    data = response.json()
    assert data["format"] == "srt"
    assert data["review_required"] is True
    assert data["audio_transcription"] is False
    assert "00:00:00,000 -->" in data["caption_text"]
    assert "Hello BMO." in data["caption_text"]


def test_script_caption_draft_rejects_empty_script():
    response = client.post("/api/v1/creator/media/captions/draft", json={"script": "   "})
    assert response.status_code == 422


def test_caption_upload_requires_valid_srt():
    job_id = create_job()
    accepted = upload_srt(job_id)
    assert accepted.status_code == 201
    assert accepted.json()["asset_type"] == "captions"
    rejected = upload_srt(job_id, "This is not a subtitle file")
    assert rejected.status_code == 415


def test_media_asset_upload_validates_job_type_and_stores_digest():
    job_id = create_job()
    response = upload_png(job_id)
    assert response.status_code == 201
    data = response.json()
    assert data["asset_type"] == "image"
    assert data["mime_type"] == "image/png"
    assert data["byte_length"] > 8
    assert len(data["sha256"]) == 64
    assert "storage_path" not in data


def test_media_upload_rejects_unsupported_file_and_missing_job():
    rejected = client.post(
        "/api/v1/creator/media/assets",
        params={"creator_job_id": "missing-job"},
        files={"file": ("script.exe", b"not-media", "application/octet-stream")},
    )
    assert rejected.status_code == 404

    job_id = create_job()
    rejected_type = client.post(
        "/api/v1/creator/media/assets",
        params={"creator_job_id": job_id},
        files={"file": ("script.exe", b"not-media", "application/octet-stream")},
    )
    assert rejected_type.status_code == 415


def test_render_job_uses_only_assets_from_same_creator_job():
    first_job = create_job()
    second_job = create_job()
    image = upload_png(first_job).json()
    response = client.post("/api/v1/creator/media/render-jobs", json={
        "creator_job_id": second_job,
        "image_asset_ids": [image["id"]],
    })
    assert response.status_code == 422


def test_local_render_completes_and_keeps_publication_unapproved(monkeypatch):
    from app import media_render
    job_id = create_job()
    image = upload_png(job_id).json()
    captions = upload_srt(job_id).json()
    render = client.post("/api/v1/creator/media/render-jobs", json={
        "creator_job_id": job_id,
        "image_asset_ids": [image["id"]],
        "caption_asset_id": captions["id"],
    })
    assert render.status_code == 202
    render_id = render.json()["id"]

    monkeypatch.setattr(media_render.shutil, "which", lambda name: "/usr/bin/ffmpeg")

    captured = {}
    def fake_run(command, **kwargs):
        captured["command"] = command
        output_path = command[-1]
        with open(output_path, "wb") as handle:
            handle.write(b"fake-mp4-output")
        return SimpleNamespace(returncode=0, stderr="", stdout="")

    monkeypatch.setattr(media_render.subprocess, "run", fake_run)
    completed = client.post(f"/api/v1/creator/media/render-jobs/{render_id}/run")
    assert completed.status_code == 200
    assert completed.json()["state"] == "completed"
    assert completed.json()["output_uri"].startswith("media://renders/")
    assert "-c:s" in captured["command"] and "mov_text" in captured["command"]
    assert "1:s:0" in captured["command"]

    db = TestingSessionLocal()
    try:
        job = db.get(CreatorJob, job_id)
        stored_render = db.get(MediaRenderJob, render_id)
        assert job.state == "rendered"
        assert job.publish_approved is False
        assert stored_render.output_path.endswith(".mp4")
    finally:
        db.close()

    download = client.get(f"/api/v1/creator/media/render-jobs/{render_id}/download")
    assert download.status_code == 200
    assert download.content == b"fake-mp4-output"


def test_private_library_lists_completed_renders_without_enabling_publishing(monkeypatch):
    from app import media_render
    job_id = create_job()
    image = upload_png(job_id).json()
    queued = client.post("/api/v1/creator/media/render-jobs", json={
        "creator_job_id": job_id,
        "image_asset_ids": [image["id"]],
    }).json()
    render = MediaRenderJob(
        id=queued["id"], creator_job_id=job_id, asset_ids=__import__("json").dumps([image["id"]]),
        state="completed", output_path=str((media_render.media_root() / "renders" / "private.mp4")),
    )
    output = media_render.media_root() / "renders" / "private.mp4"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(b"private-video")
    db = TestingSessionLocal()
    try:
        stored = db.get(MediaRenderJob, queued["id"])
        stored.state = "completed"
        stored.output_path = str(output)
        db.commit()
    finally:
        db.close()

    response = client.get("/api/v1/creator/media/library")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    item = data["items"][0]
    assert item["output_available"] is True
    assert item["review_status"] == "ready_for_owner_review"
    assert item["publishing_approved"] is False
    assert data["external_sending_enabled"] is False
    assert data["publishing_enabled"] is False
    assert str(output) not in response.text


def test_private_library_does_not_claim_temporary_storage_is_persistent(monkeypatch):
    monkeypatch.delenv("BMO_MEDIA_PERSISTENT", raising=False)
    response = client.get("/api/v1/creator/media/library")
    assert response.status_code == 200
    assert response.json()["storage"]["persistent_claim"] is False
    assert "not verified as persistent" in response.json()["storage"]["warning"]


def test_readiness_reports_caption_track_support(monkeypatch):
    from app import media_render
    monkeypatch.setattr(media_render.shutil, "which", lambda name: "/usr/bin/ffmpeg")
    response = client.get("/api/v1/creator/media/readiness")
    assert response.status_code == 200
    data = response.json()
    assert data["captions"] is True
    assert "application/x-subrip" in data["supported_assets"]["captions"]


def test_render_without_ffmpeg_fails_safely(monkeypatch):
    from app import media_render
    job_id = create_job()
    image = upload_png(job_id).json()
    render = client.post("/api/v1/creator/media/render-jobs", json={
        "creator_job_id": job_id,
        "image_asset_ids": [image["id"]],
    }).json()
    monkeypatch.setattr(media_render.shutil, "which", lambda name: None)
    response = client.post(f"/api/v1/creator/media/render-jobs/{render['id']}/run")
    assert response.status_code == 503
    assert "FFmpeg is not installed" in response.json()["detail"]
    status = client.get(f"/api/v1/creator/media/render-jobs/{render['id']}")
    assert status.json()["state"] == "failed"
