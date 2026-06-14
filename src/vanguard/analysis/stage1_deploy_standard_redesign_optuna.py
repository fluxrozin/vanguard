"""PG-9 標準新設計 Optuna: ROI 101-105% 帯内で参戦率最大化 · 券種自由 · G-PR 非必須."""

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
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    evaluate_preset_gated_metrics,
    gate_config_from_trial_params,
    suggest_preset_gate_config,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
)
from vanguard.analysis.stage1_deploy_standard_redesign_goals import (
    DEFAULT_SCORING_MODE,
    STANDARD_REDESIGN_ROI_MAX_PCT,
    STANDARD_REDESIGN_ROI_MIN_PCT,
    ScoringMode,
    describe_standard_redesign_lane,
    score_standard_redesign_full_window,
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
from vanguard.analysis.stage1_deploy_volume_v2_gates_joint_optuna import (
    DEFAULT_COMBINED_CACHE_ROOT,
    DEFAULT_WARM_START_TRIAL,
    load_fixed_focus_defensive_purchased,
    load_volume_v2_trial_params,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_standard_redesign")
DEFAULT_OUTPUT_JSON = "standard_redesign_optuna.json"
DEFAULT_TRIALS = 50
DEFAULT_SEARCH_MAX_RACES = 500
OPTUNA_STUDY_NAME = "stage1_deploy_standard_redesign"
SEARCH_SPACE_VERSION = "standard_redesign_v1"
PERFORMANCE_AUDIT_N_RACES = 4961
_IDENTITY_GATE = PresetGateConfig()


def _filter_purchased_to_eval_paths(purchased: pd.DataFrame, eval_paths: dict[str, Path]) -> pd.DataFrame:
    """評価窓に含まれる race_id だけに購入行を絞る."""
    if purchased.empty or "race_id" not in purchased.columns:
        return purchased
    race_ids: set[str] = set()
    for path in eval_paths.values():
        chunk = pd.read_csv(path, usecols=["race_id"])
        race_ids.update(chunk["race_id"].astype(str).str.strip().tolist())
    if not race_ids:
        return purchased
    mask = purchased["race_id"].astype(str).str.strip().isin(race_ids)
    return purchased.loc[mask].copy()


def standard_identity_gate_trial_params() -> dict[str, Any]:
    """標準のみ identity ゲートの trial params."""
    from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import SEARCH_SPACE_MONTHS

    params: dict[str, Any] = {}
    odds_suffixes = ("under_3", "3_5", "5_10", "10_20", "20_plus")
    for month in SEARCH_SPACE_MONTHS:
        params[f"standard_halt_month_{month:02d}"] = False
        params[f"standard_stake_scale_month_{month:02d}"] = 1.0
    for suffix in odds_suffixes:
        params[f"standard_exclude_odds_{suffix}"] = False
    params["standard_apply_mode"] = "global"
    return params


def evaluate_standard_redesign_trial(
    volume_knobs: DeployStandardVolumeV2Knobs,
    standard_gate: PresetGateConfig,
    fixed_focus_purchased: pd.DataFrame,
    fixed_defensive_purchased: pd.DataFrame,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> tuple[dict[PresetKey, PresetGatedMetrics], float, dict[str, Any]]:
    """標準 MILP 再収集 + 標準ゲート · 固定 focus/defensive で PG-9 スコアを返す."""
    focus_df = fixed_focus_purchased
    defensive_df = fixed_defensive_purchased
    if max_races_per_window > 0:
        focus_df = _filter_purchased_to_eval_paths(focus_df, eval_paths)
        defensive_df = _filter_purchased_to_eval_paths(defensive_df, eval_paths)

    standard_raw = collect_standard_volume_v2_purchased(
        volume_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": standard_raw,
        "focus": focus_df.copy(),
        "defensive": defensive_df.copy(),
    }

    metrics: dict[PresetKey, PresetGatedMetrics] = {}
    for key in ("standard", "focus", "defensive"):
        preset_key: PresetKey = key
        gate = standard_gate if preset_key == "standard" else _IDENTITY_GATE
        metrics[preset_key] = evaluate_preset_gated_metrics(
            purchased[preset_key],
            gate,
            preset_key=preset_key,
            n_total_races=n_total_races,
        )

    std_roi = metrics["standard"].recovery_pct("overall")
    roi_val = float(std_roi) if std_roi is not None else 0.0
    pr_std = metrics["standard"].purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate

    score_detail = score_standard_redesign_full_window(
        standard_purchase_rate=pr_std,
        standard_roi_pct=roi_val,
        pr_foc=pr_foc,
        pr_def=pr_def,
        scoring_mode=scoring_mode,
    )
    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "roi_band_met": score_detail["roi_band_met"],
        "scoring_mode": score_detail["scoring_mode"],
        "roi_below_penalty": score_detail["roi_below_penalty"],
        "roi_above_penalty": score_detail["roi_above_penalty"],
        "g_pr_product_order_met": score_detail["g_pr_product_order_met"],
        "g_pr_product_order_required": score_detail["g_pr_product_order_required"],
    }
    return metrics, float(score_detail["score"]), detail


def _evaluate_standard_redesign_full_window(
    volume_knobs: DeployStandardVolumeV2Knobs,
    standard_gate: PresetGateConfig,
    *,
    oof_path: Path,
    remediation_config_path: Path,
    params_toml: Path,
    work_root: Path,
    fixed_focus: pd.DataFrame,
    fixed_defensive: pd.DataFrame,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> tuple[dict[PresetKey, PresetGatedMetrics], dict[str, Any]]:
    """全窓 (4961) で標準新設計 trial を評価する."""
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

    metrics: dict[PresetKey, PresetGatedMetrics] = {}
    for key in ("standard", "focus", "defensive"):
        preset_key: PresetKey = key
        gate = standard_gate if preset_key == "standard" else _IDENTITY_GATE
        metrics[preset_key] = evaluate_preset_gated_metrics(
            purchased[preset_key],
            gate,
            preset_key=preset_key,
            n_total_races=PERFORMANCE_AUDIT_N_RACES,
        )

    std_roi = metrics["standard"].recovery_pct("overall")
    roi_val = float(std_roi) if std_roi is not None else 0.0
    score_detail = score_standard_redesign_full_window(
        standard_purchase_rate=metrics["standard"].purchase_rate,
        standard_roi_pct=roi_val,
        pr_foc=metrics["focus"].purchase_rate,
        pr_def=metrics["defensive"].purchase_rate,
        scoring_mode=scoring_mode,
    )
    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {
            "standard": metrics["standard"].purchase_rate,
            "focus": metrics["focus"].purchase_rate,
            "defensive": metrics["defensive"].purchase_rate,
        },
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "roi_band_met": score_detail["roi_band_met"],
        "scoring_mode": score_detail["scoring_mode"],
        "g_pr_product_order_met": score_detail["g_pr_product_order_met"],
    }
    return metrics, detail


def describe_standard_redesign_search_space() -> dict[str, Any]:
    """PG-9 探索空間メタデータ."""
    lane = describe_standard_redesign_lane()
    return {
        "version": SEARCH_SPACE_VERSION,
        "study_name": OPTUNA_STUDY_NAME,
        "lane": lane,
        "volume_v2_search": "standard MILP recollected each trial (doctrine / objective / bet_type_profile)",
        "gate_search": "standard postpurchase gates only · focus/defensive identity",
        "roi_band_pct": [STANDARD_REDESIGN_ROI_MIN_PCT, STANDARD_REDESIGN_ROI_MAX_PCT],
        "evaluation": "search_window_for_optuna · best_trial_full_window_required",
    }


def run_standard_redesign_optuna(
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
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> dict[str, Any]:
    """PG-9 標準新設計 Optuna を実行し全窓 best 評価まで行う."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_focus, fixed_defensive, fixed_cache_source = load_fixed_focus_defensive_purchased(combined_cache_root)

    resolved_work = work_root or (output_root / "_work_standard_redesign")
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
    ref_metrics, ref_score, ref_detail = evaluate_standard_redesign_trial(
        ref_knobs,
        _IDENTITY_GATE,
        fixed_focus,
        fixed_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        volume_knobs = volume_v2_knobs_from_trial(trial)
        standard_gate = suggest_preset_gate_config(trial, "standard")
        _metrics, score, detail = evaluate_standard_redesign_trial(
            volume_knobs,
            standard_gate,
            fixed_focus,
            fixed_defensive,
            eval_paths=eval_paths,
            supplements=supplements,
            n_total_races=n_total_races,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
            scoring_mode=scoring_mode,
        )
        trial.set_user_attr("roi_band_met", detail["roi_band_met"])
        trial.set_user_attr("scoring_mode", scoring_mode)
        trial.set_user_attr("purchase_rate_standard", detail["purchase_rates"]["standard"])
        trial.set_user_attr("roi_pct_standard", detail["overall_roi_pct"]["standard"])
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "detail": detail,
                "volume_v2_knobs": volume_v2_knobs_to_dict(volume_knobs),
                "standard_gate_config": standard_gate.to_dict(),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=study_name, sampler=sampler)

    warm_merged = {
        **load_volume_v2_trial_params(warm_start_json, warm_start_trial_number),
        **standard_identity_gate_trial_params(),
    }
    study.enqueue_trial(warm_merged)
    logger.info(
        "standard_redesign_warm_start_enqueued",
        warm_start_json=str(warm_start_json),
        trial_number=warm_start_trial_number,
    )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_volume_knobs = volume_v2_knobs_from_trial(best_trial)
    best_standard_gate = gate_config_from_trial_params(best_trial.params, "standard")

    best_metrics, best_score, best_detail = evaluate_standard_redesign_trial(
        best_volume_knobs,
        best_standard_gate,
        fixed_focus,
        fixed_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    full_work = output_root / "_work_standard_redesign_full"
    best_full_metrics, best_full_detail = _evaluate_standard_redesign_full_window(
        best_volume_knobs,
        best_standard_gate,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "best",
        fixed_focus=fixed_focus,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )
    ref_full_metrics, ref_full_detail = _evaluate_standard_redesign_full_window(
        ref_knobs,
        _IDENTITY_GATE,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "reference",
        fixed_focus=fixed_focus,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "standard_redesign_optuna",
        "study_name": study_name,
        "search_space": describe_standard_redesign_search_space(),
        "oof_path": str(oof_path),
        "output_root": str(output_root),
        "fixed_cache_source": fixed_cache_source,
        "combined_cache_root": str(combined_cache_root),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "scoring_mode": scoring_mode,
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
            },
        },
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "detail": best_detail,
            "volume_v2_knobs": volume_v2_knobs_to_dict(best_volume_knobs),
            "standard_gate_config": best_standard_gate.to_dict(),
            "metrics": _metrics_to_dict(best_metrics),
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
        "plateau": plateau,
        "trial_summaries": trial_summaries,
        "focus_defensive_gate_policy": "identity (fixed cache)",
    }

    artifact_path = output_root / DEFAULT_OUTPUT_JSON
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "standard_redesign_optuna_complete",
        best_trial=best_trial.number,
        search_score=best_score,
        scoring_mode=scoring_mode,
        full_window_pr=best_full_detail["purchase_rates"]["standard"],
        full_window_roi=best_full_detail["overall_roi_pct"]["standard"],
        roi_band_met=best_full_detail["roi_band_met"],
        artifact_path=str(artifact_path),
    )
    return artifact
