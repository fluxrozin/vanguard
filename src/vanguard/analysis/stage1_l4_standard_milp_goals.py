"""L4 Phase 2 PG-L4-1: 標準 MILP 再設計の採用ゴールとスコアリング."""

from __future__ import annotations

from typing import Literal, TypedDict

from vanguard.analysis.stage1_deploy_standard_redesign_goals import (
    HARD_BAND_FAIL_SCORE,
    STANDARD_REDESIGN_ROI_MAX_PCT,
    STANDARD_REDESIGN_ROI_MIN_PCT,
    standard_redesign_roi_band_met,
)

ScoringMode = Literal["soft", "hard"]
DEFAULT_SCORING_MODE: ScoringMode = "hard"

L4_STANDARD_MILP_LANE_ID = "PG-L4-1"
L4_STANDARD_MILP_SEARCH_SPACE_VERSION = "l4_standard_milp_v1"

G_YEAR_MIN_PCT = 100.0
FPA009_STANDARD_YEAR_2025_BASELINE_PCT = 83.1
FPA009_IMPROVEMENT_TARGET_PT = 3.0


class L4StandardMilpScoreDetail(TypedDict):
    """L4 標準 MILP trial のスコア内訳."""

    score: float
    standard_purchase_rate: float
    standard_roi_pct_overall: float
    standard_roi_pct_year_2025: float
    roi_band_met: bool
    g_year_met: bool
    fpa009_non_inferior_met: bool
    fpa009_improvement_pt: float
    scoring_mode: ScoringMode
    roi_below_penalty: float
    roi_above_penalty: float
    g_year_penalty: float


def g_year_met(year_2025_roi_pct: float, *, min_pct: float = G_YEAR_MIN_PCT) -> bool:
    """2025 通年回収が G-YEAR 下限を満たすか."""
    return year_2025_roi_pct >= min_pct


def score_l4_standard_milp_full_window(
    *,
    standard_purchase_rate: float,
    standard_roi_pct_overall: float,
    standard_roi_pct_year_2025: float,
    fpa009_baseline_2025_pct: float = FPA009_STANDARD_YEAR_2025_BASELINE_PCT,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> L4StandardMilpScoreDetail:
    """全窓で参戦率を最大化し、G-BAND · G-YEAR hard を満たす trial を優先する."""
    roi_below = max(0.0, STANDARD_REDESIGN_ROI_MIN_PCT - standard_roi_pct_overall)
    roi_above = max(0.0, standard_roi_pct_overall - STANDARD_REDESIGN_ROI_MAX_PCT)
    g_year_gap = max(0.0, G_YEAR_MIN_PCT - standard_roi_pct_year_2025)

    roi_below_penalty = roi_below * 4.0
    roi_above_penalty = roi_above * 2.0
    g_year_penalty = g_year_gap * 6.0
    penalty = roi_below_penalty + roi_above_penalty + g_year_penalty

    band_met = standard_redesign_roi_band_met(standard_roi_pct_overall)
    year_met = g_year_met(standard_roi_pct_year_2025)
    fpa009_improvement_pt = standard_roi_pct_year_2025 - fpa009_baseline_2025_pct
    fpa009_non_inferior = standard_roi_pct_year_2025 >= fpa009_baseline_2025_pct

    hard_pass = band_met and year_met
    pr_component = standard_purchase_rate * 100.0
    improvement_bonus = max(0.0, fpa009_improvement_pt - FPA009_IMPROVEMENT_TARGET_PT) * 0.5
    score = (
        HARD_BAND_FAIL_SCORE - penalty
        if scoring_mode == "hard" and not hard_pass
        else pr_component + improvement_bonus - (penalty if scoring_mode == "soft" else 0.0)
    )

    return L4StandardMilpScoreDetail(
        score=score,
        standard_purchase_rate=standard_purchase_rate,
        standard_roi_pct_overall=standard_roi_pct_overall,
        standard_roi_pct_year_2025=standard_roi_pct_year_2025,
        roi_band_met=band_met,
        g_year_met=year_met,
        fpa009_non_inferior_met=fpa009_non_inferior,
        fpa009_improvement_pt=fpa009_improvement_pt,
        scoring_mode=scoring_mode,
        roi_below_penalty=roi_below_penalty,
        roi_above_penalty=roi_above_penalty,
        g_year_penalty=g_year_penalty,
    )


def describe_l4_standard_milp_lane() -> dict[str, object]:
    """計画書 · Optuna JSON 用 lane メタデータ."""
    return {
        "lane_id": L4_STANDARD_MILP_LANE_ID,
        "search_space_version": L4_STANDARD_MILP_SEARCH_SPACE_VERSION,
        "parent_lane": "L4 Phase 2",
        "warm_start_reference": "PG-9 fullwindow hard trial #7",
        "objective": "maximize_standard_purchase_rate_with_g_year_hard",
        "roi_band_pct": [STANDARD_REDESIGN_ROI_MIN_PCT, STANDARD_REDESIGN_ROI_MAX_PCT],
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "fpa009_baseline_year_2025_pct": FPA009_STANDARD_YEAR_2025_BASELINE_PCT,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961_required",
        "note": (
            "標準のみ再設計 · 利益最大 · 別券種は固定キャッシュ · "
            "G-BAND(101-105%) + G-YEAR(2025>=100%) hard · 本番 TOML 自動反映禁止"
        ),
    }
