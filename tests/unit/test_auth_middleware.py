"""AuthMiddleware の単体テスト."""

from __future__ import annotations

from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.auth.hmac import build_auth_token_payload, sign_auth_token
from vanguard.config import AppAuthSettings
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
    assert resp.json()["code"] == "AUTH_REQUIRED"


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
