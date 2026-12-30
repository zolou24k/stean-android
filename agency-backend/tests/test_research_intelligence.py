import os
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "research-intelligence-test-token"

from app.auth import require_token
from app.db import Base, get_db
from app.main import app
from app.creator import CreatorJob
from app.research_sources import ResearchSource
from app.research_evidence import ResearchSnapshot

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
def isolate_test_database_and_auth():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_token] = lambda: None
    yield


def seed_job(with_snapshot=True):
    db = TestingSessionLocal()
    try:
        job = CreatorJob(topic="How independent creators use animation", content_lane="creator research")
        db.add(job)
        db.flush()
        if with_snapshot:
            source = ResearchSource(
                job_id=job.id,
                source_url="https://example.org/research",
                title="Example public research page",
                source_type="web",
                summary="A discovered source lead.",
                relevance_note="Test evidence only.",
            )
            db.add(source)
            db.flush()
            db.add(ResearchSnapshot(
                id="snapshot-test-1",
                source_id=source.id,
                job_id=job.id,
                source_url=source.source_url,
                page_title="Example research page",
                extracted_text="The supplied page describes public creator workflows and animation formats.",
                content_sha256="a" * 64,
                content_type="text/html",
                byte_length=512,
                retrieved_at=datetime.now(timezone.utc),
            ))
        db.commit()
        return job.id
    finally:
        db.close()


def test_digest_requires_retrieved_source_snapshots():
    job_id = seed_job(with_snapshot=False)
    response = client.post("/api/v1/creator/research/digest", json={"job_id": job_id})
    assert response.status_code == 409
    assert "No retrieved source snapshots" in response.json()["detail"]


def test_digest_runs_vegapunk_then_caesar_and_preserves_source_ids(monkeypatch):
    from app import research_intelligence

    calls = []

    def fake_generate(**kwargs):
        calls.append(kwargs)
        if kwargs["assigned_agent"] == "VEGAPUNK":
            return {"provider_id": "test-provider", "content": "Evidence review: source snapshot is limited and unverified."}
        return {"provider_id": "test-provider", "content": "Creator brief: use cautious hooks and verify claims."}

    monkeypatch.setattr(research_intelligence, "generate_agent_task_response", fake_generate)
    job_id = seed_job()
    response = client.post("/api/v1/creator/research/digest", json={"job_id": job_id, "max_sources": 8})
    assert response.status_code == 201
    data = response.json()
    assert data["evidence_status"] == "retrieved_unverified"
    assert data["fact_verified"] is False
    assert data["external_actions_performed"] is False
    assert data["vegapunk_review"].startswith("Evidence review")
    assert data["caesar_brief"].startswith("Creator brief")
    assert len(data["source_ids"]) == 1
    assert [call["assigned_agent"] for call in calls] == ["VEGAPUNK", "CAESAR"]
    assert calls[1]["payload"]["vegapunk_review"].startswith("Evidence review")

    listed = client.get(f"/api/v1/creator/research/digests?job_id={job_id}")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["source_ids"] == data["source_ids"]


def test_digest_reports_missing_provider_without_saving(monkeypatch):
    from app import research_intelligence
    from app.provider import ProviderNotConfigured

    job_id = seed_job()
    monkeypatch.setattr(
        research_intelligence,
        "generate_agent_task_response",
        lambda **kwargs: (_ for _ in ()).throw(ProviderNotConfigured("No provider configured.")),
    )
    response = client.post("/api/v1/creator/research/digest", json={"job_id": job_id})
    assert response.status_code == 503
    assert response.json()["detail"] == "No provider configured."
    assert client.get(f"/api/v1/creator/research/digests?job_id={job_id}").json()["items"] == []
