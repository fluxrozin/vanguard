"""週次運用状況 API のユニットテスト."""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from vanguard.api.routes import monitoring
from vanguard.main import app


def test_get_weekly_progress_returns_summary(tmp_path: Path) -> None:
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
                "entries": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    with patch.object(monitoring, "_MVP_WEEKLY_BASE", tmp_path):
        client = TestClient(app)
        res = client.get("/api/monitoring/weekly/progress")

    assert res.status_code == 200
    data = res.json()
    assert data["cg1_target_n_bets"] == 300
    assert data["cg1_cumulative_n_bets"] == 297
    assert data["latest_rollback_status"] == "stop"
    assert "entries" not in data


def test_get_weekly_progress_404_when_missing(tmp_path: Path) -> None:
    """progress.json が無い場合は 404 を返す."""
    with patch.object(monitoring, "_MVP_WEEKLY_BASE", tmp_path):
        client = TestClient(app)
        res = client.get("/api/monitoring/weekly/progress")

    assert res.status_code == 404


def test_get_weekly_latest_returns_week_json(tmp_path: Path) -> None:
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

    with patch.object(monitoring, "_MVP_WEEKLY_BASE", tmp_path):
        client = TestClient(app)
        res = client.get("/api/monitoring/weekly/latest")

    assert res.status_code == 200
    data = res.json()
    assert data["week_label"] == "2026w11"
    assert data["operation_recommendation"]["action"] == "stop"


def test_post_weekly_pipeline_403_when_disabled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ホストジョブ無効時は POST が 403 であること."""
    monkeypatch.chdir(tmp_path)
    client = TestClient(app)
    res = client.post(
        "/api/monitoring/jobs/weekly-pipeline",
        json={
            "week_label": "2026w12",
            "run_config_path": "configs/backtest/x.toml",
            "confirmed_odds_source": "artifacts/confirmed_odds/y.csv",
            "count_for_cg1": True,
        },
    )
    assert res.status_code == 403
    body = res.json()
    assert body["detail"]["code"] == "MONITORING_JOBS_DISABLED"


def test_post_weekly_pipeline_422_path_traversal(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """run_config に .. を含む場合は 422 であること."""
    monkeypatch.chdir(tmp_path)
    with patch("vanguard.services.monitoring_job_service.monitoring_jobs_enabled", return_value=True):
        client = TestClient(app)
        res = client.post(
            "/api/monitoring/jobs/weekly-pipeline",
            json={
                "week_label": "2026w12",
                "run_config_path": "configs/backtest/../secrets.toml",
                "confirmed_odds_source": "artifacts/confirmed_odds/y.csv",
                "count_for_cg1": True,
            },
        )
    assert res.status_code == 422
    assert res.json()["detail"]["code"] == "WEEKLY_PIPELINE_PATH_INVALID"


def test_post_weekly_pipeline_starts_job(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """有効時は subprocess を起動し、ジョブ状態を取得できること."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "configs/backtest").mkdir(parents=True)
    (tmp_path / "artifacts/confirmed_odds").mkdir(parents=True)
    (tmp_path / "configs/backtest/run.toml").write_text("", encoding="utf-8")
    (tmp_path / "artifacts/confirmed_odds/odds.csv").write_text("", encoding="utf-8")

    fake = subprocess.CompletedProcess(
        args=[],
        returncode=0,
        stdout="pipeline_ok",
        stderr="",
    )
    with (
        patch("vanguard.services.monitoring_job_service.monitoring_jobs_enabled", return_value=True),
        patch("vanguard.services.monitoring_job_service.subprocess.run", return_value=fake) as mock_run,
    ):
        client = TestClient(app)
        res = client.post(
            "/api/monitoring/jobs/weekly-pipeline",
            json={
                "week_label": "2026w12",
                "run_config_path": "configs/backtest/run.toml",
                "confirmed_odds_source": "artifacts/confirmed_odds/odds.csv",
                "count_for_cg1": True,
            },
        )
        assert res.status_code == 202
        job_id = res.json()["job_id"]

        deadline = time.monotonic() + 5.0
        last_status = "pending"
        while time.monotonic() < deadline:
            st = client.get(f"/api/monitoring/jobs/{job_id}")
            assert st.status_code == 200
            last_status = st.json()["status"]
            if last_status != "running":
                break
            time.sleep(0.05)

        assert last_status == "succeeded"
        mock_run.assert_called_once()

    unknown = client.get("/api/monitoring/jobs/wp_job_nonexistent000")
    assert unknown.status_code == 404
