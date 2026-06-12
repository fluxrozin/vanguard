"""AuthMiddleware の単体テスト."""

from __future__ import annotations

from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.auth.hmac import build_auth_token_payload, sign_auth_token
from vanguard.config import AppAuthSettings
from vanguard.exceptions import DbConnectionError, VanguardError
from vanguard.middleware.auth import AuthMiddleware


def _build_test_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(AuthMiddleware)  # type: ignore[arg-type]

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/races/x/predict")
    def predict() -> dict[str, bool]:
        return {"ok": True}

    return app


def test_health_is_public() -> None:
    client = TestClient(_build_test_app())
    resp = client.get("/health")
    assert resp.status_code == 200


def test_api_rejects_when_auth_not_configured(mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "", "VANGUARD_AUTH_BYPASS": False}),
    )
    client = TestClient(_build_test_app())
    resp = client.post("/api/races/x/predict")
    assert resp.status_code == 503
    assert resp.json()["code"] == "AUTH_NOT_CONFIGURED"


def test_api_requires_auth_when_secret_configured(mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret", "VANGUARD_AUTH_BYPASS": False}),
    )
    client = TestClient(_build_test_app())
    resp = client.post("/api/races/x/predict")
    assert resp.status_code == 401
    body = resp.json()
    assert body["code"] == "AUTH_REQUIRED"
    assert body["message"]
    assert "detail" not in body


def test_api_accepts_valid_hmac(mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret", "VANGUARD_AUTH_BYPASS": False}),
    )
    mocker.patch(
        "vanguard.middleware.auth.refresh_user_status",
        return_value=MagicMock(
            user_id="11111111-1111-4111-8111-111111111111",
            email="user@example.com",
            role="member",
            status="active",
        ),
    )
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
    )
    token = sign_auth_token(payload, secret="secret")
    client = TestClient(_build_test_app())
    resp = client.post("/api/races/x/predict", headers={"X-Vanguard-Auth": token})
    assert resp.status_code == 200


def test_pending_user_blocked_on_mutating_api(mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret", "VANGUARD_AUTH_BYPASS": False}),
    )
    mocker.patch(
        "vanguard.middleware.auth.refresh_user_status",
        return_value=MagicMock(
            user_id="11111111-1111-4111-8111-111111111111",
            email="pending@example.com",
            role="member",
            status="pending",
        ),
    )
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="pending@example.com",
        role="member",
        status="pending",
    )
    token = sign_auth_token(payload, secret="secret")
    client = TestClient(_build_test_app())
    resp = client.post("/api/races/x/predict", headers={"X-Vanguard-Auth": token})
    assert resp.status_code == 403
    assert resp.json()["code"] == "USER_PENDING"


def test_pending_user_can_patch_me(mocker: MockerFixture) -> None:
    """pending ユーザーが PATCH /api/me できること."""
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret", "VANGUARD_AUTH_BYPASS": False}),
    )
    mocker.patch(
        "vanguard.middleware.auth.refresh_user_status",
        return_value=MagicMock(
            user_id="11111111-1111-4111-8111-111111111111",
            email="pending@example.com",
            role="member",
            status="pending",
        ),
    )
    app = FastAPI()
    app.add_middleware(AuthMiddleware)  # type: ignore[arg-type]

    @app.patch("/api/me")
    def patch_me() -> dict[str, str]:
        return {"ok": "true"}

    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="pending@example.com",
        role="member",
        status="pending",
    )
    token = sign_auth_token(payload, secret="secret")
    client = TestClient(app)
    resp = client.patch(
        "/api/me",
        json={"display_name": "新しい名前"},
        headers={"X-Vanguard-Auth": token},
    )
    assert resp.status_code == 200


def test_auth_bypass_rejected_in_production(mocker: MockerFixture) -> None:
    """本番環境では VANGUARD_AUTH_BYPASS を拒否すること."""
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate(
            {
                "VANGUARD_INTERNAL_AUTH_SECRET": "",
                "VANGUARD_AUTH_BYPASS": True,
                "VANGUARD_ENV": "production",
            },
        ),
    )
    client = TestClient(_build_test_app())
    resp = client.post("/api/races/x/predict")
    assert resp.status_code == 503
    assert resp.json()["code"] == "AUTH_BYPASS_FORBIDDEN"


def test_db_connection_error_returns_service_unavailable(mocker: MockerFixture) -> None:
    """認証 DB 接続失敗時は 503 を返し 401 と区別すること."""
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret", "VANGUARD_AUTH_BYPASS": False}),
    )
    mocker.patch(
        "vanguard.middleware.auth.refresh_user_status",
        side_effect=DbConnectionError("app-db 接続エラー"),
    )
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
    )
    token = sign_auth_token(payload, secret="secret")
    client = TestClient(_build_test_app())
    resp = client.post("/api/races/x/predict", headers={"X-Vanguard-Auth": token})
    assert resp.status_code == 503
    assert resp.json()["code"] == "SERVICE_UNAVAILABLE"


def test_non_api_path_denied_by_default(mocker: MockerFixture) -> None:
    """許可リスト外パスは deny-by-default で 404 となること (OS-m2 / PR-P2-6)."""
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret", "VANGUARD_AUTH_BYPASS": False}),
    )
    app = FastAPI()
    app.add_middleware(AuthMiddleware)  # type: ignore[arg-type]

    @app.get("/metrics")
    def metrics() -> dict[str, str]:
        return {"ok": "true"}

    client = TestClient(app)
    resp = client.get("/metrics")
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"


def test_missing_user_returns_auth_invalid(mocker: MockerFixture) -> None:
    """ユーザー不在時は 401 AUTH_INVALID を返すこと."""
    mocker.patch(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret", "VANGUARD_AUTH_BYPASS": False}),
    )
    mocker.patch(
        "vanguard.middleware.auth.refresh_user_status",
        side_effect=VanguardError("ユーザーが存在しない"),
    )
    payload = build_auth_token_payload(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        role="member",
        status="active",
    )
    token = sign_auth_token(payload, secret="secret")
    client = TestClient(_build_test_app())
    resp = client.post("/api/races/x/predict", headers={"X-Vanguard-Auth": token})
    assert resp.status_code == 401
    assert resp.json()["code"] == "AUTH_INVALID"
