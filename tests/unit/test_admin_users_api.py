"""admin users API の単体テスト."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.api.routes import admin_users
from vanguard.app_db.users import AdminUserRow, UserStateError
from vanguard.auth.context import UserContext, UserStatus


def _sample_row(*, status: UserStatus = "pending") -> AdminUserRow:
    return AdminUserRow(
        user_id="11111111-1111-4111-8111-111111111111",
        email="pending@example.com",
        display_name="Pending",
        role="member",
        status=status,
        kelly_bankroll_jpy=857_000,
        max_bet_per_race_jpy=5_000,
        max_bet_per_day_jpy=180_000,
        created_at=datetime(2026, 5, 28, 12, 0, 0, tzinfo=UTC),
        last_login_at=None,
    )


def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(admin_users.router, prefix="/api")

    @app.middleware("http")
    async def inject_admin(request, call_next):
        request.state.user = UserContext(
            user_id="22222222-2222-4222-8222-222222222222",
            email="admin@example.com",
            role="admin",
            status="active",
        )
        return await call_next(request)

    return app


def test_list_users_requires_admin_role() -> None:
    """member は ADMIN_REQUIRED で 403 になること."""
    app = FastAPI()
    app.include_router(admin_users.router, prefix="/api")

    @app.middleware("http")
    async def inject_member(request, call_next):
        request.state.user = UserContext(
            user_id="33333333-3333-4333-8333-333333333333",
            email="member@example.com",
            role="member",
            status="active",
        )
        return await call_next(request)

    client = TestClient(app)
    resp = client.get("/api/admin/users")
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "ADMIN_REQUIRED"


def test_list_users_success(mocker: MockerFixture) -> None:
    """pending フィルタ付き一覧を返すこと."""
    mocker.patch(
        "vanguard.api.routes.admin_users.list_admin_users",
        return_value=[_sample_row()],
    )
    client = TestClient(_build_app())
    resp = client.get("/api/admin/users?status=pending")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["users"]) == 1
    assert body["users"][0]["status"] == "pending"


def test_approve_user_success(mocker: MockerFixture) -> None:
    """承認 API が active ユーザーを返すこと."""
    mocker.patch(
        "vanguard.api.routes.admin_users.approve_user",
        return_value=_sample_row(status="active"),
    )
    client = TestClient(_build_app())
    resp = client.post(
        "/api/admin/users/11111111-1111-4111-8111-111111111111/approve",
        json={
            "kelly_bankroll_jpy": 500_000,
            "max_bet_per_race_jpy": 4_000,
            "max_bet_per_day_jpy": 100_000,
            "role": "member",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "active"


def test_approve_user_conflict(mocker: MockerFixture) -> None:
    """pending 以外の承認は 409 になること."""
    mocker.patch(
        "vanguard.api.routes.admin_users.approve_user",
        side_effect=UserStateError("承認できるのは pending ユーザーのみ"),
    )
    client = TestClient(_build_app())
    resp = client.post(
        "/api/admin/users/11111111-1111-4111-8111-111111111111/approve",
        json={
            "kelly_bankroll_jpy": 500_000,
            "max_bet_per_race_jpy": 4_000,
            "max_bet_per_day_jpy": 100_000,
        },
    )
    assert resp.status_code == 409
