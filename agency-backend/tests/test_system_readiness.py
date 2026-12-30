import os

from app import system_readiness


def test_system_readiness_describes_android_shell_without_claiming_windows(monkeypatch):
    for key in list(os.environ):
        if key.startswith("BMO_"):
            monkeypatch.delenv(key, raising=False)
    report = system_readiness.system_readiness()
    assert report["host_platform"]["target"] == "Android 16 / Samsung Android device"
    assert report["host_platform"]["android_system_replacement"] is False
    assert report["host_platform"]["device_checked_live"] is False
    assert report["desktop_platform"]["windows_client_implemented"] is False
    assert report["desktop_platform"]["windows_execution_available"] is False
    assert report["readiness"]["ready_for_production"] is False
    assert report["readiness"]["configured_checks"] == 0


def test_system_readiness_validates_key_and_never_returns_secrets(monkeypatch):
    from cryptography.fernet import Fernet
    secret = Fernet.generate_key().decode()
    monkeypatch.setenv("BMO_AGENCY_API_TOKEN", "private-api-token")
    monkeypatch.setenv("BMO_CREDENTIALS_ENCRYPTION_KEY", secret)
    monkeypatch.setenv("BMO_AGENCY_DATABASE_URL", "postgresql://user:private-password@db.example/bmo")
    monkeypatch.setenv("BMO_PUBLIC_BASE_URL", "https://bmo.example")
    report = system_readiness.system_readiness()
    assert report["readiness"]["configured_checks"] == 4
    rendered = repr(report)
    assert "private-api-token" not in rendered
    assert secret not in rendered
    assert "private-password" not in rendered


def test_invalid_vault_key_is_reported_without_echoing_value(monkeypatch):
    monkeypatch.setenv("BMO_CREDENTIALS_ENCRYPTION_KEY", "bad-private-key")
    report = system_readiness.system_readiness()
    vault = next(item for item in report["checks"] if item["id"] == "vault_encryption")
    assert vault["status"] == "invalid"
    assert "bad-private-key" not in repr(report)


def test_readiness_defaults_to_development_sqlite_and_needs_https(monkeypatch):
    for key in list(os.environ):
        if key.startswith("BMO_"):
            monkeypatch.delenv(key, raising=False)

    report = system_readiness.system_readiness()
    checks = {item["id"]: item for item in report["checks"]}

    assert checks["durable_database"]["status"] == "development_only"
    assert checks["durable_database"]["configured"] is False
    assert checks["public_https"]["status"] == "needs_https_host"
    assert report["mode"] == "configuration_preflight_only"
    assert report["readiness"]["ready_for_production"] is False
    assert "does not test a live provider account" in report["limitations"][0]


def test_readiness_does_not_treat_http_or_invalid_key_as_ready(monkeypatch):
    monkeypatch.setenv("BMO_AGENCY_API_TOKEN", "configured-token")
    monkeypatch.setenv("BMO_CREDENTIALS_ENCRYPTION_KEY", "malformed-key")
    monkeypatch.setenv("BMO_AGENCY_DATABASE_URL", "postgresql://db.example/bmo")
    monkeypatch.setenv("BMO_PUBLIC_BASE_URL", "http://bmo.example")

    report = system_readiness.system_readiness()
    checks = {item["id"]: item for item in report["checks"]}

    assert checks["api_auth"]["configured"] is True
    assert checks["vault_encryption"]["status"] == "invalid"
    assert checks["durable_database"]["configured"] is True
    assert checks["public_https"]["configured"] is False
    assert report["readiness"]["ready_for_production"] is False
