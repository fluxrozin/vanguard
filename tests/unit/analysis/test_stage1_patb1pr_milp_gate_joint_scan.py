"""PATB-1PR MILP x gate joint スキャンの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pandas as pd

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGateConfig, PresetKey
from vanguard.analysis.stage1_patb1pr_milp_gate_joint_scan import (
    _evaluate_standard_slot,
    _p1_p2_pass,
    _safe_float,
    _standard_proxy_purchase_rate_pct,
    rank_milp_trials_by_proxy_pr,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
STANDARD7A_JSON = REPO_ROOT / "artifacts/monitoring/stage1_l4_standard_milp_v7/stage1_l4_standard_milp_v7_optuna.json"


def test_standard_proxy_purchase_rate_pct_fraction() -> None:
    row = {"detail": {"purchase_rates": {"standard": 0.114}}}
    assert _standard_proxy_purchase_rate_pct(row) == 11.4


def test_standard_proxy_purchase_rate_pct_percent() -> None:
    row = {"detail": {"purchase_rates": {"standard": 14.0}}}
    assert _standard_proxy_purchase_rate_pct(row) == 14.0


def test_rank_milp_trials_by_proxy_pr_includes_baseline() -> None:
    ranked = rank_milp_trials_by_proxy_pr(STANDARD7A_JSON, include_trials=(56,))
    assert ranked
    assert 56 in ranked
    assert ranked.index(27) < ranked.index(56)


def test_p1_p2_pass_thresholds() -> None:
    assert _p1_p2_pass(11.80, 100.0)["p1_p2_both"] is True
    assert _p1_p2_pass(11.79, 100.0)["p1_p2_both"] is False
    assert _p1_p2_pass(12.0, 99.9)["p1_p2_both"] is False


def test_rank_milp_trials_from_minimal_json(tmp_path: Path) -> None:
    payload = {
        "trial_summaries": [
            {"trial": 1, "detail": {"purchase_rates": {"standard": 0.10}}},
            {"trial": 2, "detail": {"purchase_rates": {"standard": 0.15}}},
        ]
    }
    path = tmp_path / "mini.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    ranked = rank_milp_trials_by_proxy_pr(path, include_trials=(99,))
    assert ranked[0] == 2
    assert ranked[-1] == 99


def test_evaluate_standard_slot_empty_purchased() -> None:
    empty = pd.DataFrame()
    result = _evaluate_standard_slot(
        {"standard": empty, "focus": empty, "defensive": empty},
        cast(dict[PresetKey, PresetGateConfig], {}),
        scoring_baseline={},
    )
    assert result["empty_standard_purchased"] is True
    assert result["n_bets"] == 0
    assert _safe_float(None) == 0.0
