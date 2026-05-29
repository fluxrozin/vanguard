"""verify_app_db の単体テスト."""

from __future__ import annotations

from pathlib import Path

from pytest_mock import MockerFixture
from scripts.verify_app_db import run_verify


def test_run_verify_all_pass(mocker: MockerFixture, tmp_path: Path) -> None:
    """全チェック PASS の経路."""
    mocker.patch(
        "scripts.verify_app_db.settings_app_db",
        mocker.Mock(is_configured=True, host="app-db", port=5432, name="vanguard_app"),
    )
    mocker.patch(
        "scripts.verify_app_db.settings_db",
        mocker.Mock(host="192.168.1.10", port=5432, name="jvstable"),
    )
    ok = mocker.Mock(name="app_db_connect", passed=True, detail="ok")
    mocker.patch("scripts.verify_app_db._check_connect", return_value=ok)
    mocker.patch(
        "scripts.verify_app_db._check_alembic_head",
        return_value=mocker.Mock(name="alembic_at_head", passed=True, detail="ok"),
    )
    mocker.patch(
        "scripts.verify_app_db._check_required_tables",
        return_value=mocker.Mock(name="required_tables", passed=True, detail="ok"),
    )
    mocker.patch(
        "scripts.verify_app_db._check_jvstable_separation",
        return_value=mocker.Mock(name="jvstable_separation", passed=True, detail="ok"),
    )
    mocker.patch("scripts.verify_app_db.run_app_db_migrations")
    mocker.patch("scripts.verify_app_db._write_users_export", return_value=tmp_path / "users.json")
    mocker.patch("scripts.verify_app_db._write_auto_predict_runs_export", return_value=tmp_path / "runs.csv")
    (tmp_path / "users.json").write_text("[]\n", encoding="utf-8")
    (tmp_path / "runs.csv").write_text("race_id\n", encoding="utf-8")

    results = run_verify(skip_migration_rerun=False)
    assert all(item.passed for item in results)
    assert len(results) == 8


def test_run_verify_stops_when_url_missing(mocker: MockerFixture) -> None:
    """URL 未設定時は接続チェック以降を実行しないこと."""
    mocker.patch(
        "scripts.verify_app_db.settings_app_db",
        mocker.Mock(is_configured=False, host="", port=5432, name=""),
    )
    connect = mocker.patch("scripts.verify_app_db._check_connect")
    results = run_verify()
    assert len(results) == 1
    assert results[0].name == "app_db_url_configured"
    assert results[0].passed is False
    connect.assert_not_called()
