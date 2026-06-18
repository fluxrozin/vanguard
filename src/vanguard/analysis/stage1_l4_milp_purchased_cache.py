"""L4 Phase 2 PG-L4-4: PG-L4-1〜3 固定 MILP 購入行キャッシュ生成."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_OPTUNA_JSON as DEFAULT_PG7_DECOUPLE_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    load_defensive_decouple_best_knobs,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import collect_defensive_decouple_purchased
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import _find_trial_record
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FocusThrottleKnobs,
    PresetKey,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_dict,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_REMEDIATION_CONFIG,
    DeployStandardVolumeV2Knobs,
    collect_standard_volume_v2_purchased,
    volume_v2_knobs_from_dict,
)
from vanguard.analysis.stage1_l4_defensive_milp_optuna import DEFAULT_WARM_START_TRIAL as DEFAULT_PG7_TRIAL_NUMBER
from vanguard.analysis.stage1_l4_focus_milp_optuna import (
    DEFAULT_OUTPUT_JSON as DEFAULT_L4_FOCUS_JSON_NAME,
)
from vanguard.analysis.stage1_l4_standard_milp_optuna import (
    DEFAULT_OUTPUT_JSON as DEFAULT_L4_STANDARD_JSON_NAME,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_postpurchase_gates/l4_milp_purchased_cache")
DEFAULT_L4_STANDARD_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_l4_standard_milp_redesign/stage1_l4_standard_milp_optuna.json"
)
DEFAULT_L4_FOCUS_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_l4_focus_milp_redesign/stage1_l4_focus_milp_optuna.json"
)
DEFAULT_L4_STANDARD_TRIAL_NUMBER = 56
DEFAULT_L4_FOCUS_TRIAL_NUMBER = 16
DEFAULT_PG7_OPTUNA_JSON = DEFAULT_PG7_DECOUPLE_OPTUNA_JSON

L4_CACHE_FILENAMES: dict[PresetKey, str] = {
    "standard": "standard_purchased_l4_milp_cache.csv",
    "focus": "focus_purchased_l4_milp_cache.csv",
    "defensive": "defensive_purchased_l4_milp_cache.csv",
}


def load_l4_standard_trial_volume_knobs(
    optuna_json_path: Path,
    *,
    trial_number: int,
) -> tuple[DeployStandardVolumeV2Knobs, dict[str, Any]]:
    """L4 標準 MILP Optuna JSON から volume_v2_knobs を読み込む."""
    if not optuna_json_path.is_file():
        msg = f"L4 標準 Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))
    record = _find_trial_record(payload, trial_number)
    knobs_raw = record.get("volume_v2_knobs")
    if not isinstance(knobs_raw, dict):
        msg = f"trial #{trial_number} に volume_v2_knobs が無い: {optuna_json_path}"
        raise ValueError(msg)
    return volume_v2_knobs_from_dict(cast(dict[str, object], knobs_raw)), record


def load_l4_focus_trial_throttle_knobs(
    optuna_json_path: Path,
    *,
    trial_number: int,
) -> tuple[FocusThrottleKnobs, dict[str, Any]]:
    """L4 利益最大 MILP Optuna JSON から focus_throttle_knobs を読み込む."""
    if not optuna_json_path.is_file():
        msg = f"L4 利益最大 Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))
    record = _find_trial_record(payload, trial_number)
    knobs_raw = record.get("focus_throttle_knobs")
    if not isinstance(knobs_raw, dict):
        msg = f"trial #{trial_number} に focus_throttle_knobs が無い: {optuna_json_path}"
        raise ValueError(msg)
    return focus_throttle_knobs_from_dict(cast(dict[str, object], knobs_raw)), record


def resolve_l4_milp_cache_paths(cache_root: Path) -> dict[PresetKey, Path]:
    """L4 MILP 購入 CSV パスを解決する."""
    return {key: cache_root / L4_CACHE_FILENAMES[key] for key in L4_CACHE_FILENAMES}


def load_l4_milp_purchased_cache(cache_root: Path) -> dict[PresetKey, pd.DataFrame]:
    """L4 MILP 購入 CSV を読み込む."""
    paths = resolve_l4_milp_cache_paths(cache_root)
    loaded: dict[PresetKey, pd.DataFrame] = {}
    for key, path in paths.items():
        if not path.is_file():
            msg = f"L4 MILP 購入キャッシュが無い: {path}"
            raise FileNotFoundError(msg)
        loaded[key] = pd.read_csv(path)
    return loaded


def collect_l4_milp_purchased(
    *,
    l4_standard_optuna_json: Path = DEFAULT_L4_STANDARD_OPTUNA_JSON,
    l4_standard_trial_number: int = DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    l4_focus_optuna_json: Path = DEFAULT_L4_FOCUS_OPTUNA_JSON,
    l4_focus_trial_number: int = DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    pg7_optuna_json: Path = DEFAULT_PG7_OPTUNA_JSON,
    pg7_trial_number: int = DEFAULT_PG7_TRIAL_NUMBER,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path,
    max_races_per_window: int = 0,
) -> dict[PresetKey, pd.DataFrame]:
    """PG-L4-1〜3 Tier 参照 trial の MILP 購入行を全窓収集する (購入後ゲート未適用)."""
    volume_knobs, std_meta = load_l4_standard_trial_volume_knobs(
        l4_standard_optuna_json,
        trial_number=l4_standard_trial_number,
    )
    focus_knobs, foc_meta = load_l4_focus_trial_throttle_knobs(
        l4_focus_optuna_json,
        trial_number=l4_focus_trial_number,
    )
    pg7_knobs, pg7_meta = load_defensive_decouple_best_knobs(
        pg7_optuna_json,
        trial_number=pg7_trial_number,
    )

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )

    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root,
    )

    standard = collect_standard_volume_v2_purchased(
        volume_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    focus = collect_focus_purchased_with_throttle_knobs(
        focus_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    defensive = collect_defensive_decouple_purchased(
        pg7_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )

    logger.info(
        "l4_milp_purchased_collected",
        standard_trial=l4_standard_trial_number,
        focus_trial=l4_focus_trial_number,
        pg7_trial=pg7_trial_number,
        standard_n_bets=len(standard),
        focus_n_bets=len(focus),
        defensive_n_bets=len(defensive),
        std_meta_number=std_meta.get("number", std_meta.get("trial")),
        foc_meta_number=foc_meta.get("number", foc_meta.get("trial")),
        pg7_meta_number=pg7_meta.get("trial_number", pg7_meta.get("trial")),
    )
    return {"standard": standard, "focus": focus, "defensive": defensive}


def write_l4_milp_purchased_cache(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    output_root: Path,
) -> dict[PresetKey, str]:
    """L4 MILP 購入 CSV を output_root に書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    paths: dict[PresetKey, str] = {}
    for key, frame in purchased_by_key.items():
        cache_path = output_root / L4_CACHE_FILENAMES[key]
        frame.to_csv(cache_path, index=False)
        paths[key] = str(cache_path)
        logger.info("l4_milp_cache_written", preset_key=key, n_bets=len(frame), path=str(cache_path))
    return paths


