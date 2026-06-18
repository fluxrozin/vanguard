"""L4 PG-L4-5 FPA015 監査の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGateConfig
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import load_l4_postpurchase_best_gate_bundle


def _minimal_gate_dict() -> dict[str, object]:
    return {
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
    }


def test_load_l4_postpurchase_best_gate_bundle(tmp_path: Path) -> None:
    """3 系 JSON からゲート束を組み立てられること."""
    for preset, trial in (("standard", 4), ("focus", 38), ("defensive", 49)):
        payload = {
            "best_trial": {
                "number": trial,
                "score": 1.0,
                "tier": "B",
                "gate_configs": {
                    "standard": _minimal_gate_dict(),
                    "focus": _minimal_gate_dict(),
                    "defensive": _minimal_gate_dict(),
                },
            }
        }
        payload["best_trial"]["gate_configs"][preset] = _minimal_gate_dict()
        (tmp_path / f"stage1_l4_postpurchase_gate_{preset}_optuna.json").write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    configs, meta = load_l4_postpurchase_best_gate_bundle(tmp_path)
    assert set(configs) == {"standard", "focus", "defensive"}
    assert all(isinstance(configs[k], PresetGateConfig) for k in configs)
    assert meta["trial_numbers"]["standard"] == 4
    assert meta["trial_numbers"]["focus"] == 38
    assert meta["trial_numbers"]["defensive"] == 49
