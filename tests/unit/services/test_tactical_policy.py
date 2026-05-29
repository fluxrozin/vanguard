"""TacticalPolicy 戦術プリセット ③ 層接続の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.tactical_policy import (
    apply_tactical_policy_to_portfolio_params,
    get_tactical_policy,
)


def test_get_tactical_policy_returns_none_for_standard_and_gamble() -> None:
    """標準・勝負は TacticalPolicy 対象外であること."""
    assert get_tactical_policy("standard") is None
    assert get_tactical_policy("gamble") is None


def test_conservative_excludes_win_and_sets_show_primary_weight() -> None:
    """保守は単勝を排除し複勝に重みが載ること."""
    policy = get_tactical_policy("conservative")
    assert policy is not None
    weights = policy.normalized_bet_type_weights()
    assert weights["win"] == 0.0
    assert weights["show"] > weights["wide"] > 0.0
    assert policy.objective_mode == "min_drawdown"


def test_aggressive_favors_win_over_show() -> None:
    """積極は単勝が最大重みであること."""
    policy = get_tactical_policy("aggressive")
    assert policy is not None
    weights = policy.normalized_bet_type_weights()
    assert weights["show"] == 0.0
    assert weights["win"] == pytest.approx(max(weights.values()))


def test_apply_tactical_policy_writes_w_and_objective_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    """PortfolioParams に w_* と目的関数重みが書き込まれること."""
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "0")
    base = PortfolioParams(
        w_win=0.5,
        w_show=0.3,
        w_wide=0.2,
        single_race_objective_or_hit_weight=0.0,
    )
    merged = apply_tactical_policy_to_portfolio_params(params=base, pro_race_tactic="diversify")
    assert merged.w_win == 0.0
    assert merged.w_wide > merged.w_show
    assert merged.single_race_objective_or_hit_weight == pytest.approx(0.5)
    assert merged.ev_threshold_win >= base.ev_threshold_win + 5.0


def test_apply_tactical_policy_noop_for_standard() -> None:
    """standard は params を変更しないこと."""
    base = PortfolioParams(w_win=0.42)
    merged = apply_tactical_policy_to_portfolio_params(params=base, pro_race_tactic="standard")
    assert merged.w_win == pytest.approx(0.42)
