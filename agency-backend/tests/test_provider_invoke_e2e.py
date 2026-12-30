"""End-to-end contract test for encrypted provider setup → live model invoke.

The upstream provider is mocked: this verifies BMO's integration path and secret
handling without spending money or claiming a real provider account was tested.
"""
import os

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "provider-e2e-test-token"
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


class MockProviderResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {
            "choices": [{"message": {"content": "Mock provider says: internal draft complete."}}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 7},
        }


class MockAsyncClient:
    def __init__(self, *args, **kwargs):
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, headers, json):
        self.calls.append((url, headers, json))
        assert headers["Authorization"] == "Bearer test-provider-secret-value"
        assert url == "https://mock-provider.example/v1/chat/completions"
        assert json["model"] == "mock-chat-model"
        return MockProviderResponse()


@pytest.fixture(autouse=True)
def reset_provider_table():
    # Other test modules share the FastAPI app object; reassert this module's
    # isolated in-memory DB override and clear provider rows for each case.
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_token] = lambda: None
    Base.metadata.create_all(bind=engine)
    from app.provider_vault import ProviderConnection
    session = SessionForTest()
    try:
        session.query(ProviderConnection).delete()
        session.commit()
    finally:
        session.close()
    yield


def test_provider_vault_to_model_invoke_contract(monkeypatch):
    from app import model_router

    monkeypatch.setattr(model_router.httpx, "AsyncClient", MockAsyncClient)
    secret = "test-provider-secret-value"

    saved = client.put("/api/v1/connections", json={
        "provider_id": "openai",
        "display_name": "Mock OpenAI-compatible provider",
        "api_key": secret,
        "base_url": "https://mock-provider.example/v1",
        "default_model": "mock-chat-model",
    })
    assert saved.status_code == 200
    assert saved.json()["credential_configured"] is True
    assert secret not in saved.text

    listed = client.get("/api/v1/connections")
    assert listed.status_code == 200
    assert secret not in listed.text
    assert listed.json()[0]["default_model"] == "mock-chat-model"

    invoked = client.post("/api/v1/model-router/invoke", json={
        "task": "text",
        "messages": [{"role": "user", "content": "Draft a harmless internal status note."}],
        "preferred_provider": "openai",
        "max_output_tokens": 128,
    })
    assert invoked.status_code == 200
    result = invoked.json()
    assert result["status"] == "model_response_received"
    assert result["provider_id"] == "openai"
    assert result["content"] == "Mock provider says: internal draft complete."
    assert result["credential_exposed"] is False
    assert secret not in invoked.text


def save_mock_connection(base_url="https://mock-provider.example/v1"):
    return client.put("/api/v1/connections", json={
        "provider_id": "openai",
        "display_name": "Mock provider",
        "api_key": "test-provider-secret-value",
        "base_url": base_url,
        "default_model": "mock-chat-model",
    })


def invoke_text():
    return client.post("/api/v1/model-router/invoke", json={
        "task": "text",
        "messages": [{"role": "user", "content": "Create a safe internal draft."}],
        "preferred_provider": "openai",
        "max_output_tokens": 128,
    })


def test_invoke_without_provider_connection_returns_safe_conflict():
    response = invoke_text()
    assert response.status_code == 409
    assert "credential" in response.text.lower() or "provider" in response.text.lower()


def test_invoke_rejects_plain_http_remote_endpoint():
    saved = save_mock_connection("http://provider.example/v1")
    assert saved.status_code == 422
    response = invoke_text()
    assert response.status_code == 409


def test_provider_timeout_returns_gateway_timeout_without_secret(monkeypatch):
    from app import model_router
    import httpx

    save_mock_connection()

    class TimeoutClient(MockAsyncClient):
        async def post(self, url, headers, json):
            raise httpx.TimeoutException("private timeout details")

    monkeypatch.setattr(model_router.httpx, "AsyncClient", TimeoutClient)
    response = invoke_text()
    assert response.status_code == 504
    assert "timed out" in response.text.lower()
    assert "test-provider-secret-value" not in response.text


def test_provider_http_error_does_not_forward_provider_body_or_secret(monkeypatch):
    from app import model_router
    import httpx

    save_mock_connection()

    class ErrorResponse:
        status_code = 429

    class ErrorClient(MockAsyncClient):
        async def post(self, url, headers, json):
            request = httpx.Request("POST", url)
            response = httpx.Response(429, request=request, text="private provider error and secret")
            raise httpx.HTTPStatusError("provider failed", request=request, response=response)

    monkeypatch.setattr(model_router.httpx, "AsyncClient", ErrorClient)
    response = invoke_text()
    assert response.status_code == 502
    assert "HTTP 429" in response.text
    assert "private provider error" not in response.text
    assert "test-provider-secret-value" not in response.text


def test_malformed_provider_response_returns_safe_gateway_error(monkeypatch):
    from app import model_router

    save_mock_connection()

    class MalformedResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"unexpected": "provider payload"}

    class MalformedClient(MockAsyncClient):
        async def post(self, url, headers, json):
            return MalformedResponse()

    monkeypatch.setattr(model_router.httpx, "AsyncClient", MalformedClient)
    response = invoke_text()
    assert response.status_code == 502
    assert "invalid or unavailable response" in response.text.lower()
    assert "test-provider-secret-value" not in response.text
