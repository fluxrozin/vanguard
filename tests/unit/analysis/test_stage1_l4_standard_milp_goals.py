"""L4 PG-L4-1 標準 MILP goals の単体テスト."""

from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_standard_milp_goals import (
    G_YEAR_MIN_PCT,
    g_year_met,
    score_l4_standard_milp_full_window,
)


def test_g_year_met_threshold() -> None:
    """G-YEAR 下限 100% の判定が正しいこと."""
    assert g_year_met(100.0)
    assert g_year_met(105.0)
    assert not g_year_met(99.9)


def test_hard_mode_requires_band_and_g_year() -> None:
    """hard モードで G-BAND のみ満たしても G-YEAR 未達なら大負値になること."""
    pg9_like = score_l4_standard_milp_full_window(
        standard_purchase_rate=0.13,
        standard_roi_pct_overall=101.9,
        standard_roi_pct_year_2025=83.1,
        scoring_mode="hard",
    )
    assert pg9_like["roi_band_met"]
    assert not pg9_like["g_year_met"]
    assert pg9_like["score"] < HARD_BAND_FAIL_SCORE


def test_hard_mode_pass_uses_purchase_rate() -> None:
    """hard パス時は参戦率で順位付けされること."""
    high = score_l4_standard_milp_full_window(
        standard_purchase_rate=0.16,
        standard_roi_pct_overall=103.0,
        standard_roi_pct_year_2025=G_YEAR_MIN_PCT + 1.0,
        scoring_mode="hard",
    )
    low = score_l4_standard_milp_full_window(
        standard_purchase_rate=0.12,
        standard_roi_pct_overall=103.0,
        standard_roi_pct_year_2025=G_YEAR_MIN_PCT + 1.0,
        scoring_mode="hard",
    )
    assert high["g_year_met"]
    assert high["score"] > low["score"]


def test_fpa009_non_inferior_flag() -> None:
    """FPA009 2025 ベースライン比較フラグが正しいこと."""
    below = score_l4_standard_milp_full_window(
        standard_purchase_rate=0.10,
        standard_roi_pct_overall=102.0,
        standard_roi_pct_year_2025=83.0,
        scoring_mode="soft",
    )
    above = score_l4_standard_milp_full_window(
        standard_purchase_rate=0.10,
        standard_roi_pct_overall=102.0,
        standard_roi_pct_year_2025=86.0,
        scoring_mode="soft",
    )
    assert not below["fpa009_non_inferior_met"]
    assert above["fpa009_non_inferior_met"]
