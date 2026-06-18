"""PG-L4-7d best ゲート束 + MILP 組合せ全窓監査."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import _goal_assessment
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    ObjectiveMode,
    PresetGateConfig,
    PresetKey,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_REMEDIATION_CONFIG,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_FOCUS7B_TRIAL_NUMBER,
    DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    DEFAULT_FPA015_BASELINE_JSON,
    SwapPreset,
    _fpa015_focus_snapshot,
    collect_phase3_milp_swap_purchased,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_GATE7D_FPA015_OUTPUT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import (
    gate_configs_from_bundle_trial_params,
)
from vanguard.analysis.stage1_l4_tier_s_goals import assess_tier_goals

logger = structlog.get_logger()

DEFAULT_GATE7D_FPA015_JSON = DEFAULT_GATE7D_FPA015_OUTPUT / "stage1_l4_postpurchase_gate_v7_optuna.json"
DEFAULT_GATE7D_FPA015_BEST_TRIAL = 21
DEFAULT_GATE7D_FOCUS69_JSON = DEFAULT_GATE7D_FPA015_OUTPUT / "focus69_v7" / "stage1_l4_postpurchase_gate_v7_optuna.json"
DEFAULT_GATE7D_FOCUS69_BEST_TRIAL = 44

PRESET_KEYS: tuple[PresetKey, ...] = ("standard", "focus", "defensive")


@dataclass(frozen=True, slots=True)
class Gate7dComboConfig:
    """PG-L4-7d ゲート束 + MILP 組合せ監査の正本メタデータ."""

    variant_id: str
    label: str
    lane_id: str
    milp_summary: str
    gate_summary: str
    swap_preset: SwapPreset | None
    gate7d_optuna_json: Path
    gate7d_trial_number: int
    default_output_root: Path
    default_output_json: str
    focus_v7_optuna_json: Path = DEFAULT_FOCUS7B_V7_OPTUNA_JSON
    focus_trial_number: int = DEFAULT_FOCUS7B_TRIAL_NUMBER


FPA015_GATE7D_COMBO_CONFIG = Gate7dComboConfig(
    variant_id="fpa015_gate7d_best",
    label="FPA015 MILP + PG-L4-7d best #21",
    lane_id="PG-L4-7d-x-FPA015-MILP",
    milp_summary="PG-L4-1 #56 · PG-L4-2 #16 · PG-7 #17",
    gate_summary="PG-L4-7d joint #21",
    swap_preset=None,
    gate7d_optuna_json=DEFAULT_GATE7D_FPA015_JSON,
    gate7d_trial_number=DEFAULT_GATE7D_FPA015_BEST_TRIAL,
    default_output_root=Path("artifacts/monitoring/stage1_l4_fpa015_gate7d_combo"),
    default_output_json="fpa015_gate7d_combo_audit.json",
)

FOCUS69_GATE7D_COMBO_CONFIG = Gate7dComboConfig(
    variant_id="focus69_gate7d_best",
    label="PG-L4-7b #69 + PG-L4-7d focus69 best #44",
    lane_id="PG-L4-7b-x-PG-L4-7d",
    milp_summary="PG-L4-1 #56 · PG-L4-7b #69 · PG-7 #17",
    gate_summary="PG-L4-7d focus69 joint #44",
    swap_preset="focus",
    gate7d_optuna_json=DEFAULT_GATE7D_FOCUS69_JSON,
    gate7d_trial_number=DEFAULT_GATE7D_FOCUS69_BEST_TRIAL,
    default_output_root=Path("artifacts/monitoring/stage1_l4_focus69_gate7d_combo"),
    default_output_json="focus69_gate7d_combo_audit.json",
)

FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG = Gate7dComboConfig(
    variant_id="focus69_gate7d21_hybrid",
    label="PG-L4-7b #69 + PG-L4-7d FPA015 best #21",
    lane_id="PG-L4-7b-x-PG-L4-7d-FPA015",
    milp_summary="PG-L4-1 #56 · PG-L4-7b #69 · PG-7 #17",
    gate_summary="PG-L4-7d joint #21",
    swap_preset="focus",
    gate7d_optuna_json=DEFAULT_GATE7D_FPA015_JSON,
    gate7d_trial_number=DEFAULT_GATE7D_FPA015_BEST_TRIAL,
    default_output_root=Path("artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo"),
    default_output_json="focus69_gate7d21_hybrid_combo_audit.json",
)


def load_gate7d_bundle_from_json(
    gate7d_json: Path,
    *,
    trial_number: int,
) -> tuple[dict[PresetKey, PresetGateConfig], dict[str, Any]]:
    """PG-L4-7d Optuna JSON から指定 trial の 3 系ゲート束を読み込む."""
    if not gate7d_json.is_file():
        msg = f"PG-L4-7d Optuna JSON が無い: {gate7d_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(gate7d_json.read_text(encoding="utf-8"))

    best_raw = payload.get("best_trial")
    if isinstance(best_raw, dict) and int(best_raw.get("number", -1)) == trial_number:
        gate_configs_raw = best_raw.get("gate_configs")
        if isinstance(gate_configs_raw, dict):
            configs = {
                key: PresetGateConfig.from_dict(cast(dict[str, Any], gate_configs_raw[key]))
                for key in PRESET_KEYS
                if key in gate_configs_raw
            }
            if len(configs) == 3:
                meta: dict[str, Any] = {
                    "gate7d_trial": trial_number,
                    "gate7d_source": str(gate7d_json),
                    "lane_id": payload.get("lane_id"),
                    "milp_input": payload.get("milp_input"),
                }
                return configs, meta

    for row in payload.get("trial_summaries", []):
        if not isinstance(row, dict):
            continue
        if int(row.get("trial", -1)) != trial_number:
            continue
        params = row.get("params")
        if isinstance(params, dict):
            configs = gate_configs_from_bundle_trial_params(cast(dict[str, Any], params))
            meta = {
                "gate7d_trial": trial_number,
                "gate7d_source": str(gate7d_json),
                "lane_id": payload.get("lane_id"),
                "milp_input": payload.get("milp_input"),
            }
            return configs, meta

    msg = f"PG-L4-7d trial #{trial_number} が JSON に無い: {gate7d_json}"
    raise ValueError(msg)


def run_gate7d_combo_audit(
    config: Gate7dComboConfig,
    *,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path | None = None,
    work_root: Path | None = None,
    objective_mode: ObjectiveMode = "v3_g_band",
) -> dict[str, Any]:
    """MILP + PG-L4-7d ゲート束の 3 系全窓監査を実行する."""
    resolved_output = output_root or config.default_output_root
    resolved_output.mkdir(parents=True, exist_ok=True)
    resolved_work = work_root or (resolved_output / f"_work_{config.variant_id}")

    gate_configs, gate_meta = load_gate7d_bundle_from_json(
        config.gate7d_optuna_json,
        trial_number=config.gate7d_trial_number,
    )

    if config.swap_preset is None:
        purchased_by_key = load_l4_milp_purchased_cache(l4_cache_root)
    else:
        purchased_by_key = collect_phase3_milp_swap_purchased(
            swap_preset=config.swap_preset,
            v7_optuna_json=config.focus_v7_optuna_json,
            trial_number=config.focus_trial_number,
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

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "variant_id": config.variant_id,
        "lane_id": config.lane_id,
        "method": "gate7d_milp_combo_audit",
        "milp_summary": config.milp_summary,
        "gate_summary": config.gate_summary,
        "swap_preset": config.swap_preset,
        "gate7d_optuna_json": str(config.gate7d_optuna_json),
        "gate7d_trial_number": config.gate7d_trial_number,
        "gate_bundle_meta": gate_meta,
        "gate_configs": {key: gate_configs[key].to_dict() for key in gate_configs},
        "objective_mode": objective_mode,
        "adoption_tier": tier,
        "objective_score": score,
        "goal_assessment": goals,
        "tier_s_assessment": tier_s,
        "per_preset_metrics": metrics_dict,
        "pairwise_stats": pairwise,
        "fpa015_baseline_json": str(fpa015_baseline_json),
        "fpa015_focus_baseline": fpa015_focus,
        "combo_focus_metrics": combo_focus,
        "delta_focus_vs_fpa015": delta_vs_fpa015,
        "note": f"MILP={config.milp_summary} · ゲート={config.gate_summary}",
    }

    json_path = resolved_output / config.default_output_json
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    manifest["json_path"] = str(json_path)

    logger.info(
        "gate7d_combo_audit_complete",
        variant_id=config.variant_id,
        tier=tier,
        gate7d_trial=config.gate7d_trial_number,
        json_path=str(json_path),
    )
    return manifest
