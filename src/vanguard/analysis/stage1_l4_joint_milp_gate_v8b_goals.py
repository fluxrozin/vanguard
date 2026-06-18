"""L4 Phase 4 PG-L4-8b: 標準 MILP 追加 + joint ゲート束 Tier S 採点."""

from __future__ import annotations

from typing import Any

from vanguard.analysis.stage1_l4_postpurchase_gate_v7_goals import (
    DEFAULT_SCORING_MODE,
    L4PostpurchaseGateV7ScoreDetail,
    ScoringMode,
    score_l4_postpurchase_gate_v7_bundle,
)
from vanguard.analysis.stage1_l4_tier_s_goals import describe_l4_tier_s_scoring

L4_JOINT_MILP_GATE_V8B_LANE_ID = "PG-L4-8b"
L4_JOINT_MILP_GATE_V8B_PARENT_LANE = "PG-L4-8"
L4_JOINT_MILP_GATE_V8B_SEARCH_SPACE_VERSION = "l4_joint_milp_gate_v8b"


def describe_l4_joint_milp_gate_v8b_lane() -> dict[str, Any]:
    """PG-L4-8b lane メタデータ."""
    tier_s = describe_l4_tier_s_scoring()
    return {
        "lane_id": L4_JOINT_MILP_GATE_V8B_LANE_ID,
        "parent_lane": L4_JOINT_MILP_GATE_V8B_PARENT_LANE,
        "search_space_version": L4_JOINT_MILP_GATE_V8B_SEARCH_SPACE_VERSION,
        "study_shape": "standard_volume_v2 + joint_3_preset_gate_bundle",
        "fixed_milp": "focus 8a best · defensive #17 (L4 cache)",
        "variable_milp": "standard volume_v2 knobs (PG-L4-7a 型)",
        "variable_gates": "standard · focus · defensive postpurchase gates (PG-L4-7d 型)",
        "warm_start_reference": "PG-L4-8a best trial + standard #56 volume",
        "escalation_from": "PG-L4-8a tier_s 0/80",
        "objective": "maximize_tier_s_aligned_joint_score",
        "tier_s_scoring": tier_s,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961",
        "note": "Phase 4 · 標準 MILP エスカレーション · 本番 TOML 自動反映禁止",
    }


__all__ = [
    "DEFAULT_SCORING_MODE",
    "L4_JOINT_MILP_GATE_V8B_LANE_ID",
    "L4_JOINT_MILP_GATE_V8B_PARENT_LANE",
    "L4_JOINT_MILP_GATE_V8B_SEARCH_SPACE_VERSION",
    "L4PostpurchaseGateV7ScoreDetail",
    "ScoringMode",
    "describe_l4_joint_milp_gate_v8b_lane",
    "score_l4_postpurchase_gate_v7_bundle",
]
