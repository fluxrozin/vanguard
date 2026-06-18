"""L4 PG-L4-3 別券種 MILP goals の単体テスト."""

from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_defensive_milp_goals import (
    FPA009_DEFENSIVE_YEAR_2025_BASELINE_PCT,
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    g_corr_met,
    score_l4_defensive_milp_full_window,
)


def test_g_corr_met_requires_low_corr_and_overlap() -> None:
    """相関 · 重複が閾値内なら G-CORR 達成とする."""
    assert g_corr_met(return_correlation=0.03, overlap_pct_of_defensive=0.02)
    assert not g_corr_met(return_correlation=0.5, overlap_pct_of_defensive=0.02)
    assert not g_corr_met(return_correlation=0.03, overlap_pct_of_defensive=0.5)


def test_hard_mode_requires_roi_year_and_corr() -> None:
    """hard モードで G-YEAR 未達なら大負値になること."""
    below_year = score_l4_defensive_milp_full_window(
        defensive_purchase_rate=0.08,
        defensive_roi_pct_overall=102.0,
        defensive_roi_pct_year_2025=FPA009_DEFENSIVE_YEAR_2025_BASELINE_PCT,
        return_correlation_vs_standard=0.03,
        overlap_pct_of_defensive=0.02,
        scoring_mode="hard",
    )
    assert below_year["g_corr_met"]
    assert below_year["g_roi_met"]
    assert not below_year["g_year_met"]
    assert below_year["score"] < HARD_BAND_FAIL_SCORE


def test_hard_mode_pass_uses_purchase_rate() -> None:
    """hard パス時は参戦率で順位付けされること."""
    common: dict[str, float] = {
        "defensive_roi_pct_overall": G_ROI_MIN_PCT + 1.0,
        "defensive_roi_pct_year_2025": G_YEAR_MIN_PCT + 1.0,
        "return_correlation_vs_standard": 0.02,
        "overlap_pct_of_defensive": 0.02,
    }
    high = score_l4_defensive_milp_full_window(
        defensive_purchase_rate=0.11,
        scoring_mode="hard",
        **common,
    )
    low = score_l4_defensive_milp_full_window(
        defensive_purchase_rate=0.06,
        scoring_mode="hard",
        **common,
    )
    assert high["g_corr_met"]
    assert high["score"] > low["score"]
