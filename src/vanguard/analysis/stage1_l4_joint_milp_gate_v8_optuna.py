"""L4 Phase 4 PG-L4-8a: 利益最大 MILP + joint ゲート束 Tier S 共同 Optuna."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    DEFAULT_OPTUNA_SEED,
    PresetGateConfig,
    PresetKey,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    describe_search_space,
    evaluate_trial_gate_bundle,
    suggest_preset_gate_config,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FocusConcentrationSpec,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_dict,
    focus_throttle_knobs_from_trial,
    focus_throttle_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_REMEDIATION_CONFIG,
)
from vanguard.analysis.stage1_l4_focus_milp_optuna import focus_throttle_knobs_to_trial_params
from vanguard.analysis.stage1_l4_focus_milp_v7_optuna import load_fixed_l4_standard_defensive_purchased
from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    DEFAULT_GATE7D_FPA015_BEST_TRIAL,
    DEFAULT_GATE7D_FPA015_JSON,
    load_gate7d_bundle_from_json,
)
from vanguard.analysis.stage1_l4_joint_milp_gate_v8_goals import (
    DEFAULT_SCORING_MODE,
    L4_JOINT_MILP_GATE_V8_LANE_ID,
    L4_JOINT_MILP_GATE_V8_SEARCH_SPACE_VERSION,
    ScoringMode,
    describe_l4_joint_milp_gate_v8_lane,
    score_l4_postpurchase_gate_v7_bundle,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    build_l4_milp_purchased_cache,
    load_l4_milp_purchased_cache,
    resolve_l4_milp_cache_paths,
)
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_FOCUS7B_TRIAL_NUMBER,
    DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    load_focus_v7_throttle_knobs,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import (
    gate_bundle_trial_params_from_configs,
    gate_configs_from_bundle_trial_params,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_joint_milp_gate_v8")
DEFAULT_OUTPUT_JSON = "stage1_l4_joint_milp_gate_v8_optuna.json"
DEFAULT_TRIALS = 80
OPTUNA_STUDY_NAME = "stage1_l4_joint_milp_gate_v8"
PRESET_KEYS: tuple[PresetKey, ...] = ("standard", "focus", "defensive")


def format_joint_milp_gate_v8_command() -> str:
    """PG-L4-8a Optuna の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-joint-milp-gate-v8-optuna"


def describe_l4_joint_milp_gate_v8_search_space() -> dict[str, Any]:
    """PG-L4-8a 探索空間メタデータ."""
    gate_base = describe_search_space(objective_mode="v3_g_band")
    lane = describe_l4_joint_milp_gate_v8_lane()
    gate_params = int(gate_base.get("params_per_preset", 0))
    return {
        "version": L4_JOINT_MILP_GATE_V8_SEARCH_SPACE_VERSION,
        "lane": lane,
        "focus_milp_params": 10,
        "gate_params_per_preset": gate_params,
        "total_gate_params": gate_params * 3 if gate_params else None,
        "joint_study": True,
    }


def hybrid_warm_start_trial_params(
    *,
    focus_v7_json: Path = DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    focus_trial: int = DEFAULT_FOCUS7B_TRIAL_NUMBER,
    gate7d_json: Path = DEFAULT_GATE7D_FPA015_JSON,
    gate_trial: int = DEFAULT_GATE7D_FPA015_BEST_TRIAL,
) -> dict[str, Any]:
    """FPA016 ハイブリッド (#69 MILP + 7d #21 ゲート) の enqueue params を組み立てる."""
    knobs_raw, _ = load_focus_v7_throttle_knobs(focus_v7_json, trial_number=focus_trial)
    knobs = focus_throttle_knobs_from_dict(cast(dict[str, object], knobs_raw))
    gate_configs, _ = load_gate7d_bundle_from_json(gate7d_json, trial_number=gate_trial)
    return {
        **focus_throttle_knobs_to_trial_params(knobs),
        **gate_bundle_trial_params_from_configs(gate_configs),
    }


