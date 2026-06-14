"""stage1_deploy_standard_redesign_goals の単体テスト."""

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import g_pr_product_order
from vanguard.analysis.stage1_deploy_standard_redesign_goals import (
    HARD_BAND_FAIL_SCORE,
    STANDARD_REDESIGN_REQUIRE_G_PR_PRODUCT_ORDER,
    score_standard_redesign_full_window,
    standard_redesign_roi_band_met,
)


def test_standard_redesign_roi_band_met() -> None:
    assert standard_redesign_roi_band_met(103.0)
    assert not standard_redesign_roi_band_met(100.5)
    assert not standard_redesign_roi_band_met(105.5)


def test_score_standard_redesign_prefers_higher_pr_in_band() -> None:
    high = score_standard_redesign_full_window(standard_purchase_rate=0.16, standard_roi_pct=103.0)
    low = score_standard_redesign_full_window(standard_purchase_rate=0.12, standard_roi_pct=103.0)
    assert high["score"] > low["score"]
    assert high["roi_band_met"]


def test_score_standard_redesign_penalizes_roi_below_band() -> None:
    out = score_standard_redesign_full_window(
        standard_purchase_rate=0.20,
        standard_roi_pct=90.0,
        scoring_mode="soft",
    )
    assert out["score"] < 0.0
    assert not out["roi_band_met"]


def test_score_standard_redesign_hard_mode_rejects_out_of_band() -> None:
    """hard モードでは帯外 trial が大負値になること."""
    out = score_standard_redesign_full_window(
        standard_purchase_rate=0.20,
        standard_roi_pct=90.0,
        scoring_mode="hard",
    )
    assert out["score"] < HARD_BAND_FAIL_SCORE
    assert not out["roi_band_met"]
    assert out["scoring_mode"] == "hard"


def test_score_standard_redesign_hard_mode_in_band_uses_pr_only() -> None:
    """hard モードで帯内なら参戦率のみで順位付けされること."""
    high = score_standard_redesign_full_window(
        standard_purchase_rate=0.16,
        standard_roi_pct=103.0,
        scoring_mode="hard",
    )
    low = score_standard_redesign_full_window(
        standard_purchase_rate=0.12,
        standard_roi_pct=103.0,
        scoring_mode="hard",
    )
    assert high["score"] > low["score"]
    assert high["score"] == 16.0
    assert low["score"] == 12.0


def test_g_pr_product_order_relaxed_only_requires_standard_above_defensive() -> None:
    assert g_pr_product_order(0.20, 0.25, 0.08, require_focus_first=False)
    assert g_pr_product_order(0.30, 0.25, 0.08, require_focus_first=False)
    assert not g_pr_product_order(0.20, 0.25, 0.30, require_focus_first=False)


def test_standard_redesign_lane_does_not_require_g_pr() -> None:
    assert STANDARD_REDESIGN_REQUIRE_G_PR_PRODUCT_ORDER is False
