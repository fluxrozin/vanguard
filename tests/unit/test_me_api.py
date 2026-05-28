"""自分のプロフィール API の単体テスト."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.api.routes import me
from vanguard.app_db.users import AdminUserRow
from vanguard.auth.context import UserContext, UserStatus


def _sample_row(*, status: UserStatus = "active") -> AdminUserRow:
    return AdminUserRow(
        user_id="11111111-1111-4111-8111-111111111111",
        email="user@example.com",
        display_name="利用者",
        role="member",
        status=status,
        kelly_bankroll_jpy=857_000,
        max_bet_per_race_jpy=5_000,
        max_bet_per_day_jpy=180_000,
        created_at=datetime(2026, 5, 28, 12, 0, 0, tzinfo=UTC),
        last_login_at=None,
    )


def _build_app(user: UserContext) -> FastAPI:
    app = FastAPI()
    app.include_router(me.router, prefix="/api")

    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = user
        return await call_next(request)

    return app


def test_get_me_pending_allowed(mocker: MockerFixture) -> None:
    """pending ユーザーが GET /api/me できること."""
    mocker.patch(
        "vanguard.api.routes.me.get_admin_user_by_id",
        return_value=_sample_row(status="pending"),
    )
    client = TestClient(
        _build_app(
            UserContext(
                user_id="11111111-1111-4111-8111-111111111111",
                email="user@example.com",
                role="member",
                status="pending",
            ),
        ),
    )
    resp = client.get("/api/me")
    assert resp.status_code == 200
    assert resp.json()["status"] == "pending"
    assert resp.json()["email"] == "user@example.com"


def test_patch_me_updates_display_name(mocker: MockerFixture) -> None:
    """表示名を PATCH できること."""
    mocker.patch(
        "vanguard.api.routes.me.patch_user_admin",
        return_value=replace(_sample_row(status="active"), display_name="新しい名前"),
    )
    client = TestClient(
        _build_app(
            UserContext(
                user_id="11111111-1111-4111-8111-111111111111",
                email="user@example.com",
                role="member",
                status="active",
            ),
        ),
    )
    resp = client.patch("/api/me", json={"display_name": "新しい名前"})
    assert resp.status_code == 200
    assert resp.json()["display_name"] == "新しい名前"