def run_l4_joint_milp_gate_v8_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
    focus_v7_json: Path = DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
    focus_warm_trial: int = DEFAULT_FOCUS7B_TRIAL_NUMBER,
    gate7d_json: Path = DEFAULT_GATE7D_FPA015_JSON,
    gate_warm_trial: int = DEFAULT_GATE7D_FPA015_BEST_TRIAL,
    enqueue_hybrid_warm_start: bool = True,
    regenerate_cache: bool = False,
) -> dict[str, Any]:
    """PG-L4-8a: 利益最大 MILP + joint ゲート束の Tier S 共同 Optuna を実行する."""
    import optuna

    cache_paths = resolve_l4_milp_cache_paths(l4_cache_root)
    if regenerate_cache or not all(path.is_file() for path in cache_paths.values()):
        build_l4_milp_purchased_cache(output_root=l4_cache_root)

    resolved_work = work_root or (output_root / "_work_joint_v8")
    resolved_work.mkdir(parents=True, exist_ok=True)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_standard, fixed_defensive, fixed_cache_meta = load_fixed_l4_standard_defensive_purchased(l4_cache_root)
    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec: FocusConcentrationSpec | None = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )

    scoring_baseline = compute_no_gate_baseline_from_cache(load_l4_milp_purchased_cache(l4_cache_root))

    trial_summaries: list[dict[str, Any]] = []
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial: optuna.Trial) -> float:
        focus_knobs = focus_throttle_knobs_from_trial(trial)
        gate_configs: dict[PresetKey, PresetGateConfig] = {
            key: suggest_preset_gate_config(trial, key) for key in PRESET_KEYS
        }
        focus_purchased = collect_focus_purchased_with_throttle_knobs(
            focus_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            focus_spec=focus_spec,
            params_toml=params_toml,
            max_races_per_window=0,
        )
        purchased_by_key: dict[PresetKey, pd.DataFrame] = {
            "standard": fixed_standard,
            "focus": focus_purchased,
            "defensive": fixed_defensive,
        }
        metrics, pairwise, _legacy_score, legacy_tier = evaluate_trial_gate_bundle(
            purchased_by_key,
            gate_configs,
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
        trial.set_user_attr("focus_throttle_knobs", focus_throttle_knobs_to_dict(focus_knobs))
        trial.set_user_attr("gate_configs", {k: v.to_dict() for k, v in gate_configs.items()})
        trial.set_user_attr("per_preset_metrics", _metrics_to_dict(metrics))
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
                "focus_throttle_knobs": focus_throttle_knobs_to_dict(focus_knobs),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=OPTUNA_STUDY_NAME, sampler=sampler)

    if enqueue_hybrid_warm_start:
        try:
            study.enqueue_trial(
                hybrid_warm_start_trial_params(
                    focus_v7_json=focus_v7_json,
                    focus_trial=focus_warm_trial,
                    gate7d_json=gate7d_json,
                    gate_trial=gate_warm_trial,
                )
            )
            logger.info(
                "joint_v8_hybrid_warm_start_enqueued",
                focus_trial=focus_warm_trial,
                gate_trial=gate_warm_trial,
            )
        except (FileNotFoundError, ValueError) as exc:
            logger.warning("joint_v8_hybrid_warm_start_skipped", error=str(exc))

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_gate_configs = gate_configs_from_bundle_trial_params(dict(best_trial.params))
    best_focus_knobs = focus_throttle_knobs_from_trial(best_trial)
    best_focus_purchased = collect_focus_purchased_with_throttle_knobs(
        best_focus_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=0,
    )
    best_purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": fixed_standard,
        "focus": best_focus_purchased,
        "defensive": fixed_defensive,
    }
    best_metrics, best_pairwise, _legacy_score, best_legacy_tier = evaluate_trial_gate_bundle(
        best_purchased,
        best_gate_configs,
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
        "method": "l4_joint_milp_gate_v8_optuna",
        "lane_id": L4_JOINT_MILP_GATE_V8_LANE_ID,
        "scoring_mode": scoring_mode,
        "fixed_cache_meta": fixed_cache_meta,
        "search_space": describe_l4_joint_milp_gate_v8_search_space(),
        "cache_paths": {k: str(cache_paths[k]) for k in cache_paths},
        "warm_start": {
            "focus_v7_json": str(focus_v7_json),
            "focus_trial": focus_warm_trial,
            "gate7d_json": str(gate7d_json),
            "gate_trial": gate_warm_trial,
        },
        "scoring_baseline": scoring_baseline,
        "n_trials": n_trials,
        "seed": seed,
        "study_name": OPTUNA_STUDY_NAME,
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
            "focus_throttle_knobs": focus_throttle_knobs_to_dict(best_focus_knobs),
            "gate_configs": {k: v.to_dict() for k, v in best_gate_configs.items()},
            "per_preset_metrics": _metrics_to_dict(best_metrics),
            "pairwise": best_pairwise,
            "score_detail": dict(best_detail),
        },
        "plateau": plateau,
        "per_preset_metrics": _metrics_to_dict(best_metrics),
        "tier_summary": {tier: {"count": len(rows), "top_trials": rows[:10]} for tier, rows in tier_groups.items()},
        "trial_summaries": trial_summaries,
        "reproduction": format_joint_milp_gate_v8_command(),
        "note": "Phase 4 PG-L4-8a · MILP x ゲート共同探索 · 本番 TOML 自動反映禁止",
    }

    json_path = output_root / DEFAULT_OUTPUT_JSON
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "joint_milp_gate_v8_optuna_complete",
        json_path=str(json_path),
        best_score=best_detail["score"],
        best_tier=best_detail["adoption_tier"],
        tier_s_pass_count=tier_s_pass_count,
    )
    return artifact
