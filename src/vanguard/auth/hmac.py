"""Next プロキシ ↔ FastAPI 間の HMAC 署名."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from vanguard.auth.context import AUTH_SKEW_SECONDS, UserContext, UserRole, UserStatus


class AuthTokenError(ValueError):
    """HMAC トークンの検証エラー."""


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def build_auth_token_payload(
    *,
    user_id: str,
    email: str,
    role: UserRole,
    status: UserStatus,
    ttl_seconds: int = 300,
) -> dict[str, Any]:
    """署名対象ペイロードを組み立てる."""
    now = int(time.time())
    return {
        "user_id": user_id,
        "email": email,
        "role": role,
        "status": status,
        "exp": now + ttl_seconds,
    }


def sign_auth_token(payload: dict[str, Any], *, secret: str) -> str:
    """ペイロード JSON を Base64url + HMAC-SHA256 形式で署名する."""
    if not secret:
        msg = "署名 secret が空"
        raise AuthTokenError(msg)
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = _b64url_encode(payload_bytes)
    signature = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{signature}"


def verify_auth_token(token: str, *, secret: str, now: int | None = None) -> UserContext:
    """HMAC トークンを検証し UserContext を返す."""
    if not secret:
        msg = "署名 secret が空"
        raise AuthTokenError(msg)
    if "." not in token:
        msg = "トークン形式が不正"
        raise AuthTokenError(msg)

    payload_b64, signature = token.split(".", maxsplit=1)
    expected = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        msg = "署名不一致"
        raise AuthTokenError(msg)

    try:
        payload = json.loads(_b64url_decode(payload_b64))
    except (json.JSONDecodeError, ValueError) as e:
        msg = "ペイロード decode 失敗"
        raise AuthTokenError(msg) from e

    if not isinstance(payload, dict):
        msg = "ペイロードが dict ではない"
        raise AuthTokenError(msg)

    exp = payload.get("exp")
    ts = int(time.time()) if now is None else now
    if not isinstance(exp, int):
        msg = "exp が不正"
        raise AuthTokenError(msg)
    if exp < ts - AUTH_SKEW_SECONDS:
        msg = "トークン期限切れ"
        raise AuthTokenError(msg)
    if exp > ts + AUTH_SKEW_SECONDS + 3600:
        msg = "exp が未来すぎる"
        raise AuthTokenError(msg)

    user_id = payload.get("user_id")
    email = payload.get("email")
    role = payload.get("role")
    status = payload.get("status")
    if not isinstance(user_id, str) or not user_id:
        msg = "user_id が不正"
        raise AuthTokenError(msg)
    if not isinstance(email, str) or not email:
        msg = "email が不正"
        raise AuthTokenError(msg)
    if role not in ("admin", "member"):
        msg = "role が不正"
        raise AuthTokenError(msg)
    if status not in ("pending", "active", "disabled"):
        msg = "status が不正"
        raise AuthTokenError(msg)

    return UserContext(user_id=user_id, email=email, role=role, status=status)
