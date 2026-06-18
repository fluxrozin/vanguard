"""L4 Phase 3 PG-L4-7c: 別券種 MILP Tier S 採点 (G-YEAR 全スライス · G-CORR 全ペア)."""

from __future__ import annotations

from typing import Literal, TypedDict

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    CORR_THRESHOLD,
    G_BAND_BONUS,
    G_BAND_PENALTY_SCALE,
    OVERLAP_THRESHOLD,
    ROI_TARGET_PCT,
)
from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_tier_s_goals import describe_l4_tier_s_scoring

ScoringMode = Literal["soft", "hard"]
DEFAULT_SCORING_MODE: ScoringMode = "hard"

L4_DEFENSIVE_MILP_V7_LANE_ID = "PG-L4-7c"
L4_DEFENSIVE_MILP_V7_SEARCH_SPACE_VERSION = "l4_defensive_milp_v7"
L4_DEFENSIVE_MILP_V7_PARENT_LANE = "PG-L4-7"

G_ROI_MIN_PCT = ROI_TARGET_PCT
G_YEAR_MIN_PCT = 100.0
FPA009_DEFENSIVE_YEAR_2025_BASELINE_PCT = 77.0
FPA009_IMPROVEMENT_TARGET_PT = 3.0
L4_DEFENSIVE_PR_BAND: tuple[float, float] = (0.05, 0.12)
LEGACY_COPY_PENALTY_SCALE = 1.5
FOCUS_OVERLAP_PENALTY_SCALE = 30.0


class L4DefensiveMilpV7ScoreDetail(TypedDict):
    """PG-L4-7c trial のスコア内訳."""

    score: float
    defensive_purchase_rate: float
    defensive_roi_pct_overall: float
    defensive_roi_pct_year_2025: float
    defensive_roi_pct_year_2026_ytd: float
    return_correlation_vs_standard: float
    overlap_pct_of_defensive_vs_standard: float
    return_correlation_vs_focus: float | None
    overlap_pct_of_defensive_vs_focus: float
    g_roi_met: bool
    g_year_2025_met: bool
    g_year_2026_met: bool
    g_year_met: bool
    g_corr_vs_standard_met: bool
    g_corr_vs_focus_met: bool
    g_corr_met: bool
    fpa009_non_inferior_met: bool
    fpa009_improvement_pt: float
    scoring_mode: ScoringMode
    roi_below_penalty: float
    g_year_penalty: float
    g_corr_penalty: float
    pr_band_penalty: float
    pr_band_bonus: float
    legacy_copy_penalty: float
    pr_component: float
    year_bonus: float


def g_corr_pair_met(
    *,
    return_correlation: float | None,
    overlap_pct_of_defensive: float | None,
    corr_threshold: float = CORR_THRESHOLD,
    overlap_threshold: float = OVERLAP_THRESHOLD,
) -> bool:
    """1 参照系との相関 · 重複が G-CORR 閾値内か."""
    abs_corr = abs(float(return_correlation)) if return_correlation is not None else 0.0
    if return_correlation is not None and abs_corr >= corr_threshold:
        return False
    overlap_val = float(overlap_pct_of_defensive) if overlap_pct_of_defensive is not None else 1.0
    return overlap_val < overlap_threshold


def g_year_slice_met(roi_pct: float, *, min_pct: float = G_YEAR_MIN_PCT) -> bool:
    """1 年次スライスの回収が G-YEAR 下限を満たすか."""
    return roi_pct >= min_pct


def defensive_pr_band_penalty(purchase_rate: float) -> tuple[float, float]:
    """L4 別券種参照帯 (5-12%) からの (penalty, bonus) を返す."""
    low, high = L4_DEFENSIVE_PR_BAND
    if low <= purchase_rate <= high:
        return 0.0, G_BAND_BONUS
    if purchase_rate < low:
        return (low - purchase_rate) * G_BAND_PENALTY_SCALE, 0.0
    return (purchase_rate - high) * G_BAND_PENALTY_SCALE, 0.0


