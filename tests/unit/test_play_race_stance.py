"""PLAY 買い方 (通常 / 勝負) のユニットテスト."""

from __future__ import annotations

import pytest

from vanguard.models.prediction import PredictRaceRequest, SingleRaceOptionPreset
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
