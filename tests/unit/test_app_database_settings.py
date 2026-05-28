"""AppDatabaseSettings の URL 解釈."""

from __future__ import annotations

from vanguard.config import AppDatabaseSettings, UserBudgetDefaults, _parse_database_url


def test_app_database_settings_from_url() -> None:
    s = AppDatabaseSettings.model_validate(
        {"VANGUARD_APP_DATABASE_URL": "postgresql://appuser:secret@app-db:5432/vanguard_app"}
    )
    assert s.is_configured is True
    assert s.host == "app-db"
    assert s.port == 5432
    assert s.name == "vanguard_app"
    assert s.user == "appuser"
    assert s.password == "secret"
    assert "app-db" in s.dsn


def test_app_database_settings_empty() -> None:
    s = AppDatabaseSettings.model_validate({"VANGUARD_APP_DATABASE_URL": ""})
    assert s.is_configured is False
    assert s.dsn == ""


def test_user_budget_defaults() -> None:
    d = UserBudgetDefaults.model_validate({})
    assert d.kelly_bankroll_jpy == 857_000
    assert d.max_bet_per_race_jpy == 5_000
    assert d.max_bet_per_day_jpy == 180_000


def test_parse_database_url_dev_port() -> None:
    p = _parse_database_url("postgresql://vanguard_app:pass@127.0.0.1:15433/vanguard_app")
    assert p["DB_HOST"] == "127.0.0.1"
    assert p["DB_PORT"] == 15433
    assert p["DB_NAME"] == "vanguard_app"
