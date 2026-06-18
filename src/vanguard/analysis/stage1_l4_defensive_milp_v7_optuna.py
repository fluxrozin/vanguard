"""L4 Phase 3 PG-L4-7c: 別券種 MILP Tier S 向け Optuna."""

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
    compute_def_vs_focus_pairwise,
    compute_def_vs_std_pairwise,
    defensive_decouple_knobs_from_trial,
    defensive_decouple_knobs_to_dict,
    legacy_copy_penalty,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    compute_preset_pairwise_stats,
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
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_OPTUNA_SEED
from vanguard.analysis.stage1_l4_defensive_milp_optuna import warm_start_trial_params
from vanguard.analysis.stage1_l4_defensive_milp_v7_goals import (
    DEFAULT_SCORING_MODE,
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    ScoringMode,
    describe_l4_defensive_milp_v7_lane,
    score_l4_defensive_milp_v7_full_window,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    DEFAULT_PG7_TRIAL_NUMBER,
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_MILP_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_tier_s_goals import assess_tier_goals

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_defensive_milp_v7")
DEFAULT_OUTPUT_JSON = "stage1_l4_defensive_milp_v7_optuna.json"
DEFAULT_WARM_START_JSON = DEFAULT_PG7_DECOUPLE_OPTUNA_JSON
DEFAULT_WARM_START_TRIAL = DEFAULT_PG7_TRIAL_NUMBER
DEFAULT_TRIALS = 80
DEFAULT_SEARCH_MAX_RACES = 0
OPTUNA_STUDY_NAME = "stage1_l4_defensive_milp_v7"
SEARCH_SPACE_VERSION = "l4_defensive_milp_v7"
_IDENTITY_GATE = PresetGateConfig()


def load_fixed_l4_standard_focus_purchased(
    l4_cache_root: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """L4 MILP キャッシュから固定 standard / focus 購入行を読み込む."""
    cache = load_l4_milp_purchased_cache(l4_cache_root)
    meta: dict[str, object] = {
        "source": "l4_milp_purchased_cache",
        "cache_root": str(l4_cache_root),
        "standard_trial": DEFAULT_L4_STANDARD_TRIAL_NUMBER,
        "focus_trial": DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    }
    return cache["standard"].copy(), cache["focus"].copy(), meta


def evaluate_l4_defensive_milp_v7_trial(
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
) -> tuple[dict[PresetKey, PresetGatedMetrics], float, dict[str, Any], dict[str, object], dict[str, object]]:
    """別券種 MILP 再収集 + PG-L4-7c スコアを返す."""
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
    pairwise_std = compute_def_vs_std_pairwise(defensive_raw, standard_df)
    pairwise_foc = compute_def_vs_focus_pairwise(defensive_raw, focus_df)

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
    roi_2026 = defm.recovery_pct("year_2026_ytd")
    roi_overall_val = float(roi_overall) if roi_overall is not None else 0.0
    roi_2025_val = float(roi_2025) if roi_2025 is not None else 0.0
    roi_2026_val = float(roi_2026) if roi_2026 is not None else 0.0

    score_detail = score_l4_defensive_milp_v7_full_window(
        defensive_purchase_rate=defm.purchase_rate,
        defensive_roi_pct_overall=roi_overall_val,
        defensive_roi_pct_year_2025=roi_2025_val,
        defensive_roi_pct_year_2026_ytd=roi_2026_val,
        return_correlation_vs_standard=as_float(pairwise_std.get("return_correlation")),
        overlap_pct_of_defensive_vs_standard=as_float(pairwise_std.get("overlap_pct_of_defensive")),
        return_correlation_vs_focus=as_float(pairwise_foc.get("return_correlation")),
        overlap_pct_of_defensive_vs_focus=as_float(pairwise_foc.get("overlap_pct_of_defensive")),
        legacy_copy_penalty_raw=legacy_copy_penalty(defensive_knobs),
        scoring_mode=scoring_mode,
    )
    pairwise_all = compute_preset_pairwise_stats(purchased)
    tier_goals = assess_tier_goals(metrics, pairwise_all)

    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {
            "standard": metrics["standard"].purchase_rate,
            "focus": metrics["focus"].purchase_rate,
            "defensive": defm.purchase_rate,
        },
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "year_2025_roi_pct": {k: metrics[k].recovery_pct("year_2025") for k in metrics},
        "year_2026_ytd_roi_pct": {k: metrics[k].recovery_pct("year_2026_ytd") for k in metrics},
        "g_roi_met": score_detail["g_roi_met"],
        "g_year_met": score_detail["g_year_met"],
        "g_year_2025_met": score_detail["g_year_2025_met"],
        "g_year_2026_met": score_detail["g_year_2026_met"],
        "g_corr_met": score_detail["g_corr_met"],
        "g_corr_vs_standard_met": score_detail["g_corr_vs_standard_met"],
        "g_corr_vs_focus_met": score_detail["g_corr_vs_focus_met"],
        "combined_tier_goals": tier_goals,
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
        "pairwise_vs_standard": pairwise_std,
        "pairwise_vs_focus": pairwise_foc,
        "pairwise_all": pairwise_all,
        "decouple_tier": assign_decouple_tier(
            DefensiveDecoupleMetrics(
                purchase_rate=defm.purchase_rate,
                n_bets=len(defensive_raw),
                n_races=int(defensive_raw["race_id"].nunique()) if not defensive_raw.empty else 0,
                recovery_rate_pct=roi_overall_val,
                return_correlation_vs_standard=as_float(pairwise_std.get("return_correlation")),
                overlap_pct_of_defensive=as_float(pairwise_std.get("overlap_pct_of_defensive")),
                overlap_pct_of_standard=as_float(pairwise_std.get("overlap_pct_of_standard")),
            )
        ),
    }
    return metrics, float(score_detail["score"]), detail, pairwise_std, pairwise_foc


def _evaluate_l4_defensive_milp_v7_full_window(
    defensive_knobs: DeployDefensiveDecoupleKnobs,
    *,
    oof_path: Path,
    params_toml: Path,
    work_root: Path,
    fixed_standard: pd.DataFrame,
    fixed_focus: pd.DataFrame,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> tuple[dict[PresetKey, PresetGatedMetrics], dict[str, Any]]:
    """全窓 (4961) で PG-L4-7c trial を評価する."""
    eval_paths, supplements, _ = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root,
    )
    metrics, _, detail, _, _ = evaluate_l4_defensive_milp_v7_trial(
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


def describe_l4_defensive_milp_v7_search_space() -> dict[str, Any]:
    """PG-L4-7c 探索空間メタデータ."""
    lane = describe_l4_defensive_milp_v7_lane()
    return {
        "version": SEARCH_SPACE_VERSION,
        "study_name": OPTUNA_STUDY_NAME,
        "lane": lane,
        "defensive_milp_search": "PG-7 decouple knobs recollected each trial",
        "gate_search": "identity only · standard/focus fixed L4 MILP cache",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "evaluation": "full_window_4961_default",
    }


def run_l4_defensive_milp_v7_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    l4_cache_root: Path = DEFAULT_L4_MILP_CACHE_ROOT,
    warm_start_json: Path = DEFAULT_WARM_START_JSON,
    warm_start_trial_number: int = DEFAULT_WARM_START_TRIAL,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = OPTUNA_STUDY_NAME,
    max_races_per_window: int = DEFAULT_SEARCH_MAX_RACES,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> dict[str, Any]:
    """PG-L4-7c 別券種 MILP Tier S 向け Optuna を実行する."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_standard, fixed_focus, fixed_cache_meta = load_fixed_l4_standard_focus_purchased(l4_cache_root)

    resolved_work = work_root or (output_root / "_work_l4_defensive_milp_v7")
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
    ref_metrics, ref_score, ref_detail, ref_pairwise_std, ref_pairwise_foc = evaluate_l4_defensive_milp_v7_trial(
        ref_knobs,
        fixed_standard,
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=DEFAULT_PARAMS_TOML,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    trial_summaries: list[dict[str, Any]] = []
    hard_pass_count = 0

    def objective(trial: optuna.Trial) -> float:
        nonlocal hard_pass_count
        defensive_knobs = defensive_decouple_knobs_from_trial(trial)
        _metrics, score, detail, _ps, _pf = evaluate_l4_defensive_milp_v7_trial(
            defensive_knobs,
            fixed_standard,
            fixed_focus,
            eval_paths=eval_paths,
            supplements=supplements,
            n_total_races=n_total_races,
            params_toml=DEFAULT_PARAMS_TOML,
            max_races_per_window=max_races_per_window,
            scoring_mode=scoring_mode,
        )
        if detail["g_roi_met"] and detail["g_year_met"] and detail["g_corr_met"]:
            hard_pass_count += 1
        trial.set_user_attr("g_roi_met", detail["g_roi_met"])
        trial.set_user_attr("g_year_met", detail["g_year_met"])
        trial.set_user_attr("g_corr_met", detail["g_corr_met"])
        trial.set_user_attr("g_corr_vs_focus_met", detail["g_corr_vs_focus_met"])
        trial.set_user_attr("combined_adoption_tier", detail["combined_tier_goals"]["adoption_tier"])
        trial.set_user_attr("scoring_mode", scoring_mode)
        trial.set_user_attr("purchase_rate_defensive", detail["purchase_rates"]["defensive"])
        trial.set_user_attr("overlap_vs_focus", detail["pairwise_vs_focus"].get("overlap_pct_of_defensive"))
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
        "l4_defensive_milp_v7_warm_start_enqueued",
        warm_start_json=str(warm_start_json),
        trial_number=warm_start_trial_number,
    )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_knobs = defensive_decouple_knobs_from_trial(best_trial)

    best_metrics, best_score, best_detail, best_pairwise_std, best_pairwise_foc = evaluate_l4_defensive_milp_v7_trial(
        best_knobs,
        fixed_standard,
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=DEFAULT_PARAMS_TOML,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    full_work = output_root / "_work_l4_defensive_milp_v7_full"
    best_full_metrics, best_full_detail = _evaluate_l4_defensive_milp_v7_full_window(
        best_knobs,
        oof_path=oof_path,
        params_toml=DEFAULT_PARAMS_TOML,
        work_root=full_work / "best",
        fixed_standard=fixed_standard,
        fixed_focus=fixed_focus,
        scoring_mode=scoring_mode,
    )
    ref_full_metrics, ref_full_detail = _evaluate_l4_defensive_milp_v7_full_window(
        ref_knobs,
        oof_path=oof_path,
        params_toml=DEFAULT_PARAMS_TOML,
        work_root=full_work / "reference",
        fixed_standard=fixed_standard,
        fixed_focus=fixed_focus,
        scoring_mode=scoring_mode,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_defensive_milp_v7_optuna",
        "lane_id": "PG-L4-7c",
        "study_name": study_name,
        "search_space": describe_l4_defensive_milp_v7_search_space(),
        "oof_path": str(oof_path),
        "output_root": str(output_root),
        "fixed_cache_meta": fixed_cache_meta,
        "l4_cache_root": str(l4_cache_root),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "scoring_mode": scoring_mode,
        "hard_pass_count": hard_pass_count,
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
                "pairwise_vs_standard": ref_pairwise_std,
                "pairwise_vs_focus": ref_pairwise_foc,
            },
        },
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "detail": best_detail,
            "defensive_decouple_knobs": defensive_decouple_knobs_to_dict(best_knobs),
            "metrics": _metrics_to_dict(best_metrics),
            "pairwise_vs_standard": best_pairwise_std,
            "pairwise_vs_focus": best_pairwise_foc,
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
        "standard_focus_gate_policy": "identity (fixed L4 MILP cache #56/#16)",
    }

    artifact_path = output_root / DEFAULT_OUTPUT_JSON
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "l4_defensive_milp_v7_optuna_complete",
        best_trial=best_trial.number,
        search_score=best_score,
        hard_pass_count=hard_pass_count,
        scoring_mode=scoring_mode,
        overlap_vs_focus=best_full_detail["pairwise_vs_focus"].get("overlap_pct_of_defensive"),
        combined_tier=best_full_detail["combined_tier_goals"]["adoption_tier"],
        artifact_path=str(artifact_path),
    )
    return artifact
