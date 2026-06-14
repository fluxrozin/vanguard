"""volume_v2 + 購入後ゲート同時 Optuna (標準 PR 帯 · G-PR · 3 系 ROI)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    load_performance_audit_oof,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    COMBINED_CACHE_FILENAMES,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    DEFAULT_OUTPUT_ROOT as FPA013_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    ROI_TARGET_PCT,
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    apply_preset_postpurchase_gate,
    compute_no_gate_baseline_from_cache,
    compute_preset_pairwise_stats,
    compute_trial_objective_score,
    evaluate_preset_gated_metrics,
    evaluate_trial_gate_bundle,
    g_band_met,
    g_pr_product_order,
    gate_config_from_trial_params,
    suggest_preset_gate_config,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PRESET_PR_REFERENCE_BANDS,
    PresetKey,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import (
    DEFAULT_VOLUME_V2_OPTUNA_JSON,
    collect_volume_v2_triple_preset_purchased,
    load_volume_v2_best_knobs,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_REMEDIATION_CONFIG,
    DeployStandardVolumeV2Knobs,
    collect_standard_volume_v2_purchased,
    volume_v2_knobs_from_trial,
    volume_v2_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_OUTPUT_ROOT as VOLUME_V2_OUTPUT_ROOT,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = VOLUME_V2_OUTPUT_ROOT
DEFAULT_OUTPUT_JSON = "volume_v2_gates_joint_optuna.json"
DEFAULT_TRIALS = 50
DEFAULT_WARM_START_TRIAL = 15
OPTUNA_STUDY_NAME = "stage1_deploy_volume_v2_gates_joint"
SEARCH_SPACE_VERSION = "volume_v2_gates_joint_v1"
PERFORMANCE_AUDIT_N_RACES = 4961
DEFAULT_SEARCH_MAX_RACES = 500
DEFAULT_COMBINED_CACHE_ROOT = FPA013_OUTPUT_ROOT / "combined_remediation_purchased_cache"
DEFAULT_PG7_DEFENSIVE_CACHE = (
    Path("artifacts/monitoring/stage1_deploy_defensive_decouple/defensive_decouple_purchased_cache")
    / "defensive_purchased_defensive_decouple_cache.csv"
)
DEFAULT_VOLUME_V2_FOCUS_CACHE = (
    VOLUME_V2_OUTPUT_ROOT / "volume_v2_purchased_cache" / "focus_purchased_volume_v2_cache.csv"
)
_IDENTITY_GATE = PresetGateConfig()


def volume_v2_knobs_to_trial_params(knobs: DeployStandardVolumeV2Knobs) -> dict[str, Any]:
    """DeployStandardVolumeV2Knobs を Optuna enqueue 用 trial params に変換する."""
    return {
        "vol_doctrine_mode": knobs.doctrine_mode,
        "vol_objective_mode": knobs.objective_mode,
        "vol_wide_post_policy": knobs.wide_post_policy,
        "vol_selector_mode": knobs.selector_mode,
        "vol_bet_type_profile": knobs.portfolio_levers.bet_type_profile,
        "vol_min_total_expected_profit_jpy": knobs.race_gates.min_total_expected_profit_jpy,
        "vol_gate_min_profit_p10_jpy": knobs.race_gates.gate_min_profit_p10_jpy,
        "vol_gate_max_concentration_share": knobs.race_gates.gate_max_concentration_share,
        "vol_gate_min_ticket_count": knobs.race_gates.gate_min_ticket_count,
        "vol_min_distinct_horses": knobs.race_gates.min_distinct_horses,
        "vol_normalize_budget_jpy": knobs.portfolio_levers.normalize_budget_jpy,
        "vol_max_tickets_total": knobs.max_tickets_total,
        "vol_ev_threshold_bump": knobs.portfolio_levers.ev_threshold_bump,
        "vol_min_eri_delta": knobs.min_eri_delta,
        "vol_ev_threshold_relief": knobs.ev_threshold_relief,
        "vol_or_hit_weight": knobs.or_hit_weight,
        "vol_ticket_count_weight": knobs.ticket_count_weight,
    }


def load_volume_v2_trial_params(optuna_json_path: Path, trial_number: int) -> dict[str, Any]:
    """volume_v2 Optuna JSON から trial params を enqueue 用に返す."""
    knobs, _ = load_volume_v2_best_knobs(optuna_json_path, trial_number=trial_number)
    return volume_v2_knobs_to_trial_params(knobs)


def standard_focus_identity_gate_trial_params() -> dict[str, Any]:
    """標準・集中のみ identity ゲートの trial params (守備は固定)."""
    from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import SEARCH_SPACE_MONTHS

    params: dict[str, Any] = {}
    odds_suffixes = ("under_3", "3_5", "5_10", "10_20", "20_plus")
    for prefix in ("standard", "focus"):
        for month in SEARCH_SPACE_MONTHS:
            params[f"{prefix}_halt_month_{month:02d}"] = False
            params[f"{prefix}_stake_scale_month_{month:02d}"] = 1.0
        for suffix in odds_suffixes:
            params[f"{prefix}_exclude_odds_{suffix}"] = False
        params[f"{prefix}_apply_mode"] = "global"
    return params


def resolve_fixed_focus_defensive_cache(
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    *,
    pg7_defensive_cache: Path = DEFAULT_PG7_DEFENSIVE_CACHE,
    volume_v2_focus_cache: Path = DEFAULT_VOLUME_V2_FOCUS_CACHE,
) -> tuple[Path, Path, str]:
    """固定 focus / defensive キャッシュパスを解決する."""
    combined_focus = combined_cache_root / COMBINED_CACHE_FILENAMES["focus"]
    combined_def = combined_cache_root / COMBINED_CACHE_FILENAMES["defensive"]
    if combined_focus.is_file() and combined_def.is_file():
        return combined_focus, combined_def, "combined_remediation"

    if volume_v2_focus_cache.is_file() and pg7_defensive_cache.is_file():
        return volume_v2_focus_cache, pg7_defensive_cache, "volume_v2_focus_pg7_defensive"

    msg = (
        f"固定 focus/defensive キャッシュが無い: {combined_cache_root} または "
        f"{volume_v2_focus_cache} + {pg7_defensive_cache}"
    )
    raise FileNotFoundError(msg)


def load_fixed_focus_defensive_purchased(
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """固定 focus / defensive 購入行を読み込む."""
    focus_path, defensive_path, source = resolve_fixed_focus_defensive_cache(combined_cache_root)
    focus = pd.read_csv(focus_path)
    defensive = pd.read_csv(defensive_path)
    return focus, defensive, source


def _joint_goals(
    metrics: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
) -> dict[str, bool]:
    pr_std = metrics["standard"].purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    g_corr = True
    for row in pairwise:
        corr = row.get("return_correlation")
        if isinstance(corr, (int, float)) and abs(float(corr)) >= CORR_THRESHOLD:
            g_corr = False
        ov_a = row.get("overlap_pct_of_a")
        if isinstance(ov_a, (int, float)) and float(ov_a) >= OVERLAP_THRESHOLD:
            g_corr = False
    std_low, std_high = PRESET_PR_REFERENCE_BANDS["standard"]
    return {
        "g_band_met": g_band_met(metrics),
        "g_pr_product_order": g_pr_product_order(pr_foc, pr_std, pr_def),
        "g_roi_all": all((m.recovery_pct("overall") or 0.0) >= ROI_TARGET_PCT for m in metrics.values()),
        "standard_pr_in_band": std_low <= pr_std <= std_high,
        "g_corr": g_corr,
    }


def evaluate_volume_v2_gates_joint_trial(
    volume_knobs: DeployStandardVolumeV2Knobs,
    gate_configs: dict[PresetKey, PresetGateConfig],
    fixed_focus_purchased: pd.DataFrame,
    fixed_defensive_purchased: pd.DataFrame,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
    scoring_baseline: dict[PresetKey, dict[str, float]] | None = None,
) -> tuple[dict[PresetKey, PresetGatedMetrics], list[dict[str, Any]], float, dict[str, Any]]:
    """volume_v2 標準再収集 + 固定 focus/defensive + ゲート適用で評価する."""
    standard_raw = collect_standard_volume_v2_purchased(
        volume_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    purchased_by_key: dict[PresetKey, pd.DataFrame] = {
        "standard": standard_raw,
        "focus": fixed_focus_purchased.copy(),
        "defensive": fixed_defensive_purchased.copy(),
    }

    metrics, pairwise, score, tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        objective_mode="v3_g_band",
        scoring_baseline=scoring_baseline,
    )

    pr_std = metrics["standard"].purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    goals = _joint_goals(metrics, pairwise)
    detail = {
        "tier": tier,
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
        "goals": goals,
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
    }
    return metrics, pairwise, score, detail


def _evaluate_joint_on_window(
    volume_knobs: DeployStandardVolumeV2Knobs,
    gate_configs: dict[PresetKey, PresetGateConfig],
    *,
    oof_path: Path,
    remediation_config_path: Path,
    params_toml: Path,
    work_root: Path,
    max_races_per_window: int,
    fixed_focus: pd.DataFrame,
    fixed_defensive: pd.DataFrame,
    scoring_baseline: dict[PresetKey, dict[str, float]] | None,
) -> tuple[dict[PresetKey, PresetGatedMetrics], list[dict[str, Any]], dict[str, Any]]:
    """指定窓長で標準 MILP 再収集 + ゲート評価."""
    if max_races_per_window == 0:
        purchased = collect_volume_v2_triple_preset_purchased(
            volume_knobs,
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            params_toml=params_toml,
            work_root=work_root,
            max_races_per_window=0,
        )
        purchased["focus"] = fixed_focus.copy()
        purchased["defensive"] = fixed_defensive.copy()
        n_total_races = PERFORMANCE_AUDIT_N_RACES
    else:
        eval_paths, supplements, _ = _prepare_audit_eval_paths(
            oof_path,
            performance_test_start=PERFORMANCE_TEST_START,
            performance_test_end=PERFORMANCE_TEST_END,
            tmp_root=work_root,
        )
        standard_raw = collect_standard_volume_v2_purchased(
            volume_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
        )
        purchased = {
            "standard": standard_raw,
            "focus": fixed_focus.copy(),
            "defensive": fixed_defensive.copy(),
        }
        cfg = PerformanceAuditConfig(
            oof_path=oof_path,
            performance_test_start=PERFORMANCE_TEST_START,
            performance_test_end=PERFORMANCE_TEST_END,
        )
        oof_df, _ = load_performance_audit_oof(cfg)
        n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES
        n_total_races = min(n_total_races, max_races_per_window)

    gated_frames: dict[PresetKey, pd.DataFrame] = {}
    gated_metrics: dict[PresetKey, PresetGatedMetrics] = {}
    for key in ("standard", "focus", "defensive"):
        preset_key: PresetKey = key
        raw = purchased[preset_key]
        gated_frames[preset_key] = apply_preset_postpurchase_gate(raw, gate_configs[preset_key])
        gated_metrics[preset_key] = evaluate_preset_gated_metrics(
            raw,
            gate_configs[preset_key],
            preset_key=preset_key,
            n_total_races=n_total_races,
        )

    pairwise = compute_preset_pairwise_stats(gated_frames)
    score = compute_trial_objective_score(
        gated_metrics,
        pairwise,
        objective_mode="v3_g_band",
        scoring_baseline=scoring_baseline,
    )
    pr_std = gated_metrics["standard"].purchase_rate
    pr_foc = gated_metrics["focus"].purchase_rate
    pr_def = gated_metrics["defensive"].purchase_rate
    detail = {
        "score": score,
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
        "goals": _joint_goals(gated_metrics, pairwise),
        "overall_roi_pct": {k: gated_metrics[k].recovery_pct("overall") for k in gated_metrics},
    }
    return gated_metrics, pairwise, detail


def describe_volume_v2_gates_joint_search_space() -> dict[str, Any]:
    """volume_v2 + ゲート同時探索空間メタデータ."""
    return {
        "version": SEARCH_SPACE_VERSION,
        "objective": "v3_g_band_joint_volume_v2_and_standard_focus_gates",
        "study_name": OPTUNA_STUDY_NAME,
        "volume_v2_search": "standard MILP recollected each trial",
        "gate_search": "standard + focus postpurchase gates · defensive identity fixed",
        "fixed_presets": "focus + defensive from combined remediation or volume_v2+pg7 cache",
        "warm_start_trial": DEFAULT_WARM_START_TRIAL,
        "preset_pr_reference_bands": {k: list(v) for k, v in PRESET_PR_REFERENCE_BANDS.items()},
    }


def run_volume_v2_gates_joint_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    warm_start_json: Path = DEFAULT_VOLUME_V2_OPTUNA_JSON,
    warm_start_trial_number: int = DEFAULT_WARM_START_TRIAL,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = OPTUNA_STUDY_NAME,
    max_races_per_window: int = DEFAULT_SEARCH_MAX_RACES,
) -> dict[str, Any]:
    """volume_v2 + ゲート同時 Optuna を実行し全窓再評価まで行う."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_focus, fixed_defensive, fixed_cache_source = load_fixed_focus_defensive_purchased(combined_cache_root)

    resolved_work = work_root or (output_root / "_work_volume_v2_gates_joint")
    eval_paths, supplements, _ = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES
    if max_races_per_window > 0:
        n_total_races = min(n_total_races, max_races_per_window)

    ref_knobs, ref_meta = load_volume_v2_best_knobs(warm_start_json, trial_number=warm_start_trial_number)
    baseline_frames: dict[PresetKey, pd.DataFrame] = {
        "standard": collect_standard_volume_v2_purchased(
            ref_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
        ),
        "focus": fixed_focus,
        "defensive": fixed_defensive,
    }
    scoring_baseline = compute_no_gate_baseline_from_cache(baseline_frames, n_total_races=n_total_races)

    identity_gates: dict[PresetKey, PresetGateConfig] = {
        "standard": _IDENTITY_GATE,
        "focus": _IDENTITY_GATE,
        "defensive": _IDENTITY_GATE,
    }
    ref_metrics, ref_pairwise, ref_score, ref_detail = evaluate_volume_v2_gates_joint_trial(
        ref_knobs,
        identity_gates,
        fixed_focus,
        fixed_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_baseline=scoring_baseline,
    )

    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        volume_knobs = volume_v2_knobs_from_trial(trial)
        gate_configs: dict[PresetKey, PresetGateConfig] = {
            "standard": suggest_preset_gate_config(trial, "standard"),
            "focus": suggest_preset_gate_config(trial, "focus"),
            "defensive": _IDENTITY_GATE,
        }
        _, _, score, detail = evaluate_volume_v2_gates_joint_trial(
            volume_knobs,
            gate_configs,
            fixed_focus,
            fixed_defensive,
            eval_paths=eval_paths,
            supplements=supplements,
            n_total_races=n_total_races,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
            scoring_baseline=scoring_baseline,
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "tier": detail.get("tier"),
                "goals": detail.get("goals"),
                "purchase_rates": detail.get("purchase_rates"),
                "overall_roi_pct": detail.get("overall_roi_pct"),
                "volume_v2_params": volume_v2_knobs_to_dict(volume_knobs),
                "gate_configs": {k: v.to_dict() for k, v in gate_configs.items()},
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=study_name, sampler=sampler)

    warm_merged = {
        **load_volume_v2_trial_params(warm_start_json, warm_start_trial_number),
        **standard_focus_identity_gate_trial_params(),
    }
    study.enqueue_trial(warm_merged)
    logger.info(
        "volume_v2_gates_joint_warm_start_enqueued",
        warm_start_json=str(warm_start_json),
        trial_number=warm_start_trial_number,
    )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_volume_knobs = volume_v2_knobs_from_trial(best_trial)
    best_gate_configs: dict[PresetKey, PresetGateConfig] = {
        "standard": gate_config_from_trial_params(best_trial.params, "standard"),
        "focus": gate_config_from_trial_params(best_trial.params, "focus"),
        "defensive": _IDENTITY_GATE,
    }
    best_metrics, best_pairwise, best_score, best_detail = evaluate_volume_v2_gates_joint_trial(
        best_volume_knobs,
        best_gate_configs,
        fixed_focus,
        fixed_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_baseline=scoring_baseline,
    )

    full_work = output_root / "_work_volume_v2_gates_joint_full"
    full_nogate = collect_volume_v2_triple_preset_purchased(
        best_volume_knobs,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "best_nogate",
        max_races_per_window=0,
    )
    full_nogate["focus"] = fixed_focus
    full_nogate["defensive"] = fixed_defensive
    full_scoring_baseline = compute_no_gate_baseline_from_cache(full_nogate, n_total_races=PERFORMANCE_AUDIT_N_RACES)

    best_full_metrics, best_full_pairwise, best_full_detail = _evaluate_joint_on_window(
        best_volume_knobs,
        best_gate_configs,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "best",
        max_races_per_window=0,
        fixed_focus=fixed_focus,
        fixed_defensive=fixed_defensive,
        scoring_baseline=full_scoring_baseline,
    )
    ref_full_metrics, ref_full_pairwise, ref_full_detail = _evaluate_joint_on_window(
        ref_knobs,
        identity_gates,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "reference",
        max_races_per_window=0,
        fixed_focus=fixed_focus,
        fixed_defensive=fixed_defensive,
        scoring_baseline=full_scoring_baseline,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "volume_v2_gates_joint_optuna",
        "study_name": study_name,
        "search_space": describe_volume_v2_gates_joint_search_space(),
        "oof_path": str(oof_path),
        "output_root": str(output_root),
        "fixed_cache_source": fixed_cache_source,
        "combined_cache_root": str(combined_cache_root),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "n_total_races_search": n_total_races,
        "n_total_races_full": PERFORMANCE_AUDIT_N_RACES,
        "warm_start": {
            "json": str(warm_start_json),
            "trial_number": warm_start_trial_number,
            "trial_meta": ref_meta,
            "search_window": {
                "score": ref_score,
                "detail": ref_detail,
                "metrics": _metrics_to_dict(ref_metrics),
                "pairwise": ref_pairwise,
            },
        },
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "detail": best_detail,
            "volume_v2_knobs": volume_v2_knobs_to_dict(best_volume_knobs),
            "gate_configs": {k: v.to_dict() for k, v in best_gate_configs.items()},
            "metrics": _metrics_to_dict(best_metrics),
            "pairwise": best_pairwise,
        },
        "search_vs_full_window": {
            "best_trial": {
                "trial_number": best_trial.number,
                "search_window": {
                    "metrics": _metrics_to_dict(best_metrics),
                    "detail": best_detail,
                },
                "full_window": {
                    "metrics": _metrics_to_dict(best_full_metrics),
                    "detail": best_full_detail,
                    "pairwise": best_full_pairwise,
                },
            },
            "reference_trial": {
                "trial_number": warm_start_trial_number,
                "search_window": {
                    "metrics": _metrics_to_dict(ref_metrics),
                    "detail": ref_detail,
                },
                "full_window": {
                    "metrics": _metrics_to_dict(ref_full_metrics),
                    "detail": ref_full_detail,
                    "pairwise": ref_full_pairwise,
                },
            },
        },
        "plateau": plateau,
        "trial_summaries": trial_summaries,
        "defensive_gate_policy": "identity (fixed)",
    }

    artifact_path = output_root / DEFAULT_OUTPUT_JSON
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "volume_v2_gates_joint_optuna_complete",
        artifact_path=str(artifact_path),
        best_trial=best_trial.number,
        best_score=best_score,
        best_full_std_pr=best_full_detail["purchase_rates"]["standard"],
        goals_full=best_full_detail.get("goals"),
    )
    return artifact
