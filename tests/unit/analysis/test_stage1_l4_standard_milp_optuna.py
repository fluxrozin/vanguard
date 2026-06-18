"""L4 PG-L4-1 Optuna メタデータ · warm-start 読込の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGateConfig
from vanguard.analysis.stage1_l4_standard_milp_goals import DEFAULT_SCORING_MODE
from vanguard.analysis.stage1_l4_standard_milp_optuna import (
    DEFAULT_WARM_START_JSON,
    DEFAULT_WARM_START_TRIAL,
    describe_l4_standard_milp_search_space,
    gate_config_to_trial_params,
    load_pg9_redesign_trial_bundle,
    warm_start_trial_params,
)


def test_describe_l4_standard_milp_search_space() -> None:
    """探索空間メタに PG-L4-1 lane が含まれること."""
    space = describe_l4_standard_milp_search_space()
    assert space["lane"]["lane_id"] == "PG-L4-1"
    assert space["g_year_min_pct"] == 100.0
    assert space["lane"]["scoring_mode_default"] == DEFAULT_SCORING_MODE


def test_gate_config_to_trial_params_roundtrip_keys() -> None:
    """ゲート config → trial params に standard 前缀が付くこと."""
    config = PresetGateConfig(apply_mode="year_2025_only")
    params = gate_config_to_trial_params(config, "standard")
    assert params["standard_apply_mode"] == "year_2025_only"
    assert "standard_halt_month_07" in params


@pytest.mark.skipif(not DEFAULT_WARM_START_JSON.is_file(), reason="PG-9 fullwindow JSON が無い")
def test_load_pg9_redesign_trial_bundle_trial7() -> None:
    """PG-9 trial #7 を warm-start として読めること."""
    knobs, gate, meta = load_pg9_redesign_trial_bundle(
        DEFAULT_WARM_START_JSON,
        trial_number=DEFAULT_WARM_START_TRIAL,
    )
    assert knobs.selector_mode == "milp"
    assert isinstance(gate, PresetGateConfig)
    assert int(meta.get("trial", meta.get("number", -1))) == DEFAULT_WARM_START_TRIAL


@pytest.mark.skipif(not DEFAULT_WARM_START_JSON.is_file(), reason="PG-9 fullwindow JSON が無い")
def test_warm_start_trial_params_non_empty() -> None:
    """warm-start enqueue params が生成できること."""
    params = warm_start_trial_params(DEFAULT_WARM_START_JSON, trial_number=DEFAULT_WARM_START_TRIAL)
    assert params
    assert "standard_apply_mode" in params
