"""PG-7 守備 MILP ROI 回復 Optuna (G-CORR 維持 · 守備 ROI ≥100% 志向)."""

from __future__ import annotations

import json
from collections.abc import Mapping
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
    collect_defensive_decouple_triple_preset_purchased,
    load_defensive_decouple_best_knobs,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    CORR_THRESHOLD,
    DEFAULT_OPTUNA_SEED,
    DEFAULT_REMEDIATION_CONFIG,
    DEFENSIVE_PR_REFERENCE_BAND,
    OVERLAP_THRESHOLD,
    ROI_TARGET_PCT,
    DefensiveDecoupleMetrics,
    DeployDefensiveDecoupleKnobs,
    assign_decouple_tier,
    collect_defensive_decouple_purchased,
    compute_def_vs_std_pairwise,
    defensive_decouple_knobs_from_trial,
    defensive_decouple_knobs_to_dict,
    legacy_copy_penalty,
    metrics_to_dict,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DEFAULT_OUTPUT_ROOT as PG7_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    purchase_rate_band_penalty,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    collect_steady_standard_purchased,
    compute_purchase_rate,
    recovery_rate_pct_from_purchased,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = PG7_OUTPUT_ROOT
DEFAULT_OUTPUT_JSON = "pg7_defensive_roi_recovery_optuna.json"
DEFAULT_OUTPUT_JSON_HARD_GCORR = "pg7_defensive_roi_recovery_optuna_hard_gcorr.json"
DEFAULT_TRIALS = 50
DEFAULT_WARM_START_TRIAL = 17
OPTUNA_STUDY_NAME = "stage1_deploy_pg7_defensive_roi_recovery"
OPTUNA_STUDY_NAME_HARD_GCORR = "stage1_deploy_pg7_defensive_roi_recovery_hard_gcorr"
SEARCH_SPACE_VERSION = "pg7_roi_recovery_v1"
PERFORMANCE_AUDIT_N_RACES = 4961
DEFAULT_SEARCH_MAX_RACES = 500

ROI_PENALTY_SCALE = 25.0
ROI_TARGET_BONUS = 15.0
G_CORR_VIOLATION_PENALTY = 40.0
G_CORR_HOLD_BONUS = 12.0
OVERLAP_VIOLATION_SCALE = 20.0
HARD_G_CORR_REJECT_SCORE = -1e9
LEGACY_COPY_PENALTY_SCALE = 1.5


def g_corr_violated(pairwise: Mapping[str, object]) -> bool:
    """overlap≥40% または |corr|≥0.4 なら G-CORR 違反."""
    corr = pairwise.get("return_correlation")
    overlap = pairwise.get("overlap_pct_of_defensive")
    abs_corr = abs(float(corr)) if isinstance(corr, (int, float)) else 0.0
    overlap_val = float(overlap) if isinstance(overlap, (int, float)) else 0.0
    return abs_corr >= CORR_THRESHOLD or overlap_val >= OVERLAP_THRESHOLD


def defensive_decouple_knobs_to_trial_params(knobs: DeployDefensiveDecoupleKnobs) -> dict[str, Any]:
    """DeployDefensiveDecoupleKnobs を Optuna enqueue 用 trial params に変換する."""
    return {
        "def_milp_base": knobs.milp_base,
        "def_wide_policy": knobs.wide_policy,
        "def_selector_mode": knobs.selector_mode,
        "def_bet_type_profile": knobs.portfolio_levers.bet_type_profile,
        "def_min_total_expected_profit_jpy": knobs.race_gates.min_total_expected_profit_jpy,
        "def_gate_min_profit_p10_jpy": knobs.race_gates.gate_min_profit_p10_jpy,
        "def_gate_max_concentration_share": knobs.race_gates.gate_max_concentration_share,
        "def_gate_min_ticket_count": knobs.race_gates.gate_min_ticket_count,
        "def_min_distinct_horses": knobs.race_gates.min_distinct_horses,
        "def_normalize_budget_jpy": knobs.portfolio_levers.normalize_budget_jpy,
        "def_max_tickets_total": knobs.max_tickets_total,
        "def_ev_threshold_bump": knobs.portfolio_levers.ev_threshold_bump,
        "def_min_expected_return_index": knobs.min_expected_return_index,
        "def_min_odds_wide": knobs.min_odds_wide,
        "def_gamble_min_eri_extra": knobs.gamble_min_eri_extra,
        "def_or_hit_weight": knobs.or_hit_weight,
    }


def load_pg7_decouple_trial_params(
    optuna_json_path: Path,
    trial_number: int,
) -> dict[str, Any]:
    """PG-7 decouple Optuna JSON から trial params を enqueue 用に返す."""
    knobs, _ = load_defensive_decouple_best_knobs(optuna_json_path, trial_number=trial_number)
    return defensive_decouple_knobs_to_trial_params(knobs)


