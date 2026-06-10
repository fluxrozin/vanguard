"""中穴候補プール再構築のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u4_mid_range_candidate_pool import (
    build_neutral_mid_range_pool_params,
    evaluate_candidate_pool_sanity,
    ticket_key_with_race,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml


def test_ticket_key_with_race_includes_race_id() -> None:
    key = ticket_key_with_race("202601010101", "win:3:0:0")
    assert key == "202601010101:win:3:0:0"


def test_neutral_pool_params_disables_wide_exclude() -> None:
    base = load_params_from_toml(DEFAULT_PARAMS_TOML)
    neutral = build_neutral_mid_range_pool_params(base)
    assert neutral.wide_min_odds_exclude_enabled is False
    assert neutral.wide_pair_topk >= 10
    assert neutral.staking_mode == "fixed"
    assert neutral.fixed_bet_amount == 100


def test_sanity_fails_on_empty_pool() -> None:
    result = evaluate_candidate_pool_sanity(__import__("pandas").DataFrame(), n_oof_races=100)
    assert result["passed"] is False
    assert "pool_empty" in result["failures"]
