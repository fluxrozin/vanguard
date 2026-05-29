"""admin prediction history API の単体テスト."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from tests.conftest import TEST_USER_ID
from vanguard.api.routes import admin_prediction_history, admin_users
from vanguard.app_db.users import AdminUserRow
from vanguard.auth.context import UserContext
from vanguard.services.admin_prediction_history_purge import AdminPredictionHistoryPurgeResult


def _sample_row() -> AdminUserRow:
    return AdminUserRow(
        user_id=TEST_USER_ID,
        email="user@example.com",
        display_name="User",
        role="member",
        status="active",
        kelly_bankroll_jpy=857_000,
        max_bet_per_race_jpy=5_000,
        max_bet_per_day_jpy=180_000,
        created_at=datetime(2026, 5, 28, 12, 0, 0, tzinfo=UTC),
        last_login_at=None,
    )


def _purge_result(*, user_id: str | None = None) -> AdminPredictionHistoryPurgeResult:
    return AdminPredictionHistoryPurgeResult(
        user_id=user_id,
        pro_snapshots_removed=2,
        play_snapshots_removed=1,
    )


def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(admin_users.router, prefix="/api")
    app.include_router(admin_prediction_history.router, prefix="/api")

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


def test_delete_user_prediction_history_requires_admin() -> None:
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
    resp = client.delete(f"/api/admin/users/{TEST_USER_ID}/prediction-history")
    assert resp.status_code == 403


def test_delete_user_prediction_history_success(mocker: MockerFixture) -> None:
    """ユーザー単位の予測履歴削除が成功すること."""
    mocker.patch(
        "vanguard.api.routes.admin_users.get_admin_user_by_id",
        return_value=_sample_row(),
    )
    mocker.patch(
        "vanguard.api.routes.admin_users.purge_prediction_history_for_user",
        return_value=_purge_result(user_id=TEST_USER_ID),
    )
    client = TestClient(_build_app())
    resp = client.post(f"/api/admin/users/{TEST_USER_ID}/prediction-history/delete")
    assert resp.status_code == 200
    body = resp.json()
    assert body["user_id"] == TEST_USER_ID
    assert body["total_snapshots_removed"] == 3


def test_delete_all_prediction_history_success(mocker: MockerFixture) -> None:
    """全ユーザー予測履歴削除が成功すること."""
    mocker.patch(
        "vanguard.api.routes.admin_prediction_history.purge_prediction_history_all_users",
        return_value=_purge_result(user_id=None),
    )
    client = TestClient(_build_app())
    resp = client.post("/api/admin/prediction-history/delete")
    assert resp.status_code == 200
    assert resp.json()["user_id"] is None
    assert resp.json()["total_snapshots_removed"] == 3
