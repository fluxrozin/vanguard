"""L4 PG-L4-7a 標準 MILP v7 goals の単体テスト."""

from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_standard_milp_v7_goals import (
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    score_l4_standard_milp_v7_full_window,
)


def test_v7_hard_requires_2026_ytd() -> None:
    """2026 YTD 未達なら hard 大負値とする."""
    below_2026 = score_l4_standard_milp_v7_full_window(
        standard_purchase_rate=0.14,
        standard_roi_pct_overall=G_ROI_MIN_PCT + 1.0,
        standard_roi_pct_year_2025=G_YEAR_MIN_PCT + 1.0,
        standard_roi_pct_year_2026_ytd=97.1,
        scoring_mode="hard",
    )
    assert below_2026["g_year_2025_met"]
    assert not below_2026["g_year_2026_met"]
    assert not below_2026["g_year_met"]
    assert below_2026["score"] < HARD_BAND_FAIL_SCORE


def test_v7_hard_pass_uses_purchase_rate() -> None:
    """hard パス時は参戦率で順位付けされること."""
    base = {
        "standard_roi_pct_overall": G_ROI_MIN_PCT + 1.0,
        "standard_roi_pct_year_2025": G_YEAR_MIN_PCT + 2.0,
        "standard_roi_pct_year_2026_ytd": G_YEAR_MIN_PCT + 1.0,
    }
    high = score_l4_standard_milp_v7_full_window(standard_purchase_rate=0.15, scoring_mode="hard", **base)
    low = score_l4_standard_milp_v7_full_window(standard_purchase_rate=0.12, scoring_mode="hard", **base)
    assert high["g_year_met"]
    assert high["g_roi_met"]
    assert high["score"] > low["score"]
