"""HMAC jti ファイルストア (m-A4 マルチワーカー)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from vanguard.auth.hmac import AuthTokenError, build_auth_token_payload, sign_auth_token, verify_auth_token
from vanguard.auth.jti_store import consume_jti, file_store_snapshot, reset_jti_stores_for_tests


@pytest.fixture(autouse=True)
def _clear_memory_jti() -> Iterator[None]:
    reset_jti_stores_for_tests()
    yield
    reset_jti_stores_for_tests()


def test_jti_file_store_rejects_replay_across_calls(tmp_path: Path) -> None:
    """ファイルストアで同一 jti の再使用を拒否すること."""
    store_path = tmp_path / "jti_store.json"
    consume_jti("abc123", exp=9_999_999_999, store_path=store_path)
    with pytest.raises(AuthTokenError, match="リプレイ"):
        consume_jti("abc123", exp=9_999_999_999, store_path=store_path)
    snapshot = file_store_snapshot(store_path)
    assert snapshot.get("abc123") == 9_999_999_999


def test_verify_auth_token_uses_file_store(tmp_path: Path) -> None:
    """verify_auth_token が jti_store_path を渡すこと."""
    store_path = tmp_path / "jti.json"
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
        ttl_seconds=600,
    )
    token = sign_auth_token(payload, secret="test-secret")
    now = payload["exp"] - 60
    verify_auth_token(token, secret="test-secret", now=now, jti_store_path=store_path)
    with pytest.raises(AuthTokenError, match="リプレイ"):
        verify_auth_token(token, secret="test-secret", now=now, jti_store_path=store_path)