def _g_corr_met(pairwise: Mapping[str, object]) -> bool:
    corr = pairwise.get("return_correlation")
    overlap = pairwise.get("overlap_pct_of_defensive")
    abs_corr = abs(float(corr)) if isinstance(corr, (int, float)) else 1.0
    overlap_val = float(overlap) if isinstance(overlap, (int, float)) else 1.0
    return abs_corr < CORR_THRESHOLD and overlap_val < OVERLAP_THRESHOLD


def compute_roi_recovery_objective_score(
    metrics: DefensiveDecoupleMetrics,
    pairwise: Mapping[str, object],
    *,
    knobs: DeployDefensiveDecoupleKnobs | None = None,
    hard_g_corr_reject: bool = False,
) -> tuple[float, dict[str, Any]]:
    """ROI 回復志向スコア (G-CORR 維持 · 守備 PR 帯 · ROI ≥100%)."""
    if hard_g_corr_reject and g_corr_violated(pairwise):
        return HARD_G_CORR_REJECT_SCORE, {
            "roi_pct": float(metrics.recovery_rate_pct or 0.0),
            "purchase_rate": metrics.purchase_rate,
            "g_corr_met": False,
            "g_band_defensive_met": False,
            "roi_target_met": False,
            "hard_g_corr_reject": True,
            "bonus": 0.0,
            "penalty": 0.0,
        }

    roi = metrics.recovery_rate_pct
    roi_val = float(roi) if roi is not None else 0.0
    g_corr = _g_corr_met(pairwise)

    penalty = 0.0
    bonus = 0.0

    if roi is None:
        penalty += 30.0
    elif roi_val < ROI_TARGET_PCT:
        ratio = max(0.0, roi_val / ROI_TARGET_PCT)
        penalty += (1.0 - ratio) ** 2 * ROI_PENALTY_SCALE
    else:
        bonus += ROI_TARGET_BONUS + (roi_val - ROI_TARGET_PCT) * 0.15

    corr = pairwise.get("return_correlation")
    if isinstance(corr, (int, float)):
        abs_corr = abs(float(corr))
        if abs_corr >= CORR_THRESHOLD:
            penalty += G_CORR_VIOLATION_PENALTY + (abs_corr - CORR_THRESHOLD) * 60.0
        elif g_corr:
            bonus += G_CORR_HOLD_BONUS

    overlap = pairwise.get("overlap_pct_of_defensive")
    if isinstance(overlap, (int, float)):
        overlap_val = float(overlap)
        if overlap_val >= OVERLAP_THRESHOLD:
            penalty += (overlap_val - OVERLAP_THRESHOLD) * OVERLAP_VIOLATION_SCALE

    band_pen, band_bon = purchase_rate_band_penalty(metrics.purchase_rate, "defensive")
    penalty += band_pen
    bonus += band_bon

    if knobs is not None:
        penalty += legacy_copy_penalty(knobs) * LEGACY_COPY_PENALTY_SCALE

    if roi_val >= ROI_TARGET_PCT and g_corr:
        bonus += 10.0

    score = roi_val + bonus - penalty
    low, high = DEFENSIVE_PR_REFERENCE_BAND
    g_band_met = low <= metrics.purchase_rate <= high
    detail = {
        "roi_pct": roi_val,
        "purchase_rate": metrics.purchase_rate,
        "g_corr_met": g_corr,
        "g_band_defensive_met": g_band_met,
        "roi_target_met": roi_val >= ROI_TARGET_PCT,
        "hard_g_corr_reject": False,
        "legacy_copy_penalty": legacy_copy_penalty(knobs) * LEGACY_COPY_PENALTY_SCALE if knobs else 0.0,
        "bonus": bonus,
        "penalty": penalty,
    }
    return float(score), detail


