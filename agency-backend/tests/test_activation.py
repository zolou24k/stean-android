import os

import pytest

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "activation-test-token"
os.environ["BMO_CREDENTIALS_ENCRYPTION_KEY"] = Fernet.generate_key().decode()

from app.db import Base, get_db
from app.main import app, require_token

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
SessionForTest = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_db():
    session = SessionForTest()
    try:
        yield session
    finally:
        session.close()


app.dependency_overrides[get_db] = override_db
app.dependency_overrides[require_token] = lambda: None
client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_activation_state(monkeypatch):
    from app.provider_vault import ProviderConnection
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_token] = lambda: None
    for name in ("BMO_AGENCY_API_TOKEN", "BMO_CREDENTIALS_ENCRYPTION_KEY", "BMO_AGENCY_DATABASE_URL", "BMO_PUBLIC_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("BMO_AGENCY_API_TOKEN", "activation-test-token")
    monkeypatch.setenv("BMO_CREDENTIALS_ENCRYPTION_KEY", Fernet.generate_key().decode())
    Base.metadata.create_all(bind=engine)
    session = SessionForTest()
    try:
        session.query(ProviderConnection).delete()
        session.commit()
    finally:
        session.close()
    yield


def test_activation_readiness_reports_missing_setup_without_secrets():
    response = client.get("/api/v1/activation/readiness")
    assert response.status_code == 200
    report = response.json()
    assert report["mode"] == "activation_preflight"
    assert report["ready_for_online_text_test"] is False
    assert report["live_provider_tested"] is False
    assert report["device_tested"] is False
    checks = {item["id"]: item for item in report["checks"]}
    assert checks["backend_token"]["configured"] is True
    assert checks["vault_key"]["configured"] is True
    assert checks["public_https"]["status"] == "needs_https_host"
    assert checks["durable_database"]["status"] == "development_only"
    assert checks["text_provider"]["status"] == "needs_provider"
    assert "activation-test-token" not in response.text


def test_activation_readiness_marks_online_test_prerequisites_when_configured(monkeypatch):
    from app.provider_vault import ProviderConnection, encrypt_secret
    monkeypatch.setenv("BMO_AGENCY_DATABASE_URL", "postgresql://host/db")
    monkeypatch.setenv("BMO_PUBLIC_BASE_URL", "https://bmo.example")
    session = SessionForTest()
    try:
        session.add(ProviderConnection(
            provider_id="openai", display_name="Mock text provider",
            base_url="https://mock-provider.example/v1", default_model="mock-chat",
            encrypted_api_key=encrypt_secret("private-provider-secret"),
        ))
        session.commit()
    finally:
        session.close()

    response = client.get("/api/v1/activation/readiness")
    assert response.status_code == 200
    report = response.json()
    assert report["ready_for_online_text_test"] is True
    assert report["live_provider_tested"] is False
    assert report["providers"][0]["text_capable"] is True
    assert report["providers"][0]["credential_configured"] is True
    assert "private-provider-secret" not in response.text
    assert "Run one harmless text prompt" in report["next_steps"][0]


def test_activation_readiness_does_not_mark_http_provider_ready(monkeypatch):
    from app.provider_vault import ProviderConnection, encrypt_secret
    monkeypatch.setenv("BMO_AGENCY_DATABASE_URL", "postgresql://host/db")
    monkeypatch.setenv("BMO_PUBLIC_BASE_URL", "https://bmo.example")
    session = SessionForTest()
    try:
        session.add(ProviderConnection(
            provider_id="openai", display_name="Unsafe endpoint",
            base_url="http://provider.example/v1", default_model="mock-chat",
            encrypted_api_key=encrypt_secret("private-provider-secret"),
        ))
        session.commit()
    finally:
        session.close()
    report = client.get("/api/v1/activation/readiness").json()
    assert report["ready_for_online_text_test"] is False
    assert report["providers"][0]["endpoint_https"] is False
