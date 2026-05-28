"""週次運用状況 API のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.api.routes import monitoring
from vanguard.main import app


def test_get_weekly_progress_returns_summary(tmp_path: Path, mocker: MockerFixture) -> None:
    """GET /api/monitoring/weekly/progress が要約を返す."""
    progress_path = tmp_path / "progress.json"
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    progress_path.write_text(
        json.dumps(
            {
                "generated_at": "2026-03-24T12:00:00",
                "cg1_target_n_bets": 300,
                "cg1_cumulative_n_bets": 297,
                "cg1_progress_rate": 0.99,
                "latest_guardrail_triggered": True,
                "latest_guardrail_reasons": "daily_stop",
                "latest_rollback_status": "stop",
                "latest_rollback_reason": "rollback_guardrail_streak",
                "latest_metrics_by_bet_type": {
                    "win": {"n_bets": 2, "roi": 1.1, "hit_rate": 0.5},
                },
                "entries": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    mocker.patch.object(monitoring, "_MVP_WEEKLY_BASE", tmp_path)
    client = TestClient(app)
    res = client.get("/api/monitoring/weekly/progress")

    assert res.status_code == 200
    data = res.json()
    assert data["cg1_target_n_bets"] == 300
    assert data["cg1_cumulative_n_bets"] == 297
    assert data["latest_rollback_status"] == "stop"
    assert data["latest_metrics_by_bet_type"]["win"]["n_bets"] == 2
    assert "entries" not in data


def test_get_weekly_progress_404_when_missing(tmp_path: Path, mocker: MockerFixture) -> None:
    """progress.json が無い場合は 404 を返す."""
    mocker.patch.object(monitoring, "_MVP_WEEKLY_BASE", tmp_path)
    client = TestClient(app)
    res = client.get("/api/monitoring/weekly/progress")

    assert res.status_code == 404


def test_get_weekly_latest_returns_week_json(tmp_path: Path, mocker: MockerFixture) -> None:
    """GET /api/monitoring/weekly/latest が最新週の JSON を返す."""
    progress_path = tmp_path / "progress.json"
    week_path = tmp_path / "2026w11.json"
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    progress_path.write_text(
        json.dumps(
            {
                "entries": [{"week_label": "2026w11"}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    week_path.write_text(
        json.dumps(
            {
                "week_label": "2026w11",
                "operation_recommendation": {
                    "action": "stop",
                    "reason": "rollback_guardrail_streak",
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    mocker.patch.object(monitoring, "_MVP_WEEKLY_BASE", tmp_path)
    client = TestClient(app)
    res = client.get("/api/monitoring/weekly/latest")

    assert res.status_code == 200
    data = res.json()
    assert data["week_label"] == "2026w11"
    assert data["operation_recommendation"]["action"] == "stop"


def test_get_performance_dashboard_returns_json(tmp_path: Path, mocker: MockerFixture) -> None:
    """GET /api/monitoring/performance が performance_dashboard.json を返す."""
    mvp_weekly = tmp_path / "mvp_weekly"
    mvp_weekly.mkdir(parents=True)
    dashboard_path = tmp_path / "performance_dashboard.json"
    dashboard_path.write_text(
        json.dumps(
            {
                "generated_at": "2026-05-28T00:00:00+00:00",
                "data_kind": "forward_ops",
                "presets": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    mocker.patch.object(monitoring, "_MVP_WEEKLY_BASE", mvp_weekly)
    client = TestClient(app)
    res = client.get("/api/monitoring/performance")

    assert res.status_code == 200
    data = res.json()
    assert data["data_kind"] == "forward_ops"
