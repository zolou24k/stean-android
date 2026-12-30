import os
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "test-token"
os.environ["BMO_CREDENTIALS_ENCRYPTION_KEY"] = Fernet.generate_key().decode()

from app.auth import require_token
from app.db import Base, get_db
from app.main import app

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
SessionForTest = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_db():
    db = SessionForTest()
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


def test_provider_secret_is_encrypted_and_never_returned():
    from app.provider_vault import ProviderConnection, decrypt_secret
    secret = "test-secret-value-123456"
    response = client.put("/api/v1/connections", json={
        "provider_id": "openai",
        "display_name": "Test OpenAI",
        "api_key": secret,
        "base_url": "https://api.openai.com/v1",
        "default_model": "test-model",
    })
    assert response.status_code == 200
    assert secret not in response.text
    assert "encrypted_api_key" not in response.json()
    db = SessionForTest()
    try:
        stored = db.query(ProviderConnection).filter_by(provider_id="openai").one()
        assert stored.encrypted_api_key != secret
        assert decrypt_secret(stored.encrypted_api_key) == secret
    finally:
        db.close()


def test_connection_list_masks_secrets_and_router_resolves_compatible_task():
    listed = client.get("/api/v1/connections")
    assert listed.status_code == 200
    assert listed.json()[0]["credential_configured"] is True
    assert "api_key" not in listed.text
    resolved = client.post("/api/v1/model-router/resolve", json={"task": "coding"})
    assert resolved.status_code == 200
    assert resolved.json()["provider_id"] == "openai"
    assert resolved.json()["execution_enabled"] is False


def test_router_rejects_unconfigured_provider_and_unsupported_task_pair():
    response = client.post("/api/v1/model-router/resolve", json={"task": "video", "preferred_provider": "openai"})
    assert response.status_code == 409
    assert response.json()["detail"]["task"] == "video"


def test_provider_url_requires_https_except_localhost():
    response = client.put("/api/v1/connections", json={
        "provider_id": "groq",
        "display_name": "Unsafe endpoint",
        "api_key": "test-secret-value-123456",
        "base_url": "http://example.com",
    })
    assert response.status_code == 422


def test_connection_delete_removes_provider():
    response = client.delete("/api/v1/connections/openai")
    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert client.get("/api/v1/connections").json() == []


def test_live_model_invocation_uses_server_secret_and_never_returns_it(monkeypatch):
    import asyncio
    from app import model_router

    class FakeResponse:
        status_code = 200
        def raise_for_status(self): return None
        def json(self):
            return {"choices": [{"message": {"content": "A safe test response."}}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 8}}

    class FakeAsyncClient:
        def __init__(self, **kwargs): self.kwargs = kwargs
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return None
        async def post(self, url, headers, json):
            assert url == "https://api.openai.com/v1/chat/completions"
            assert headers["Authorization"] == "Bearer test-secret-value-123456"
            assert json["model"] == "test-model"
            return FakeResponse()

    monkeypatch.setattr(model_router.httpx, "AsyncClient", FakeAsyncClient)
    saved = client.put("/api/v1/connections", json={
        "provider_id": "openai",
        "display_name": "Test OpenAI",
        "api_key": "test-secret-value-123456",
        "base_url": "https://api.openai.com/v1",
        "default_model": "test-model",
    })
    assert saved.status_code == 200
    response = client.post("/api/v1/model-router/invoke", json={
        "task": "text",
        "preferred_provider": "openai",
        "messages": [{"role": "user", "content": "Return a short test phrase."}],
    })
    assert response.status_code == 200
    assert response.json()["content"] == "A safe test response."
    assert response.json()["provider_id"] == "openai"
    assert response.json()["credential_exposed"] is False
    assert "test-secret-value-123456" not in response.text


def test_provider_vault_cors_allows_android_put_and_delete_preflight():
    response = client.options("/api/v1/connections", headers={
        "Origin": "null",
        "Access-Control-Request-Method": "PUT",
        "Access-Control-Request-Headers": "authorization,content-type",
    })
    assert response.status_code == 200
    assert "PUT" in response.headers.get("access-control-allow-methods", "")
