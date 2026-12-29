import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "test-token"

from app.db import Base, get_db
from app.main import app, require_token

test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=test_engine)


def override_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
app.dependency_overrides[require_token] = lambda: None
client = TestClient(app)


def test_health_is_public_and_reports_no_live_integrations():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["integrations"] == "mock/not configured"


def test_create_and_list_prospect():
    response = client.post("/api/v1/prospects", json={"business_name": "Sample Roof Co", "industry": "roofing", "location": "Test City"})
    assert response.status_code == 201
    prospect_id = response.json()["id"]
    listed = client.get("/api/v1/prospects").json()
    assert any(item["id"] == prospect_id for item in listed)


def test_duplicate_prospect_rejected():
    client.post("/api/v1/prospects", json={"business_name": "Unique Demo Business"})
    response = client.post("/api/v1/prospects", json={"business_name": "unique demo business"})
    assert response.status_code == 409


def test_job_is_queued_not_executed_and_idempotent():
    prospect = client.post("/api/v1/prospects", json={"business_name": "Job Demo Business"}).json()
    body = {"job_type": "verify", "entity_id": prospect["id"], "idempotency_key": "test-verify-1"}
    first = client.post("/api/v1/jobs", json=body)
    second = client.post("/api/v1/jobs", json=body)
    assert first.status_code == 202
    assert first.json()["state"] == "queued"
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["attempts"] == 0


def test_invalid_job_type_rejected():
    response = client.post("/api/v1/jobs", json={"job_type": "send_everything"})
    assert response.status_code == 422


def test_creator_job_is_queued_and_idempotent():
    body = {
        "topic": "A funny original short about a robot learning to cook",
        "content_lane": "comedy",
        "format": "Short",
        "audience": "general audience",
        "idempotency_key": "creator-short-test-001",
    }
    first = client.post("/api/v1/creator/jobs", json=body)
    second = client.post("/api/v1/creator/jobs", json=body)
    assert first.status_code == 202
    assert first.json()["state"] == "queued"
    assert first.json()["stage"] == "idea"
    assert first.json()["publish_approved"] is False
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["script_text"] == ""
    assert first.json()["output_uri"] == ""


def test_creator_rejects_invalid_format():
    response = client.post("/api/v1/creator/jobs", json={"topic": "A video idea", "format": "spam"})
    assert response.status_code == 422


def test_creator_job_list_endpoint():
    client.post("/api/v1/creator/jobs", json={"topic": "A second original video idea"})
    response = client.get("/api/v1/creator/jobs")
    assert response.status_code == 200
    assert any(item["topic"] == "A second original video idea" for item in response.json())


def test_long_form_requires_at_least_fifteen_minutes():
    response = client.post("/api/v1/creator/jobs", json={
        "topic": "A deep dive long video topic",
        "format": "Long-form",
        "target_duration_seconds": 899,
    })
    assert response.status_code == 422


def test_long_form_review_defaults_to_vegapunk_pending_and_owner_required():
    response = client.post("/api/v1/creator/jobs", json={
        "topic": "A 20 minute original documentary style video",
        "format": "Long-form",
        "target_duration_seconds": 1200,
    })
    assert response.status_code == 202
    data = response.json()
    assert data["target_duration_seconds"] == 1200
    assert data["vegapunk_review"] == "not_reviewed"
    assert data["vegapunk_recommendation"] == "pending"
    assert data["owner_decision"] == "pending"
    assert data["publish_approved"] is False


def test_creator_owner_cannot_approve_without_finished_output():
    job = client.post("/api/v1/creator/jobs", json={"topic": "Test approval gate"}).json()
    response = client.post(f"/api/v1/creator/jobs/{job['id']}/owner-decision", json={"decision": "approve"})
    assert response.status_code == 409


def test_long_form_owner_approval_requires_vegapunk_positive_review_and_output():
    job = client.post("/api/v1/creator/jobs", json={
        "topic": "An original 20 minute story",
        "format": "Long-form",
        "target_duration_seconds": 1200,
    }).json()
    decision = client.post(f"/api/v1/creator/jobs/{job['id']}/owner-decision", json={"decision": "approve"})
    assert decision.status_code == 409
    reviewed = client.post(f"/api/v1/creator/jobs/{job['id']}/vegapunk-review", json={
        "recommendation": "publish_recommended",
        "report": "The pacing, clarity, and originality meet review criteria.",
    })
    assert reviewed.status_code == 200
    assert reviewed.json()["publish_approved"] is False
    assert reviewed.json()["owner_decision"] == "pending"


def test_vegapunk_cannot_review_shorts():
    job = client.post("/api/v1/creator/jobs", json={"topic": "Short comedy story"}).json()
    response = client.post(f"/api/v1/creator/jobs/{job['id']}/vegapunk-review", json={
        "recommendation": "publish_recommended",
        "report": "Review is not applicable to this format.",
    })
    assert response.status_code == 409
