"""L4 PG-L4-2 Optuna メタデータ · warm-start 読込の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGateConfig
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_FOCUS_CONFIG
from vanguard.analysis.stage1_l4_focus_milp_goals import (
    DEFAULT_SCORING_MODE,
    focus_q3_only_gate_destructive,
)
from vanguard.analysis.stage1_l4_focus_milp_optuna import (
    DEFAULT_WARM_START_JSON,
    DEFAULT_WARM_START_TRIAL,
    describe_l4_focus_milp_search_space,
    load_joint_focus_gate_bundle,
    load_joint_focus_gate_bundle_repaired,
    warm_start_trial_params,
)
from vanguard.analysis.stage1_l4_standard_milp_optuna import gate_config_to_trial_params


def test_describe_l4_focus_milp_search_space() -> None:
    """探索空間メタに PG-L4-2 lane が含まれること."""
    space = describe_l4_focus_milp_search_space()
    assert space["lane"]["lane_id"] == "PG-L4-2"
    assert space["lane"]["search_space_version"] == "l4_focus_milp_v3"
    assert space["g_q3_min_pct"] == 80.0
    assert space["lane"]["min_focus_q3_bets_raw"] == 40
    assert space["lane"]["scoring_mode_default"] == DEFAULT_SCORING_MODE


def test_gate_config_to_trial_params_focus_prefix() -> None:
    """ゲート config → trial params に focus 前缀が付くこと."""
    config = PresetGateConfig(apply_mode="year_2025_q3_only")
    params = gate_config_to_trial_params(config, "focus")
    assert params["focus_apply_mode"] == "year_2025_q3_only"
    assert "focus_halt_month_07" in params


@pytest.mark.skipif(not DEFAULT_WARM_START_JSON.is_file(), reason="joint gates JSON が無い")
def test_load_joint_focus_gate_bundle_trial24() -> None:
    """joint trial #24 の focus ゲートを warm-start として読めること."""
    gate, meta = load_joint_focus_gate_bundle(
        DEFAULT_WARM_START_JSON,
        trial_number=DEFAULT_WARM_START_TRIAL,
    )
    assert isinstance(gate, PresetGateConfig)
    assert int(meta.get("trial", meta.get("number", -1))) == DEFAULT_WARM_START_TRIAL


@pytest.mark.skipif(not DEFAULT_WARM_START_JSON.is_file(), reason="joint gates JSON が無い")
def test_load_joint_focus_gate_bundle_repaired_not_destructive() -> None:
    """修復済み warm-start ゲートは Q3 全 halt 破壊設定でないこと."""
    gate, _ = load_joint_focus_gate_bundle_repaired(
        DEFAULT_WARM_START_JSON,
        trial_number=DEFAULT_WARM_START_TRIAL,
    )
    assert not focus_q3_only_gate_destructive(gate)


@pytest.mark.skipif(
    not DEFAULT_WARM_START_JSON.is_file() or not DEFAULT_FOCUS_CONFIG.is_file(),
    reason="warm-start 入力が無い",
)
def test_warm_start_trial_params_non_empty() -> None:
    """warm-start enqueue params が生成できること."""
    params = warm_start_trial_params(
        DEFAULT_FOCUS_CONFIG,
        DEFAULT_WARM_START_JSON,
        trial_number=DEFAULT_WARM_START_TRIAL,
    )
    assert params
    assert "focus_apply_mode" in params
    assert "foc_min_eri_extra" in params
