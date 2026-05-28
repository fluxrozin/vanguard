"""HMAC 認証トークンの単体テスト."""

from __future__ import annotations

import pytest

from vanguard.auth.hmac import (
    AuthTokenError,
    build_auth_token_payload,
    sign_auth_token,
    verify_auth_token,
)


def test_sign_and_verify_roundtrip() -> None:
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
        ttl_seconds=600,
    )
    token = sign_auth_token(payload, secret="test-secret")
    ctx = verify_auth_token(token, secret="test-secret", now=payload["exp"] - 60)
    assert ctx.user_id == payload["user_id"]
    assert ctx.email == payload["email"]
    assert ctx.role == "member"
    assert ctx.status == "active"


def test_verify_rejects_bad_signature() -> None:
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
    )
    token = sign_auth_token(payload, secret="test-secret") + "x"
    with pytest.raises(AuthTokenError, match="署名不一致"):
        verify_auth_token(token, secret="test-secret")


def test_verify_rejects_expired_token() -> None:
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="admin",
        status="pending",
        ttl_seconds=10,
    )
    token = sign_auth_token(payload, secret="test-secret")
    with pytest.raises(AuthTokenError, match="期限切れ"):
        verify_auth_token(token, secret="test-secret", now=payload["exp"] + 120)
