"""PG-L4-7b x FPA015: 利益最大 MILP #69 + PG-L4-4 ゲート #38 組合せ全窓監査."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import ObjectiveMode, PresetKey
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_milp_purchased_cache import DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_FOCUS7B_TRIAL_NUMBER,
    DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    DEFAULT_FPA015_BASELINE_JSON,
    FOCUS69_SWAP_CONFIG,
    collect_phase3_milp_swap_purchased,
    load_focus_v7_throttle_knobs,
    run_phase3_milp_swap_fpa015_combo_audit,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_GATE_OUTPUT_ROOT,
)

DEFAULT_FOCUS69_V7_OPTUNA_JSON = DEFAULT_FOCUS7B_V7_OPTUNA_JSON
DEFAULT_FOCUS69_TRIAL_NUMBER = DEFAULT_FOCUS7B_TRIAL_NUMBER
DEFAULT_OUTPUT_ROOT = FOCUS69_SWAP_CONFIG.default_output_root
DEFAULT_OUTPUT_JSON = FOCUS69_SWAP_CONFIG.default_output_json
COMBO_REVIEW_ID = FOCUS69_SWAP_CONFIG.review_id
COMBO_LANE_ID = FOCUS69_SWAP_CONFIG.lane_id


def load_focus69_throttle_knobs(
    v7_optuna_json: Path,
    *,
    trial_number: int = DEFAULT_FOCUS69_TRIAL_NUMBER,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """PG-L4-7b Optuna JSON から trial の focus_throttle_knobs を読み込む."""
    return load_focus_v7_throttle_knobs(v7_optuna_json, trial_number=trial_number)


def collect_focus69_combo_purchased(
    *,
    v7_optuna_json: Path = DEFAULT_FOCUS69_V7_OPTUNA_JSON,
    focus_trial_number: int = DEFAULT_FOCUS69_TRIAL_NUMBER,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path,
) -> dict[PresetKey, pd.DataFrame]:
    """標準·別券種は L4 キャッシュ · 利益最大のみ #69 MILP を全窓再収集する."""
    return collect_phase3_milp_swap_purchased(
        swap_preset="focus",
        v7_optuna_json=v7_optuna_json,
        trial_number=focus_trial_number,
        l4_cache_root=l4_cache_root,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=work_root,
    )


def run_focus69_fpa015_gate38_combo_audit(
    *,
    v7_optuna_json: Path = DEFAULT_FOCUS69_V7_OPTUNA_JSON,
    focus_trial_number: int = DEFAULT_FOCUS69_TRIAL_NUMBER,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    objective_mode: ObjectiveMode = "v3_g_band",
) -> dict[str, Any]:
    """利益最大 MILP #69 + FPA015 ゲート #38 の 3 系全窓監査を実行する."""
    return run_phase3_milp_swap_fpa015_combo_audit(
        FOCUS69_SWAP_CONFIG,
        v7_optuna_json=v7_optuna_json,
        trial_number=focus_trial_number,
        l4_cache_root=l4_cache_root,
        l4_gate_output_root=l4_gate_output_root,
        fpa015_baseline_json=fpa015_baseline_json,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        output_root=output_root,
        work_root=work_root,
        objective_mode=objective_mode,
    )
