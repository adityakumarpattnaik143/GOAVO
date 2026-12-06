"""Password hashing and HMAC-SHA256 bearer token helpers."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import secrets
from typing import Any
from fastapi import Depends, HTTPException, Request, status

from backend.config import Settings, get_settings
from backend.database import UserRecord, get_user_by_id


_PBKDF2_ITERATIONS = 120_000


def hash_password(password: str) -> str:
    """Hash a password with a per-user random salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification against a stored PBKDF2 hash."""
    if "$" not in stored_hash:
        return False
    salt, expected_hex = stored_hash.split("$", 1)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS)
    return hmac.compare_digest(digest.hex(), expected_hex)


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64_decode(encoded: str) -> bytes:
    pad = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + pad)


def create_access_token(user: UserRecord, secret: str, ttl_hours: int = 24) -> str:
    """Create a signed HMAC-SHA256 bearer token."""
    exp = int((datetime.now(timezone.utc) + timedelta(hours=ttl_hours)).timestamp())
    payload = {
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "exp": exp,
    }
    body_b64 = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(secret.encode("utf-8"), body_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{body_b64}.{_b64_encode(sig)}"


def decode_access_token(token: str, secret: str) -> dict[str, Any]:
    """Verify signature and expiry of a bearer token."""
    if "." not in token:
        raise ValueError("Malformed token")
    body_b64, sig_b64 = token.split(".", 1)
    expected_sig = hmac.new(secret.encode("utf-8"), body_b64.encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(_b64_encode(expected_sig), sig_b64):
        raise ValueError("Invalid token signature")
    payload = json.loads(_b64_decode(body_b64).decode("utf-8"))
    if int(payload.get("exp", 0)) < int(datetime.now(timezone.utc).timestamp()):
        raise ValueError("Token expired")
    return payload


def _extract_bearer(request: Request) -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def get_optional_user(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> UserRecord | None:
    """Return the authenticated user if a valid Bearer token is present, else None."""
    token = _extract_bearer(request)
    if not token:
        return None
    try:
        payload = decode_access_token(token, settings.auth_secret)
        user_id = int(payload["sub"])
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        ) from exc
    user = get_user_by_id(settings.db_path, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled or does not exist.",
        )
    return user


def get_current_user(user: UserRecord | None = Depends(get_optional_user)) -> UserRecord:
    """Require an authenticated active user."""
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
        )
    return user


def require_admin(user: UserRecord = Depends(get_current_user)) -> UserRecord:
    """Require an authenticated admin user."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )
    return user