def evaluate_defensive_roi_recovery_knobs(
    knobs: DeployDefensiveDecoupleKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    standard_purchased: pd.DataFrame,
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
    hard_g_corr_reject: bool = False,
) -> tuple[DefensiveDecoupleMetrics, float, dict[str, object], dict[str, Any]]:
    """1 trial 分の守備 ROI 回復評価."""
    def_purchased = collect_defensive_decouple_purchased(
        knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    pairwise = compute_def_vs_std_pairwise(def_purchased, standard_purchased)
    metrics = DefensiveDecoupleMetrics(
        purchase_rate=compute_purchase_rate(def_purchased, n_total_races),
        n_bets=len(def_purchased),
        n_races=int(def_purchased["race_id"].nunique()) if not def_purchased.empty else 0,
        recovery_rate_pct=recovery_rate_pct_from_purchased(def_purchased),
        return_correlation_vs_standard=as_float(pairwise.get("return_correlation")),
        overlap_pct_of_defensive=as_float(pairwise.get("overlap_pct_of_defensive")),
        overlap_pct_of_standard=as_float(pairwise.get("overlap_pct_of_standard")),
    )
    score, detail = compute_roi_recovery_objective_score(
        metrics,
        pairwise,
        knobs=knobs,
        hard_g_corr_reject=hard_g_corr_reject,
    )
    return metrics, score, pairwise, detail


def _evaluate_knobs_on_window(
    knobs: DeployDefensiveDecoupleKnobs,
    *,
    oof_path: Path,
    remediation_config_path: Path,
    params_toml: Path,
    work_root: Path,
    max_races_per_window: int,
) -> tuple[DefensiveDecoupleMetrics, dict[str, object], dict[str, Any]]:
    """指定窓長で守備 MILP を再収集しメトリクスを返す."""
    purchased = collect_defensive_decouple_triple_preset_purchased(
        knobs,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=work_root,
        max_races_per_window=max_races_per_window,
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

    defensive = purchased["defensive"]
    standard = purchased["standard"]
    pairwise = compute_def_vs_std_pairwise(defensive, standard)
    metrics = DefensiveDecoupleMetrics(
        purchase_rate=compute_purchase_rate(defensive, n_total_races),
        n_bets=len(defensive),
        n_races=int(defensive["race_id"].nunique()) if not defensive.empty else 0,
        recovery_rate_pct=recovery_rate_pct_from_purchased(defensive),
        return_correlation_vs_standard=as_float(pairwise.get("return_correlation")),
        overlap_pct_of_defensive=as_float(pairwise.get("overlap_pct_of_defensive")),
        overlap_pct_of_standard=as_float(pairwise.get("overlap_pct_of_standard")),
    )
    _, detail = compute_roi_recovery_objective_score(metrics, pairwise)
    return metrics, pairwise, detail


def _goal_met(metrics: DefensiveDecoupleMetrics, pairwise: Mapping[str, object]) -> dict[str, bool]:
    roi = metrics.recovery_rate_pct
    return {
        "g_corr": _g_corr_met(pairwise),
        "g_band_defensive": DEFENSIVE_PR_REFERENCE_BAND[0] <= metrics.purchase_rate <= DEFENSIVE_PR_REFERENCE_BAND[1],
        "g_roi_defensive": roi is not None and float(roi) >= ROI_TARGET_PCT,
    }


def describe_roi_recovery_search_space(*, hard_g_corr_reject: bool = False) -> dict[str, Any]:
    """PG-7 ROI 回復探索空間メタデータ."""
    return {
        "version": SEARCH_SPACE_VERSION if not hard_g_corr_reject else "pg7_roi_recovery_hard_gcorr_v1",
        "objective": "maximize_defensive_roi_while_holding_g_corr_and_pr_band",
        "study_name": OPTUNA_STUDY_NAME if not hard_g_corr_reject else OPTUNA_STUDY_NAME_HARD_GCORR,
        "hard_g_corr_reject": hard_g_corr_reject,
        "corr_threshold": CORR_THRESHOLD,
        "overlap_threshold": OVERLAP_THRESHOLD,
        "roi_target_pct": ROI_TARGET_PCT,
        "defensive_pr_reference_band": list(DEFENSIVE_PR_REFERENCE_BAND),
        "warm_start_trial": DEFAULT_WARM_START_TRIAL,
        "legacy_copy_penalty_scale": LEGACY_COPY_PENALTY_SCALE,
        "note": (
            "G-CORR 違反は大ペナルティ · ROI 未達も大ペナルティ · G-CORR を ROI のために犠牲にしない"
            if not hard_g_corr_reject
            else (
                "hard_g_corr_reject: overlap>=40% または |corr|>=0.4 で score=-1e9 · "
                "legacy_wide_exclude+standard_milp_alt 強化ペナルティ"
            )
        ),
    }


def run_pg7_defensive_roi_recovery_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    warm_start_json: Path = DEFAULT_PG7_DECOUPLE_OPTUNA_JSON,
    warm_start_trial_number: int = DEFAULT_WARM_START_TRIAL,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str | None = None,
    output_json_name: str | None = None,
    max_races_per_window: int = DEFAULT_SEARCH_MAX_RACES,
    hard_g_corr_reject: bool = False,
) -> dict[str, Any]:
    """PG-7 守備 ROI 回復 Optuna を実行し全窓再評価まで行う."""
    import optuna

    resolved_study = study_name or (OPTUNA_STUDY_NAME_HARD_GCORR if hard_g_corr_reject else OPTUNA_STUDY_NAME)
    resolved_output_json = output_json_name or (
        DEFAULT_OUTPUT_JSON_HARD_GCORR if hard_g_corr_reject else DEFAULT_OUTPUT_JSON
    )

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    resolved_work = work_root or (output_root / "_work_pg7_roi_recovery")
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

    standard_purchased = collect_steady_standard_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )

    reference_knobs, _reference_meta = load_defensive_decouple_best_knobs(
        warm_start_json,
        trial_number=warm_start_trial_number,
    )
    ref_metrics, ref_score, ref_pairwise, ref_detail = evaluate_defensive_roi_recovery_knobs(
        reference_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        standard_purchased=standard_purchased,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        hard_g_corr_reject=hard_g_corr_reject,
    )

    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        knobs = defensive_decouple_knobs_from_trial(trial)
        metrics, score, pairwise, detail = evaluate_defensive_roi_recovery_knobs(
            knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            standard_purchased=standard_purchased,
            n_total_races=n_total_races,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
            hard_g_corr_reject=hard_g_corr_reject,
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "tier": assign_decouple_tier(metrics),
                "goals": _goal_met(metrics, pairwise),
                "detail": detail,
                "params": defensive_decouple_knobs_to_dict(knobs),
                "metrics": metrics_to_dict(metrics),
                "pairwise_vs_standard": pairwise,
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=resolved_study, sampler=sampler)

    if warm_start_json.is_file():
        warm_params = load_pg7_decouple_trial_params(warm_start_json, warm_start_trial_number)
        study.enqueue_trial(warm_params)
        logger.info(
            "pg7_roi_recovery_warm_start_enqueued",
            warm_start_json=str(warm_start_json),
            trial_number=warm_start_trial_number,
        )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_knobs = defensive_decouple_knobs_from_trial(best_trial)
    best_metrics, best_score, best_pairwise, best_detail = evaluate_defensive_roi_recovery_knobs(
        best_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        standard_purchased=standard_purchased,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        hard_g_corr_reject=hard_g_corr_reject,
    )

    full_work = output_root / "_work_pg7_roi_recovery_full"
    best_full_metrics, best_full_pairwise, best_full_detail = _evaluate_knobs_on_window(
        best_knobs,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "best",
        max_races_per_window=0,
    )
    ref_full_metrics, ref_full_pairwise, ref_full_detail = _evaluate_knobs_on_window(
        reference_knobs,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "reference",
        max_races_per_window=0,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "pg7_defensive_roi_recovery_optuna",
        "standard_baseline": "steady_trial_v1",
        "study_name": resolved_study,
        "search_space": describe_roi_recovery_search_space(hard_g_corr_reject=hard_g_corr_reject),
        "hard_g_corr_reject": hard_g_corr_reject,
        "oof_path": str(oof_path),
        "output_root": str(output_root),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "n_total_races_search": n_total_races,
        "n_total_races_full": PERFORMANCE_AUDIT_N_RACES,
        "warm_start": {
            "json": str(warm_start_json),
            "trial_number": warm_start_trial_number,
            "search_window": {
                "metrics": metrics_to_dict(ref_metrics),
                "score": ref_score,
                "detail": ref_detail,
                "pairwise_vs_standard": ref_pairwise,
            },
        },
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "tier": assign_decouple_tier(best_metrics),
            "goals_search_window": _goal_met(best_metrics, best_pairwise),
            "detail": best_detail,
            "knobs": defensive_decouple_knobs_to_dict(best_knobs),
            "metrics": metrics_to_dict(best_metrics),
            "pairwise_vs_standard": best_pairwise,
        },
        "search_vs_full_window": {
            "best_trial": {
                "trial_number": best_trial.number,
                "search_window": metrics_to_dict(best_metrics),
                "full_window": metrics_to_dict(best_full_metrics),
                "full_window_pairwise": best_full_pairwise,
                "full_window_detail": best_full_detail,
                "goals_full_window": _goal_met(best_full_metrics, best_full_pairwise),
            },
            "reference_trial": {
                "trial_number": warm_start_trial_number,
                "search_window": metrics_to_dict(ref_metrics),
                "full_window": metrics_to_dict(ref_full_metrics),
                "full_window_pairwise": ref_full_pairwise,
                "full_window_detail": ref_full_detail,
                "goals_full_window": _goal_met(ref_full_metrics, ref_full_pairwise),
            },
        },
        "plateau": plateau,
        "trial_summaries": trial_summaries,
    }

    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / resolved_output_json
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "pg7_defensive_roi_recovery_complete",
        artifact_path=str(artifact_path),
        best_trial=best_trial.number,
        best_score=best_score,
        best_full_roi=best_full_detail["roi_pct"],
        best_full_g_corr=best_full_detail["g_corr_met"],
        ref_full_roi=ref_full_detail["roi_pct"],
    )
    return artifact
