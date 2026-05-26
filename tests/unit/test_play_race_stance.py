"""PLAY 買い方 (通常 / 勝負) のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.unit.test_prediction_api import _sample_race_detail
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.config import settings_api
from vanguard.main import app
from vanguard.models.prediction import PredictRaceRequest, SingleRaceOptionPreset
from vanguard.services import prediction_service
from vanguard.services.play_session_service import (
    compute_play_all_in_race_budget_jpy,
    compute_play_race_budget_jpy,
)
from vanguard.services.prediction_service import (
    _scale_gamble_preset_for_play_budget,
)


def test_compute_play_race_budget_normal_cap() -> None:
    assert compute_play_race_budget_jpy(remaining_budget_jpy=3000) == 900
    assert compute_play_all_in_race_budget_jpy(remaining_budget_jpy=3000) == 3000


def test_scale_gamble_preset_for_small_remaining() -> None:
    gamble = SingleRaceOptionPreset(
        max_bet_per_race=5000,
        max_tickets_total=20,
        max_tickets_per_bet_type=20,
        min_expected_return_index=1.0,
        max_share_per_bet_type=0.95,
        min_total_expected_profit_jpy=0,
    )
    scaled = _scale_gamble_preset_for_play_budget(gamble=gamble, remaining_budget_jpy=500)
    assert scaled.max_bet_per_race == 500
    assert scaled.max_tickets_total == 5
    assert scaled.max_tickets_per_bet_type == 5


def test_predict_race_request_play_all_in_sets_strategy() -> None:
    req = PredictRaceRequest(
        session_mode="play",
        play_session_id="play_test123456",
        play_race_stance="all_in",
    )
    assert req.play_race_stance == "all_in"
    assert req.strategy_mode == "single_race_opt"
    assert req.single_race_preset == "gamble"


def test_predict_race_request_play_rejects_pro_tactic() -> None:
    with pytest.raises(ValueError, match="pro_race_tactic"):
        PredictRaceRequest(
            session_mode="play",
            play_session_id="play_test123456",
            pro_race_tactic="aggressive",
        )


def test_play_predict_all_in_uses_full_remaining_budget(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """API 経由で play_race_stance=all_in のとき残額フル cap になること."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_race_detail(),
    )
    client = TestClient(app)
    session_id = client.post("/api/play/sessions", json={"initial_budget_jpy": 5000}).json()["session_id"]
    race_id = "202605010811"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={
            "session_mode": "play",
            "play_session_id": session_id,
            "play_race_stance": "all_in",
        },
    )
    assert predict_res.status_code == 202
    job = client.get(f"/api/jobs/{predict_res.json()['job_id']}").json()
    assert job["status"] == "succeeded"
    result = job["result"]
    assert result["play_race_stance"] == "all_in"
    assert result["strategy_summary"]["budget_per_race"] == 5000
    assert result["strategy_summary"]["strategy_mode"] == "single_race_opt"


def test_play_predict_normal_uses_thirty_percent_cap(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """play_race_stance 未指定時は残額 30% cap になること."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_race_detail(),
    )
    client = TestClient(app)
    session_id = client.post("/api/play/sessions", json={"initial_budget_jpy": 5000}).json()["session_id"]
    race_id = "202605010811"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={
            "session_mode": "play",
            "play_session_id": session_id,
            "play_race_stance": "normal",
        },
    )
    assert predict_res.status_code == 202
    job = client.get(f"/api/jobs/{predict_res.json()['job_id']}").json()
    result = job["result"]
    assert result["play_race_stance"] == "normal"
    assert result["strategy_summary"]["budget_per_race"] == 1500
    assert result["strategy_summary"]["strategy_mode"] == "long_horizon"