def score_l4_defensive_milp_v7_full_window(
    *,
    defensive_purchase_rate: float,
    defensive_roi_pct_overall: float,
    defensive_roi_pct_year_2025: float,
    defensive_roi_pct_year_2026_ytd: float,
    return_correlation_vs_standard: float | None,
    overlap_pct_of_defensive_vs_standard: float | None,
    return_correlation_vs_focus: float | None,
    overlap_pct_of_defensive_vs_focus: float | None,
    legacy_copy_penalty_raw: float = 0.0,
    fpa009_baseline_2025_pct: float = FPA009_DEFENSIVE_YEAR_2025_BASELINE_PCT,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> L4DefensiveMilpV7ScoreDetail:
    """Tier S 採点共通化に沿い別券種 MILP trial を評価する."""
    roi_below = max(0.0, G_ROI_MIN_PCT - defensive_roi_pct_overall)
    g_year_2025_gap = max(0.0, G_YEAR_MIN_PCT - defensive_roi_pct_year_2025)
    g_year_2026_gap = max(0.0, G_YEAR_MIN_PCT - defensive_roi_pct_year_2026_ytd)

    corr_std_met = g_corr_pair_met(
        return_correlation=return_correlation_vs_standard,
        overlap_pct_of_defensive=overlap_pct_of_defensive_vs_standard,
    )
    corr_foc_met = g_corr_pair_met(
        return_correlation=return_correlation_vs_focus,
        overlap_pct_of_defensive=overlap_pct_of_defensive_vs_focus,
    )

    abs_corr_std = abs(float(return_correlation_vs_standard)) if return_correlation_vs_standard is not None else 0.0
    overlap_std = (
        float(overlap_pct_of_defensive_vs_standard) if overlap_pct_of_defensive_vs_standard is not None else 1.0
    )
    overlap_foc = float(overlap_pct_of_defensive_vs_focus) if overlap_pct_of_defensive_vs_focus is not None else 1.0
    corr_foc_excess = (
        max(0.0, abs(float(return_correlation_vs_focus)) - CORR_THRESHOLD)
        if return_correlation_vs_focus is not None
        else 0.0
    )

    roi_below_penalty = roi_below * 4.0
    g_year_penalty = (g_year_2025_gap + g_year_2026_gap) * 6.0
    g_corr_penalty = (
        max(0.0, abs_corr_std - CORR_THRESHOLD) * 40.0
        + max(0.0, overlap_std - OVERLAP_THRESHOLD) * 20.0
        + corr_foc_excess * 40.0
        + max(0.0, overlap_foc - OVERLAP_THRESHOLD) * FOCUS_OVERLAP_PENALTY_SCALE
    )
    legacy_copy_penalty = legacy_copy_penalty_raw * LEGACY_COPY_PENALTY_SCALE
    hard_fail_penalty = roi_below_penalty + g_year_penalty + g_corr_penalty + legacy_copy_penalty

    roi_met = defensive_roi_pct_overall >= G_ROI_MIN_PCT
    year_2025_met = g_year_slice_met(defensive_roi_pct_year_2025)
    year_2026_met = g_year_slice_met(defensive_roi_pct_year_2026_ytd)
    year_met = year_2025_met and year_2026_met
    corr_met = corr_std_met and corr_foc_met
    fpa009_improvement_pt = defensive_roi_pct_year_2025 - fpa009_baseline_2025_pct
    fpa009_non_inferior = defensive_roi_pct_year_2025 >= fpa009_baseline_2025_pct

    hard_pass = roi_met and year_met and corr_met
    pr_component = defensive_purchase_rate * 100.0
    year_bonus = max(0.0, fpa009_improvement_pt - FPA009_IMPROVEMENT_TARGET_PT) * 0.5
    pr_band_penalty, pr_band_bonus = defensive_pr_band_penalty(defensive_purchase_rate)

    if scoring_mode == "hard" and not hard_pass:
        score = HARD_BAND_FAIL_SCORE - hard_fail_penalty
    elif scoring_mode == "soft":
        score = pr_component + year_bonus + pr_band_bonus - pr_band_penalty - hard_fail_penalty
    else:
        score = pr_component + year_bonus + pr_band_bonus - pr_band_penalty

    return L4DefensiveMilpV7ScoreDetail(
        score=score,
        defensive_purchase_rate=defensive_purchase_rate,
        defensive_roi_pct_overall=defensive_roi_pct_overall,
        defensive_roi_pct_year_2025=defensive_roi_pct_year_2025,
        defensive_roi_pct_year_2026_ytd=defensive_roi_pct_year_2026_ytd,
        return_correlation_vs_standard=abs_corr_std if return_correlation_vs_standard is not None else 0.0,
        overlap_pct_of_defensive_vs_standard=overlap_std,
        return_correlation_vs_focus=return_correlation_vs_focus,
        overlap_pct_of_defensive_vs_focus=overlap_foc,
        g_roi_met=roi_met,
        g_year_2025_met=year_2025_met,
        g_year_2026_met=year_2026_met,
        g_year_met=year_met,
        g_corr_vs_standard_met=corr_std_met,
        g_corr_vs_focus_met=corr_foc_met,
        g_corr_met=corr_met,
        fpa009_non_inferior_met=fpa009_non_inferior,
        fpa009_improvement_pt=fpa009_improvement_pt,
        scoring_mode=scoring_mode,
        roi_below_penalty=roi_below_penalty,
        g_year_penalty=g_year_penalty,
        g_corr_penalty=g_corr_penalty,
        pr_band_penalty=pr_band_penalty,
        pr_band_bonus=pr_band_bonus,
        legacy_copy_penalty=legacy_copy_penalty,
        pr_component=pr_component,
        year_bonus=year_bonus,
    )


def describe_l4_defensive_milp_v7_lane() -> dict[str, object]:
    """PG-L4-7c lane メタデータ."""
    tier_s = describe_l4_tier_s_scoring()
    return {
        "lane_id": L4_DEFENSIVE_MILP_V7_LANE_ID,
        "parent_lane": L4_DEFENSIVE_MILP_V7_PARENT_LANE,
        "search_space_version": L4_DEFENSIVE_MILP_V7_SEARCH_SPACE_VERSION,
        "warm_start_reference": "PG-7 decouple trial #17",
        "fixed_presets": "PG-L4-1 #56 standard · PG-L4-2 #16 focus (L4 MILP cache)",
        "objective": "maximize_defensive_pr_with_tier_s_aligned_hard",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "g_year_slices": ["year_2025", "year_2026_ytd"],
        "g_corr_pairs": ["defensive_vs_standard", "defensive_vs_focus"],
        "g_corr_corr_threshold": CORR_THRESHOLD,
        "g_corr_overlap_threshold": OVERLAP_THRESHOLD,
        "defensive_pr_reference_band": list(L4_DEFENSIVE_PR_BAND),
        "tier_s_scoring": tier_s,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961_required",
        "note": ("Tier S 一括狙い · 別券種 MILP のみ · 利益最大との overlap hard · 本番 TOML 自動反映禁止"),
    }
