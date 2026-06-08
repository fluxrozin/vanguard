"""TacticalPolicy 戦術プリセット ③ 層接続の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.tactical_policy import (
    apply_standard_bt_doctrine_exclusions,
    apply_standard_bt_doctrine_policy,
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


def test_apply_tactical_policy_delegates_to_tactic_profile_for_diversify() -> None:
    """四戦術は TacticProfile 経路に委譲されること."""
    base = PortfolioParams(
        w_win=0.5,
        w_show=0.3,
        w_wide=0.2,
        single_race_objective_or_hit_weight=0.0,
    )
    merged = apply_tactical_policy_to_portfolio_params(params=base, pro_race_tactic="diversify")
    assert merged.w_win == 0.0
    assert merged.w_wide > merged.w_show
    assert merged.single_race_cover_pass_enabled is False


def test_apply_tactical_policy_noop_for_standard() -> None:
    """standard は params を変更しないこと."""
    base = PortfolioParams(w_win=0.42)
    merged = apply_tactical_policy_to_portfolio_params(params=base, pro_race_tactic="standard")
    assert merged.w_win == pytest.approx(0.42)


def test_apply_standard_bt_doctrine_excludes_trifecta_and_trio() -> None:
    """standard BT 用ドクトリンは三連系の ERI 閾値を excluded 相当で引き上げること."""
    base = PortfolioParams(
        ev_threshold_trifecta=1.03,
        ev_threshold_trio=1.05,
        ev_threshold_wide=1.10,
    )
    merged = apply_standard_bt_doctrine_policy(params=base)
    assert merged.ev_threshold_trifecta == pytest.approx(base.ev_threshold_trifecta + 5.0)
    assert merged.ev_threshold_trio == pytest.approx(base.ev_threshold_trio + 5.0)
    assert merged.ev_threshold_wide == pytest.approx(base.ev_threshold_wide)


def test_apply_standard_bt_doctrine_satellite_and_core() -> None:
    """Satellite は Core より厳しい ERI 加算、Core は複勝が最大重みであること."""
    base = PortfolioParams(
        ev_threshold_exacta=1.04,
        ev_threshold_quinella=1.06,
        ev_threshold_frame_quinella=1.08,
        ev_threshold_show=1.02,
        w_show=0.1,
        w_wide=0.1,
        w_win=0.8,
        single_race_objective_profit_sum_weight=1.0,
        single_race_objective_concentration_penalty_weight=0.05,
    )
    merged = apply_standard_bt_doctrine_policy(params=base)
    assert merged.ev_threshold_exacta == pytest.approx(base.ev_threshold_exacta + 0.20)
    assert merged.ev_threshold_quinella == pytest.approx(base.ev_threshold_quinella + 0.20)
    assert merged.ev_threshold_frame_quinella == pytest.approx(base.ev_threshold_frame_quinella + 0.02)
    assert merged.ev_threshold_show == pytest.approx(base.ev_threshold_show)
    assert merged.w_show > merged.w_wide
    assert merged.w_show > merged.w_win
    assert merged.w_wide == pytest.approx(merged.w_win)
    assert merged.single_race_objective_concentration_penalty_weight == pytest.approx(0.4)
    assert merged.single_race_objective_profit_sum_weight == pytest.approx(0.85)


def test_apply_standard_bt_doctrine_exclusions_alias() -> None:
    """後方互換エイリアスがフルポリシーと同一であること."""
    base = PortfolioParams(ev_threshold_trifecta=1.03)
    assert apply_standard_bt_doctrine_exclusions(params=base) == apply_standard_bt_doctrine_policy(params=base)
