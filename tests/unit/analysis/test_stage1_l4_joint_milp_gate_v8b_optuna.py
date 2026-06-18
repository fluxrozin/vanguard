"""PG-L4-8b 標準 MILP x ゲート Optuna の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_joint_milp_gate_v8b_goals import describe_l4_joint_milp_gate_v8b_lane
from vanguard.analysis.stage1_l4_joint_milp_gate_v8b_optuna import (
    format_joint_milp_gate_v8b_command,
    joint_v8b_warm_start_trial_params,
    load_joint_v8a_fixed_focus_knobs,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import gate_configs_from_bundle_trial_params


def test_format_joint_milp_gate_v8b_command() -> None:
    """再現コマンドに task 名が含まれること."""
    cmd = format_joint_milp_gate_v8b_command()
    assert "analysis:stage1-l4-joint-milp-gate-v8b-optuna" in cmd


def test_describe_lane_includes_escalation() -> None:
    """lane メタデータに 8a エスカレーションが含まれること."""
    lane = describe_l4_joint_milp_gate_v8b_lane()
    assert lane["lane_id"] == "PG-L4-8b"
    assert lane["escalation_from"] == "PG-L4-8a tier_s 0/80"


def test_load_v8a_focus_and_warm_start_merge(tmp_path: Path) -> None:
    """8a JSON から focus 固定と warm-start 合成ができること."""
    v8a_payload = {
        "best_trial": {
            "number": 0,
            "params": {
                "foc_min_eri_extra": 0.2,
                "standard_apply_mode": "global",
                "focus_apply_mode": "global",
                "defensive_apply_mode": "global",
            },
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
    v8a_path = tmp_path / "v8a.json"
    std_path = tmp_path / "std.json"
    v8a_path.write_text(json.dumps(v8a_payload), encoding="utf-8")
    std_path.write_text(json.dumps(std_payload), encoding="utf-8")

    knobs = load_joint_v8a_fixed_focus_knobs(v8a_path)
    assert knobs.focus_min_eri_extra == 0.2

    params = joint_v8b_warm_start_trial_params(
        v8a_json=v8a_path,
        standard_optuna_json=std_path,
        standard_trial=56,
    )
    assert params["vol_selector_mode"] == "milp"
    assert params["foc_min_eri_extra"] == 0.2
    configs = gate_configs_from_bundle_trial_params(params)
    assert len(configs) == 3
