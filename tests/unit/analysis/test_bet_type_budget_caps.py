"""bet_type_budget_caps の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.bet_type_budget_caps import (
    compute_effective_bet_type_caps,
    compute_effective_bet_type_caps_from_params,
    per_bet_type_cap_for_ticket,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import BetType


def test_compute_effective_caps_diversify_uniform_ceiling() -> None:
    """分散: w_wide=0.39 だが uniform 0.35 が効いて 1750 円 (AC-02)."""
    weights: dict[BetType, float] = {
        "win": 0.0,
        "show": 0.09,
        "wide": 0.39,
        "frame_quinella": 0.09,
        "quinella": 0.22,
        "exacta": 0.0,
        "trio": 0.22,
        "trifecta": 0.0,
    }
    caps = compute_effective_bet_type_caps(5000, weights, uniform_share=0.35)
    assert caps["wide"] == 1750
    assert caps["win"] == 0


def test_compute_effective_caps_aggressive_win_dominates() -> None:
    weights: dict[BetType, float] = {
        "win": 0.45,
        "show": 0.0,
        "wide": 0.0,
        "frame_quinella": 0.0,
        "quinella": 0.09,
        "exacta": 0.32,
        "trio": 0.09,
        "trifecta": 0.05,
    }
    caps = compute_effective_bet_type_caps(5000, weights, uniform_share=0.70)
    assert caps["win"] == 2250
    assert caps["exacta"] == 1600


def test_compute_effective_caps_from_params_matches_milp_selector_formula() -> None:
    """milp_selector と同型: type_cap = int(budget * w)."""
    params = PortfolioParams(
        w_win=0.45,
        w_show=0.0,
        w_wide=0.0,
        w_frame_quinella=0.0,
        w_quinella=0.09,
        w_exacta=0.32,
        w_trio=0.09,
        w_trifecta=0.05,
        single_race_max_share_per_bet_type=1.0,
    )
    caps = compute_effective_bet_type_caps_from_params(params=params, budget_exec=5000)
    assert caps["win"] == int(5000 * 0.45)
    assert per_bet_type_cap_for_ticket("win", caps) == 2250


def test_zero_weight_excluded() -> None:
    weights: dict[BetType, float] = {
        "win": 0.0,
        "show": 1.0,
        "wide": 0.0,
        "frame_quinella": 0.0,
        "quinella": 0.0,
        "exacta": 0.0,
        "trio": 0.0,
        "trifecta": 0.0,
    }
    caps = compute_effective_bet_type_caps(5000, weights, uniform_share=0.5)
    assert caps["win"] == 0
    assert caps["show"] == pytest.approx(2500)
