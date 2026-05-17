from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
from binascii import Error as Base64Error
from datetime import UTC, datetime, timedelta
from json import JSONDecodeError
from typing import Any

from electronics_sales.domain.exceptions import AuthenticationError, AuthorizationError
from electronics_sales.domain.models import Role, User

_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)


def get_signing_secret() -> str:
    return os.getenv("APP_SIGNING_SECRET", _EPHEMERAL_DEV_SECRET)


def hash_password(password: str, *, salt: str = "electronics-sales") -> str:
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return base64.urlsafe_b64encode(digest).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return hmac.compare_digest(hash_password(password), password_hash)


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64decode(raw: str) -> bytes:
    padding = "=" * (-len(raw) % 4)
    try:
        return base64.urlsafe_b64decode(raw + padding)
    except (Base64Error, ValueError) as exc:
        raise AuthenticationError("Malformed bearer token") from exc


def issue_token(user: User, *, expires_minutes: int = 60) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value,
        "exp": int((datetime.now(UTC) + timedelta(minutes=expires_minutes)).timestamp()),
    }
    encoded_header = _b64encode(json.dumps(header, separators=(",", ":")).encode())
    encoded_payload = _b64encode(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{encoded_header}.{encoded_payload}"
    signature = hmac.new(get_signing_secret().encode(), signing_input.encode(), hashlib.sha256)
    return f"{signing_input}.{_b64encode(signature.digest())}"


def decode_token(token: str) -> dict[str, Any]:
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except ValueError as exc:
        raise AuthenticationError("Malformed bearer token") from exc

    signing_input = f"{header_b64}.{payload_b64}"
    expected = hmac.new(get_signing_secret().encode(), signing_input.encode(), hashlib.sha256)
    supplied = _b64decode(signature_b64)
    if not hmac.compare_digest(expected.digest(), supplied):
        raise AuthenticationError("Invalid token signature")

    try:
        payload = json.loads(_b64decode(payload_b64))
        if int(payload["exp"]) < int(datetime.now(UTC).timestamp()):
            raise AuthenticationError("Expired token")
        return payload
    except (JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise AuthenticationError("Malformed bearer token") from exc


def ensure_role(user: User, allowed: set[Role]) -> None:
    if user.role not in allowed:
        raise AuthorizationError(f"Role {user.role.value} cannot perform this action")
