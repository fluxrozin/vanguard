"""bootstrap admin seed の単体テスト."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from pytest_mock import MockerFixture

from vanguard.app_db.seed import seed_bootstrap_admin
from vanguard.config import AppAuthSettings, UserBudgetDefaults

if TYPE_CHECKING:
    from collections.abc import Generator


def _setup_seed_mocks(
    mocker: MockerFixture,
    *,
    admin_count: int,
    bootstrap_email: str = "admin@example.com",
    rowcount: int = 1,
) -> MagicMock:
    """seed_bootstrap_admin 用の DB / 設定モック."""
    mocker.patch(
        "vanguard.app_db.seed.settings_app_auth",
        AppAuthSettings.model_validate({"VANGUARD_BOOTSTRAP_ADMIN_EMAIL": bootstrap_email}),
    )
    mocker.patch(
        "vanguard.app_db.seed.settings_user_budget_defaults",
        UserBudgetDefaults.model_validate(
            {
                "VANGUARD_USER_BUDGET_DEFAULT_KELLY_BANKROLL_JPY": "900000",
                "VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_RACE_JPY": "6000",
                "VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_DAY_JPY": "200000",
            }
        ),
    )

    cursor = MagicMock()
    cursor.fetchone.return_value = (admin_count,)
    cursor.rowcount = rowcount

    conn = MagicMock()

    @contextmanager
    def fake_get_app_connection() -> Generator[MagicMock]:
        yield conn

    mocker.patch("vanguard.app_db.seed.get_app_connection", fake_get_app_connection)
    conn.cursor.return_value.__enter__.return_value = cursor
    return cursor


def test_seed_bootstrap_admin_inserts_when_no_admin(mocker: MockerFixture) -> None:
    """admin 0 名かつ email 設定時に INSERT すること."""
    cursor = _setup_seed_mocks(mocker, admin_count=0, rowcount=1)
    assert seed_bootstrap_admin() is True
    assert cursor.execute.call_count == 2
    insert_sql = cursor.execute.call_args_list[1].args[0]
    assert "INSERT INTO users" in insert_sql
    insert_params = cursor.execute.call_args_list[1].args[1]
    assert insert_params[0] == "admin@example.com"
    assert insert_params[2] == "admin"
    assert insert_params[3] == "active"
    assert insert_params[4] == 900_000


def test_seed_bootstrap_admin_skips_when_admin_exists(mocker: MockerFixture) -> None:
    """既存 admin がある場合は INSERT しないこと."""
    cursor = _setup_seed_mocks(mocker, admin_count=1)
    assert seed_bootstrap_admin() is False
    assert cursor.execute.call_count == 1


def test_seed_bootstrap_admin_skips_without_email(mocker: MockerFixture) -> None:
    """bootstrap email 未設定時は何もしないこと."""
    cursor = _setup_seed_mocks(mocker, admin_count=0, bootstrap_email="")
    assert seed_bootstrap_admin() is False
    assert cursor.execute.call_count == 0


def test_seed_bootstrap_admin_idempotent_on_conflict(mocker: MockerFixture) -> None:
    """ON CONFLICT で INSERT されなかった場合 False を返すこと."""
    cursor = _setup_seed_mocks(mocker, admin_count=0, rowcount=0)
    assert seed_bootstrap_admin() is False
    assert cursor.execute.call_count == 2
