import os

from fastapi.testclient import TestClient

os.environ["BMO_AGENCY_API_TOKEN"] = "test-token"

from app.auth import require_token
from app.main import app

app.dependency_overrides[require_token] = lambda: None
client = TestClient(app)


def test_elevenlabs_speech_status_masks_configuration(monkeypatch):
    monkeypatch.delenv("BMO_ELEVENLABS_API_KEY", raising=False)
    monkeypatch.delenv("BMO_ELEVENLABS_VOICE_ID", raising=False)
    response = client.get("/api/v1/speech/status")
    assert response.status_code == 200
    assert response.json()["configured"] is False
    assert response.json()["api_key_server_side_only"] is True


def test_elevenlabs_synthesis_requires_backend_credentials(monkeypatch):
    monkeypatch.delenv("BMO_ELEVENLABS_API_KEY", raising=False)
    monkeypatch.delenv("BMO_ELEVENLABS_VOICE_ID", raising=False)
    response = client.post("/api/v1/speech/elevenlabs/synthesize", json={"text": "Hello BMO"})
    assert response.status_code == 503
    assert "fake-server-secret" not in response.text


def test_elevenlabs_synthesis_returns_audio_without_exposing_secret(monkeypatch):
    monkeypatch.setenv("BMO_ELEVENLABS_API_KEY", "fake-server-secret")
    monkeypatch.setenv("BMO_ELEVENLABS_VOICE_ID", "voice-demo-123")

    class FakeResponse:
        content = b"fake-mp3-audio"
        def raise_for_status(self): return None

    class FakeAsyncClient:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return None
        async def post(self, url, headers, json):
            assert url.endswith("/voice-demo-123")
            assert headers["xi-api-key"] == "fake-server-secret"
            assert json["text"] == "Hello BMO"
            return FakeResponse()

    from app import speech
    monkeypatch.setattr(speech.httpx, "AsyncClient", FakeAsyncClient)
    response = client.post("/api/v1/speech/elevenlabs/synthesize", json={"text": "Hello BMO"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.content == b"fake-mp3-audio"
    assert "fake-server-secret" not in response.text
