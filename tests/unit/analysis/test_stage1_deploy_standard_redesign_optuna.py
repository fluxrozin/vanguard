"""stage1_deploy_standard_redesign_optuna の単体テスト."""

from __future__ import annotations

from vanguard.analysis.stage1_deploy_standard_redesign_goals import (
    DEFAULT_SCORING_MODE,
    score_standard_redesign_full_window,
)
from vanguard.analysis.stage1_deploy_standard_redesign_optuna import (
    describe_standard_redesign_search_space,
    standard_identity_gate_trial_params,
)


def test_standard_identity_gate_params_only_standard_prefix() -> None:
    """identity ゲート params が standard のみであること."""
    params = standard_identity_gate_trial_params()
    assert "standard_halt_month_07" in params
    assert "focus_halt_month_07" not in params
    assert params["standard_exclude_odds_under_3"] is False


def test_describe_standard_redesign_search_space() -> None:
    """探索空間メタに PG-9 lane が含まれること."""
    space = describe_standard_redesign_search_space()
    assert space["lane"]["lane_id"] == "PG-9"
    assert space["roi_band_pct"] == [101.0, 105.0]
    assert space["lane"]["scoring_mode_default"] == DEFAULT_SCORING_MODE


def test_score_prefers_higher_pr_when_roi_in_band() -> None:
    """ROI 帯内では参戦率が高い方がスコアが高いこと."""
    high = score_standard_redesign_full_window(
        standard_purchase_rate=0.16,
        standard_roi_pct=103.0,
        pr_foc=0.31,
        pr_def=0.08,
    )
    low = score_standard_redesign_full_window(
        standard_purchase_rate=0.12,
        standard_roi_pct=103.0,
        pr_foc=0.31,
        pr_def=0.08,
    )
    assert high["score"] > low["score"]
    assert high["g_pr_product_order_met"] is True


def test_g_pr_relaxed_when_standard_above_focus() -> None:
    """標準参戦が利益最大を上回っても g_pr_product_order_met が true になること."""
    detail = score_standard_redesign_full_window(
        standard_purchase_rate=0.32,
        standard_roi_pct=102.0,
        pr_foc=0.28,
        pr_def=0.07,
    )
    assert detail["g_pr_product_order_met"] is True
