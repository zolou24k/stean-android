"""One-response first-run activation preflight for BMO.

Reports what is configured and what still needs owner setup. It does not make
provider calls, expose secrets, or claim a live connection/device is tested.
"""
import os
from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import require_token
from .db import get_db
from .provider_vault import ProviderConnection
from .model_router import CAPABILITIES

router = APIRouter(prefix="/api/v1/activation", tags=["activation"])


def activation_readiness(db: Session) -> dict:
    token_present = bool(os.getenv("BMO_AGENCY_API_TOKEN", "").strip())
    raw_key = os.getenv("BMO_CREDENTIALS_ENCRYPTION_KEY", "").strip()
    vault_key_valid = False
    if raw_key:
        try:
            Fernet(raw_key.encode("ascii"))
            vault_key_valid = True
        except (ValueError, TypeError, UnicodeError):
            pass

    database_url = os.getenv("BMO_AGENCY_DATABASE_URL", "sqlite:///./bmo_agency.db").strip()
    durable_db = bool(database_url) and not database_url.lower().startswith("sqlite")
    public_url = os.getenv("BMO_PUBLIC_BASE_URL", "").strip()
    public_https = public_url.startswith("https://")

    connections = db.scalars(select(ProviderConnection).order_by(ProviderConnection.provider_id)).all()
    usable = [
        item for item in connections
        if item.provider_id in CAPABILITIES
        and item.base_url.startswith("https://")
        and bool(item.default_model.strip())
        and bool(item.encrypted_api_key)
        and "text" in CAPABILITIES[item.provider_id]
    ]
    checks = [
        {"id": "backend_token", "label": "Private backend API token", "configured": token_present,
         "status": "configured" if token_present else "needs_owner_setup"},
        {"id": "vault_key", "label": "Valid provider credential encryption key", "configured": vault_key_valid,
         "status": "valid" if vault_key_valid else ("invalid" if raw_key else "needs_owner_setup")},
        {"id": "public_https", "label": "Declared public HTTPS backend URL", "configured": public_https,
         "status": "configured" if public_https else "needs_https_host"},
        {"id": "durable_database", "label": "Persistent non-SQLite database", "configured": durable_db,
         "status": "configured" if durable_db else "development_only"},
        {"id": "text_provider", "label": "Compatible encrypted text model connection", "configured": bool(usable),
         "status": "configured" if usable else "needs_provider"},
    ]
    ready = all(item["configured"] for item in checks)
    return {
        "mode": "activation_preflight",
        "ready_for_online_text_test": ready,
        "live_provider_tested": False,
        "device_tested": False,
        "checks": checks,
        "providers": [
            {"provider_id": item.provider_id, "display_name": item.display_name,
             "model_id": item.default_model, "credential_configured": bool(item.encrypted_api_key),
             "endpoint_https": item.base_url.startswith("https://"),
             "text_capable": "text" in CAPABILITIES.get(item.provider_id, set()),
             "live_tested": False}
            for item in connections
        ],
        "next_steps": (
            ["Run one harmless text prompt through /api/v1/model-router/invoke after reviewing provider usage/cost."]
            if ready else
            ["Configure backend token, valid vault encryption key, public HTTPS and durable database in the host's secret settings.",
             "Save one HTTPS text-capable provider connection in the encrypted Provider Hub.",
             "Then run a harmless provider test prompt; a saved key alone does not prove the provider works."]
        ),
        "security": "Configuration metadata only. No secrets returned, no provider network request made, and no paid usage incurred.",
        "limitations": ["This endpoint is a configuration preflight, not a live provider, production deployment, or Android device acceptance test."],
    }


@router.get("/readiness", dependencies=[Depends(require_token)])
def get_activation_readiness(db: Session = Depends(get_db)):
    return activation_readiness(db)
