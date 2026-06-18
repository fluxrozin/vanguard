"""L4 Phase 3 PG-L4-7: Tier S 採点 — assign_adoption_tier と探索スコアの共通化."""

from __future__ import annotations

from typing import Any, TypedDict

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    ROI_TARGET_PCT,
    AdoptionTier,
    PresetGatedMetrics,
    assign_adoption_tier,
    g_pr_product_order,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey

L4_TIER_S_LANE_ID = "PG-L4-7"
L4_TIER_S_SCORING_VERSION = "l4_tier_s_v1"


class TierGoalAssessment(TypedDict):
    """3 系 gated metrics + pairwise から Tier 関連ゴールを評価した結果."""

    g_roi: bool
    g_year: bool
    g_pr: bool
    g_corr: bool
    adoption_tier: AdoptionTier


def roi_meets_target(roi_pct: float | None, *, target: float = ROI_TARGET_PCT) -> bool:
    """回収率が目標以上か."""
    return roi_pct is not None and roi_pct >= target


def g_year_preset_met(metrics: PresetGatedMetrics, *, min_pct: float = ROI_TARGET_PCT) -> bool:
    """2025 通年 · 2026 YTD の両方が G-YEAR 下限を満たすか (assign_adoption_tier 同型)."""
    return roi_meets_target(metrics.recovery_pct("year_2025"), target=min_pct) and roi_meets_target(
        metrics.recovery_pct("year_2026_ytd"),
        target=min_pct,
    )


def g_corr_pair_row_met(row: dict[str, Any]) -> bool:
    """1 ペアの I01/I02 が G-CORR 閾値内か (assign_adoption_tier 同型)."""
    corr = row.get("return_correlation")
    if isinstance(corr, (int, float)) and abs(float(corr)) >= CORR_THRESHOLD:
        return False
    ov_a = row.get("overlap_pct_of_a")
    return not (isinstance(ov_a, (int, float)) and float(ov_a) >= OVERLAP_THRESHOLD)


def g_corr_all_pairs_met(pairwise: list[dict[str, Any]]) -> bool:
    """全ペアが G-CORR を満たすか."""
    return all(g_corr_pair_row_met(row) for row in pairwise)


def assess_tier_goals(
    metrics_by_preset: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
) -> TierGoalAssessment:
    """§0.6 Tier 判定と同じ定義で G-ROI · G-YEAR · G-PR · G-CORR を評価する."""
    keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive")
    g_roi = all(roi_meets_target(metrics_by_preset[k].recovery_pct("overall")) for k in keys)
    g_year = all(g_year_preset_met(metrics_by_preset[k]) for k in keys)
    pr_std = metrics_by_preset["standard"].purchase_rate
    pr_foc = metrics_by_preset["focus"].purchase_rate
    pr_def = metrics_by_preset["defensive"].purchase_rate
    g_pr = g_pr_product_order(pr_foc, pr_std, pr_def)
    g_corr = g_corr_all_pairs_met(pairwise)
    tier = assign_adoption_tier(metrics_by_preset, pairwise)
    return TierGoalAssessment(
        g_roi=g_roi,
        g_year=g_year,
        g_pr=g_pr,
        g_corr=g_corr,
        adoption_tier=tier,
    )


def describe_l4_tier_s_scoring() -> dict[str, object]:
    """計画書 · Optuna JSON 用 Tier S 採点メタデータ."""
    return {
        "lane_id": L4_TIER_S_LANE_ID,
        "scoring_version": L4_TIER_S_SCORING_VERSION,
        "tier_s_requires": ["g_roi", "g_year", "g_pr", "g_corr"],
        "g_year_slices": ["year_2025", "year_2026_ytd"],
        "g_corr_thresholds": {
            "abs_return_correlation_max": CORR_THRESHOLD,
            "overlap_pct_of_a_max": OVERLAP_THRESHOLD,
        },
        "tier_assignment": "assign_adoption_tier (stage1_deploy_postpurchase_gate_optuna)",
        "note": "探索 hard と FPA 監査 Tier 判定の正本を一致させる",
    }
