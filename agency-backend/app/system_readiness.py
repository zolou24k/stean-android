"""Platform and deployment preflight for BMO's Android-hosted assistant shell.

Reports configuration presence and declared host targets only. It does not probe
or execute on the owner's phone, expose secret values, or claim Windows support.
"""
import os
from cryptography.fernet import Fernet


def system_readiness() -> dict:
    token_configured = bool(os.getenv("BMO_AGENCY_API_TOKEN", "").strip())
    raw_key = os.getenv("BMO_CREDENTIALS_ENCRYPTION_KEY", "").strip()
    vault_key_valid = False
    if raw_key:
        try:
            Fernet(raw_key.encode("ascii"))
            vault_key_valid = True
        except (ValueError, TypeError, UnicodeError):
            vault_key_valid = False

    database_url = os.getenv("BMO_AGENCY_DATABASE_URL", "sqlite:///./bmo_agency.db").strip()
    durable_database_configured = bool(database_url) and not database_url.startswith("sqlite")
    backend_https_configured = os.getenv("BMO_PUBLIC_BASE_URL", "").strip().startswith("https://")

    checks = [
        {"id": "api_auth", "label": "Backend bearer authentication secret", "configured": token_configured,
         "status": "configured" if token_configured else "needs_secret"},
        {"id": "vault_encryption", "label": "Provider-vault Fernet key", "configured": vault_key_valid,
         "status": "valid" if vault_key_valid else ("invalid" if raw_key else "needs_secret")},
        {"id": "durable_database", "label": "Non-SQLite durable database URL", "configured": durable_database_configured,
         "status": "configured" if durable_database_configured else "development_only"},
        {"id": "public_https", "label": "Declared public HTTPS backend URL", "configured": backend_https_configured,
         "status": "configured" if backend_https_configured else "needs_https_host"},
    ]
    return {
        "mode": "configuration_preflight_only",
        "checks": checks,
        "host_platform": {
            "target": "Android 16 / Samsung Android device",
            "integration_model": "BMO assistant and command shell running within Android; Android remains the operating system.",
            "android_system_replacement": False,
            "device_checked_live": False,
        },
        "desktop_platform": {
            "windows_client_implemented": False,
            "windows_execution_available": False,
            "note": "A Windows client or Windows execution host is a separate future integration. Android shell features cannot run Windows desktop programs natively.",
        },
        "readiness": {
            "configured_checks": sum(1 for item in checks if item["configured"]),
            "total_checks": len(checks),
            "ready_for_production": False,
        },
        "security": "Only configuration status is returned. Secret values, provider keys, and database credentials are never included.",
        "limitations": [
            "This report does not test a live provider account or make a network connection.",
            "Android 16 device behavior, microphone/wake-word operation, Bluetooth permissions, background execution, and UI acceptance still require installation and device testing.",
            "Production readiness requires a deployed HTTPS backend, valid secrets, durable storage, provider testing, and release review.",
        ],
    }
