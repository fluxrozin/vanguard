"""L4 Phase 2 PG-L4-3: 別券種 MILP 再設計の採用ゴールとスコアリング."""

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

ScoringMode = Literal["soft", "hard"]
DEFAULT_SCORING_MODE: ScoringMode = "hard"

L4_DEFENSIVE_MILP_LANE_ID = "PG-L4-3"
L4_DEFENSIVE_MILP_SEARCH_SPACE_VERSION = "l4_defensive_milp_v1"

G_ROI_MIN_PCT = ROI_TARGET_PCT
G_YEAR_MIN_PCT = 100.0
FPA009_DEFENSIVE_YEAR_2025_BASELINE_PCT = 77.0
FPA009_IMPROVEMENT_TARGET_PT = 3.0
L4_DEFENSIVE_PR_BAND: tuple[float, float] = (0.05, 0.12)
LEGACY_COPY_PENALTY_SCALE = 1.5


class L4DefensiveMilpScoreDetail(TypedDict):
    """L4 別券種 MILP trial のスコア内訳."""

    score: float
    defensive_purchase_rate: float
    defensive_roi_pct_overall: float
    defensive_roi_pct_year_2025: float
    return_correlation_vs_standard: float
    overlap_pct_of_defensive: float
    g_roi_met: bool
    g_year_met: bool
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


def g_corr_met(
    *,
    return_correlation: float | None,
    overlap_pct_of_defensive: float | None,
    corr_threshold: float = CORR_THRESHOLD,
    overlap_threshold: float = OVERLAP_THRESHOLD,
) -> bool:
    """標準との相関 · 重複が G-CORR 閾値内か."""
    abs_corr = abs(float(return_correlation)) if return_correlation is not None else 1.0
    overlap_val = float(overlap_pct_of_defensive) if overlap_pct_of_defensive is not None else 1.0
    return abs_corr < corr_threshold and overlap_val < overlap_threshold


def g_year_met(year_2025_roi_pct: float, *, min_pct: float = G_YEAR_MIN_PCT) -> bool:
    """2025 通年回収が G-YEAR 下限を満たすか."""
    return year_2025_roi_pct >= min_pct


def defensive_pr_band_penalty(purchase_rate: float) -> tuple[float, float]:
    """L4 別券種参照帯 (5-12%) からの (penalty, bonus) を返す."""
    low, high = L4_DEFENSIVE_PR_BAND
    if low <= purchase_rate <= high:
        return 0.0, G_BAND_BONUS
    if purchase_rate < low:
        return (low - purchase_rate) * G_BAND_PENALTY_SCALE, 0.0
    return (purchase_rate - high) * G_BAND_PENALTY_SCALE, 0.0


def score_l4_defensive_milp_full_window(
    *,
    defensive_purchase_rate: float,
    defensive_roi_pct_overall: float,
    defensive_roi_pct_year_2025: float,
    return_correlation_vs_standard: float | None,
    overlap_pct_of_defensive: float | None,
    legacy_copy_penalty_raw: float = 0.0,
    fpa009_baseline_2025_pct: float = FPA009_DEFENSIVE_YEAR_2025_BASELINE_PCT,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> L4DefensiveMilpScoreDetail:
    """G-ROI · G-YEAR · G-CORR hard 下で参戦率を最大化する."""
    roi_below = max(0.0, G_ROI_MIN_PCT - defensive_roi_pct_overall)
    g_year_gap = max(0.0, G_YEAR_MIN_PCT - defensive_roi_pct_year_2025)
    abs_corr = abs(float(return_correlation_vs_standard)) if return_correlation_vs_standard is not None else 1.0
    overlap_val = float(overlap_pct_of_defensive) if overlap_pct_of_defensive is not None else 1.0
    corr_excess = max(0.0, abs_corr - CORR_THRESHOLD)
    overlap_excess = max(0.0, overlap_val - OVERLAP_THRESHOLD)

    roi_below_penalty = roi_below * 4.0
    g_year_penalty = g_year_gap * 6.0
    g_corr_penalty = corr_excess * 40.0 + overlap_excess * 20.0
    legacy_copy_penalty = legacy_copy_penalty_raw * LEGACY_COPY_PENALTY_SCALE
    hard_fail_penalty = roi_below_penalty + g_year_penalty + g_corr_penalty + legacy_copy_penalty

    roi_met = defensive_roi_pct_overall >= G_ROI_MIN_PCT
    year_met = g_year_met(defensive_roi_pct_year_2025)
    corr_met = g_corr_met(
        return_correlation=return_correlation_vs_standard,
        overlap_pct_of_defensive=overlap_pct_of_defensive,
    )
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

    return L4DefensiveMilpScoreDetail(
        score=score,
        defensive_purchase_rate=defensive_purchase_rate,
        defensive_roi_pct_overall=defensive_roi_pct_overall,
        defensive_roi_pct_year_2025=defensive_roi_pct_year_2025,
        return_correlation_vs_standard=abs_corr if return_correlation_vs_standard is not None else 1.0,
        overlap_pct_of_defensive=overlap_val,
        g_roi_met=roi_met,
        g_year_met=year_met,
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


def describe_l4_defensive_milp_lane() -> dict[str, object]:
    """計画書 · Optuna JSON 用 lane メタデータ."""
    return {
        "lane_id": L4_DEFENSIVE_MILP_LANE_ID,
        "search_space_version": L4_DEFENSIVE_MILP_SEARCH_SPACE_VERSION,
        "parent_lane": "L4 Phase 2",
        "warm_start_reference": "PG-7 decouple trial #17",
        "objective": "maximize_defensive_pr_with_g_roi_g_year_g_corr_hard",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "g_corr_corr_threshold": CORR_THRESHOLD,
        "g_corr_overlap_threshold": OVERLAP_THRESHOLD,
        "defensive_pr_reference_band": list(L4_DEFENSIVE_PR_BAND),
        "fpa009_baseline_year_2025_pct": FPA009_DEFENSIVE_YEAR_2025_BASELINE_PCT,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961_required",
        "note": ("別券種 MILP のみ再設計 · 標準 · 利益最大は固定キャッシュ · G-CORR 維持 · 本番 TOML 自動反映禁止"),
    }
