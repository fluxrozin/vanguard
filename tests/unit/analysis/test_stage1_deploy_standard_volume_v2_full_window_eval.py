"""stage1_deploy_standard_volume_v2_full_window_eval の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import (
    load_volume_v2_best_knobs,
    volume_v2_knobs_from_optuna_trial_params,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    volume_v2_knobs_from_dict,
    volume_v2_knobs_to_dict,
)


def test_volume_v2_knobs_from_optuna_trial_params_vol_prefix() -> None:
    """vol_ 接頭辞付き trial params から knobs を復元できること."""
    params = {
        "vol_doctrine_mode": "greedy_volume",
        "vol_objective_mode": "min_drawdown",
        "vol_wide_post_policy": "keep_all",
        "vol_selector_mode": "milp",
        "vol_bet_type_profile": "no_trio",
        "vol_min_total_expected_profit_jpy": 0,
        "vol_gate_min_profit_p10_jpy": -10000.0,
        "vol_gate_max_concentration_share": 0.95,
        "vol_gate_min_ticket_count": 1,
        "vol_min_distinct_horses": 2,
        "vol_normalize_budget_jpy": 3500,
        "vol_max_tickets_total": 32,
        "vol_ev_threshold_bump": 0.02,
        "vol_min_eri_delta": -0.39573042910822387,
        "vol_ev_threshold_relief": 0.24,
        "vol_or_hit_weight": 0.25,
        "vol_ticket_count_weight": 0.3,
    }
    knobs = volume_v2_knobs_from_optuna_trial_params(params)
    assert knobs.doctrine_mode == "greedy_volume"
    assert knobs.max_tickets_total == 32
    assert knobs.portfolio_levers.bet_type_profile == "no_trio"


def test_volume_v2_knobs_from_optuna_trial_params_dict_format() -> None:
    """volume_v2_knobs_to_dict 形式の params も読めること."""
    sample = volume_v2_knobs_to_dict(
        volume_v2_knobs_from_dict(
            {
                "doctrine_mode": "greedy_volume",
                "objective_mode": "min_drawdown",
                "wide_post_policy": "keep_all",
                "selector_mode": "milp",
                "min_eri_delta": -0.2,
                "max_tickets_total": 24,
                "ev_threshold_relief": 0.12,
                "or_hit_weight": 0.1,
                "ticket_count_weight": 0.2,
                "race_gates": {"gate_min_ticket_count": 1},
                "portfolio_levers": {"normalize_budget_jpy": 3000, "single_race_max_tickets_total": 24},
            }
        )
    )
    knobs = volume_v2_knobs_from_optuna_trial_params(sample)
    assert knobs.doctrine_mode == "greedy_volume"
    assert knobs.max_tickets_total == 24


def test_load_volume_v2_best_knobs_from_minimal_json(tmp_path: Path) -> None:
    """最小 Optuna JSON から trial #15 の knobs を読めること."""
    payload = {
        "best_trial": {
            "trial": 15,
            "params": {
                "doctrine_mode": "greedy_volume",
                "objective_mode": "min_drawdown",
                "wide_post_policy": "keep_all",
                "selector_mode": "milp",
                "min_eri_delta": -0.3,
                "max_tickets_total": 32,
                "ev_threshold_relief": 0.24,
                "or_hit_weight": 0.25,
                "ticket_count_weight": 0.3,
                "race_gates": {"gate_min_ticket_count": 1},
                "portfolio_levers": {
                    "normalize_budget_jpy": 3500,
                    "single_race_max_tickets_total": 32,
                    "bet_type_profile": "no_trio",
                },
            },
        }
    }
    path = tmp_path / "optuna.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    knobs, meta = load_volume_v2_best_knobs(path, trial_number=15)
    assert knobs.doctrine_mode == "greedy_volume"
    assert int(meta["trial_number"]) == 15
