import hmac
import os

from fastapi import Header, HTTPException

API_TOKEN = os.getenv("BMO_AGENCY_API_TOKEN", "")


def require_token(authorization: str | None = Header(default=None)) -> None:
    if not API_TOKEN:
        raise HTTPException(status_code=503, detail="Backend API token is not configured. Set BMO_AGENCY_API_TOKEN.")
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not hmac.compare_digest(supplied, API_TOKEN):
        raise HTTPException(status_code=401, detail="Valid bearer token required.")
