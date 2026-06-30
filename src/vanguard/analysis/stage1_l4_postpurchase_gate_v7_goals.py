"""L4 Phase 3 PG-L4-7d: 購入後ゲート束 Tier S 採点."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    ROI_TARGET_PCT,
    PresetGatedMetrics,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_tier_s_goals import (
    TierGoalAssessment,
    assess_tier_goals,
    describe_l4_tier_s_scoring,
    g_corr_pair_row_met,
)

ScoringMode = Literal["soft", "hard", "participation_first"]
DEFAULT_SCORING_MODE: ScoringMode = "hard"

L4_POSTPURCHASE_GATE_V7_LANE_ID = "PG-L4-7d"
L4_POSTPURCHASE_GATE_V7_SEARCH_SPACE_VERSION = "l4_postpurchase_gate_v7"
L4_POSTPURCHASE_GATE_V7_PARENT_LANE = "PG-L4-7"

G_ROI_MIN_PCT = ROI_TARGET_PCT
G_YEAR_MIN_PCT = 100.0
TIER_S_BONUS = 50.0
# PATB-1PR: standard ROI 100% 未満は参加率に関わらず大ペナルティ
PARTICIPATION_FIRST_STD_ROI_FAIL_MULT = 80.0
PARTICIPATION_FIRST_CORR_PENALTY_SCALE = 0.5
PARTICIPATION_FIRST_PR_ORDER_PENALTY_SCALE = 0.25


class L4PostpurchaseGateV7ScoreDetail(TypedDict):
    """PG-L4-7d ゲート束 trial のスコア内訳."""

    score: float
    adoption_tier: str
    g_roi: bool
    g_year: bool
    g_pr: bool
    g_corr: bool
    tier_s_pass: bool
    focus_purchase_rate: float
    standard_purchase_rate: float
    standard_overall_roi_pct: float | None
    min_overall_roi_pct: float
    scoring_mode: ScoringMode
    roi_below_penalty: float
    g_year_penalty: float
    g_corr_penalty: float
    g_pr_penalty: float


def _slice_gap(roi_pct: float | None, *, min_pct: float = G_YEAR_MIN_PCT) -> float:
    if roi_pct is None:
        return min_pct
    return max(0.0, min_pct - float(roi_pct))


def _year_penalty(metrics_by_preset: dict[PresetKey, PresetGatedMetrics]) -> float:
    total = 0.0
    for key in ("standard", "focus", "defensive"):
        metrics = metrics_by_preset[key]
        total += _slice_gap(metrics.recovery_pct("year_2025")) * 6.0
        total += _slice_gap(metrics.recovery_pct("year_2026_ytd")) * 6.0
    return total


def _roi_penalty(metrics_by_preset: dict[PresetKey, PresetGatedMetrics]) -> float:
    total = 0.0
    for key in ("standard", "focus", "defensive"):
        roi = metrics_by_preset[key].recovery_pct("overall")
        total += _slice_gap(roi, min_pct=G_ROI_MIN_PCT) * 4.0
    return total


def _corr_penalty(pairwise: list[dict[str, Any]]) -> float:
    total = 0.0
    for row in pairwise:
        if g_corr_pair_row_met(row):
            continue
        corr = row.get("return_correlation")
        if isinstance(corr, (int, float)):
            total += max(0.0, abs(float(corr)) - CORR_THRESHOLD) * 40.0
        ov_a = row.get("overlap_pct_of_a")
        if isinstance(ov_a, (int, float)):
            total += max(0.0, float(ov_a) - OVERLAP_THRESHOLD) * 20.0
    return total


def _pr_penalty(metrics_by_preset: dict[PresetKey, PresetGatedMetrics]) -> float:
    pr_foc = metrics_by_preset["focus"].purchase_rate
    pr_std = metrics_by_preset["standard"].purchase_rate
    pr_def = metrics_by_preset["defensive"].purchase_rate
    if pr_foc > pr_std > pr_def:
        return 0.0
    return 25.0


def score_l4_postpurchase_gate_v7_bundle(
    metrics_by_preset: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
    *,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> L4PostpurchaseGateV7ScoreDetail:
    """3 系ゲート束を Tier S 採点共通化で評価する."""
    assessment: TierGoalAssessment = assess_tier_goals(metrics_by_preset, pairwise)
    g_roi = assessment["g_roi"]
    g_year = assessment["g_year"]
    g_pr = assessment["g_pr"]
    g_corr = assessment["g_corr"]
    tier_s_pass = g_roi and g_year and g_pr and g_corr

    roi_below_penalty = _roi_penalty(metrics_by_preset)
    g_year_penalty = _year_penalty(metrics_by_preset)
    g_corr_penalty = _corr_penalty(pairwise)
    g_pr_penalty = _pr_penalty(metrics_by_preset)
    hard_fail_penalty = roi_below_penalty + g_year_penalty + g_corr_penalty + g_pr_penalty

    focus_pr = metrics_by_preset["focus"].purchase_rate
    std_pr = metrics_by_preset["standard"].purchase_rate
    std_roi_raw = metrics_by_preset["standard"].recovery_pct("overall")
    std_roi = float(std_roi_raw) if isinstance(std_roi_raw, (int, float)) else None
    overall_rois: list[float] = []
    for key in ("standard", "focus", "defensive"):
        roi = metrics_by_preset[key].recovery_pct("overall")
        if isinstance(roi, (int, float)):
            overall_rois.append(float(roi))
    min_overall = min(overall_rois) if overall_rois else 0.0
    pr_component = focus_pr * 100.0
    roi_floor_bonus = max(0.0, min_overall - G_ROI_MIN_PCT) * 0.25
    tier_bonus = TIER_S_BONUS if tier_s_pass else 0.0

    if scoring_mode == "participation_first":
        std_roi_penalty = _slice_gap(std_roi, min_pct=G_ROI_MIN_PCT) * PARTICIPATION_FIRST_STD_ROI_FAIL_MULT
        corr_scaled = g_corr_penalty * PARTICIPATION_FIRST_CORR_PENALTY_SCALE
        pr_order_scaled = g_pr_penalty * PARTICIPATION_FIRST_PR_ORDER_PENALTY_SCALE
        if std_roi is None or std_roi < G_ROI_MIN_PCT:
            score = HARD_BAND_FAIL_SCORE - std_roi_penalty - corr_scaled - pr_order_scaled
        else:
            score = std_pr * 100.0 - corr_scaled - pr_order_scaled
    elif scoring_mode == "hard" and not tier_s_pass:
        score = HARD_BAND_FAIL_SCORE - hard_fail_penalty
    elif scoring_mode == "soft":
        score = pr_component + roi_floor_bonus + tier_bonus - hard_fail_penalty
    else:
        score = pr_component + roi_floor_bonus + tier_bonus

    return L4PostpurchaseGateV7ScoreDetail(
        score=score,
        adoption_tier=assessment["adoption_tier"],
        g_roi=g_roi,
        g_year=g_year,
        g_pr=g_pr,
        g_corr=g_corr,
        tier_s_pass=tier_s_pass,
        focus_purchase_rate=focus_pr,
        standard_purchase_rate=std_pr,
        standard_overall_roi_pct=std_roi,
        min_overall_roi_pct=min_overall,
        scoring_mode=scoring_mode,
        roi_below_penalty=roi_below_penalty,
        g_year_penalty=g_year_penalty,
        g_corr_penalty=g_corr_penalty,
        g_pr_penalty=g_pr_penalty,
    )


def describe_l4_postpurchase_gate_v7_lane() -> dict[str, object]:
    """PG-L4-7d lane メタデータ."""
    tier_s = describe_l4_tier_s_scoring()
    return {
        "lane_id": L4_POSTPURCHASE_GATE_V7_LANE_ID,
        "parent_lane": L4_POSTPURCHASE_GATE_V7_PARENT_LANE,
        "search_space_version": L4_POSTPURCHASE_GATE_V7_SEARCH_SPACE_VERSION,
        "study_shape": "joint_3_preset_gate_bundle",
        "milp_input_default": "fpa015_l4_cache (#56/#16/#17)",
        "milp_input_optional": "focus69_v7 (#56/#69/#17)",
        "warm_start_reference": "PG-L4-4 FPA015 gates #4/#38/#49",
        "objective": "maximize_tier_s_aligned_gate_bundle_score",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "tier_s_scoring": tier_s,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961",
        "note": ("Tier S 一括狙い · 3 系ゲート同時探索 · 本番 TOML 自動反映禁止"),
    }
