"""L4 Phase 3: 1 系 MILP 差し替え + FPA015 ゲート束の 3 系全窓監査."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    collect_defensive_decouple_purchased,
    defensive_decouple_knobs_from_dict,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import _goal_assessment
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    ObjectiveMode,
    PresetKey,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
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
    volume_v2_knobs_to_dict,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    DEFAULT_PG7_TRIAL_NUMBER,
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_GATE_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    load_l4_postpurchase_best_gate_bundle,
)
from vanguard.analysis.stage1_l4_standard_milp_v7_optuna import (
    load_l4_standard_milp_trial_bundle,
)
from vanguard.analysis.stage1_l4_tier_s_goals import assess_tier_goals

logger = structlog.get_logger()

SwapPreset = Literal["standard", "focus", "defensive"]

DEFAULT_FOCUS7B_V7_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_l4_focus_milp_v7/stage1_l4_focus_milp_v7_optuna.json"
)
DEFAULT_FOCUS7B_TRIAL_NUMBER = 69
DEFAULT_STANDARD7A_V7_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_l4_standard_milp_v7/stage1_l4_standard_milp_v7_optuna.json"
)
DEFAULT_STANDARD7A_TRIAL_NUMBER = 0
DEFAULT_DEFENSIVE7C_V7_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_l4_defensive_milp_v7/stage1_l4_defensive_milp_v7_optuna.json"
)
DEFAULT_DEFENSIVE7C_TRIAL_NUMBER = 45
DEFAULT_FPA015_BASELINE_JSON = Path("artifacts/monitoring/stage1_l4_fpa015_audit/fpa015_l4_milp_gates_audit.json")
DEFAULT_FPA015_GATE_SUMMARY = "PG-L4-4 #4 · #38 · #49"


@dataclass(frozen=True, slots=True)
class Phase3MilpSwapComboConfig:
    """Phase 3 MILP 差し替え監査の正本メタデータ."""

    variant_id: str
    label: str
    lane_id: str
    swap_preset: SwapPreset
    milp_summary: str
    default_v7_optuna_json: Path
    default_trial_number: int
    default_output_root: Path
    default_output_json: str
    review_id: str
    method: str


FOCUS69_SWAP_CONFIG = Phase3MilpSwapComboConfig(
    variant_id="focus69_gate38",
    label="PG-L4-7b #69 + FPA015 ゲート #38",
    lane_id="PG-L4-7b-x-FPA015",
    swap_preset="focus",
    milp_summary="PG-L4-1 #56 · PG-L4-7b #69 · PG-7 #17",
    default_v7_optuna_json=DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    default_trial_number=DEFAULT_FOCUS7B_TRIAL_NUMBER,
    default_output_root=Path("artifacts/monitoring/stage1_l4_focus69_fpa015_gate38_combo"),
    default_output_json="focus69_fpa015_gate38_combo_audit.json",
    review_id="20260616_u4_production_performance_audit_focus69_fpa015_gate38_combo",
    method="focus69_milp_fpa015_gate38_combo_audit",
)

STANDARD7A_SWAP_CONFIG = Phase3MilpSwapComboConfig(
    variant_id="standard7a_fpa015",
    label="PG-L4-7a #0 + FPA015 ゲート",
    lane_id="PG-L4-7a-x-FPA015",
    swap_preset="standard",
    milp_summary="PG-L4-7a #0 · PG-L4-2 #16 · PG-7 #17",
    default_v7_optuna_json=DEFAULT_STANDARD7A_V7_OPTUNA_JSON,
    default_trial_number=DEFAULT_STANDARD7A_TRIAL_NUMBER,
    default_output_root=Path("artifacts/monitoring/stage1_l4_standard7a_fpa015_combo"),
    default_output_json="standard7a_fpa015_combo_audit.json",
    review_id="20260616_u4_production_performance_audit_standard7a_fpa015_combo",
    method="standard7a_milp_fpa015_combo_audit",
)

DEFENSIVE7C_SWAP_CONFIG = Phase3MilpSwapComboConfig(
    variant_id="defensive7c_fpa015",
    label="PG-L4-7c #45 + FPA015 ゲート",
    lane_id="PG-L4-7c-x-FPA015",
    swap_preset="defensive",
    milp_summary="PG-L4-1 #56 · PG-L4-2 #16 · PG-L4-7c #45",
    default_v7_optuna_json=DEFAULT_DEFENSIVE7C_V7_OPTUNA_JSON,
    default_trial_number=DEFAULT_DEFENSIVE7C_TRIAL_NUMBER,
    default_output_root=Path("artifacts/monitoring/stage1_l4_defensive7c_fpa015_combo"),
    default_output_json="defensive7c_fpa015_combo_audit.json",
    review_id="20260616_u4_production_performance_audit_defensive7c_fpa015_combo",
    method="defensive7c_milp_fpa015_combo_audit",
)


def load_focus_v7_throttle_knobs(
    v7_optuna_json: Path,
    *,
    trial_number: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """PG-L4-7b Optuna JSON から focus_throttle_knobs を読み込む."""
    if not v7_optuna_json.is_file():
        msg = f"PG-L4-7b Optuna JSON が無い: {v7_optuna_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(v7_optuna_json.read_text(encoding="utf-8"))
    for row in payload.get("trial_summaries", []):
        if not isinstance(row, dict):
            continue
        if int(row.get("trial", -1)) == trial_number:
            knobs_raw = row.get("focus_throttle_knobs")
            if isinstance(knobs_raw, dict):
                return cast(dict[str, Any], knobs_raw), row
    best_raw = payload.get("best_trial")
    if isinstance(best_raw, dict) and int(best_raw.get("number", -1)) == trial_number:
        knobs_raw = best_raw.get("focus_throttle_knobs")
        if isinstance(knobs_raw, dict):
            return cast(dict[str, Any], knobs_raw), cast(dict[str, Any], best_raw)
    msg = f"PG-L4-7b trial #{trial_number} が JSON に無い: {v7_optuna_json}"
    raise ValueError(msg)


def load_standard_v7_volume_knobs(
    v7_optuna_json: Path,
    *,
    trial_number: int,
) -> tuple[DeployStandardVolumeV2Knobs, dict[str, Any]]:
    """PG-L4-7a Optuna JSON から volume_v2_knobs を読み込む."""
    knobs, _gate, row = load_l4_standard_milp_trial_bundle(v7_optuna_json, trial_number=trial_number)
    return knobs, row


def load_defensive_v7_decouple_knobs(
    v7_optuna_json: Path,
    *,
    trial_number: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """PG-L4-7c Optuna JSON から defensive_decouple_knobs を読み込む."""
    if not v7_optuna_json.is_file():
        msg = f"PG-L4-7c Optuna JSON が無い: {v7_optuna_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(v7_optuna_json.read_text(encoding="utf-8"))
    for row in payload.get("trial_summaries", []):
        if not isinstance(row, dict):
            continue
        if int(row.get("trial", -1)) == trial_number:
            knobs_raw = row.get("defensive_decouple_knobs")
            if isinstance(knobs_raw, dict):
                return cast(dict[str, Any], knobs_raw), row
    best_raw = payload.get("best_trial")
    if isinstance(best_raw, dict) and int(best_raw.get("number", -1)) == trial_number:
        knobs_raw = best_raw.get("defensive_decouple_knobs")
        if isinstance(knobs_raw, dict):
            return cast(dict[str, Any], knobs_raw), cast(dict[str, Any], best_raw)
    msg = f"PG-L4-7c trial #{trial_number} が JSON に無い: {v7_optuna_json}"
    raise ValueError(msg)


def collect_phase3_milp_swap_purchased(
    *,
    swap_preset: SwapPreset,
    v7_optuna_json: Path,
    trial_number: int,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path,
) -> dict[PresetKey, pd.DataFrame]:
    """差し替え 1 系のみ v7 MILP 再収集 · 他 2 系は L4 キャッシュ固定."""
    cache = load_l4_milp_purchased_cache(l4_cache_root)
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

    if swap_preset == "standard":
        volume_knobs, _ = load_standard_v7_volume_knobs(v7_optuna_json, trial_number=trial_number)
        standard_purchased = collect_standard_volume_v2_purchased(
            volume_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            max_races_per_window=0,
        )
        purchased: dict[PresetKey, pd.DataFrame] = {
            "standard": standard_purchased,
            "focus": cache["focus"].copy(),
            "defensive": cache["defensive"].copy(),
        }
    elif swap_preset == "focus":
        knobs_raw, _ = load_focus_v7_throttle_knobs(v7_optuna_json, trial_number=trial_number)
        focus_knobs = focus_throttle_knobs_from_dict(knobs_raw)
        focus_purchased = collect_focus_purchased_with_throttle_knobs(
            focus_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            focus_spec=focus_spec,
            params_toml=params_toml,
            max_races_per_window=0,
        )
        purchased: dict[PresetKey, pd.DataFrame] = {
            "standard": cache["standard"].copy(),
            "focus": focus_purchased,
            "defensive": cache["defensive"].copy(),
        }
    elif swap_preset == "defensive":
        knobs_raw, _ = load_defensive_v7_decouple_knobs(v7_optuna_json, trial_number=trial_number)
        defensive_knobs = defensive_decouple_knobs_from_dict(knobs_raw)
        defensive_purchased = collect_defensive_decouple_purchased(
            defensive_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            max_races_per_window=0,
        )
        purchased: dict[PresetKey, pd.DataFrame] = {
            "standard": cache["standard"].copy(),
            "focus": cache["focus"].copy(),
            "defensive": defensive_purchased,
        }
    else:
        msg = f"未知の swap_preset: {swap_preset}"
        raise ValueError(msg)

    logger.info(
        "phase3_milp_swap_purchased_collected",
        swap_preset=swap_preset,
        trial_number=trial_number,
        standard_n_bets=len(purchased["standard"]),
        focus_n_bets=len(purchased["focus"]),
        defensive_n_bets=len(purchased["defensive"]),
    )
    return purchased


def _fpa015_focus_snapshot(baseline_json: Path) -> dict[str, Any]:
    """FPA015 正本 JSON から利益最大スライスを抜粋する."""
    if not baseline_json.is_file():
        return {}
    payload = json.loads(baseline_json.read_text(encoding="utf-8"))
    focus = payload.get("per_preset_metrics", {}).get("focus", {})
    if not isinstance(focus, dict):
        return {}
    return {
        "adoption_tier": payload.get("adoption_tier"),
        "overall_recovery_rate_pct": focus.get("overall_recovery_rate_pct"),
        "year_2025_recovery_rate_pct": focus.get("year_2025_recovery_rate_pct"),
        "year_2026_ytd_recovery_rate_pct": focus.get("year_2026_ytd_recovery_rate_pct"),
        "purchase_rate": focus.get("purchase_rate"),
        "n_bets": focus.get("n_bets"),
        "milp_trial": DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    }


def _swap_knobs_snapshot(
    *,
    swap_preset: SwapPreset,
    v7_optuna_json: Path,
    trial_number: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    if swap_preset == "standard":
        knobs, row = load_standard_v7_volume_knobs(v7_optuna_json, trial_number=trial_number)
        return volume_v2_knobs_to_dict(knobs), row
    if swap_preset == "focus":
        return load_focus_v7_throttle_knobs(v7_optuna_json, trial_number=trial_number)
    knobs_raw, row = load_defensive_v7_decouple_knobs(v7_optuna_json, trial_number=trial_number)
    return knobs_raw, row


def run_phase3_milp_swap_fpa015_combo_audit(
    config: Phase3MilpSwapComboConfig,
    *,
    v7_optuna_json: Path | None = None,
    trial_number: int | None = None,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path | None = None,
    work_root: Path | None = None,
    objective_mode: ObjectiveMode = "v3_g_band",
) -> dict[str, Any]:
    """Phase 3 MILP 1 系差し替え + FPA015 ゲート束の 3 系全窓監査を実行する."""
    resolved_v7_json = v7_optuna_json or config.default_v7_optuna_json
    resolved_trial = trial_number if trial_number is not None else config.default_trial_number
    resolved_output = output_root or config.default_output_root
    resolved_output.mkdir(parents=True, exist_ok=True)
    resolved_work = work_root or (resolved_output / f"_work_{config.variant_id}")

    gate_configs, gate_meta = load_l4_postpurchase_best_gate_bundle(l4_gate_output_root)

    purchased_by_key = collect_phase3_milp_swap_purchased(
        swap_preset=config.swap_preset,
        v7_optuna_json=resolved_v7_json,
        trial_number=resolved_trial,
        l4_cache_root=l4_cache_root,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=resolved_work,
    )

    fpa015_cache = load_l4_milp_purchased_cache(l4_cache_root)
    scoring_baseline = compute_no_gate_baseline_from_cache(fpa015_cache)
    metrics_by_preset, pairwise, score, tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        objective_mode=objective_mode,
        scoring_baseline=scoring_baseline,
    )
    metrics_dict = _metrics_to_dict(metrics_by_preset)
    goals = _goal_assessment(metrics_by_preset, pairwise)
    tier_s = assess_tier_goals(metrics_by_preset, pairwise)

    knobs_raw, trial_meta = _swap_knobs_snapshot(
        swap_preset=config.swap_preset,
        v7_optuna_json=resolved_v7_json,
        trial_number=resolved_trial,
    )
    fpa015_focus = _fpa015_focus_snapshot(fpa015_baseline_json)

    foc = metrics_dict.get("focus", {})
    combo_focus = {
        "overall_recovery_rate_pct": foc.get("overall_recovery_rate_pct"),
        "year_2025_recovery_rate_pct": foc.get("year_2025_recovery_rate_pct"),
        "year_2026_ytd_recovery_rate_pct": foc.get("year_2026_ytd_recovery_rate_pct"),
        "purchase_rate": foc.get("purchase_rate"),
        "n_bets": foc.get("n_bets"),
    }
    delta_vs_fpa015: dict[str, float | None] = {}
    if fpa015_focus:
        for key in (
            "overall_recovery_rate_pct",
            "year_2025_recovery_rate_pct",
            "year_2026_ytd_recovery_rate_pct",
            "purchase_rate",
        ):
            combo_val = combo_focus.get(key)
            base_val = fpa015_focus.get(key)
            if isinstance(combo_val, (int, float)) and isinstance(base_val, (int, float)):
                delta_vs_fpa015[key] = float(combo_val) - float(base_val)
            else:
                delta_vs_fpa015[key] = None

    milp_trials = {
        "standard": resolved_trial if config.swap_preset == "standard" else DEFAULT_L4_STANDARD_TRIAL_NUMBER,
        "focus": resolved_trial if config.swap_preset == "focus" else DEFAULT_L4_FOCUS_TRIAL_NUMBER,
        "defensive": resolved_trial if config.swap_preset == "defensive" else DEFAULT_PG7_TRIAL_NUMBER,
    }

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "review_id": config.review_id,
        "lane_id": config.lane_id,
        "method": config.method,
        "variant_id": config.variant_id,
        "swap_preset": config.swap_preset,
        "milp_swap_trial": resolved_trial,
        "milp_swap_source": str(resolved_v7_json),
        "milp_trials": milp_trials,
        "milp_cache_root": str(l4_cache_root),
        "gate_bundle_meta": gate_meta,
        "gate_configs": {key: gate_configs[key].to_dict() for key in gate_configs},
        "swap_knobs": knobs_raw,
        "swap_v7_trial_meta": trial_meta,
        "objective_mode": objective_mode,
        "adoption_tier": tier,
        "objective_score": score,
        "goal_assessment": goals,
        "tier_s_assessment": tier_s,
        "per_preset_metrics": metrics_dict,
        "pairwise_stats": pairwise,
        "fpa015_baseline_json": str(fpa015_baseline_json),
        "fpa015_baseline_tier": fpa015_focus.get("adoption_tier") if fpa015_focus else None,
        "fpa015_focus_baseline": fpa015_focus,
        "combo_focus_metrics": combo_focus,
        "delta_focus_vs_fpa015": delta_vs_fpa015,
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
        "note": (
            f"差し替え={config.swap_preset} PG-L4-7 trial #{resolved_trial} · "
            f"ゲート=FPA015 {DEFAULT_FPA015_GATE_SUMMARY}"
        ),
    }

    json_path = resolved_output / config.default_output_json
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    manifest["json_path"] = str(json_path)

    logger.info(
        "phase3_milp_swap_combo_audit_complete",
        variant_id=config.variant_id,
        swap_preset=config.swap_preset,
        trial=resolved_trial,
        tier=tier,
        tier_s_adoption=tier_s["adoption_tier"],
        json_path=str(json_path),
    )
    return manifest
