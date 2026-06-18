"""L4 PG-L4-4 購入後ゲート Optuna · MILP キャッシュの単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    DEFAULT_PG3_GATE_TRIAL_NUMBER,
    DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import identity_gate_trial_params
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_OPTUNA_JSON,
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_OPTUNA_JSON,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    load_l4_focus_trial_throttle_knobs,
    load_l4_standard_trial_volume_knobs,
    resolve_l4_milp_cache_paths,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    describe_l4_postpurchase_gate_search_space,
    identity_gate_trial_params_for_preset,
    warm_start_params_for_preset,
)


def test_describe_l4_postpurchase_gate_search_space() -> None:
    """探索空間メタに PG-L4-4 lane が含まれること."""
    space = describe_l4_postpurchase_gate_search_space("standard")
    assert space["lane"]["lane_id"] == "PG-L4-4"
    assert space["lane"]["target_preset"] == "standard"
    assert space["lane"]["joint_study_forbidden"] is True
    assert space["version"] == "l4_postpurchase_gate_v1"


def test_identity_gate_trial_params_for_preset_subset() -> None:
    """単系 identity params が全系 params の部分集合であること."""
    all_params = identity_gate_trial_params()
    std_params = identity_gate_trial_params_for_preset("standard")
    assert std_params
    assert all(key.startswith("standard_") for key in std_params)
    for key, value in std_params.items():
        assert all_params[key] == value


def test_resolve_l4_milp_cache_paths() -> None:
    """キャッシュパスが 3 系分解決できること."""
    paths = resolve_l4_milp_cache_paths(Path("/tmp/l4_cache"))
    assert set(paths) == {"standard", "focus", "defensive"}


@pytest.mark.skipif(not DEFAULT_L4_STANDARD_OPTUNA_JSON.is_file(), reason="L4 標準 JSON が無い")
def test_load_l4_standard_trial56() -> None:
    """PG-L4-1 best #56 の volume knobs を読めること."""
    knobs, meta = load_l4_standard_trial_volume_knobs(
        DEFAULT_L4_STANDARD_OPTUNA_JSON,
        trial_number=DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    )
    assert knobs.objective_mode in {"max_expected_profit", "balanced", "min_drawdown"}
    assert int(meta.get("number", meta.get("trial", -1))) == DEFAULT_L4_STANDARD_TRIAL_NUMBER


@pytest.mark.skipif(not DEFAULT_L4_FOCUS_OPTUNA_JSON.is_file(), reason="L4 利益最大 JSON が無い")
def test_load_l4_focus_trial16() -> None:
    """PG-L4-2 best #16 の focus throttle を読めること."""
    knobs, meta = load_l4_focus_trial_throttle_knobs(
        DEFAULT_L4_FOCUS_OPTUNA_JSON,
        trial_number=DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    )
    assert knobs.focus_portfolio_levers.bet_type_profile
    assert int(meta.get("number", meta.get("trial", -1))) == DEFAULT_L4_FOCUS_TRIAL_NUMBER


@pytest.mark.skipif(not DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON.is_file(), reason="PG-3 JSON が無い")
def test_warm_start_params_for_preset_standard() -> None:
    """PG-3 trial #89 から standard 系 params だけ抽出できること."""
    params = warm_start_params_for_preset(
        DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
        DEFAULT_PG3_GATE_TRIAL_NUMBER,
        "standard",
    )
    assert params
    assert all(key.startswith("standard_") for key in params)
