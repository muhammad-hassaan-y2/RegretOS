from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .settings import settings
from .storage import Database, get_db

security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"pbkdf2_sha256${base64.urlsafe_b64encode(salt).decode()}${base64.urlsafe_b64encode(digest).decode()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt_b64, digest_b64 = encoded.split("$", 2)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    salt = base64.urlsafe_b64decode(salt_b64.encode())
    expected = base64.urlsafe_b64decode(digest_b64.encode())
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return hmac.compare_digest(actual, expected)


def create_token(payload: dict[str, Any], ttl_seconds: int = 60 * 60 * 24 * 7) -> str:
    body = dict(payload)
    body["exp"] = int(time.time()) + ttl_seconds
    raw = json.dumps(body, separators=(",", ":"), sort_keys=True).encode()
    body_b64 = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    signature = hmac.new(settings.secret.encode(), body_b64.encode(), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return f"{body_b64}.{sig_b64}"


def read_token(token: str) -> dict[str, Any] | None:
    try:
        body_b64, sig_b64 = token.split(".", 1)
        expected = hmac.new(settings.secret.encode(), body_b64.encode(), hashlib.sha256).digest()
        provided = base64.urlsafe_b64decode(_pad_b64(sig_b64))
        if not hmac.compare_digest(expected, provided):
            return None
        body = json.loads(base64.urlsafe_b64decode(_pad_b64(body_b64)).decode())
    except Exception:
        return None
    if int(body.get("exp", 0)) < int(time.time()):
        return None
    return body


def _pad_b64(value: str) -> bytes:
    return (value + "=" * (-len(value) % 4)).encode()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Database = Depends(get_db),
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    payload = read_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get_user(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user

