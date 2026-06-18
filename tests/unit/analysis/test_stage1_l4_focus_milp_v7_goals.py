"""L4 PG-L4-7b 利益最大 MILP v7 goals の単体テスト."""

from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_focus_milp_v7_goals import (
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    score_l4_focus_milp_v7_full_window,
)


def test_v7_hard_requires_2025_year() -> None:
    """2025 通年未達なら hard 大負値とする."""
    below_2025 = score_l4_focus_milp_v7_full_window(
        focus_purchase_rate=0.25,
        focus_roi_pct_overall=G_ROI_MIN_PCT + 1.0,
        focus_roi_pct_year_2025=99.0,
        scoring_mode="hard",
    )
    assert below_2025["g_roi_met"]
    assert not below_2025["g_year_2025_met"]
    assert not below_2025["g_year_met"]
    assert below_2025["score"] < HARD_BAND_FAIL_SCORE


def test_v7_hard_pass_uses_purchase_rate() -> None:
    """hard パス時は参戦率で順位付けされること."""
    base = {
        "focus_roi_pct_overall": G_ROI_MIN_PCT + 1.0,
        "focus_roi_pct_year_2025": G_YEAR_MIN_PCT + 2.0,
    }
    high = score_l4_focus_milp_v7_full_window(focus_purchase_rate=0.28, scoring_mode="hard", **base)
    low = score_l4_focus_milp_v7_full_window(focus_purchase_rate=0.22, scoring_mode="hard", **base)
    assert high["g_year_met"]
    assert high["g_roi_met"]
    assert high["score"] > low["score"]
