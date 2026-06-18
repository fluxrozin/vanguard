"""L4 Phase 4 PG-L4-8d: 3 系 MILP + joint ゲート束 Tier S 完全 joint 採点."""

from __future__ import annotations

from typing import Any

from vanguard.analysis.stage1_l4_postpurchase_gate_v7_goals import (
    DEFAULT_SCORING_MODE,
    L4PostpurchaseGateV7ScoreDetail,
    ScoringMode,
    score_l4_postpurchase_gate_v7_bundle,
)
from vanguard.analysis.stage1_l4_tier_s_goals import describe_l4_tier_s_scoring

L4_JOINT_MILP_GATE_V8D_LANE_ID = "PG-L4-8d"
L4_JOINT_MILP_GATE_V8D_PARENT_LANE = "PG-L4-8"
L4_JOINT_MILP_GATE_V8D_SEARCH_SPACE_VERSION = "l4_joint_milp_gate_v8d"


def describe_l4_joint_milp_gate_v8d_lane() -> dict[str, Any]:
    """PG-L4-8d lane メタデータ."""
    tier_s = describe_l4_tier_s_scoring()
    return {
        "lane_id": L4_JOINT_MILP_GATE_V8D_LANE_ID,
        "parent_lane": L4_JOINT_MILP_GATE_V8D_PARENT_LANE,
        "search_space_version": L4_JOINT_MILP_GATE_V8D_SEARCH_SPACE_VERSION,
        "study_shape": "standard_volume_v2 + focus_throttle + defensive_decouple + joint_3_preset_gate_bundle",
        "fixed_milp": "なし — 3 系 MILP すべて可変",
        "variable_milp": "standard volume_v2 · focus throttle · defensive decouple",
        "variable_gates": "standard · focus · defensive postpurchase gates (PG-L4-7d 型)",
        "warm_start_reference": "FPA016 hybrid #69 + 7d #21 + standard #56 + defensive #17",
        "escalation_from": "PG-L4-8a/b/c 分割エスカレーション tier_s 0/240",
        "objective": "maximize_tier_s_aligned_full_joint_score",
        "tier_s_scoring": tier_s,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961",
        "note": "Phase 4 · 完全 joint · 本番 TOML 自動反映禁止",
    }


__all__ = [
    "DEFAULT_SCORING_MODE",
    "L4_JOINT_MILP_GATE_V8D_LANE_ID",
    "L4_JOINT_MILP_GATE_V8D_PARENT_LANE",
    "L4_JOINT_MILP_GATE_V8D_SEARCH_SPACE_VERSION",
    "L4PostpurchaseGateV7ScoreDetail",
    "ScoringMode",
    "describe_l4_joint_milp_gate_v8d_lane",
    "score_l4_postpurchase_gate_v7_bundle",
]
