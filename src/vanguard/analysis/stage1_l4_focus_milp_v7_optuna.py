"""L4 Phase 3 PG-L4-7b: 利益最大 MILP Tier S 向け Optuna."""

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
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    compute_preset_pairwise_stats,
    evaluate_preset_gated_metrics,
    gate_config_from_trial_params,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FocusThrottleKnobs,
    PresetKey,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_dict,
    focus_throttle_knobs_from_trial,
    focus_throttle_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    FocusConcentrationSpec,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_redesign_optuna import (
    PERFORMANCE_AUDIT_N_RACES,
    _filter_purchased_to_eval_paths,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_REMEDIATION_CONFIG,
)
from vanguard.analysis.stage1_l4_focus_milp_goals import suggest_l4_focus_gate_config
from vanguard.analysis.stage1_l4_focus_milp_optuna import focus_throttle_knobs_to_trial_params
from vanguard.analysis.stage1_l4_focus_milp_v7_goals import (
    DEFAULT_SCORING_MODE,
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    ScoringMode,
    describe_l4_focus_milp_v7_lane,
    score_l4_focus_milp_v7_full_window,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_OPTUNA_JSON,
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    DEFAULT_PG7_TRIAL_NUMBER,
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_MILP_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_standard_milp_optuna import gate_config_to_trial_params
from vanguard.analysis.stage1_l4_tier_s_goals import assess_tier_goals

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_focus_milp_v7")
DEFAULT_OUTPUT_JSON = "stage1_l4_focus_milp_v7_optuna.json"
DEFAULT_WARM_START_JSON = DEFAULT_L4_FOCUS_OPTUNA_JSON
DEFAULT_WARM_START_TRIAL = DEFAULT_L4_FOCUS_TRIAL_NUMBER
DEFAULT_TRIALS = 80
DEFAULT_SEARCH_MAX_RACES = 0
OPTUNA_STUDY_NAME = "stage1_l4_focus_milp_v7"
SEARCH_SPACE_VERSION = "l4_focus_milp_v7"
_IDENTITY_GATE = PresetGateConfig()


def load_l4_focus_milp_trial_bundle(
    optuna_json_path: Path,
    *,
    trial_number: int,
) -> tuple[FocusThrottleKnobs, PresetGateConfig, dict[str, Any]]:
    """PG-L4-2 Optuna JSON から trial バンドルを読み込む."""
    if not optuna_json_path.is_file():
        msg = f"L4 利益最大 Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))

    summaries = payload.get("trial_summaries")
    if isinstance(summaries, list):
        for row in summaries:
            if not isinstance(row, dict):
                continue
            if int(row.get("trial", -1)) == trial_number:
                knobs_raw = row.get("focus_throttle_knobs")
                gate_raw = row.get("focus_gate_config")
                if isinstance(knobs_raw, dict) and isinstance(gate_raw, dict):
                    return (
                        focus_throttle_knobs_from_dict(cast(dict[str, object], knobs_raw)),
                        PresetGateConfig.from_dict(cast(dict[str, Any], gate_raw)),
                        cast(dict[str, Any], row),
                    )

    best_raw = payload.get("best_trial")
    if isinstance(best_raw, dict) and int(best_raw.get("number", -1)) == trial_number:
        knobs_raw = best_raw.get("focus_throttle_knobs")
        gate_raw = best_raw.get("focus_gate_config")
        if isinstance(knobs_raw, dict) and isinstance(gate_raw, dict):
            return (
                focus_throttle_knobs_from_dict(cast(dict[str, object], knobs_raw)),
                PresetGateConfig.from_dict(cast(dict[str, Any], gate_raw)),
                cast(dict[str, Any], best_raw),
            )

    msg = f"L4 利益最大 trial #{trial_number} が JSON に無い: {optuna_json_path}"
    raise ValueError(msg)


def warm_start_trial_params(
    warm_start_json: Path,
    *,
    trial_number: int,
) -> dict[str, Any]:
    """warm-start 用の Optuna enqueue params を組み立てる."""
    knobs, gate, _ = load_l4_focus_milp_trial_bundle(warm_start_json, trial_number=trial_number)
    return {
        **focus_throttle_knobs_to_trial_params(knobs),
        **gate_config_to_trial_params(gate, "focus"),
    }


def load_fixed_l4_standard_defensive_purchased(
    l4_cache_root: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """L4 MILP キャッシュから固定 standard / defensive 購入行を読み込む."""
    cache = load_l4_milp_purchased_cache(l4_cache_root)
    meta: dict[str, object] = {
        "source": "l4_milp_purchased_cache",
        "cache_root": str(l4_cache_root),
        "standard_trial": DEFAULT_L4_STANDARD_TRIAL_NUMBER,
        "defensive_trial": DEFAULT_PG7_TRIAL_NUMBER,
    }
    return cache["standard"].copy(), cache["defensive"].copy(), meta


def evaluate_l4_focus_milp_v7_trial(
    focus_knobs: FocusThrottleKnobs,
    focus_gate: PresetGateConfig,
    fixed_standard_purchased: pd.DataFrame,
    fixed_defensive_purchased: pd.DataFrame,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_grouped: dict[str, pd.DataFrame],
    focus_spec: FocusConcentrationSpec | None,
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> tuple[dict[PresetKey, PresetGatedMetrics], float, dict[str, Any]]:
    """利益最大 MILP 再収集 + PG-L4-7b スコアを返す."""
    standard_df = fixed_standard_purchased
    defensive_df = fixed_defensive_purchased
    if max_races_per_window > 0:
        standard_df = _filter_purchased_to_eval_paths(standard_df, eval_paths)
        defensive_df = _filter_purchased_to_eval_paths(defensive_df, eval_paths)

    focus_raw = collect_focus_purchased_with_throttle_knobs(
        focus_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": standard_df.copy(),
        "focus": focus_raw,
        "defensive": defensive_df.copy(),
    }

    metrics: dict[PresetKey, PresetGatedMetrics] = {}
    for key in ("standard", "focus", "defensive"):
        preset_key: PresetKey = key
        gate = focus_gate if preset_key == "focus" else _IDENTITY_GATE
        metrics[preset_key] = evaluate_preset_gated_metrics(
            purchased[preset_key],
            gate,
            preset_key=preset_key,
            n_total_races=n_total_races,
        )

    foc = metrics["focus"]
    roi_overall = foc.recovery_pct("overall")
    roi_2025 = foc.recovery_pct("year_2025")
    roi_overall_val = float(roi_overall) if roi_overall is not None else 0.0
    roi_2025_val = float(roi_2025) if roi_2025 is not None else 0.0

    score_detail = score_l4_focus_milp_v7_full_window(
        focus_purchase_rate=foc.purchase_rate,
        focus_roi_pct_overall=roi_overall_val,
        focus_roi_pct_year_2025=roi_2025_val,
        scoring_mode=scoring_mode,
    )
    pairwise_all = compute_preset_pairwise_stats(purchased)
    tier_goals = assess_tier_goals(metrics, pairwise_all)

    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {
            "standard": metrics["standard"].purchase_rate,
            "focus": foc.purchase_rate,
            "defensive": metrics["defensive"].purchase_rate,
        },
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "year_2025_roi_pct": {k: metrics[k].recovery_pct("year_2025") for k in metrics},
        "year_2026_ytd_roi_pct": {k: metrics[k].recovery_pct("year_2026_ytd") for k in metrics},
        "g_roi_met": score_detail["g_roi_met"],
        "g_year_met": score_detail["g_year_met"],
        "g_year_2025_met": score_detail["g_year_2025_met"],
        "combined_tier_goals": tier_goals,
        "fpa009_non_inferior_met": score_detail["fpa009_non_inferior_met"],
        "fpa009_improvement_pt": score_detail["fpa009_improvement_pt"],
        "scoring_mode": score_detail["scoring_mode"],
        "roi_below_penalty": score_detail["roi_below_penalty"],
        "g_year_penalty": score_detail["g_year_penalty"],
        "pairwise_all": pairwise_all,
        "focus_gate_config": focus_gate.to_dict(),
    }
    return metrics, float(score_detail["score"]), detail


def _evaluate_l4_focus_milp_v7_full_window(
    focus_knobs: FocusThrottleKnobs,
    focus_gate: PresetGateConfig,
    *,
    oof_path: Path,
    remediation_config_path: Path,
    params_toml: Path,
    work_root: Path,
    fixed_standard: pd.DataFrame,
    fixed_defensive: pd.DataFrame,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> tuple[dict[PresetKey, PresetGatedMetrics], dict[str, Any]]:
    """全窓 (4961) で PG-L4-7b trial を評価する."""
    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root,
    )
    metrics, _, detail = evaluate_l4_focus_milp_v7_trial(
        focus_knobs,
        focus_gate,
        fixed_standard,
        fixed_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        n_total_races=PERFORMANCE_AUDIT_N_RACES,
        params_toml=params_toml,
        max_races_per_window=0,
        scoring_mode=scoring_mode,
    )
    return metrics, detail


def describe_l4_focus_milp_v7_search_space() -> dict[str, Any]:
    """PG-L4-7b 探索空間メタデータ."""
    lane = describe_l4_focus_milp_v7_lane()
    return {
        "version": SEARCH_SPACE_VERSION,
        "study_name": OPTUNA_STUDY_NAME,
        "lane": lane,
        "focus_milp_search": "focus throttle MILP recollected each trial",
        "gate_search": "focus postpurchase gates only",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "g_year_slices": ["year_2025"],
        "evaluation": "full_window_4961_default",
    }


def run_l4_focus_milp_v7_optuna(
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
    """PG-L4-7b 利益最大 MILP Tier S 向け Optuna を実行する."""
    import optuna

    resolved_remediation = remediation_config_path if remediation_config_path.is_file() else DEFAULT_REMEDIATION_CONFIG

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_standard, fixed_defensive, fixed_cache_meta = load_fixed_l4_standard_defensive_purchased(l4_cache_root)

    base_remediation = load_deploy_remediation_config(resolved_remediation) if resolved_remediation.is_file() else None
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )

    resolved_work = work_root or (output_root / "_work_l4_focus_milp_v7")
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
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

    ref_knobs, ref_gate, ref_meta = load_l4_focus_milp_trial_bundle(
        warm_start_json,
        trial_number=warm_start_trial_number,
    )
    ref_metrics, ref_score, ref_detail = evaluate_l4_focus_milp_v7_trial(
        ref_knobs,
        ref_gate,
        fixed_standard,
        fixed_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    trial_summaries: list[dict[str, Any]] = []
    hard_pass_count = 0

    def objective(trial: optuna.Trial) -> float:
        nonlocal hard_pass_count
        focus_knobs = focus_throttle_knobs_from_trial(trial)
        focus_gate = suggest_l4_focus_gate_config(trial)
        _metrics, score, detail = evaluate_l4_focus_milp_v7_trial(
            focus_knobs,
            focus_gate,
            fixed_standard,
            fixed_defensive,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            focus_spec=focus_spec,
            n_total_races=n_total_races,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
            scoring_mode=scoring_mode,
        )
        if detail["g_roi_met"] and detail["g_year_met"]:
            hard_pass_count += 1
        trial.set_user_attr("g_roi_met", detail["g_roi_met"])
        trial.set_user_attr("g_year_met", detail["g_year_met"])
        trial.set_user_attr("g_year_2025_met", detail["g_year_2025_met"])
        trial.set_user_attr("combined_adoption_tier", detail["combined_tier_goals"]["adoption_tier"])
        trial.set_user_attr("scoring_mode", scoring_mode)
        trial.set_user_attr("purchase_rate_focus", detail["purchase_rates"]["focus"])
        trial.set_user_attr("roi_pct_focus_year_2025", detail["year_2025_roi_pct"]["focus"])
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "detail": detail,
                "focus_throttle_knobs": focus_throttle_knobs_to_dict(focus_knobs),
                "focus_gate_config": focus_gate.to_dict(),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=study_name, sampler=sampler)
    study.enqueue_trial(warm_start_trial_params(warm_start_json, trial_number=warm_start_trial_number))
    logger.info(
        "l4_focus_milp_v7_warm_start_enqueued",
        warm_start_json=str(warm_start_json),
        trial_number=warm_start_trial_number,
    )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_focus_knobs = focus_throttle_knobs_from_trial(best_trial)
    best_focus_gate = gate_config_from_trial_params(best_trial.params, "focus")

    best_metrics, best_score, best_detail = evaluate_l4_focus_milp_v7_trial(
        best_focus_knobs,
        best_focus_gate,
        fixed_standard,
        fixed_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        scoring_mode=scoring_mode,
    )

    full_work = output_root / "_work_l4_focus_milp_v7_full"
    best_full_metrics, best_full_detail = _evaluate_l4_focus_milp_v7_full_window(
        best_focus_knobs,
        best_focus_gate,
        oof_path=oof_path,
        remediation_config_path=resolved_remediation,
        params_toml=params_toml,
        work_root=full_work / "best",
        fixed_standard=fixed_standard,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )
    ref_full_metrics, ref_full_detail = _evaluate_l4_focus_milp_v7_full_window(
        ref_knobs,
        ref_gate,
        oof_path=oof_path,
        remediation_config_path=resolved_remediation,
        params_toml=params_toml,
        work_root=full_work / "reference",
        fixed_standard=fixed_standard,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_focus_milp_v7_optuna",
        "lane_id": "PG-L4-7b",
        "study_name": study_name,
        "search_space": describe_l4_focus_milp_v7_search_space(),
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
            "l4_focus_json": str(warm_start_json),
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
            "focus_throttle_knobs": focus_throttle_knobs_to_dict(best_focus_knobs),
            "focus_gate_config": best_focus_gate.to_dict(),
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
        "standard_defensive_gate_policy": "identity (fixed L4 MILP cache #56/#17)",
    }

    artifact_path = output_root / DEFAULT_OUTPUT_JSON
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "l4_focus_milp_v7_optuna_complete",
        best_trial=best_trial.number,
        search_score=best_score,
        hard_pass_count=hard_pass_count,
        year_2025_full=best_full_detail["year_2025_roi_pct"].get("focus"),
        combined_tier=best_full_detail["combined_tier_goals"]["adoption_tier"],
        artifact_path=str(artifact_path),
    )
    return artifact
