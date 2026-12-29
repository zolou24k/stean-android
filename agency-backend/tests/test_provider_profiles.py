import os

from app.provider_profiles import provider_status


def test_provider_status_never_returns_secret_value(monkeypatch):
    monkeypatch.setenv("BMO_OPENROUTER_API_KEY", "do-not-return-this-secret")
    result = provider_status()
    assert result["secrets_exposed"] is False
    openrouter = next(p for p in result["providers"] if p["id"] == "openrouter")
    assert openrouter["configured"] is True
    assert openrouter["status"] == "ready"
    assert "do-not-return-this-secret" not in str(result)
    assert "api_key" not in openrouter


def test_provider_status_lists_unconfigured_without_fake_readiness(monkeypatch):
    monkeypatch.delenv("BMO_GROQ_API_KEY", raising=False)
    result = provider_status()
    groq = next(p for p in result["providers"] if p["id"] == "groq")
    assert groq["configured"] is False
    assert groq["status"] == "needs_key"
    assert groq["base_url"] is None
