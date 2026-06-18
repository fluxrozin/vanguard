"""L4 Phase 2 PG-L4-4: 系別購入後ゲート Optuna (L4 MILP キャッシュ入力 · joint 禁止)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    DEFAULT_PG3_GATE_TRIAL_NUMBER,
    DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    DEFAULT_OPTUNA_SEED,
    ObjectiveMode,
    PresetGateConfig,
    PresetKey,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    describe_search_space,
    evaluate_trial_gate_bundle,
    g_band_met,
    g_pr_product_order,
    gate_config_from_trial_params,
    identity_gate_trial_params,
    load_pg3_trial_params,
    suggest_preset_gate_config,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    build_l4_milp_purchased_cache,
    load_l4_milp_purchased_cache,
    resolve_l4_milp_cache_paths,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_postpurchase_gates")
DEFAULT_TRIALS_L4 = 80
SEARCH_SPACE_VERSION = "l4_postpurchase_gate_v1"
_IDENTITY_GATE = PresetGateConfig()
PRESET_KEYS: tuple[PresetKey, ...] = ("standard", "focus", "defensive")


def output_json_name_for_preset(preset: PresetKey) -> str:
    """系別 Optuna 成果物 JSON 名を返す."""
    return f"stage1_l4_postpurchase_gate_{preset}_optuna.json"


def study_name_for_preset(preset: PresetKey) -> str:
    """系別 Optuna study 名を返す."""
    return f"stage1_l4_postpurchase_gate_{preset}_optuna"


def identity_gate_trial_params_for_preset(prefix: PresetKey) -> dict[str, Any]:
    """1 系分の identity ゲート trial params を返す."""
    all_params = identity_gate_trial_params()
    return {key: value for key, value in all_params.items() if key.startswith(f"{prefix}_")}


def warm_start_params_for_preset(
    warm_start_json: Path,
    trial_number: int,
    target_preset: PresetKey,
) -> dict[str, Any]:
    """PG-3 warm-start から対象系の params だけを抽出する."""
    all_params = load_pg3_trial_params(warm_start_json, trial_number)
    prefix = f"{target_preset}_"
    return {key: value for key, value in all_params.items() if key.startswith(prefix)}


def suggest_single_preset_gate_configs(trial: object, target_preset: PresetKey) -> dict[PresetKey, PresetGateConfig]:
    """対象系のみ探索 · 他系は identity ゲート."""
    configs: dict[PresetKey, PresetGateConfig] = {}
    for key in PRESET_KEYS:
        if key == target_preset:
            configs[key] = suggest_preset_gate_config(trial, key)
        else:
            configs[key] = _IDENTITY_GATE
    return configs


def gate_configs_from_single_preset_trial_params(
    params: dict[str, Any],
    target_preset: PresetKey,
) -> dict[PresetKey, PresetGateConfig]:
    """単系 trial params から 3 系ゲート設定を復元する."""
    return {
        key: gate_config_from_trial_params(params, key) if key == target_preset else _IDENTITY_GATE
        for key in PRESET_KEYS
    }


def describe_l4_postpurchase_gate_lane(target_preset: PresetKey) -> dict[str, Any]:
    """PG-L4-4 系別ゲート探索の lane メタデータ."""
    return {
        "lane_id": "PG-L4-4",
        "target_preset": target_preset,
        "search_space_version": SEARCH_SPACE_VERSION,
        "joint_study_forbidden": True,
        "milp_fixed": "PG-L4-1 #56 standard · PG-L4-2 #16 focus · PG-7 #17 defensive",
        "objective_mode_default": "v3_g_band",
        "cache_profile": "l4_milp_purchased",
    }


def describe_l4_postpurchase_gate_search_space(target_preset: PresetKey) -> dict[str, Any]:
    """PG-L4-4 探索空間メタデータ."""
    base = describe_search_space(objective_mode="v3_g_band")
    lane = describe_l4_postpurchase_gate_lane(target_preset)
    return {
        "version": SEARCH_SPACE_VERSION,
        "lane": lane,
        "target_preset": target_preset,
        "pg3_search_space": base,
        "params_per_study": base.get("params_per_preset"),
        "other_presets": "identity_gate_fixed",
    }


def run_l4_postpurchase_gate_optuna(
    target_preset: PresetKey,
    *,
    cache_root: Path = DEFAULT_CACHE_ROOT,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    n_trials: int = DEFAULT_TRIALS_L4,
    seed: int = DEFAULT_OPTUNA_SEED,
    objective_mode: ObjectiveMode = "v3_g_band",
    warm_start_json: Path = DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
    warm_start_trial_number: int = DEFAULT_PG3_GATE_TRIAL_NUMBER,
    enqueue_identity_gate_trial: bool = True,
    regenerate_cache: bool = False,
    output_json_name: str | None = None,
) -> dict[str, Any]:
    """1 系の購入後ゲート Optuna を実行し JSON を保存する."""
    import optuna

    if objective_mode != "v3_g_band":
        msg = "PG-L4-4 は v3_g_band 目的のみ対応"
        raise ValueError(msg)

    cache_paths = resolve_l4_milp_cache_paths(cache_root)
    if regenerate_cache or not all(path.is_file() for path in cache_paths.values()):
        build_l4_milp_purchased_cache(output_root=cache_root)

    purchased_by_key = load_l4_milp_purchased_cache(cache_root)
    scoring_baseline = compute_no_gate_baseline_from_cache(purchased_by_key)
    baseline_source = "l4_milp_no_gate_from_cache"

    output_root.mkdir(parents=True, exist_ok=True)
    study_name = study_name_for_preset(target_preset)
    resolved_json_name = output_json_name or output_json_name_for_preset(target_preset)

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        configs = suggest_single_preset_gate_configs(trial, target_preset)
        metrics, pairwise, score, tier = evaluate_trial_gate_bundle(
            purchased_by_key,
            configs,
            objective_mode=objective_mode,
            scoring_baseline=scoring_baseline,
        )
        pr_foc = metrics["focus"].purchase_rate
        pr_std = metrics["standard"].purchase_rate
        pr_def = metrics["defensive"].purchase_rate
        trial.set_user_attr("tier", tier)
        trial.set_user_attr("target_preset", target_preset)
        trial.set_user_attr("g_band_met", g_band_met(metrics))
        trial.set_user_attr("g_pr_product_order", g_pr_product_order(pr_foc, pr_std, pr_def))
        trial.set_user_attr("gate_configs", {k: v.to_dict() for k, v in configs.items()})
        trial.set_user_attr("per_preset_metrics", _metrics_to_dict(metrics))
        trial.set_user_attr("pairwise", pairwise)
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "tier": tier,
                "g_band_met": g_band_met(metrics),
                "g_pr_product_order": g_pr_product_order(pr_foc, pr_std, pr_def),
                "params": dict(trial.params),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=study_name, sampler=sampler)

    if enqueue_identity_gate_trial:
        study.enqueue_trial(identity_gate_trial_params_for_preset(target_preset))
        logger.info("l4_postpurchase_gate_identity_enqueued", target_preset=target_preset)

    if warm_start_json.is_file():
        warm_params = warm_start_params_for_preset(
            warm_start_json,
            warm_start_trial_number,
            target_preset,
        )
        if warm_params:
            study.enqueue_trial(warm_params)
            logger.info(
                "l4_postpurchase_gate_warm_start",
                target_preset=target_preset,
                warm_start_json=str(warm_start_json),
                warm_start_trial_number=warm_start_trial_number,
            )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_configs = gate_configs_from_single_preset_trial_params(
        dict(best_trial.params),
        target_preset,
    )
    best_metrics, best_pairwise, best_score, best_tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        best_configs,
        objective_mode=objective_mode,
        scoring_baseline=scoring_baseline,
    )
    best_pr_foc = best_metrics["focus"].purchase_rate
    best_pr_std = best_metrics["standard"].purchase_rate
    best_pr_def = best_metrics["defensive"].purchase_rate
    best_g_band_met = g_band_met(best_metrics)
    best_g_pr_product_order = g_pr_product_order(best_pr_foc, best_pr_std, best_pr_def)

    tier_groups: dict[str, list[dict[str, Any]]] = {t: [] for t in ("S", "A", "B", "C", "—")}
    for row in trial_summaries:
        tier_key = str(row.get("tier", "—"))
        if tier_key in tier_groups:
            tier_groups[tier_key].append(row)
    for tier_key in tier_groups:
        tier_groups[tier_key] = sorted(tier_groups[tier_key], key=lambda r: float(r.get("score", 0.0)), reverse=True)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_postpurchase_gate_optuna_single_preset",
        "lane_id": "PG-L4-4",
        "target_preset": target_preset,
        "objective_mode": objective_mode,
        "input_cache_profile": "l4_milp_purchased",
        "search_space": describe_l4_postpurchase_gate_search_space(target_preset),
        "cache_paths": {k: str(cache_paths[k]) for k in cache_paths},
        "scoring_baseline": scoring_baseline,
        "scoring_baseline_source": baseline_source,
        "n_trials": n_trials,
        "seed": seed,
        "study_name": study_name,
        "warm_start_json": str(warm_start_json) if warm_start_json.is_file() else None,
        "warm_start_trial_number": warm_start_trial_number if warm_start_json.is_file() else None,
        "enqueue_identity_gate_trial": enqueue_identity_gate_trial,
        "g_band_met": best_g_band_met,
        "g_pr_product_order": best_g_pr_product_order,
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "tier": best_tier,
            "g_band_met": best_g_band_met,
            "g_pr_product_order": best_g_pr_product_order,
            "params": dict(best_trial.params),
            "gate_configs": {k: v.to_dict() for k, v in best_configs.items()},
            "per_preset_metrics": _metrics_to_dict(best_metrics),
            "pairwise": best_pairwise,
        },
        "plateau": plateau,
        "correlation_matrix": best_pairwise,
        "per_preset_metrics": _metrics_to_dict(best_metrics),
        "tier_summary": {tier: {"count": len(rows), "top_trials": rows[:10]} for tier, rows in tier_groups.items()},
        "trial_summaries": trial_summaries,
    }
    json_path = output_root / resolved_json_name
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "l4_postpurchase_gate_optuna_complete",
        target_preset=target_preset,
        json_path=str(json_path),
        best_score=best_score,
        best_tier=best_tier,
        g_band_met=best_g_band_met,
    )
    artifact["json_path"] = str(json_path)
    return artifact


def load_l4_postpurchase_best_gate_bundle(
    gate_output_root: Path,
    *,
    standard_json: Path | None = None,
    focus_json: Path | None = None,
    defensive_json: Path | None = None,
) -> tuple[dict[PresetKey, PresetGateConfig], dict[str, Any]]:
    """PG-L4-4 系別 Optuna JSON の best trial から 3 系ゲート束を組み立てる."""
    json_paths: dict[PresetKey, Path] = {
        "standard": standard_json or (gate_output_root / output_json_name_for_preset("standard")),
        "focus": focus_json or (gate_output_root / output_json_name_for_preset("focus")),
        "defensive": defensive_json or (gate_output_root / output_json_name_for_preset("defensive")),
    }
    configs: dict[PresetKey, PresetGateConfig] = {}
    trials: dict[str, Any] = {}
    scores: dict[str, Any] = {}
    tiers: dict[str, Any] = {}
    for key, path in json_paths.items():
        if not path.is_file():
            msg = f"PG-L4-4 Optuna JSON が無い: {path}"
            raise FileNotFoundError(msg)
        payload = json.loads(path.read_text(encoding="utf-8"))
        best_raw = payload.get("best_trial")
        if not isinstance(best_raw, dict):
            msg = f"best_trial が無い: {path}"
            raise ValueError(msg)
        gate_configs_raw = best_raw.get("gate_configs")
        if not isinstance(gate_configs_raw, dict):
            msg = f"gate_configs が無い: {path}"
            raise ValueError(msg)
        preset_gate_raw = gate_configs_raw.get(key)
        if not isinstance(preset_gate_raw, dict):
            msg = f"{key} gate_configs が無い: {path}"
            raise ValueError(msg)
        configs[key] = PresetGateConfig.from_dict(cast(dict[str, Any], preset_gate_raw))
        trials[key] = int(best_raw.get("number", -1))
        scores[key] = best_raw.get("score")
        tiers[key] = best_raw.get("tier")
    meta: dict[str, Any] = {
        "lane_id": "PG-L4-4",
        "gate_output_root": str(gate_output_root),
        "trial_numbers": trials,
        "trial_scores": scores,
        "single_preset_tiers": tiers,
        "json_paths": {k: str(json_paths[k]) for k in json_paths},
    }
    return configs, meta


def run_l4_postpurchase_gate_optuna_all_presets(
    *,
    cache_root: Path = DEFAULT_CACHE_ROOT,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    n_trials: int = DEFAULT_TRIALS_L4,
    seed: int = DEFAULT_OPTUNA_SEED,
    warm_start_json: Path = DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
    warm_start_trial_number: int = DEFAULT_PG3_GATE_TRIAL_NUMBER,
    regenerate_cache: bool = False,
) -> dict[str, Any]:
    """3 系を順次 Optuna する (各 study は独立 · joint 禁止)."""
    results: dict[str, Any] = {}
    for preset in PRESET_KEYS:
        results[preset] = run_l4_postpurchase_gate_optuna(
            preset,
            cache_root=cache_root,
            output_root=output_root,
            n_trials=n_trials,
            seed=seed,
            warm_start_json=warm_start_json,
            warm_start_trial_number=warm_start_trial_number,
            regenerate_cache=regenerate_cache and preset == PRESET_KEYS[0],
        )
    summary_path = output_root / "stage1_l4_postpurchase_gates_summary.json"
    summary = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_postpurchase_gate_optuna_all_presets",
        "lane_id": "PG-L4-4",
        "n_trials_per_preset": n_trials,
        "results": results,
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    summary["summary_path"] = str(summary_path)
    logger.info("l4_postpurchase_gate_all_presets_complete", summary_path=str(summary_path))
    return summary
