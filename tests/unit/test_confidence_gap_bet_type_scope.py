"""差ゲート券種スコープの単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.portfolio_simulator import (
    NoBetConfig,
    PortfolioParams,
    _race_no_bet_reasons,
    apply_confidence_gap_bet_type_scope_to_candidates,
)


def _race_df(*, gap: float) -> pd.DataFrame:
    # top1-top2 = gap
    return pd.DataFrame(
        {
            "pred_proba": [0.40 + gap, 0.40, 0.10],
            "odds": [2.0, 5.0, 10.0],
            "popularity": [1.0, 2.0, 3.0],
            "race_date": ["2026-01-01"] * 3,
        }
    )


def test_race_level_gap_still_blocks_when_scope_none() -> None:
    params = PortfolioParams(no_bet=NoBetConfig(min_confidence_gap=0.10, min_race_ev=-1.0))
    candidates = pd.DataFrame({"ev_adj": [0.2, 0.3], "bet_type": ["win", "quinella"]})
    reasons = _race_no_bet_reasons(_race_df(gap=0.02), candidates, params)
    assert "min_confidence_gap" in reasons


def test_scoped_gap_does_not_race_block_and_filters_win_only() -> None:
    params = PortfolioParams(
        no_bet=NoBetConfig(
            min_confidence_gap=0.10,
            min_race_ev=-1.0,
            confidence_gap_applies_to_bet_types=["win"],
        )
    )
    race = _race_df(gap=0.02)
    candidates = pd.DataFrame({"ev_adj": [0.2, 0.3], "bet_type": ["win", "quinella"]})
    reasons = _race_no_bet_reasons(race, candidates, params)
    assert "min_confidence_gap" not in reasons
    filtered = apply_confidence_gap_bet_type_scope_to_candidates(race, candidates, params)
    assert list(filtered["bet_type"]) == ["quinella"]


def test_scoped_gap_pass_keeps_all_bet_types() -> None:
    params = PortfolioParams(
        no_bet=NoBetConfig(
            min_confidence_gap=0.10,
            min_race_ev=-1.0,
            confidence_gap_applies_to_bet_types=["win"],
        )
    )
    race = _race_df(gap=0.20)
    candidates = pd.DataFrame({"ev_adj": [0.2, 0.3], "bet_type": ["win", "quinella"]})
    filtered = apply_confidence_gap_bet_type_scope_to_candidates(race, candidates, params)
    assert list(filtered["bet_type"]) == ["win", "quinella"]
