"""internal auth API の単体テスト."""

from __future__ import annotations

from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.api.routes import internal_auth
from vanguard.config import AppAuthSettings


def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(internal_auth.router, prefix="/api")
    return app


def test_upsert_on_login_requires_secret(mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.api.routes.internal_auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret"}),
    )
    client = TestClient(_build_app())
    resp = client.post(
        "/api/internal/auth/upsert-on-login",
        json={"email": "new@example.com", "display_name": "New"},
    )
    assert resp.status_code == 401


def test_upsert_on_login_success(mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.api.routes.internal_auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "secret"}),
    )
    mocker.patch(
        "vanguard.api.routes.internal_auth.upsert_user_on_login",
        return_value=MagicMock(
            user_id="11111111-1111-4111-8111-111111111111",
            email="new@example.com",
            display_name="New",
            role="member",
            status="pending",
        ),
    )
    client = TestClient(_build_app())
    resp = client.post(
        "/api/internal/auth/upsert-on-login",
        json={"email": "new@example.com", "display_name": "New"},
        headers={"X-Vanguard-Internal-Secret": "secret"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "pending"
    assert body["email"] == "new@example.com"


def test_upsert_on_login_rejects_invalid_secret(mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.api.routes.internal_auth.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_INTERNAL_AUTH_SECRET": "expected-secret"}),
    )
    client = TestClient(_build_app())
    resp = client.post(
        "/api/internal/auth/upsert-on-login",
        json={"email": "new@example.com", "display_name": "New"},
        headers={"X-Vanguard-Internal-Secret": "wrong-secret"},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"]["code"] == "AUTH_INVALID"
