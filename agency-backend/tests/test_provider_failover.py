import httpx
import pytest

from app import provider


@pytest.fixture(autouse=True)
def isolate_vault_from_environment_failover_tests(monkeypatch):
    monkeypatch.setattr(provider, "configured_vault_providers", lambda: [])


def test_configured_provider_order_skips_missing_keys(monkeypatch):
    monkeypatch.setenv("BMO_PROVIDER_ORDER", "groq,openrouter,groq,unknown,legacy_creator")
    monkeypatch.setenv("BMO_OPENROUTER_API_KEY", "fake-router-key")
    monkeypatch.setenv("BMO_CREATOR_API_KEY", "fake-legacy-key")
    monkeypatch.delenv("BMO_GROQ_API_KEY", raising=False)
    assert provider.configured_provider_ids() == ["openrouter", "legacy_creator"]


def test_generate_plan_fails_over_to_next_provider(monkeypatch):
    monkeypatch.setenv("BMO_PROVIDER_ORDER", "openrouter,groq")
    monkeypatch.setenv("BMO_OPENROUTER_API_KEY", "fake-router-key")
    monkeypatch.setenv("BMO_GROQ_API_KEY", "fake-groq-key")
    calls = []

    def fake_request(**kwargs):
        calls.append(kwargs["provider_id"])
        if kwargs["provider_id"] == "openrouter":
            raise httpx.HTTPStatusError("rate limited", request=None, response=None)
        return {"script": "test script", "scenes": [], "provider_used": "groq"}

    monkeypatch.setattr(provider, "_request_plan", fake_request)
    result = provider.generate_plan(topic="test", content_lane="comedy", video_format="Short",
                                   audience="general", duration_seconds=30)
    assert calls == ["openrouter", "groq"]
    assert result["provider_used"] == "groq"
    assert result["provider_failover"] is True


def test_generate_plan_reports_no_configured_provider(monkeypatch):
    monkeypatch.setenv("BMO_PROVIDER_ORDER", "openrouter,groq")
    monkeypatch.delenv("BMO_OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("BMO_GROQ_API_KEY", raising=False)
    with pytest.raises(provider.ProviderNotConfigured):
        provider.generate_plan(topic="test", content_lane="comedy", video_format="Short",
                               audience="general", duration_seconds=30)


def test_provider_settings_requires_endpoint_and_model(monkeypatch):
    monkeypatch.setenv("BMO_CUSTOM_COMPAT_API_KEY", "fake-key")
    monkeypatch.delenv("BMO_CUSTOM_COMPAT_API_BASE", raising=False)
    monkeypatch.delenv("BMO_CUSTOM_COMPAT_MODEL", raising=False)
    with pytest.raises(provider.ProviderNotConfigured):
        provider.provider_settings("custom")


def test_generate_plan_prefers_encrypted_vault_connections(monkeypatch):
    monkeypatch.setattr(provider, "configured_vault_providers", lambda: [{
        "provider_id": "openai", "api_key": "vault-only-secret", "base_url": "https://api.openai.com/v1",
        "model": "test-model",
    }])
    monkeypatch.setattr(provider, "configured_provider_ids", lambda: ["groq"])
    calls = []

    def fake_vault_request(**kwargs):
        calls.append(kwargs["connection"]["provider_id"])
        return {"script": "vault generated script", "scenes": [], "provider_used": "openai"}

    def unexpected_env_request(**kwargs):
        raise AssertionError("Environment fallback should not be called after vault succeeds.")

    monkeypatch.setattr(provider, "_request_plan_with_vault_credentials", fake_vault_request)
    monkeypatch.setattr(provider, "_request_plan", unexpected_env_request)
    result = provider.generate_plan(topic="test", content_lane="comedy", video_format="Short",
                                    audience="general", duration_seconds=30)
    assert calls == ["openai"]
    assert result["provider_used"] == "openai"
    assert result["script"] == "vault generated script"
