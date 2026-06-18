"""L4 Phase 2 PG-L4-3: 別券種 MILP 再設計 Optuna (G-CORR · G-YEAR hard · PG-7 warm-start)."""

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
from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_OPTUNA_JSON as DEFAULT_PG7_DECOUPLE_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    load_defensive_decouple_best_knobs,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DefensiveDecoupleMetrics,
    DeployDefensiveDecoupleKnobs,
    assign_decouple_tier,
    collect_defensive_decouple_purchased,
    compute_def_vs_std_pairwise,
    defensive_decouple_knobs_from_trial,
    defensive_decouple_knobs_to_dict,
    legacy_copy_penalty,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    load_combined_remediation_purchased_cache,
)
from vanguard.analysis.stage1_deploy_pg7_defensive_roi_recovery_optuna import (
    defensive_decouple_knobs_to_trial_params,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    evaluate_preset_gated_metrics,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
)
from vanguard.analysis.stage1_deploy_standard_redesign_optuna import (
    PERFORMANCE_AUDIT_N_RACES,
    _filter_purchased_to_eval_paths,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_REMEDIATION_CONFIG,
)
from vanguard.analysis.stage1_deploy_volume_v2_gates_joint_optuna import (
    DEFAULT_COMBINED_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_defensive_milp_goals import (
    DEFAULT_SCORING_MODE,
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    ScoringMode,
    describe_l4_defensive_milp_lane,
    score_l4_defensive_milp_full_window,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_defensive_milp_redesign")
DEFAULT_OUTPUT_JSON = "stage1_l4_defensive_milp_optuna.json"
DEFAULT_WARM_START_JSON = DEFAULT_PG7_DECOUPLE_OPTUNA_JSON
DEFAULT_WARM_START_TRIAL = 17
DEFAULT_TRIALS = 80
DEFAULT_SEARCH_MAX_RACES = 0
OPTUNA_STUDY_NAME = "stage1_l4_defensive_milp_redesign"
SEARCH_SPACE_VERSION = "l4_defensive_milp_v1"
_IDENTITY_GATE = PresetGateConfig()


def load_fixed_standard_focus_purchased(
    combined_cache_root: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """固定 standard / focus 購入行を読み込む."""
    cache = load_combined_remediation_purchased_cache(combined_cache_root)
    return cache["standard"].copy(), cache["focus"].copy(), "combined_remediation"


def warm_start_trial_params(
    warm_start_json: Path,
    *,
    trial_number: int,
) -> dict[str, Any]:
    """warm-start 用の Optuna enqueue params を組み立てる."""
    knobs, _ = load_defensive_decouple_best_knobs(warm_start_json, trial_number=trial_number)
    return defensive_decouple_knobs_to_trial_params(knobs)


def evaluate_l4_defensive_milp_trial(
    defensive_knobs: DeployDefensiveDecoupleKnobs,
    fixed_standard_purchased: pd.DataFrame,
    fixed_focus_purchased: pd.DataFrame,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> tuple[dict[PresetKey, PresetGatedMetrics], float, dict[str, Any], dict[str, object]]:
    """別券種 MILP 再収集 + L4 スコアを返す."""
    standard_df = fixed_standard_purchased
    focus_df = fixed_focus_purchased
    if max_races_per_window > 0:
        standard_df = _filter_purchased_to_eval_paths(standard_df, eval_paths)
        focus_df = _filter_purchased_to_eval_paths(focus_df, eval_paths)

    defensive_raw = collect_defensive_decouple_purchased(
        defensive_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    pairwise = compute_def_vs_std_pairwise(defensive_raw, standard_df)

    purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": standard_df.copy(),
        "focus": focus_df.copy(),
        "defensive": defensive_raw,
    }
    metrics: dict[PresetKey, PresetGatedMetrics] = {}
    for key in ("standard", "focus", "defensive"):
        preset_key: PresetKey = key
        metrics[preset_key] = evaluate_preset_gated_metrics(
            purchased[preset_key],
            _IDENTITY_GATE,
            preset_key=preset_key,
            n_total_races=n_total_races,
        )

    defm = metrics["defensive"]
    roi_overall = defm.recovery_pct("overall")
    roi_2025 = defm.recovery_pct("year_2025")
    roi_overall_val = float(roi_overall) if roi_overall is not None else 0.0
    roi_2025_val = float(roi_2025) if roi_2025 is not None else 0.0

    score_detail = score_l4_defensive_milp_full_window(
        defensive_purchase_rate=defm.purchase_rate,
        defensive_roi_pct_overall=roi_overall_val,
        defensive_roi_pct_year_2025=roi_2025_val,
        return_correlation_vs_standard=as_float(pairwise.get("return_correlation")),
        overlap_pct_of_defensive=as_float(pairwise.get("overlap_pct_of_defensive")),
        legacy_copy_penalty_raw=legacy_copy_penalty(defensive_knobs),
        scoring_mode=scoring_mode,
    )
    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {
            "standard": metrics["standard"].purchase_rate,
            "focus": metrics["focus"].purchase_rate,
            "defensive": defm.purchase_rate,
        },
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "year_2025_roi_pct": {k: metrics[k].recovery_pct("year_2025") for k in metrics},
        "g_roi_met": score_detail["g_roi_met"],
        "g_year_met": score_detail["g_year_met"],
        "g_corr_met": score_detail["g_corr_met"],
        "fpa009_non_inferior_met": score_detail["fpa009_non_inferior_met"],
        "fpa009_improvement_pt": score_detail["fpa009_improvement_pt"],
        "scoring_mode": score_detail["scoring_mode"],
        "roi_below_penalty": score_detail["roi_below_penalty"],
        "g_year_penalty": score_detail["g_year_penalty"],
        "g_corr_penalty": score_detail["g_corr_penalty"],
        "pr_band_penalty": score_detail["pr_band_penalty"],
        "pr_band_bonus": score_detail["pr_band_bonus"],
        "legacy_copy_penalty": score_detail["legacy_copy_penalty"],
        "pr_component": score_detail["pr_component"],
        "year_bonus": score_detail["year_bonus"],
        "pairwise_vs_standard": pairwise,
        "decouple_tier": assign_decouple_tier(
            DefensiveDecoupleMetrics(
                purchase_rate=defm.purchase_rate,
                n_bets=len(defensive_raw),
                n_races=int(defensive_raw["race_id"].nunique()) if not defensive_raw.empty else 0,
                recovery_rate_pct=roi_overall_val,
                return_correlation_vs_standard=as_float(pairwise.get("return_correlation")),
                overlap_pct_of_defensive=as_float(pairwise.get("overlap_pct_of_defensive")),
                overlap_pct_of_standard=as_float(pairwise.get("overlap_pct_of_standard")),
            )
        ),
    }
    return metrics, float(score_detail["score"]), detail, pairwise


def _evaluate_l4_defensive_milp_full_window(
    defensive_knobs: DeployDefensiveDecoupleKnobs,
    *,
    oof_path: Path,
    params_toml: Path,
    work_root: Path,
    fixed_standard: pd.DataFrame,
    fixed_focus: pd.DataFrame,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> tuple[dict[PresetKey, PresetGatedMetrics], dict[str, Any]]:
    """全窓 (4961) で L4 別券種 trial を評価する."""
    eval_paths, supplements, _ = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root,
    )
    metrics, _, detail, _ = evaluate_l4_defensive_milp_trial(
        defensive_knobs,
        fixed_standard,
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=PERFORMANCE_AUDIT_N_RACES,
        params_toml=params_toml,
        max_races_per_window=0,
        scoring_mode=scoring_mode,
    )
    return metrics, detail


def describe_l4_defensive_milp_search_space() -> dict[str, Any]:
    """PG-L4-3 探索空間メタデータ."""
    lane = describe_l4_defensive_milp_lane()
    return {
        "version": SEARCH_SPACE_VERSION,
        "study_name": OPTUNA_STUDY_NAME,
        "lane": lane,
        "defensive_milp_search": "PG-7 decouple knobs recollected each trial",
        "gate_search": "identity only · standard/focus fixed cache",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "g_corr_corr_threshold": CORR_THRESHOLD,
        "g_corr_overlap_threshold": OVERLAP_THRESHOLD,
        "evaluation": "full_window_4961_default",
    }


def run_l4_defensive_milp_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    warm_start_json: Path = DEFAULT_WARM_START_JSON,
    warm_start_trial_number: int = DEFAULT_WARM_START_TRIAL,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = OPTUNA_STUDY_NAME,
    max_races_per_window: int = DEFAULT_SEARCH_MAX_RACES,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> dict[str, Any]:
    """PG-L4-3 別券種 MILP 再設計 Optuna を実行する."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_standard, fixed_focus, fixed_cache_source = load_fixed_standard_focus_purchased(combined_cache_root)

    resolved_work = work_root or (output_root / "_work_l4_defensive_milp")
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

    ref_knobs, ref_meta = load_defensive_decouple_best_knobs(
        warm_start_json,
        trial_number=warm_start_trial_number,
    )
    ref_metrics, ref_score, ref_detail, ref_pairwise = evaluate_l4_defensive_milp_trial(
        ref_knobs,
        fixed_standard,
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        defensive_knobs = defensive_decouple_knobs_from_trial(trial)
        _metrics, score, detail, _pairwise = evaluate_l4_defensive_milp_trial(
            defensive_knobs,
            fixed_standard,
            fixed_focus,
            eval_paths=eval_paths,
            supplements=supplements,
            n_total_races=n_total_races,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
            scoring_mode=scoring_mode,
        )
        trial.set_user_attr("g_roi_met", detail["g_roi_met"])
        trial.set_user_attr("g_year_met", detail["g_year_met"])
        trial.set_user_attr("g_corr_met", detail["g_corr_met"])
        trial.set_user_attr("scoring_mode", scoring_mode)
        trial.set_user_attr("purchase_rate_defensive", detail["purchase_rates"]["defensive"])
        trial.set_user_attr("roi_pct_defensive_overall", detail["overall_roi_pct"]["defensive"])
        trial.set_user_attr("roi_pct_defensive_year_2025", detail["year_2025_roi_pct"]["defensive"])
        trial.set_user_attr(
            "corr_vs_standard",
            detail["pairwise_vs_standard"].get("return_correlation"),
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "detail": detail,
                "defensive_decouple_knobs": defensive_decouple_knobs_to_dict(defensive_knobs),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=study_name, sampler=sampler)
    study.enqueue_trial(
        warm_start_trial_params(
            warm_start_json,
            trial_number=warm_start_trial_number,
        )
    )
    logger.info(
        "l4_defensive_milp_warm_start_enqueued",
        warm_start_json=str(warm_start_json),
        trial_number=warm_start_trial_number,
    )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_knobs = defensive_decouple_knobs_from_trial(best_trial)

    best_metrics, best_score, best_detail, best_pairwise = evaluate_l4_defensive_milp_trial(
        best_knobs,
        fixed_standard,
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    full_work = output_root / "_work_l4_defensive_milp_full"
    best_full_metrics, best_full_detail = _evaluate_l4_defensive_milp_full_window(
        best_knobs,
        oof_path=oof_path,
        params_toml=params_toml,
        work_root=full_work / "best",
        fixed_standard=fixed_standard,
        fixed_focus=fixed_focus,
        scoring_mode=scoring_mode,
    )
    ref_full_metrics, ref_full_detail = _evaluate_l4_defensive_milp_full_window(
        ref_knobs,
        oof_path=oof_path,
        params_toml=params_toml,
        work_root=full_work / "reference",
        fixed_standard=fixed_standard,
        fixed_focus=fixed_focus,
        scoring_mode=scoring_mode,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_defensive_milp_optuna",
        "study_name": study_name,
        "search_space": describe_l4_defensive_milp_search_space(),
        "oof_path": str(oof_path),
        "output_root": str(output_root),
        "fixed_cache_source": fixed_cache_source,
        "combined_cache_root": str(combined_cache_root),
        "remediation_config_path": str(remediation_config_path),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "scoring_mode": scoring_mode,
        "n_total_races_search": n_total_races,
        "n_total_races_full": PERFORMANCE_AUDIT_N_RACES,
        "warm_start": {
            "pg7_decouple_json": str(warm_start_json),
            "trial_number": warm_start_trial_number,
            "trial_meta": ref_meta,
            "search_window": {
                "score": ref_score,
                "detail": ref_detail,
                "metrics": _metrics_to_dict(ref_metrics),
                "pairwise_vs_standard": ref_pairwise,
            },
        },
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "detail": best_detail,
            "defensive_decouple_knobs": defensive_decouple_knobs_to_dict(best_knobs),
            "metrics": _metrics_to_dict(best_metrics),
            "pairwise_vs_standard": best_pairwise,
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
                },
            },
        },
        "optuna_plateau": plateau,
        "trial_summaries": trial_summaries,
        "standard_focus_gate_policy": "identity (fixed combined cache)",
    }

    artifact_path = output_root / DEFAULT_OUTPUT_JSON
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "l4_defensive_milp_optuna_complete",
        best_trial=best_trial.number,
        search_score=best_score,
        scoring_mode=scoring_mode,
        full_window_pr=best_full_detail["purchase_rates"]["defensive"],
        full_window_roi_overall=best_full_detail["overall_roi_pct"]["defensive"],
        full_window_roi_year_2025=best_full_detail["year_2025_roi_pct"]["defensive"],
        full_window_corr=best_full_detail["pairwise_vs_standard"].get("return_correlation"),
        g_year_met=best_full_detail["g_year_met"],
        g_corr_met=best_full_detail["g_corr_met"],
        g_roi_met=best_full_detail["g_roi_met"],
        artifact_path=str(artifact_path),
    )
    return artifact
