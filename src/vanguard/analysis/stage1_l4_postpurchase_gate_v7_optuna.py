"""L4 Phase 3 PG-L4-7d: 購入後ゲート束 Tier S 向け Optuna."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    DEFAULT_OPTUNA_SEED,
    PresetGateConfig,
    PresetKey,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    describe_search_space,
    evaluate_trial_gate_bundle,
    gate_config_from_trial_params,
    identity_gate_trial_params,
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
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_FOCUS7B_TRIAL_NUMBER,
    DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    collect_phase3_milp_swap_purchased,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_GATE_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    load_l4_postpurchase_best_gate_bundle,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_goals import (
    DEFAULT_SCORING_MODE,
    L4_POSTPURCHASE_GATE_V7_LANE_ID,
    L4_POSTPURCHASE_GATE_V7_SEARCH_SPACE_VERSION,
    ScoringMode,
    describe_l4_postpurchase_gate_v7_lane,
    score_l4_postpurchase_gate_v7_bundle,
)
from vanguard.analysis.stage1_l4_standard_milp_v7_optuna import gate_config_to_trial_params

logger = structlog.get_logger()

MilpInput = Literal["fpa015_l4_cache", "focus69_v7"]
DEFAULT_MILP_INPUT: MilpInput = "fpa015_l4_cache"
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_postpurchase_gate_v7")
DEFAULT_OUTPUT_JSON = "stage1_l4_postpurchase_gate_v7_optuna.json"
DEFAULT_TRIALS = 80
OPTUNA_STUDY_NAME = "stage1_l4_postpurchase_gate_v7"
PRESET_KEYS: tuple[PresetKey, ...] = ("standard", "focus", "defensive")


def describe_l4_postpurchase_gate_v7_search_space() -> dict[str, Any]:
    """PG-L4-7d 探索空間メタデータ."""
    base = describe_search_space(objective_mode="v3_g_band")
    lane = describe_l4_postpurchase_gate_v7_lane()
    return {
        "version": L4_POSTPURCHASE_GATE_V7_SEARCH_SPACE_VERSION,
        "lane": lane,
        "joint_study": True,
        "params_per_preset": base.get("params_per_preset"),
        "total_gate_params": int(base.get("params_per_preset", 0)) * 3 if base.get("params_per_preset") else None,
    }


def gate_bundle_trial_params_from_configs(
    configs: dict[PresetKey, PresetGateConfig],
) -> dict[str, Any]:
    """3 系ゲート設定を Optuna enqueue 用 params に変換する."""
    params: dict[str, Any] = {}
    for key in PRESET_KEYS:
        params.update(gate_config_to_trial_params(configs[key], key))
    return params


def gate_configs_from_bundle_trial_params(params: dict[str, Any]) -> dict[PresetKey, PresetGateConfig]:
    """joint trial params から 3 系ゲート束を復元する."""
    return {key: gate_config_from_trial_params(params, key) for key in PRESET_KEYS}


DEFAULT_PATB1_GATE7D_JSON = Path(
    "artifacts/monitoring/stage1_patb1_l4_gate7d_optuna/stage1_l4_postpurchase_gate_v7_optuna.json"
)
PATB1_GATE7D_BEST_TRIAL = 79


def load_gate_v7_trial_params(optuna_json: Path, trial_number: int) -> dict[str, Any]:
    """PG-L4-7d Optuna JSON から指定 trial の joint params を読み込む."""
    if not optuna_json.is_file():
        msg = f"PG-L4-7d Optuna JSON が無い: {optuna_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json.read_text(encoding="utf-8"))
    best_raw = payload.get("best_trial")
    if isinstance(best_raw, dict) and int(best_raw.get("number", -1)) == trial_number:
        params = best_raw.get("params")
        if isinstance(params, dict):
            return dict(params)
    for row in payload.get("trial_summaries", []):
        if not isinstance(row, dict):
            continue
        if int(row.get("trial", -1)) == trial_number:
            params = row.get("params")
            if isinstance(params, dict):
                return dict(params)
    plateau = payload.get("plateau")
    if isinstance(plateau, dict):
        for key in ("top_50_trials", "top_10_trials"):
            trials = plateau.get(key)
            if not isinstance(trials, list):
                continue
            for trial in trials:
                if not isinstance(trial, dict):
                    continue
                if int(trial.get("number", -1)) == trial_number:
                    params = trial.get("params")
                    if isinstance(params, dict):
                        return dict(params)
    msg = f"PG-L4-7d trial #{trial_number} が JSON に無い: {optuna_json}"
    raise ValueError(msg)


def build_patb1pr_pr_tune_trial_params(
    *,
    patb1_json: Path = DEFAULT_PATB1_GATE7D_JSON,
    parent_trial: int = PATB1_GATE7D_BEST_TRIAL,
) -> dict[str, Any]:
    """PATB-1 gate #79 ベース · standard スロット PR-TUNE warm-start params."""
    from dataclasses import replace

    params = load_gate_v7_trial_params(patb1_json, parent_trial)
    configs = gate_configs_from_bundle_trial_params(params)
    configs["standard"] = replace(
        configs["standard"],
        halt_month_10=False,
        stake_scale_month_10=0.25,
    )
    return gate_bundle_trial_params_from_configs(configs)


