import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "business-trust-test-token"

from app.auth import require_token
from app.db import Base, get_db
from app.main import app
from app.revenue import RevenueRecord
from app.business_trust import SimulatedPaymentSignal, BusinessSample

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


def create_prospect(name="Sample Business Trust Test"):
    response = client.post("/api/v1/prospects", json={"business_name": name, "industry": "local business"})
    assert response.status_code == 201
    return response.json()


def test_free_sample_requires_ai_disclosure_and_no_fee():
    prospect = create_prospect()
    response = client.post("/api/v1/business/samples", json={
        "prospect_id": prospect["id"],
        "title": "Example promotional concept",
        "sample_type": "ad_concept",
        "description": "A short demonstration concept created for review only.",
        "ai_disclosure": True,
        "no_fee": True,
    })
    assert response.status_code == 201
    sample = response.json()
    assert sample["status"] == "draft"
    assert sample["ai_disclosure"] is True
    assert sample["no_fee"] is True

    rejected = client.post("/api/v1/business/samples", json={
        "prospect_id": prospect["id"],
        "title": "Hidden AI sample",
        "description": "This sample attempts to omit the disclosure.",
        "ai_disclosure": False,
        "no_fee": True,
    })
    assert rejected.status_code == 422


def test_sample_owner_approval_never_sends_external_message():
    prospect = create_prospect("Manual Review Sample Business")
    sample = client.post("/api/v1/business/samples", json={
        "prospect_id": prospect["id"],
        "title": "Free sample concept",
        "description": "A clearly labeled free demonstration for internal review.",
    }).json()
    approved = client.post(f"/api/v1/business/samples/{sample['id']}/approve-for-manual-review")
    assert approved.status_code == 200
    assert approved.json()["status"] == "owner_approved_for_manual_sharing"
    policy = client.get("/api/v1/business/trust-policy").json()
    assert policy["free_sample_first"] is True
    assert policy["ai_disclosure_required"] is True
    assert policy["external_contact_enabled"] is False
    assert policy["publishing_enabled"] is False


def test_simulated_payment_signal_can_match_but_never_confirm_invoice():
    prospect = create_prospect("Payment Simulation Business")
    invoice = client.post("/api/v1/revenue/records", json={
        "prospect_id": prospect["id"],
        "offer_title": "Test-only simulated offer",
        "amount_expected": 50.0,
        "currency": "USD",
        "payment_method": "venmo",
    })
    assert invoice.status_code == 201
    record_id = invoice.json()["id"]

    signal = client.post("/api/v1/payments/simulated-signals", json={
        "simulation_only": True,
        "source_event_id": "fake-event-001",
        "revenue_record_id": record_id,
        "provider": "venmo",
        "signal_source": "payment_notification",
        "amount": 50.0,
        "currency": "USD",
        "transaction_reference": "SIMULATED-ONLY-001",
    })
    assert signal.status_code == 201
    data = signal.json()
    assert data["match_status"] == "candidate_match"
    assert data["verification_status"] == "unconfirmed"
    assert data["simulation_only"] is True

    db = TestingSessionLocal()
    try:
        stored = db.get(RevenueRecord, record_id)
        assert stored.status == "draft"
        assert stored.amount_received == 0
        assert stored.owner_payment_confirmed_at is None
    finally:
        db.close()


def test_simulated_payment_signal_rejects_duplicate_and_real_event_flag():
    body = {
        "simulation_only": True,
        "source_event_id": "fake-event-duplicate",
        "provider": "cash_app",
        "signal_source": "email_receipt",
        "amount": 12.50,
        "currency": "USD",
        "transaction_reference": "SIM-12",
    }
    assert client.post("/api/v1/payments/simulated-signals", json=body).status_code == 201
    assert client.post("/api/v1/payments/simulated-signals", json=body).status_code == 409
    real_event = {**body, "source_event_id": "not-a-simulation", "simulation_only": False}
    assert client.post("/api/v1/payments/simulated-signals", json=real_event).status_code == 422


def test_payment_monitor_capabilities_are_simulation_only():
    response = client.get("/api/v1/payments/monitor-capabilities")
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "simulation_only"
    assert data["live_notification_access"] is False
    assert data["live_email_access"] is False
    assert data["can_confirm_real_payment"] is False
    assert data["can_initiate_payment_or_refund"] is False
