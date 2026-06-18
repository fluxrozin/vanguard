"""L4 PG-L4-3 Optuna メタデータ · warm-start 読込の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    load_defensive_decouple_best_knobs,
)
from vanguard.analysis.stage1_l4_defensive_milp_goals import DEFAULT_SCORING_MODE
from vanguard.analysis.stage1_l4_defensive_milp_optuna import (
    DEFAULT_WARM_START_JSON,
    DEFAULT_WARM_START_TRIAL,
    describe_l4_defensive_milp_search_space,
    warm_start_trial_params,
)


def test_describe_l4_defensive_milp_search_space() -> None:
    """探索空間メタに PG-L4-3 lane が含まれること."""
    space = describe_l4_defensive_milp_search_space()
    assert space["lane"]["lane_id"] == "PG-L4-3"
    assert space["lane"]["search_space_version"] == "l4_defensive_milp_v1"
    assert space["g_corr_corr_threshold"] == 0.4
    assert space["lane"]["scoring_mode_default"] == DEFAULT_SCORING_MODE


@pytest.mark.skipif(not DEFAULT_WARM_START_JSON.is_file(), reason="PG-7 decouple JSON が無い")
def test_load_pg7_warm_start_trial17() -> None:
    """PG-7 trial #17 を warm-start として読めること."""
    knobs, meta = load_defensive_decouple_best_knobs(
        DEFAULT_WARM_START_JSON,
        trial_number=DEFAULT_WARM_START_TRIAL,
    )
    assert knobs.milp_base in {"gamble_sparse", "standard_greedy", "standard_milp_alt"}
    assert meta.get("decouple_success") is True


@pytest.mark.skipif(not DEFAULT_WARM_START_JSON.is_file(), reason="PG-7 decouple JSON が無い")
def test_warm_start_trial_params_non_empty() -> None:
    """warm-start enqueue params が生成できること."""
    params = warm_start_trial_params(
        DEFAULT_WARM_START_JSON,
        trial_number=DEFAULT_WARM_START_TRIAL,
    )
    assert params
    assert "def_milp_base" in params
    assert "def_wide_policy" in params
