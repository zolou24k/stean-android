import os
import pytest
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


@pytest.fixture(autouse=True)
def isolate_test_database_and_auth():
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_token] = lambda: None
    yield


def test_health_is_public_and_reports_no_live_integrations():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["integrations"] == "mock/not configured"


def test_offline_android_origin_can_preflight_authenticated_api_requests():
    response = client.options(
        "/api/v1/creator/jobs",
        headers={
            "Origin": "null",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"
    assert "authorization" in response.headers["access-control-allow-headers"].lower()
    assert response.headers.get("access-control-allow-credentials") != "true"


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
    # Simulate the rendered-file stage in this API workflow test; review must refuse
    # to run until a real output URI exists, and this fixture is not a real video.
    db = TestingSessionLocal()
    try:
        from app.creator import CreatorJob
        stored_job = db.get(CreatorJob, job["id"])
        stored_job.output_uri = "test-fixture://rendered-video.mp4"
        db.commit()
    finally:
        db.close()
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


def test_revenue_ledger_requires_owner_confirmed_payment_before_delivery():
    prospect = client.post("/api/v1/prospects", json={"business_name": "Revenue Ledger Test Co"}).json()
    created = client.post("/api/v1/revenue/records", json={
        "prospect_id": prospect["id"],
        "offer_title": "Small website refresh",
        "scope_summary": "Draft preview only; final scope to be accepted",
        "amount_expected": 125.00,
        "currency": "USD",
        "payment_method": "venmo",
        "payment_instruction": "Owner-configured payment instructions only",
    })
    assert created.status_code == 201
    record = created.json()
    assert record["status"] == "draft"
    assert record["amount_received"] == 0
    assert record["owner_payment_confirmed_at"] is None

    issued = client.post(f"/api/v1/revenue/records/{record['id']}/issue", json={
        "accepted_scope": "Business accepted a one-page site refresh at $125."
    })
    assert issued.status_code == 200
    assert issued.json()["status"] == "awaiting_payment"

    no_owner_check = client.post(f"/api/v1/revenue/records/{record['id']}/confirm-payment", json={
        "amount_received": 125,
        "transaction_reference": "test-ref-123",
        "owner_checked_provider": False,
    })
    assert no_owner_check.status_code == 409

    underpaid = client.post(f"/api/v1/revenue/records/{record['id']}/confirm-payment", json={
        "amount_received": 100,
        "transaction_reference": "test-ref-123",
        "owner_checked_provider": True,
    })
    assert underpaid.status_code == 409

    delivered_early = client.post(f"/api/v1/revenue/records/{record['id']}/mark-delivered", json={
        "delivery_note": "Sent deliverable"
    })
    assert delivered_early.status_code == 409

    paid = client.post(f"/api/v1/revenue/records/{record['id']}/confirm-payment", json={
        "amount_received": 125,
        "transaction_reference": "owner-verified-test-123",
        "owner_checked_provider": True,
    })
    assert paid.status_code == 200
    assert paid.json()["status"] == "payment_confirmed"

    delivered = client.post(f"/api/v1/revenue/records/{record['id']}/mark-delivered", json={
        "delivery_note": "Final deliverable handed over after payment confirmation."
    })
    assert delivered.status_code == 200
    assert delivered.json()["status"] == "delivered"


def test_revenue_record_rejects_unknown_prospect_and_invalid_amount():
    missing = client.post("/api/v1/revenue/records", json={
        "prospect_id": "no-such-prospect",
        "offer_title": "Test offer",
        "amount_expected": 25,
    })
    assert missing.status_code == 404
    invalid = client.post("/api/v1/revenue/records", json={
        "prospect_id": "no-such-prospect",
        "offer_title": "Test offer",
        "amount_expected": 0,
    })
    assert invalid.status_code == 422


def test_generate_plan_calls_provider_and_saves_script_storyboard(monkeypatch):
    import app.creator as creator_module

    def fake_generate_plan(**kwargs):
        assert kwargs["topic"] == "A robot's first cooking show"
        assert kwargs["video_format"] == "Short"
        return {
            "title": "BMO's Kitchen Chaos",
            "script": "A concise original script with setup, action, and payoff.",
            "scenes": [{"scene_number": 1, "estimated_seconds": 30, "visual": "Original cartoon kitchen"}],
            "research_needed": [],
            "source_notes": "No web research performed.",
        }

    monkeypatch.setattr(creator_module.provider, "generate_plan", fake_generate_plan)
    job = client.post("/api/v1/creator/jobs", json={
        "topic": "A robot's first cooking show", "format": "Short", "target_duration_seconds": 45,
    }).json()
    response = client.post(f"/api/v1/creator/jobs/{job['id']}/generate-plan")
    assert response.status_code == 200
    data = response.json()
    assert data["script_text"].startswith("A concise original script")
    assert data["stage"] == "script_storyboard_plan"
    assert data["state"] == "plan_ready"
    assert "BMO's Kitchen Chaos" in data["provider_result"]
    assert data["publish_approved"] is False
    assert data["output_uri"] == ""


def test_generate_plan_reports_provider_not_configured(monkeypatch):
    import app.creator as creator_module

    def missing_provider(**kwargs):
        raise creator_module.provider.ProviderNotConfigured("Provider key missing for test.")

    monkeypatch.setattr(creator_module.provider, "generate_plan", missing_provider)
    job = client.post("/api/v1/creator/jobs", json={"topic": "An original test idea"}).json()
    response = client.post(f"/api/v1/creator/jobs/{job['id']}/generate-plan")
    assert response.status_code == 503
    assert "Provider key missing" in response.json()["detail"]


def test_generate_plan_rejects_unknown_job():
    response = client.post("/api/v1/creator/jobs/not-a-real-job/generate-plan")
    assert response.status_code == 404


def test_live_model_discovery_endpoint_returns_metadata_only(monkeypatch):
    import app.main as main_module
    monkeypatch.setattr(main_module.model_discovery, "discover_models", lambda **kwargs: [{
        "id": "test/model", "pipeline_tag": kwargs["task"], "license": "apache-2.0",
        "verified_license": False, "download_enabled": False, "install_state": "not_installed",
    }])
    response = client.get("/api/v1/brain/discover?task=text-generation&query=brand")
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "live_discovery_only"
    assert data["download_enabled"] is False
    assert data["items"][0]["verified_license"] is False


def test_live_model_discovery_rejects_unsupported_task():
    response = client.get("/api/v1/brain/discover?task=unsupported")
    assert response.status_code == 422


def test_creator_research_source_requires_existing_job_and_records_provenance():
    missing = client.post("/api/v1/creator/research/sources", json={
        "job_id": "missing-creator-job",
        "source_url": "https://www.example.com/research",
        "title": "Example research source",
    })
    assert missing.status_code == 404

    job = client.post("/api/v1/creator/jobs", json={"topic": "Research-backed original short"}).json()
    body = {
        "job_id": job["id"],
        "source_url": "https://www.example.com/research",
        "title": "Example research source",
        "source_type": "official",
        "published_at": "2026-12-01",
        "summary": "A concise factual source note.",
        "relevance_note": "Use only as a fact-checking reference.",
    }
    created = client.post("/api/v1/creator/research/sources", json=body)
    assert created.status_code == 201
    assert created.json()["job_id"] == job["id"]
    assert created.json()["source_url"] == body["source_url"]

    duplicate = client.post("/api/v1/creator/research/sources", json=body)
    assert duplicate.status_code == 409

    listed = client.get("/api/v1/creator/research/sources", params={"job_id": job["id"]})
    assert listed.status_code == 200
    assert len(listed.json()) == 1



def test_creator_trends_endpoint_marks_results_as_unverified_signals(monkeypatch):
    import app.main as main_module
    monkeypatch.setattr(main_module.research_discovery, "discover_daily_trends", lambda **kwargs: [{
        "title": "Example trend",
        "source_url": "https://trends.google.com/trending/rss?geo=US",
        "signal_type": "search_trend",
        "interpretation": "Trend signal only.",
    }])
    response = client.get("/api/v1/creator/research/trends?limit=1")
    assert response.status_code == 200
    data = response.json()
    assert data["signal_only"] is True
    assert data["fact_verified"] is False
    assert data["items"][0]["title"] == "Example trend"


def test_creator_trends_endpoint_rejects_out_of_range_limit():
    response = client.get("/api/v1/creator/research/trends?limit=0")
    assert response.status_code == 422



def test_creator_research_discovery_can_record_public_signals_to_job(monkeypatch):
    import app.main as main_module
    job = client.post("/api/v1/creator/jobs", json={"topic": "Research-backed original video"}).json()
    sample = {
        "title": "Public video idea signal",
        "source_url": "https://www.youtube.com/watch?v=public123",
        "published_at": "2026-12-29T12:00:00+00:00",
        "source_type": "video",
        "signal_type": "public_video",
        "interpretation": "Public feed discovery only; verify independently.",
    }
    monkeypatch.setattr(main_module.research_discovery, "discover_research_signals", lambda **kwargs: {
        "items": [sample],
        "counts": {"search_trends": 0, "public_video_and_community_feeds": 1},
        "configured_public_feeds": 1,
        "signal_only": True,
        "fact_verified": False,
    })
    response = client.get("/api/v1/creator/research/discover", params={"job_id": job["id"]})
    assert response.status_code == 200
    assert response.json()["recorded_to_job"] == 1
    listed = client.get("/api/v1/creator/research/sources", params={"job_id": job["id"]})
    assert listed.status_code == 200
    assert listed.json()[0]["source_type"] == "video"

    duplicate = client.get("/api/v1/creator/research/discover", params={"job_id": job["id"]})
    assert duplicate.status_code == 200
    assert duplicate.json()["recorded_to_job"] == 0
    assert duplicate.json()["duplicates_skipped"] == 1


def test_creator_research_discovery_rejects_unknown_job(monkeypatch):
    import app.main as main_module
    monkeypatch.setattr(main_module.research_discovery, "discover_research_signals", lambda **kwargs: {
        "items": [], "counts": {}, "configured_public_feeds": 0,
        "signal_only": True, "fact_verified": False,
    })
    response = client.get("/api/v1/creator/research/discover", params={"job_id": "missing-job"})
    assert response.status_code == 404


def test_creator_research_discovery_rejects_invalid_limit():
    response = client.get("/api/v1/creator/research/discover?limit=0")
    assert response.status_code == 422



def test_research_quality_and_claim_support_are_explicitly_heuristic():
    job = client.post("/api/v1/creator/jobs", json={"topic": "Research claim verification"}).json()
    for url, title, summary, kind in [
        ("https://www.cdc.gov/example", "Public health climate change report", "Climate change affects public health according to published data.", "official"),
        ("https://www.who.int/example", "Climate change and public health", "Public health impacts of climate change are documented.", "official"),
    ]:
        created = client.post("/api/v1/creator/research/sources", json={
            "job_id": job["id"], "source_url": url, "title": title,
            "source_type": kind, "summary": summary,
        })
        assert created.status_code == 201

    ranked = client.get("/api/v1/creator/research/quality", params={"job_id": job["id"]})
    assert ranked.status_code == 200
    assert ranked.json()["items"][0]["score_is_heuristic"] is True

    checked = client.post("/api/v1/creator/research/claim-check", json={
        "job_id": job["id"],
        "claims": ["Climate change affects public health"],
        "minimum_distinct_hosts": 2,
    })
    assert checked.status_code == 200
    result = checked.json()
    assert result["fact_verified"] is False
    assert result["claims"][0]["status"] == "multi_host_support_signal"
    assert result["claims"][0]["fact_verified"] is False



def test_research_page_fetch_stores_hashed_snapshot_and_claim_check_uses_page_text(monkeypatch):
    import app.research_evidence as evidence_module
    job = client.post("/api/v1/creator/jobs", json={"topic": "Research page retrieval test"}).json()
    source = client.post("/api/v1/creator/research/sources", json={
        "job_id": job["id"],
        "source_url": "https://www.example.com/research",
        "title": "Example source",
        "source_type": "web",
        "summary": "A short listing summary.",
    }).json()

    monkeypatch.setattr(evidence_module, "retrieve_page", lambda url: {
        "title": "Independent climate report",
        "extracted_text": "Independent climate report documents rising global temperatures and measured climate impacts across regions.",
        "content_sha256": "a" * 64,
        "content_type": "text/html",
        "byte_length": 512,
    })
    fetched = client.post("/api/v1/creator/research/fetch-source", json={"source_id": source["id"]})
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "retrieved_unverified"
    assert fetched.json()["fact_verified"] is False
    assert fetched.json()["content_sha256"] == "a" * 64

    listed = client.get("/api/v1/creator/research/snapshots", params={"job_id": job["id"]})
    assert listed.status_code == 200
    assert listed.json()["items"][0]["source_id"] == source["id"]

    checked = client.post("/api/v1/creator/research/claim-check", json={
        "job_id": job["id"], "claims": ["rising global temperatures measured climate impacts"],
        "minimum_distinct_hosts": 2,
    })
    assert checked.status_code == 200
    assert checked.json()["fact_verified"] is False
    assert checked.json()["claims"][0]["matching_sources"][0]["evidence_text_used"] == "page_snapshot"


def test_research_page_fetch_rejects_unknown_source():
    response = client.post("/api/v1/creator/research/fetch-source", json={"source_id": "missing-source"})
    assert response.status_code == 404



def test_youtube_oauth_requires_server_configuration(monkeypatch):
    import app.youtube_oauth as youtube_module
    monkeypatch.delenv("BMO_YOUTUBE_CLIENT_ID", raising=False)
    monkeypatch.delenv("BMO_YOUTUBE_CLIENT_SECRET", raising=False)
    monkeypatch.delenv("BMO_YOUTUBE_REDIRECT_URI", raising=False)
    response = client.post("/api/v1/youtube/connect")
    assert response.status_code == 503
    status = client.get("/api/v1/youtube/status")
    assert status.status_code == 200
    assert status.json()["connected"] is False
    assert status.json()["uploads_enabled"] is False
    assert status.json()["public_publishing_enabled"] is False


def test_youtube_oauth_start_uses_pkce_and_read_only_scope(monkeypatch):
    from cryptography.fernet import Fernet
    monkeypatch.setenv("BMO_YOUTUBE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")
    monkeypatch.setenv("BMO_YOUTUBE_CLIENT_SECRET", "test-client-secret")
    monkeypatch.setenv("BMO_YOUTUBE_REDIRECT_URI", "https://bmo.example.com/api/v1/youtube/oauth/callback")
    monkeypatch.setenv("BMO_YOUTUBE_TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode("ascii"))
    response = client.post("/api/v1/youtube/connect")
    assert response.status_code == 200
    data = response.json()
    assert "accounts.google.com/o/oauth2/v2/auth" in data["authorization_url"]
    assert "code_challenge_method=S256" in data["authorization_url"]
    assert "youtube.readonly" in data["authorization_url"]
    assert "youtube.upload" not in data["authorization_url"]
    assert data["expires_in_seconds"] == 600


def test_youtube_oauth_callback_rejects_unknown_state():
    response = client.get("/api/v1/youtube/oauth/callback", params={"state": "x" * 32, "code": "fake-code"})
    assert response.status_code == 400
