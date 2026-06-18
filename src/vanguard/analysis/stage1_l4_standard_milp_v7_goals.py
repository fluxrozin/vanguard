"""L4 Phase 3 PG-L4-7a: 標準 MILP Tier S 採点 (G-YEAR 全スライス · G-ROI)."""

from __future__ import annotations

from typing import Literal, TypedDict

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import ROI_TARGET_PCT
from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_tier_s_goals import describe_l4_tier_s_scoring

ScoringMode = Literal["soft", "hard"]
DEFAULT_SCORING_MODE: ScoringMode = "hard"

L4_STANDARD_MILP_V7_LANE_ID = "PG-L4-7a"
L4_STANDARD_MILP_V7_SEARCH_SPACE_VERSION = "l4_standard_milp_v7"
L4_STANDARD_MILP_V7_PARENT_LANE = "PG-L4-7"

G_ROI_MIN_PCT = ROI_TARGET_PCT
G_YEAR_MIN_PCT = 100.0
FPA009_STANDARD_YEAR_2025_BASELINE_PCT = 83.1
FPA009_IMPROVEMENT_TARGET_PT = 3.0


class L4StandardMilpV7ScoreDetail(TypedDict):
    """PG-L4-7a trial のスコア内訳."""

    score: float
    standard_purchase_rate: float
    standard_roi_pct_overall: float
    standard_roi_pct_year_2025: float
    standard_roi_pct_year_2026_ytd: float
    g_roi_met: bool
    g_year_2025_met: bool
    g_year_2026_met: bool
    g_year_met: bool
    fpa009_non_inferior_met: bool
    fpa009_improvement_pt: float
    scoring_mode: ScoringMode
    roi_below_penalty: float
    g_year_penalty: float


def g_year_slice_met(roi_pct: float, *, min_pct: float = G_YEAR_MIN_PCT) -> bool:
    """1 年次スライスの回収が G-YEAR 下限を満たすか."""
    return roi_pct >= min_pct


def score_l4_standard_milp_v7_full_window(
    *,
    standard_purchase_rate: float,
    standard_roi_pct_overall: float,
    standard_roi_pct_year_2025: float,
    standard_roi_pct_year_2026_ytd: float,
    fpa009_baseline_2025_pct: float = FPA009_STANDARD_YEAR_2025_BASELINE_PCT,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> L4StandardMilpV7ScoreDetail:
    """Tier S 採点共通化に沿い標準 MILP trial を評価する."""
    roi_below = max(0.0, G_ROI_MIN_PCT - standard_roi_pct_overall)
    g_year_2025_gap = max(0.0, G_YEAR_MIN_PCT - standard_roi_pct_year_2025)
    g_year_2026_gap = max(0.0, G_YEAR_MIN_PCT - standard_roi_pct_year_2026_ytd)

    roi_below_penalty = roi_below * 4.0
    g_year_penalty = (g_year_2025_gap + g_year_2026_gap) * 6.0
    hard_fail_penalty = roi_below_penalty + g_year_penalty

    roi_met = standard_roi_pct_overall >= G_ROI_MIN_PCT
    year_2025_met = g_year_slice_met(standard_roi_pct_year_2025)
    year_2026_met = g_year_slice_met(standard_roi_pct_year_2026_ytd)
    year_met = year_2025_met and year_2026_met
    fpa009_improvement_pt = standard_roi_pct_year_2025 - fpa009_baseline_2025_pct
    fpa009_non_inferior = standard_roi_pct_year_2025 >= fpa009_baseline_2025_pct

    hard_pass = roi_met and year_met
    pr_component = standard_purchase_rate * 100.0
    improvement_bonus = max(0.0, fpa009_improvement_pt - FPA009_IMPROVEMENT_TARGET_PT) * 0.5

    if scoring_mode == "hard" and not hard_pass:
        score = HARD_BAND_FAIL_SCORE - hard_fail_penalty
    elif scoring_mode == "soft":
        score = pr_component + improvement_bonus - hard_fail_penalty
    else:
        score = pr_component + improvement_bonus

    return L4StandardMilpV7ScoreDetail(
        score=score,
        standard_purchase_rate=standard_purchase_rate,
        standard_roi_pct_overall=standard_roi_pct_overall,
        standard_roi_pct_year_2025=standard_roi_pct_year_2025,
        standard_roi_pct_year_2026_ytd=standard_roi_pct_year_2026_ytd,
        g_roi_met=roi_met,
        g_year_2025_met=year_2025_met,
        g_year_2026_met=year_2026_met,
        g_year_met=year_met,
        fpa009_non_inferior_met=fpa009_non_inferior,
        fpa009_improvement_pt=fpa009_improvement_pt,
        scoring_mode=scoring_mode,
        roi_below_penalty=roi_below_penalty,
        g_year_penalty=g_year_penalty,
    )


def describe_l4_standard_milp_v7_lane() -> dict[str, object]:
    """PG-L4-7a lane メタデータ."""
    tier_s = describe_l4_tier_s_scoring()
    return {
        "lane_id": L4_STANDARD_MILP_V7_LANE_ID,
        "parent_lane": L4_STANDARD_MILP_V7_PARENT_LANE,
        "search_space_version": L4_STANDARD_MILP_V7_SEARCH_SPACE_VERSION,
        "warm_start_reference": "PG-L4-1 trial #56",
        "fixed_presets": "PG-L4-2 #16 focus · PG-7 #17 defensive (L4 MILP cache)",
        "objective": "maximize_standard_pr_with_tier_s_g_year_hard",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "g_year_slices": ["year_2025", "year_2026_ytd"],
        "tier_s_scoring": tier_s,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961_required",
        "note": ("Tier S 一括狙い · 標準 MILP+ゲート · 2026 YTD hard · 本番 TOML 自動反映禁止"),
    }
