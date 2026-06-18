"""L4 Phase 3 PG-L4-7a: 標準 MILP Tier S 向け Optuna."""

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
    PerformanceAuditConfig,
    load_performance_audit_oof,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    SEARCH_SPACE_MONTHS,
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    compute_preset_pairwise_stats,
    evaluate_preset_gated_metrics,
    gate_config_from_trial_params,
    suggest_preset_gate_config,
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
from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import (
    collect_volume_v2_triple_preset_purchased,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_OPTUNA_SEED,
    DeployStandardVolumeV2Knobs,
    collect_standard_volume_v2_purchased,
    volume_v2_knobs_from_dict,
    volume_v2_knobs_from_trial,
    volume_v2_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_volume_v2_gates_joint_optuna import volume_v2_knobs_to_trial_params
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    DEFAULT_PG7_TRIAL_NUMBER,
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_MILP_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_standard_milp_v7_goals import (
    DEFAULT_SCORING_MODE,
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    ScoringMode,
    describe_l4_standard_milp_v7_lane,
    score_l4_standard_milp_v7_full_window,
)
from vanguard.analysis.stage1_l4_tier_s_goals import assess_tier_goals

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_standard_milp_v7")
DEFAULT_OUTPUT_JSON = "stage1_l4_standard_milp_v7_optuna.json"
DEFAULT_WARM_START_JSON = Path(
    "artifacts/monitoring/stage1_l4_standard_milp_redesign/stage1_l4_standard_milp_optuna.json"
)
DEFAULT_WARM_START_TRIAL = DEFAULT_L4_STANDARD_TRIAL_NUMBER
DEFAULT_TRIALS = 80
DEFAULT_SEARCH_MAX_RACES = 0
OPTUNA_STUDY_NAME = "stage1_l4_standard_milp_v7"
SEARCH_SPACE_VERSION = "l4_standard_milp_v7"
_IDENTITY_GATE = PresetGateConfig()


def gate_config_to_trial_params(config: PresetGateConfig, prefix: PresetKey) -> dict[str, Any]:
    """PresetGateConfig を Optuna enqueue 用 params に変換する."""
    payload = config.to_dict()
    params: dict[str, Any] = {}
    for month in SEARCH_SPACE_MONTHS:
        params[f"{prefix}_halt_month_{month:02d}"] = bool(payload.get(f"halt_month_{month:02d}", False))
        params[f"{prefix}_stake_scale_month_{month:02d}"] = float(payload.get(f"stake_scale_month_{month:02d}", 1.0))
    params[f"{prefix}_exclude_odds_under_3"] = payload.get("exclude_odds_under_3", False)
    params[f"{prefix}_exclude_odds_3_5"] = payload.get("exclude_odds_3_5", False)
    params[f"{prefix}_exclude_odds_5_10"] = payload.get("exclude_odds_5_10", False)
    params[f"{prefix}_exclude_odds_10_20"] = payload.get("exclude_odds_10_20", False)
    params[f"{prefix}_exclude_odds_20_plus"] = payload.get("exclude_odds_20_plus", False)
    params[f"{prefix}_apply_mode"] = payload.get("apply_mode", "global")
    return params


def load_l4_standard_milp_trial_bundle(
    optuna_json_path: Path,
    *,
    trial_number: int,
) -> tuple[DeployStandardVolumeV2Knobs, PresetGateConfig, dict[str, Any]]:
    """PG-L4-1 Optuna JSON から trial バンドルを読み込む."""
    if not optuna_json_path.is_file():
        msg = f"L4 標準 Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))

    summaries = payload.get("trial_summaries")
    if isinstance(summaries, list):
        for row in summaries:
            if not isinstance(row, dict):
                continue
            if int(row.get("trial", -1)) == trial_number:
                knobs_raw = row.get("volume_v2_knobs")
                gate_raw = row.get("standard_gate_config")
                if isinstance(knobs_raw, dict) and isinstance(gate_raw, dict):
                    return (
                        volume_v2_knobs_from_dict(cast(dict[str, object], knobs_raw)),
                        PresetGateConfig.from_dict(cast(dict[str, Any], gate_raw)),
                        cast(dict[str, Any], row),
                    )

    best_raw = payload.get("best_trial")
    if isinstance(best_raw, dict) and int(best_raw.get("number", -1)) == trial_number:
        knobs_raw = best_raw.get("volume_v2_knobs")
        gate_raw = best_raw.get("standard_gate_config")
        if isinstance(knobs_raw, dict) and isinstance(gate_raw, dict):
            return (
                volume_v2_knobs_from_dict(cast(dict[str, object], knobs_raw)),
                PresetGateConfig.from_dict(cast(dict[str, Any], gate_raw)),
                cast(dict[str, Any], best_raw),
            )

    msg = f"L4 標準 trial #{trial_number} が JSON に無い: {optuna_json_path}"
    raise ValueError(msg)


def warm_start_trial_params(
    warm_start_json: Path,
    *,
    trial_number: int,
) -> dict[str, Any]:
    """warm-start 用の Optuna enqueue params を組み立てる."""
    knobs, gate, _ = load_l4_standard_milp_trial_bundle(warm_start_json, trial_number=trial_number)
    return {
        **volume_v2_knobs_to_trial_params(knobs),
        **gate_config_to_trial_params(gate, "standard"),
    }


def load_fixed_l4_focus_defensive_purchased(
    l4_cache_root: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """L4 MILP キャッシュから固定 focus / defensive 購入行を読み込む."""
    cache = load_l4_milp_purchased_cache(l4_cache_root)
    meta: dict[str, object] = {
        "source": "l4_milp_purchased_cache",
        "cache_root": str(l4_cache_root),
        "focus_trial": DEFAULT_L4_FOCUS_TRIAL_NUMBER,
        "defensive_trial": DEFAULT_PG7_TRIAL_NUMBER,
    }
    return cache["focus"].copy(), cache["defensive"].copy(), meta


def evaluate_l4_standard_milp_v7_trial(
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
    """標準 MILP 再収集 + PG-L4-7a スコアを返す."""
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

    std = metrics["standard"]
    roi_overall = std.recovery_pct("overall")
    roi_2025 = std.recovery_pct("year_2025")
    roi_2026 = std.recovery_pct("year_2026_ytd")
    roi_overall_val = float(roi_overall) if roi_overall is not None else 0.0
    roi_2025_val = float(roi_2025) if roi_2025 is not None else 0.0
    roi_2026_val = float(roi_2026) if roi_2026 is not None else 0.0

    score_detail = score_l4_standard_milp_v7_full_window(
        standard_purchase_rate=std.purchase_rate,
        standard_roi_pct_overall=roi_overall_val,
        standard_roi_pct_year_2025=roi_2025_val,
        standard_roi_pct_year_2026_ytd=roi_2026_val,
        scoring_mode=scoring_mode,
    )
    pairwise_all = compute_preset_pairwise_stats(purchased)
    tier_goals = assess_tier_goals(metrics, pairwise_all)

    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {
            "standard": std.purchase_rate,
            "focus": metrics["focus"].purchase_rate,
            "defensive": metrics["defensive"].purchase_rate,
        },
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "year_2025_roi_pct": {k: metrics[k].recovery_pct("year_2025") for k in metrics},
        "year_2026_ytd_roi_pct": {k: metrics[k].recovery_pct("year_2026_ytd") for k in metrics},
        "g_roi_met": score_detail["g_roi_met"],
        "g_year_met": score_detail["g_year_met"],
        "g_year_2025_met": score_detail["g_year_2025_met"],
        "g_year_2026_met": score_detail["g_year_2026_met"],
        "combined_tier_goals": tier_goals,
        "fpa009_non_inferior_met": score_detail["fpa009_non_inferior_met"],
        "fpa009_improvement_pt": score_detail["fpa009_improvement_pt"],
        "scoring_mode": score_detail["scoring_mode"],
        "roi_below_penalty": score_detail["roi_below_penalty"],
        "g_year_penalty": score_detail["g_year_penalty"],
        "pairwise_all": pairwise_all,
        "standard_gate_config": standard_gate.to_dict(),
    }
    return metrics, float(score_detail["score"]), detail


def _evaluate_l4_standard_milp_v7_full_window(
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
    """全窓 (4961) で PG-L4-7a trial を評価する."""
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

    std = metrics["standard"]
    roi_overall = std.recovery_pct("overall")
    roi_2025 = std.recovery_pct("year_2025")
    roi_2026 = std.recovery_pct("year_2026_ytd")
    score_detail = score_l4_standard_milp_v7_full_window(
        standard_purchase_rate=std.purchase_rate,
        standard_roi_pct_overall=float(roi_overall) if roi_overall is not None else 0.0,
        standard_roi_pct_year_2025=float(roi_2025) if roi_2025 is not None else 0.0,
        standard_roi_pct_year_2026_ytd=float(roi_2026) if roi_2026 is not None else 0.0,
        scoring_mode=scoring_mode,
    )
    pairwise_all = compute_preset_pairwise_stats(purchased)
    tier_goals = assess_tier_goals(metrics, pairwise_all)
    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {
            "standard": std.purchase_rate,
            "focus": metrics["focus"].purchase_rate,
            "defensive": metrics["defensive"].purchase_rate,
        },
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "year_2025_roi_pct": {k: metrics[k].recovery_pct("year_2025") for k in metrics},
        "year_2026_ytd_roi_pct": {k: metrics[k].recovery_pct("year_2026_ytd") for k in metrics},
        "g_roi_met": score_detail["g_roi_met"],
        "g_year_met": score_detail["g_year_met"],
        "g_year_2025_met": score_detail["g_year_2025_met"],
        "g_year_2026_met": score_detail["g_year_2026_met"],
        "combined_tier_goals": tier_goals,
        "fpa009_non_inferior_met": score_detail["fpa009_non_inferior_met"],
        "fpa009_improvement_pt": score_detail["fpa009_improvement_pt"],
        "scoring_mode": score_detail["scoring_mode"],
        "pairwise_all": pairwise_all,
    }
    return metrics, detail


def describe_l4_standard_milp_v7_search_space() -> dict[str, Any]:
    """PG-L4-7a 探索空間メタデータ."""
    lane = describe_l4_standard_milp_v7_lane()
    return {
        "version": SEARCH_SPACE_VERSION,
        "study_name": OPTUNA_STUDY_NAME,
        "lane": lane,
        "volume_v2_search": "standard MILP recollected each trial",
        "gate_search": "standard postpurchase gates only",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "evaluation": "full_window_4961_default",
    }


def run_l4_standard_milp_v7_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path,
    params_toml: Path = DEFAULT_PARAMS_TOML,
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
    """PG-L4-7a 標準 MILP Tier S 向け Optuna を実行する."""
    import optuna

    from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG

    resolved_remediation = remediation_config_path if remediation_config_path.is_file() else DEFAULT_REMEDIATION_CONFIG

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_focus, fixed_defensive, fixed_cache_meta = load_fixed_l4_focus_defensive_purchased(l4_cache_root)

    resolved_work = work_root or (output_root / "_work_l4_standard_milp_v7")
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

    ref_knobs, ref_gate, ref_meta = load_l4_standard_milp_trial_bundle(
        warm_start_json,
        trial_number=warm_start_trial_number,
    )
    ref_metrics, ref_score, ref_detail = evaluate_l4_standard_milp_v7_trial(
        ref_knobs,
        ref_gate,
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
    hard_pass_count = 0

    def objective(trial: optuna.Trial) -> float:
        nonlocal hard_pass_count
        volume_knobs = volume_v2_knobs_from_trial(trial)
        standard_gate = suggest_preset_gate_config(trial, "standard")
        _metrics, score, detail = evaluate_l4_standard_milp_v7_trial(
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
        if detail["g_roi_met"] and detail["g_year_met"]:
            hard_pass_count += 1
        trial.set_user_attr("g_roi_met", detail["g_roi_met"])
        trial.set_user_attr("g_year_met", detail["g_year_met"])
        trial.set_user_attr("g_year_2026_met", detail["g_year_2026_met"])
        trial.set_user_attr("combined_adoption_tier", detail["combined_tier_goals"]["adoption_tier"])
        trial.set_user_attr("scoring_mode", scoring_mode)
        trial.set_user_attr("purchase_rate_standard", detail["purchase_rates"]["standard"])
        trial.set_user_attr("roi_pct_standard_year_2026", detail["year_2026_ytd_roi_pct"]["standard"])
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
    study.enqueue_trial(warm_start_trial_params(warm_start_json, trial_number=warm_start_trial_number))
    logger.info(
        "l4_standard_milp_v7_warm_start_enqueued",
        warm_start_json=str(warm_start_json),
        trial_number=warm_start_trial_number,
    )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_volume_knobs = volume_v2_knobs_from_trial(best_trial)
    best_standard_gate = gate_config_from_trial_params(best_trial.params, "standard")

    best_metrics, best_score, best_detail = evaluate_l4_standard_milp_v7_trial(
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

    full_work = output_root / "_work_l4_standard_milp_v7_full"
    best_full_metrics, best_full_detail = _evaluate_l4_standard_milp_v7_full_window(
        best_volume_knobs,
        best_standard_gate,
        oof_path=oof_path,
        remediation_config_path=resolved_remediation,
        params_toml=params_toml,
        work_root=full_work / "best",
        fixed_focus=fixed_focus,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )
    ref_full_metrics, ref_full_detail = _evaluate_l4_standard_milp_v7_full_window(
        ref_knobs,
        ref_gate,
        oof_path=oof_path,
        remediation_config_path=resolved_remediation,
        params_toml=params_toml,
        work_root=full_work / "reference",
        fixed_focus=fixed_focus,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_standard_milp_v7_optuna",
        "lane_id": "PG-L4-7a",
        "study_name": study_name,
        "search_space": describe_l4_standard_milp_v7_search_space(),
        "oof_path": str(oof_path),
        "output_root": str(output_root),
        "fixed_cache_meta": fixed_cache_meta,
        "l4_cache_root": str(l4_cache_root),
        "remediation_config_path": str(resolved_remediation),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "scoring_mode": scoring_mode,
        "hard_pass_count": hard_pass_count,
        "n_total_races_search": n_total_races,
        "n_total_races_full": PERFORMANCE_AUDIT_N_RACES,
        "warm_start": {
            "l4_standard_json": str(warm_start_json),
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
        "optuna_plateau": plateau,
        "trial_summaries": trial_summaries,
        "focus_defensive_gate_policy": "identity (fixed L4 MILP cache #16/#17)",
    }

    artifact_path = output_root / DEFAULT_OUTPUT_JSON
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "l4_standard_milp_v7_optuna_complete",
        best_trial=best_trial.number,
        search_score=best_score,
        hard_pass_count=hard_pass_count,
        year_2026_full=best_full_detail["year_2026_ytd_roi_pct"].get("standard"),
        combined_tier=best_full_detail["combined_tier_goals"]["adoption_tier"],
        artifact_path=str(artifact_path),
    )
    return artifact
