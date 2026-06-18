"""PG-L4-8a joint MILP x ゲート Optuna の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_joint_milp_gate_v8_goals import describe_l4_joint_milp_gate_v8_lane
from vanguard.analysis.stage1_l4_joint_milp_gate_v8_optuna import (
    format_joint_milp_gate_v8_command,
    hybrid_warm_start_trial_params,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import gate_configs_from_bundle_trial_params


def test_format_joint_milp_gate_v8_command() -> None:
    """再現コマンドに task 名が含まれること."""
    cmd = format_joint_milp_gate_v8_command()
    assert "analysis:stage1-l4-joint-milp-gate-v8-optuna" in cmd


def test_describe_lane_includes_parent() -> None:
    """lane メタデータに PG-L4-8 親レーンが含まれること."""
    lane = describe_l4_joint_milp_gate_v8_lane()
    assert lane["lane_id"] == "PG-L4-8a"
    assert lane["parent_lane"] == "PG-L4-8"


def test_hybrid_warm_start_merges_focus_and_gate_params(tmp_path: Path) -> None:
    """ハイブリッド warm-start が focus MILP と gate 束の params を合成できること."""
    focus_payload = {
        "trial_summaries": [
            {
                "trial": 7,
                "focus_throttle_knobs": {
                    "focus_min_eri_extra": 0.2,
                    "focus_race_gates": {
                        "min_total_expected_profit_jpy": 5000,
                        "gate_min_profit_p10_jpy": -10000.0,
                        "gate_max_concentration_share": 0.5,
                        "gate_min_ticket_count": 2,
                        "min_distinct_horses": 2,
                    },
                    "focus_portfolio_levers": {
                        "normalize_budget_jpy": 2500,
                        "single_race_max_tickets_total": 4,
                        "ev_threshold_bump": 0.02,
                        "bet_type_profile": "default",
                    },
                },
            }
        ]
    }
    gate_payload = {
        "trial_summaries": [
            {
                "trial": 3,
                "params": {
                    "standard_exclude_odds_under_3": False,
                    "standard_apply_mode": "global",
                    "focus_exclude_odds_under_3": False,
                    "focus_apply_mode": "global",
                    "defensive_exclude_odds_under_3": False,
                    "defensive_apply_mode": "global",
                },
            }
        ],
    }
    focus_path = tmp_path / "focus_v7.json"
    gate_path = tmp_path / "gate7d.json"
    focus_path.write_text(json.dumps(focus_payload), encoding="utf-8")
    gate_path.write_text(json.dumps(gate_payload), encoding="utf-8")

    params = hybrid_warm_start_trial_params(
        focus_v7_json=focus_path,
        focus_trial=7,
        gate7d_json=gate_path,
        gate_trial=3,
    )
    assert params["foc_min_eri_extra"] == 0.2
    configs = gate_configs_from_bundle_trial_params(params)
    assert len(configs) == 3