def resolve_gate_v7_purchased_by_key(
    milp_input: MilpInput,
    *,
    cache_root: Path,
    focus69_v7_json: Path,
    focus69_trial: int,
    work_root: Path,
) -> dict[PresetKey, pd.DataFrame]:
    """MILP 入力プロファイルに応じた購入行キャッシュを返す."""
    if milp_input == "fpa015_l4_cache":
        return load_l4_milp_purchased_cache(cache_root)
    return collect_phase3_milp_swap_purchased(
        swap_preset="focus",
        v7_optuna_json=focus69_v7_json,
        trial_number=focus69_trial,
        l4_cache_root=cache_root,
        work_root=work_root,
    )


def run_l4_postpurchase_gate_v7_optuna(
    *,
    milp_input: MilpInput = DEFAULT_MILP_INPUT,
    cache_root: Path = DEFAULT_CACHE_ROOT,
    gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    focus69_v7_json: Path = DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    focus69_trial: int = DEFAULT_FOCUS7B_TRIAL_NUMBER,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
    enqueue_identity_gate_trial: bool = True,
    enqueue_fpa015_warm_start: bool = True,
    enqueue_patb1_warm_start: bool = False,
    regenerate_cache: bool = False,
    output_json_name: str | None = None,
) -> dict[str, Any]:
    """PG-L4-7d: 3 系ゲート束 joint Optuna を実行する."""
    import optuna

    cache_paths = resolve_l4_milp_cache_paths(cache_root)
    if regenerate_cache or not all(path.is_file() for path in cache_paths.values()):
        build_l4_milp_purchased_cache(output_root=cache_root)

    resolved_work = work_root or (output_root / "_work_gate_v7")
    purchased_by_key = resolve_gate_v7_purchased_by_key(
        milp_input,
        cache_root=cache_root,
        focus69_v7_json=focus69_v7_json,
        focus69_trial=focus69_trial,
        work_root=resolved_work,
    )
    scoring_baseline = compute_no_gate_baseline_from_cache(purchased_by_key)

    output_root.mkdir(parents=True, exist_ok=True)
    resolved_json_name = output_json_name or DEFAULT_OUTPUT_JSON
    trial_summaries: list[dict[str, Any]] = []

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial: optuna.Trial) -> float:
        configs: dict[PresetKey, PresetGateConfig] = {
            key: suggest_preset_gate_config(trial, key) for key in PRESET_KEYS
        }
        metrics, pairwise, _legacy_score, legacy_tier = evaluate_trial_gate_bundle(
            purchased_by_key,
            configs,
            objective_mode="v3_g_band",
            scoring_baseline=scoring_baseline,
        )
        detail = score_l4_postpurchase_gate_v7_bundle(
            metrics,
            pairwise,
            scoring_mode=scoring_mode,
        )
        score = float(detail["score"])
        trial.set_user_attr("tier", detail["adoption_tier"])
        trial.set_user_attr("legacy_tier", legacy_tier)
        trial.set_user_attr("tier_s_pass", detail["tier_s_pass"])
        trial.set_user_attr("g_roi", detail["g_roi"])
        trial.set_user_attr("g_year", detail["g_year"])
        trial.set_user_attr("g_pr", detail["g_pr"])
        trial.set_user_attr("g_corr", detail["g_corr"])
        trial.set_user_attr("gate_configs", {k: v.to_dict() for k, v in configs.items()})
        trial.set_user_attr("per_preset_metrics", _metrics_to_dict(metrics))
        std_dict = _metrics_to_dict(metrics).get("standard", {})
        if isinstance(std_dict, dict):
            trial.set_user_attr("standard_purchase_rate", std_dict.get("purchase_rate"))
            trial.set_user_attr("standard_overall_recovery_rate_pct", std_dict.get("overall_recovery_rate_pct"))
        trial.set_user_attr("pairwise", pairwise)
        trial.set_user_attr("score_detail", cast(dict[str, Any], dict(detail)))
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "tier": detail["adoption_tier"],
                "legacy_tier": legacy_tier,
                "tier_s_pass": detail["tier_s_pass"],
                "g_roi": detail["g_roi"],
                "g_year": detail["g_year"],
                "g_pr": detail["g_pr"],
                "g_corr": detail["g_corr"],
                "params": dict(trial.params),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=OPTUNA_STUDY_NAME, sampler=sampler)

    if enqueue_identity_gate_trial:
        study.enqueue_trial(identity_gate_trial_params())
        logger.info("gate_v7_identity_enqueued")

    if enqueue_fpa015_warm_start and gate_output_root.is_dir():
        try:
            fpa015_configs, gate_meta = load_l4_postpurchase_best_gate_bundle(gate_output_root)
            study.enqueue_trial(gate_bundle_trial_params_from_configs(fpa015_configs))
            logger.info(
                "gate_v7_fpa015_warm_start_enqueued",
                trial_numbers=gate_meta.get("trial_numbers"),
            )
        except (FileNotFoundError, ValueError) as exc:
            logger.warning("gate_v7_fpa015_warm_start_skipped", error=str(exc))

    if enqueue_patb1_warm_start:
        try:
            study.enqueue_trial(load_gate_v7_trial_params(DEFAULT_PATB1_GATE7D_JSON, PATB1_GATE7D_BEST_TRIAL))
            logger.info("gate_v7_patb1_trial79_warm_start_enqueued", trial=PATB1_GATE7D_BEST_TRIAL)
            study.enqueue_trial(build_patb1pr_pr_tune_trial_params())
            logger.info("gate_v7_patb1pr_pr_tune_warm_start_enqueued")
        except (FileNotFoundError, ValueError) as exc:
            logger.warning("gate_v7_patb1_warm_start_skipped", error=str(exc))

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_configs = gate_configs_from_bundle_trial_params(dict(best_trial.params))
    best_metrics, best_pairwise, _legacy_score, best_legacy_tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        best_configs,
        objective_mode="v3_g_band",
        scoring_baseline=scoring_baseline,
    )
    best_detail = score_l4_postpurchase_gate_v7_bundle(
        best_metrics,
        best_pairwise,
        scoring_mode=scoring_mode,
    )

    tier_s_pass_count = sum(1 for row in trial_summaries if row.get("tier_s_pass") is True)
    tier_groups: dict[str, list[dict[str, Any]]] = {t: [] for t in ("S", "A", "B", "C", "—")}
    for row in trial_summaries:
        tier_key = str(row.get("tier", "—"))
        if tier_key in tier_groups:
            tier_groups[tier_key].append(row)
    for tier_key in tier_groups:
        tier_groups[tier_key] = sorted(tier_groups[tier_key], key=lambda r: float(r.get("score", 0.0)), reverse=True)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_postpurchase_gate_v7_joint_optuna",
        "lane_id": L4_POSTPURCHASE_GATE_V7_LANE_ID,
        "milp_input": milp_input,
        "focus69_v7_json": str(focus69_v7_json) if milp_input == "focus69_v7" else None,
        "focus69_trial": focus69_trial if milp_input == "focus69_v7" else None,
        "scoring_mode": scoring_mode,
        "input_cache_profile": "l4_milp_purchased",
        "search_space": describe_l4_postpurchase_gate_v7_search_space(),
        "cache_paths": {k: str(cache_paths[k]) for k in cache_paths},
        "scoring_baseline": scoring_baseline,
        "n_trials": n_trials,
        "seed": seed,
        "study_name": OPTUNA_STUDY_NAME,
        "enqueue_identity_gate_trial": enqueue_identity_gate_trial,
        "enqueue_fpa015_warm_start": enqueue_fpa015_warm_start,
        "enqueue_patb1_warm_start": enqueue_patb1_warm_start,
        "tier_s_pass_count": tier_s_pass_count,
        "hard_pass_count": tier_s_pass_count if scoring_mode == "hard" else None,
        "best_trial": {
            "number": best_trial.number,
            "score": best_detail["score"],
            "tier": best_detail["adoption_tier"],
            "legacy_tier": best_legacy_tier,
            "tier_s_pass": best_detail["tier_s_pass"],
            "g_roi": best_detail["g_roi"],
            "g_year": best_detail["g_year"],
            "g_pr": best_detail["g_pr"],
            "g_corr": best_detail["g_corr"],
            "params": dict(best_trial.params),
            "gate_configs": {k: v.to_dict() for k, v in best_configs.items()},
            "per_preset_metrics": _metrics_to_dict(best_metrics),
            "pairwise": best_pairwise,
            "score_detail": dict(best_detail),
        },
        "plateau": plateau,
        "correlation_matrix": best_pairwise,
        "per_preset_metrics": _metrics_to_dict(best_metrics),
        "tier_summary": {tier: {"count": len(rows), "top_trials": rows[:10]} for tier, rows in tier_groups.items()},
        "trial_summaries": trial_summaries,
        "note": "Tier S 採点共通化 · joint 3 系ゲート · 本番 TOML 自動反映禁止",
    }

    json_path = output_root / resolved_json_name
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "gate_v7_optuna_complete",
        json_path=str(json_path),
        best_score=best_detail["score"],
        best_tier=best_detail["adoption_tier"],
        tier_s_pass_count=tier_s_pass_count,
        milp_input=milp_input,
    )
    return artifact
