"""L4 PG-L4-7c 別券種 MILP v7 goals の単体テスト."""

from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_defensive_milp_v7_goals import (
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    g_corr_pair_met,
    score_l4_defensive_milp_v7_full_window,
)


def test_v7_hard_requires_focus_overlap_and_2026_ytd() -> None:
    """利益最大 overlap または 2026 YTD 未達なら hard 大負値とする."""
    base_kwargs = {
        "defensive_purchase_rate": 0.08,
        "defensive_roi_pct_overall": G_ROI_MIN_PCT + 1.0,
        "defensive_roi_pct_year_2025": G_YEAR_MIN_PCT + 1.0,
        "defensive_roi_pct_year_2026_ytd": G_YEAR_MIN_PCT + 1.0,
        "return_correlation_vs_standard": 0.02,
        "overlap_pct_of_defensive_vs_standard": 0.02,
        "return_correlation_vs_focus": 0.05,
    }
    high_overlap = score_l4_defensive_milp_v7_full_window(
        overlap_pct_of_defensive_vs_focus=0.65,
        scoring_mode="hard",
        **base_kwargs,
    )
    assert not high_overlap["g_corr_vs_focus_met"]
    assert high_overlap["score"] < HARD_BAND_FAIL_SCORE

    pass_all = score_l4_defensive_milp_v7_full_window(
        overlap_pct_of_defensive_vs_focus=0.10,
        scoring_mode="hard",
        **base_kwargs,
    )
    assert pass_all["g_corr_met"]
    assert pass_all["g_year_met"]
    assert pass_all["score"] > HARD_BAND_FAIL_SCORE


def test_g_corr_pair_ignores_missing_focus_correlation() -> None:
    """相関が null のとき overlap のみで G-CORR 判定する."""
    assert g_corr_pair_met(
        return_correlation=None,
        overlap_pct_of_defensive=0.10,
    )
    assert not g_corr_pair_met(
        return_correlation=None,
        overlap_pct_of_defensive=0.50,
    )
