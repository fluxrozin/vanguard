"""PG-L4-8c 別券種 MILP x ゲート Optuna の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_joint_milp_gate_v8c_goals import describe_l4_joint_milp_gate_v8c_lane
from vanguard.analysis.stage1_l4_joint_milp_gate_v8c_optuna import (
    format_joint_milp_gate_v8c_command,
    joint_v8c_warm_start_trial_params,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import gate_configs_from_bundle_trial_params


def test_format_joint_milp_gate_v8c_command() -> None:
    """再現コマンドに task 名が含まれること."""
    cmd = format_joint_milp_gate_v8c_command()
    assert "analysis:stage1-l4-joint-milp-gate-v8c-optuna" in cmd


def test_describe_lane_includes_escalation() -> None:
    """lane メタデータに 8b エスカレーションが含まれること."""
    lane = describe_l4_joint_milp_gate_v8c_lane()
    assert lane["lane_id"] == "PG-L4-8c"
    assert lane["escalation_from"] == "PG-L4-8b tier_s 0/80"


def test_joint_v8c_warm_start_merges_v8b_gate_and_defensive_params(tmp_path: Path) -> None:
    """8c warm-start が 8b ゲート束と別券種 decouple params を合成できること."""
    v8b_payload = {
        "best_trial": {
            "number": 0,
            "params": {
                "vol_selector_mode": "milp",
                "standard_apply_mode": "global",
                "focus_apply_mode": "global",
                "defensive_apply_mode": "global",
            },
        }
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
    v8b_path = tmp_path / "v8b.json"
    pg7_path = tmp_path / "pg7.json"
    v8b_path.write_text(json.dumps(v8b_payload), encoding="utf-8")
    pg7_path.write_text(json.dumps(pg7_payload), encoding="utf-8")

    params = joint_v8c_warm_start_trial_params(
        v8b_json=v8b_path,
        pg7_optuna_json=pg7_path,
        defensive_trial=17,
    )
    assert params["def_selector_mode"] == "milp"
    assert "vol_selector_mode" not in params
    assert params["standard_apply_mode"] == "global"
    configs = gate_configs_from_bundle_trial_params(params)
    assert len(configs) == 3
