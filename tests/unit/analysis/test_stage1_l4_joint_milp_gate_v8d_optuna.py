"""PG-L4-8d 完全 joint Optuna の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_joint_milp_gate_v8d_goals import describe_l4_joint_milp_gate_v8d_lane
from vanguard.analysis.stage1_l4_joint_milp_gate_v8d_optuna import (
    format_joint_milp_gate_v8d_command,
    joint_v8d_warm_start_trial_params,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import gate_configs_from_bundle_trial_params


def test_format_joint_milp_gate_v8d_command() -> None:
    """再現コマンドに task 名が含まれること."""
    cmd = format_joint_milp_gate_v8d_command()
    assert "analysis:stage1-l4-joint-milp-gate-v8d-optuna" in cmd


def test_describe_lane_full_joint() -> None:
    """lane メタデータに完全 joint が含まれること."""
    lane = describe_l4_joint_milp_gate_v8d_lane()
    assert lane["lane_id"] == "PG-L4-8d"
    assert "standard_volume_v2" in lane["study_shape"]


def test_joint_v8d_warm_start_merges_all_milp_and_gates(tmp_path: Path) -> None:
    """8d warm-start が 3 系 MILP と gate 束 params を合成できること."""
    focus_payload = {
        "trial_summaries": [
            {
                "trial": 69,
                "focus_throttle_knobs": {
                    "focus_min_eri_extra": 0.2,
                    "focus_race_gates": {
                        "min_total_expected_profit_jpy": 0,
                        "gate_min_profit_p10_jpy": -1000000.0,
                        "gate_max_concentration_share": 0.5,
                        "gate_min_ticket_count": 1,
                        "min_distinct_horses": 2,
                    },
                    "focus_portfolio_levers": {
                        "normalize_budget_jpy": 2000,
                        "single_race_max_tickets_total": 5,
                        "ev_threshold_bump": 0.04,
                        "bet_type_profile": "win_heavy",
                    },
                },
            }
        ]
    }
    gate_payload = {
        "trial_summaries": [
            {
                "trial": 21,
                "params": {
                    "standard_apply_mode": "global",
                    "focus_apply_mode": "global",
                    "defensive_apply_mode": "global",
                },
            }
        ],
    }
    std_payload = {
        "trial_summaries": [
            {
                "trial": 56,
                "volume_v2_knobs": {
                    "doctrine_mode": "doctrine_volume_override",
                    "objective_mode": "max_expected_profit",
                    "wide_post_policy": "keep_all",
                    "selector_mode": "milp",
                    "min_eri_delta": -0.1,
                    "max_tickets_total": 20,
                    "ev_threshold_relief": 0.0,
                    "or_hit_weight": 0.0,
                    "ticket_count_weight": 0.0,
                    "race_gates": {
                        "min_total_expected_profit_jpy": 0,
                        "gate_min_profit_p10_jpy": -1000000.0,
                        "gate_max_concentration_share": 1.0,
                        "gate_min_ticket_count": 1,
                        "min_distinct_horses": 1,
                    },
                    "portfolio_levers": {
                        "normalize_budget_jpy": 2000,
                        "single_race_max_tickets_total": 20,
                        "ev_threshold_bump": 0.0,
                        "bet_type_profile": "default",
                    },
                },
            }
        ]
    }
    pg7_payload = {
        "trial_summaries": [
            {
                "trial": 17,
                "knobs": {
                    "milp_base": "gamble_sparse",
                    "wide_policy": "orthogonal_profile",
                    "selector_mode": "milp",
                    "min_expected_return_index": 1.08,
                    "max_tickets_total": 3,
                    "min_odds_wide": 4.0,
                    "gamble_min_eri_extra": 0.1,
                    "or_hit_weight": 0.0,
                    "race_gates": {
                        "min_total_expected_profit_jpy": 0,
                        "gate_min_profit_p10_jpy": -1000000.0,
                        "gate_max_concentration_share": 0.65,
                        "gate_min_ticket_count": 1,
                        "min_distinct_horses": 2,
                    },
                    "portfolio_levers": {
                        "normalize_budget_jpy": 2000,
                        "single_race_max_tickets_total": 3,
                        "ev_threshold_bump": 0.0,
                        "bet_type_profile": "default",
                    },
                },
            }
        ]
    }
    focus_path = tmp_path / "focus.json"
    gate_path = tmp_path / "gate.json"
    std_path = tmp_path / "std.json"
    pg7_path = tmp_path / "pg7.json"
    focus_path.write_text(json.dumps(focus_payload), encoding="utf-8")
    gate_path.write_text(json.dumps(gate_payload), encoding="utf-8")
    std_path.write_text(json.dumps(std_payload), encoding="utf-8")
    pg7_path.write_text(json.dumps(pg7_payload), encoding="utf-8")

    params = joint_v8d_warm_start_trial_params(
        focus_v7_json=focus_path,
        focus_trial=69,
        gate7d_json=gate_path,
        gate_trial=21,
        standard_optuna_json=std_path,
        standard_trial=56,
        pg7_optuna_json=pg7_path,
        defensive_trial=17,
    )
    assert params["vol_selector_mode"] == "milp"
    assert params["def_selector_mode"] == "milp"
    assert params["foc_min_eri_extra"] == 0.2
    configs = gate_configs_from_bundle_trial_params(params)
    assert len(configs) == 3
