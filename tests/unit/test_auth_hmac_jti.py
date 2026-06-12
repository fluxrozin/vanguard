"""HMAC jti リプレイ防止 (m-A4)."""

from __future__ import annotations

import pytest

from vanguard.auth.hmac import AuthTokenError, build_auth_token_payload, sign_auth_token, verify_auth_token


def test_jti_replay_rejected() -> None:
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
        ttl_seconds=600,
    )
    token = sign_auth_token(payload, secret="test-secret")
    now = payload["exp"] - 60
    verify_auth_token(token, secret="test-secret", now=now)
    with pytest.raises(AuthTokenError, match="リプレイ"):
        verify_auth_token(token, secret="test-secret", now=now)


def test_payload_includes_jti() -> None:
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
    )
    assert isinstance(payload.get("jti"), str)
    assert len(payload["jti"]) == 32


def test_verify_rejects_missing_jti() -> None:
    """jti 無しトークンは拒否されること (OS-m1 / PR-P2-6)."""
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
        ttl_seconds=600,
    )
    del payload["jti"]
    token = sign_auth_token(payload, secret="test-secret")
    now = payload["exp"] - 60
    with pytest.raises(AuthTokenError, match="jti"):
        verify_auth_token(token, secret="test-secret", now=now)


def test_verify_rejects_empty_jti() -> None:
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
        ttl_seconds=600,
    )
    payload["jti"] = "   "
    token = sign_auth_token(payload, secret="test-secret")
    now = payload["exp"] - 60
    with pytest.raises(AuthTokenError, match="jti"):
        verify_auth_token(token, secret="test-secret", now=now)