def build_l4_milp_purchased_cache(
    *,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    l4_standard_optuna_json: Path = DEFAULT_L4_STANDARD_OPTUNA_JSON,
    l4_standard_trial_number: int = DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    l4_focus_optuna_json: Path = DEFAULT_L4_FOCUS_OPTUNA_JSON,
    l4_focus_trial_number: int = DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    pg7_optuna_json: Path = DEFAULT_PG7_OPTUNA_JSON,
    pg7_trial_number: int = DEFAULT_PG7_TRIAL_NUMBER,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path | None = None,
    max_races_per_window: int = 0,
) -> dict[str, Any]:
    """L4 MILP 購入キャッシュを生成しメタ JSON を返す."""
    resolved_work = work_root or (output_root / "_work_l4_milp_cache")
    purchased = collect_l4_milp_purchased(
        l4_standard_optuna_json=l4_standard_optuna_json,
        l4_standard_trial_number=l4_standard_trial_number,
        l4_focus_optuna_json=l4_focus_optuna_json,
        l4_focus_trial_number=l4_focus_trial_number,
        pg7_optuna_json=pg7_optuna_json,
        pg7_trial_number=pg7_trial_number,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=resolved_work,
        max_races_per_window=max_races_per_window,
    )
    cache_paths = write_l4_milp_purchased_cache(purchased, output_root)
    meta: dict[str, Any] = {
        "method": "l4_milp_purchased_cache",
        "output_root": str(output_root),
        "reference_trials": {
            "standard": {
                "source": "PG-L4-1",
                "optuna_json": str(l4_standard_optuna_json),
                "trial_number": l4_standard_trial_number,
                "json_name": DEFAULT_L4_STANDARD_JSON_NAME,
            },
            "focus": {
                "source": "PG-L4-2",
                "optuna_json": str(l4_focus_optuna_json),
                "trial_number": l4_focus_trial_number,
                "json_name": DEFAULT_L4_FOCUS_JSON_NAME,
            },
            "defensive": {
                "source": "PG-7 decouple",
                "optuna_json": str(pg7_optuna_json),
                "trial_number": pg7_trial_number,
            },
        },
        "cache_paths": cache_paths,
        "n_bets": {key: len(purchased[key]) for key in purchased},
    }
    meta_path = output_root / "l4_milp_purchased_cache_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    meta["meta_path"] = str(meta_path)
    logger.info("l4_milp_purchased_cache_complete", meta_path=str(meta_path))
    return meta
