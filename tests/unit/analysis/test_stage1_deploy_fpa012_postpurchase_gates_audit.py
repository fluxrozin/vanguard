"""FPA012 購入後ゲート監査のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from vanguard.analysis.stage1_deploy_fpa012_postpurchase_gates_audit import (
    apply_postpurchase_gates_to_frames,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    load_pg3_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import PresetKey


def test_preset_gate_config_from_dict_roundtrip() -> None:
    """PresetGateConfig.from_dict が to_dict と整合すること."""
    original = PresetGateConfig(
        exclude_odds_under_3=True,
        exclude_odds_5_10=True,
        halt_month_09=True,
        stake_scale_month_08=0.5,
        apply_mode="year_2025_only",
    )
    restored = PresetGateConfig.from_dict(original.to_dict())
    assert restored == original


def test_load_pg3_trial_gate_configs_from_minimal_json(tmp_path: Path) -> None:
    """最小 Optuna JSON から gate_configs を読めること."""
    payload = {
        "best_trial": {
            "number": 200,
            "tier": "B",
            "gate_configs": {
                "standard": {
                    "exclude_odds_under_3": True,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
                "focus": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": True,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "year_2025_only",
                },
                "defensive": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
            },
        }
    }
    path = tmp_path / "optuna.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    configs, meta = load_pg3_trial_gate_bundle(path, trial_number=200)
    assert int(meta["number"]) == 200
    assert configs["standard"].exclude_odds_under_3 is True
    assert configs["focus"].apply_mode == "year_2025_only"


def test_apply_postpurchase_gates_reduces_rows() -> None:
    """ゲート適用で購入行が減ること."""
    frame = pd.DataFrame(
        {
            "race_date": ["2025-08-01", "2025-08-02"],
            "race_id": ["r1", "r2"],
            "odds_band": ["〜3.0", "5.0〜10"],
            "bet_amount": [100, 100],
            "payout": [0, 200],
            "profit": [-100, 100],
        }
    )
    config = PresetGateConfig(exclude_odds_under_3=True, apply_mode="global")
    purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": frame,
        "focus": frame,
        "defensive": frame,
    }
    gate_configs: dict[PresetKey, PresetGateConfig] = {
        "standard": config,
        "focus": config,
        "defensive": config,
    }
    gated = apply_postpurchase_gates_to_frames(purchased, gate_configs)
    assert len(gated["standard"]) == 1
