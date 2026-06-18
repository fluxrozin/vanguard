"""L4 Phase 2 PG-L4-2: 利益最大 MILP 再設計 Optuna (Q3 耐性 · joint #24 warm-start)."""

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
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    load_combined_remediation_purchased_cache,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetGatedMetrics,
    _find_trial_record,
    _metrics_to_dict,
    evaluate_preset_gated_metrics,
    gate_config_from_trial_params,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FocusThrottleKnobs,
    PresetKey,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_remediation_config,
    focus_throttle_knobs_from_trial,
    focus_throttle_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_q3_condition_analysis import (
    _aggregate_purchased_slice,
    _filter_purchased_by_dates,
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
    DEFAULT_FOCUS_CONFIG,
    DEFAULT_OPTUNA_SEED,
    DEFAULT_REMEDIATION_CONFIG,
)
from vanguard.analysis.stage1_deploy_volume_v2_gates_joint_optuna import (
    DEFAULT_COMBINED_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_focus_milp_goals import (
    DEFAULT_SCORING_MODE,
    G_Q3_MIN_PCT,
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    ScoringMode,
    describe_l4_focus_milp_lane,
    repair_focus_gate_for_q3_exploration,
    score_l4_focus_milp_full_window,
    suggest_l4_focus_gate_config,
)
from vanguard.analysis.stage1_l4_standard_milp_optuna import gate_config_to_trial_params

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_focus_milp_redesign")
DEFAULT_OUTPUT_JSON = "stage1_l4_focus_milp_optuna.json"
DEFAULT_WARM_START_JSON = Path(
    "artifacts/monitoring/stage1_deploy_standard_volume_v2/volume_v2_gates_joint_optuna.json"
)
DEFAULT_WARM_START_TRIAL = 24
DEFAULT_TRIALS = 80
DEFAULT_SEARCH_MAX_RACES = 0
OPTUNA_STUDY_NAME = "stage1_l4_focus_milp_redesign"
SEARCH_SPACE_VERSION = "l4_focus_milp_v3"
Q3_SLICE_START = "2025-07-01"
Q3_SLICE_END = "2025-09-30"
_IDENTITY_GATE = PresetGateConfig()


def focus_throttle_knobs_to_trial_params(knobs: FocusThrottleKnobs) -> dict[str, Any]:
    """FocusThrottleKnobs を Optuna enqueue 用 params に変換する."""
    gates = knobs.focus_race_gates
    levers = knobs.focus_portfolio_levers
    return {
        "foc_min_eri_extra": knobs.focus_min_eri_extra,
        "foc_min_total_expected_profit_jpy": gates.min_total_expected_profit_jpy,
        "foc_gate_min_profit_p10_jpy": gates.gate_min_profit_p10_jpy,
        "foc_gate_max_concentration_share": gates.gate_max_concentration_share,
        "foc_gate_min_ticket_count": gates.gate_min_ticket_count,
        "foc_min_distinct_horses": gates.min_distinct_horses,
        "foc_normalize_budget_jpy": levers.normalize_budget_jpy,
        "foc_max_tickets_total": levers.single_race_max_tickets_total,
        "foc_ev_threshold_bump": levers.ev_threshold_bump,
        "foc_bet_type_profile": levers.bet_type_profile,
    }


def load_joint_focus_gate_bundle(
    optuna_json_path: Path,
    *,
    trial_number: int,
) -> tuple[PresetGateConfig, dict[str, Any]]:
    """joint gates Optuna JSON から focus ゲート trial バンドルを読み込む."""
    if not optuna_json_path.is_file():
        msg = f"joint Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))
    record = _find_trial_record(payload, trial_number)
    gate_configs_raw = record.get("gate_configs")
    if not isinstance(gate_configs_raw, dict):
        msg = f"joint trial #{trial_number} に gate_configs が無い: {optuna_json_path}"
        raise ValueError(msg)
    focus_raw = gate_configs_raw.get("focus")
    if not isinstance(focus_raw, dict):
        msg = f"joint trial #{trial_number} に focus gate が無い"
        raise ValueError(msg)
    return PresetGateConfig.from_dict(cast(dict[str, Any], focus_raw)), record


def load_joint_focus_gate_bundle_repaired(
    optuna_json_path: Path,
    *,
    trial_number: int,
) -> tuple[PresetGateConfig, dict[str, Any]]:
    """joint gates JSON から Q3 探索可能な focus ゲートを読み込む."""
    gate, record = load_joint_focus_gate_bundle(optuna_json_path, trial_number=trial_number)
    return repair_focus_gate_for_q3_exploration(gate), record


def load_fixed_standard_defensive_purchased(
    combined_cache_root: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """固定 standard / defensive 購入行を読み込む."""
    cache = load_combined_remediation_purchased_cache(combined_cache_root)
    return cache["standard"].copy(), cache["defensive"].copy(), "combined_remediation"


def warm_start_trial_params(
    focus_config_path: Path,
    warm_start_json: Path,
    *,
    trial_number: int,
) -> dict[str, Any]:
    """warm-start 用の Optuna enqueue params を組み立てる."""
    knobs = focus_throttle_knobs_from_remediation_config(focus_config_path)
    gate, _ = load_joint_focus_gate_bundle_repaired(warm_start_json, trial_number=trial_number)
    return {
        **focus_throttle_knobs_to_trial_params(knobs),
        **gate_config_to_trial_params(gate, "focus"),
    }


def evaluate_l4_focus_milp_trial(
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
    """利益最大 MILP 再収集 + focus ゲート · L4 スコアを返す."""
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
    focus_raw = purchased["focus"]
    gated_focus = focus_raw
    if focus_gate != _IDENTITY_GATE:
        from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import apply_preset_postpurchase_gate

        gated_focus = apply_preset_postpurchase_gate(focus_raw, focus_gate)

    roi_overall = foc.recovery_pct("overall")
    roi_2025 = foc.recovery_pct("year_2025")
    raw_q3_subset = _filter_purchased_by_dates(focus_raw, start=Q3_SLICE_START, end=Q3_SLICE_END)
    gated_q3_subset = _filter_purchased_by_dates(gated_focus, start=Q3_SLICE_START, end=Q3_SLICE_END)
    roi_q3_raw = float(_aggregate_purchased_slice(raw_q3_subset).get("recovery_rate_pct", 0.0) or 0.0)
    roi_q3_gated = float(_aggregate_purchased_slice(gated_q3_subset).get("recovery_rate_pct", 0.0) or 0.0)
    focus_n_races = int((foc.slices.get("overall") or {}).get("n_races", 0))
    focus_q3_n_bets_raw = len(raw_q3_subset)
    focus_q3_n_bets_gated = len(gated_q3_subset)
    roi_overall_val = float(roi_overall) if roi_overall is not None else 0.0
    roi_2025_val = float(roi_2025) if roi_2025 is not None else 0.0

    score_detail = score_l4_focus_milp_full_window(
        focus_purchase_rate=foc.purchase_rate,
        focus_roi_pct_overall=roi_overall_val,
        focus_roi_pct_year_2025=roi_2025_val,
        focus_roi_pct_year_2025_q3_raw=roi_q3_raw,
        focus_roi_pct_year_2025_q3_gated=roi_q3_gated,
        focus_n_races=focus_n_races,
        focus_q3_n_bets_raw=focus_q3_n_bets_raw,
        focus_q3_n_bets_gated=focus_q3_n_bets_gated,
        scoring_mode=scoring_mode,
    )
    detail: dict[str, Any] = {
        "score": score_detail["score"],
        "purchase_rates": {
            "standard": metrics["standard"].purchase_rate,
            "focus": foc.purchase_rate,
            "defensive": metrics["defensive"].purchase_rate,
        },
        "overall_roi_pct": {k: metrics[k].recovery_pct("overall") for k in metrics},
        "year_2025_roi_pct": {k: metrics[k].recovery_pct("year_2025") for k in metrics},
        "year_2025_q3_roi_pct": {
            "focus_raw": roi_q3_raw,
            "focus_gated": roi_q3_gated,
        },
        "focus_n_races": focus_n_races,
        "focus_q3_n_bets_raw": focus_q3_n_bets_raw,
        "focus_q3_n_bets_gated": focus_q3_n_bets_gated,
        "g_roi_met": score_detail["g_roi_met"],
        "g_year_met": score_detail["g_year_met"],
        "g_q3_met": score_detail["g_q3_met"],
        "g_q3_sample_trusted": score_detail["g_q3_sample_trusted"],
        "fpa009_non_inferior_met": score_detail["fpa009_non_inferior_met"],
        "fpa009_improvement_pt": score_detail["fpa009_improvement_pt"],
        "q3_improvement_pt": score_detail["q3_improvement_pt"],
        "scoring_mode": score_detail["scoring_mode"],
        "roi_below_penalty": score_detail["roi_below_penalty"],
        "g_year_penalty": score_detail["g_year_penalty"],
        "g_q3_penalty": score_detail["g_q3_penalty"],
        "pr_band_penalty": score_detail["pr_band_penalty"],
        "pr_band_bonus": score_detail["pr_band_bonus"],
        "pr_ratio_penalty": score_detail["pr_ratio_penalty"],
        "race_shortfall_penalty": score_detail["race_shortfall_penalty"],
        "pr_component": score_detail["pr_component"],
        "year_bonus": score_detail["year_bonus"],
        "q3_bonus": score_detail["q3_bonus"],
    }
    return metrics, float(score_detail["score"]), detail


def _evaluate_l4_focus_milp_full_window(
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
    """全窓 (4961) で L4 利益最大 trial を評価する."""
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
    metrics, _, detail = evaluate_l4_focus_milp_trial(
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


def describe_l4_focus_milp_search_space() -> dict[str, Any]:
    """PG-L4-2 探索空間メタデータ."""
    lane = describe_l4_focus_milp_lane()
    return {
        "version": SEARCH_SPACE_VERSION,
        "study_name": OPTUNA_STUDY_NAME,
        "lane": lane,
        "focus_milp_search": "focus throttle MILP recollected each trial (gamble path)",
        "gate_search": "focus postpurchase gates only · standard/defensive identity",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "g_q3_min_pct": G_Q3_MIN_PCT,
        "evaluation": "full_window_4961_default",
    }


def run_l4_focus_milp_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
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
    """PG-L4-2 利益最大 MILP 再設計 Optuna を実行する."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    output_root.mkdir(parents=True, exist_ok=True)

    fixed_standard, fixed_defensive, fixed_cache_source = load_fixed_standard_defensive_purchased(combined_cache_root)

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )

    resolved_work = work_root or (output_root / "_work_l4_focus_milp")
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

    ref_knobs = focus_throttle_knobs_from_remediation_config(focus_config_path)
    ref_gate, ref_meta = load_joint_focus_gate_bundle_repaired(warm_start_json, trial_number=warm_start_trial_number)
    ref_metrics, ref_score, ref_detail = evaluate_l4_focus_milp_trial(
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

    def objective(trial: optuna.Trial) -> float:
        focus_knobs = focus_throttle_knobs_from_trial(trial)
        focus_gate = suggest_l4_focus_gate_config(trial)
        _metrics, score, detail = evaluate_l4_focus_milp_trial(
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
        trial.set_user_attr("g_roi_met", detail["g_roi_met"])
        trial.set_user_attr("g_year_met", detail["g_year_met"])
        trial.set_user_attr("g_q3_met", detail["g_q3_met"])
        trial.set_user_attr("g_q3_sample_trusted", detail["g_q3_sample_trusted"])
        trial.set_user_attr("focus_n_races", detail["focus_n_races"])
        trial.set_user_attr("focus_q3_n_bets_raw", detail["focus_q3_n_bets_raw"])
        trial.set_user_attr("focus_q3_n_bets_gated", detail["focus_q3_n_bets_gated"])
        trial.set_user_attr("scoring_mode", scoring_mode)
        trial.set_user_attr("purchase_rate_focus", detail["purchase_rates"]["focus"])
        trial.set_user_attr("roi_pct_focus_overall", detail["overall_roi_pct"]["focus"])
        trial.set_user_attr("roi_pct_focus_year_2025", detail["year_2025_roi_pct"]["focus"])
        trial.set_user_attr("roi_pct_focus_q3_raw", detail["year_2025_q3_roi_pct"]["focus_raw"])
        trial.set_user_attr("roi_pct_focus_q3_gated", detail["year_2025_q3_roi_pct"]["focus_gated"])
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
    study.enqueue_trial(
        warm_start_trial_params(
            focus_config_path,
            warm_start_json,
            trial_number=warm_start_trial_number,
        )
    )
    logger.info(
        "l4_focus_milp_warm_start_enqueued",
        warm_start_json=str(warm_start_json),
        focus_config=str(focus_config_path),
        trial_number=warm_start_trial_number,
    )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_focus_knobs = focus_throttle_knobs_from_trial(best_trial)
    best_focus_gate = gate_config_from_trial_params(best_trial.params, "focus")

    best_metrics, best_score, best_detail = evaluate_l4_focus_milp_trial(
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

    full_work = output_root / "_work_l4_focus_milp_full"
    best_full_metrics, best_full_detail = _evaluate_l4_focus_milp_full_window(
        best_focus_knobs,
        best_focus_gate,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "best",
        fixed_standard=fixed_standard,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )
    ref_full_metrics, ref_full_detail = _evaluate_l4_focus_milp_full_window(
        ref_knobs,
        ref_gate,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=full_work / "reference",
        fixed_standard=fixed_standard,
        fixed_defensive=fixed_defensive,
        scoring_mode=scoring_mode,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_focus_milp_optuna",
        "study_name": study_name,
        "search_space": describe_l4_focus_milp_search_space(),
        "oof_path": str(oof_path),
        "output_root": str(output_root),
        "fixed_cache_source": fixed_cache_source,
        "combined_cache_root": str(combined_cache_root),
        "focus_config_path": str(focus_config_path),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "scoring_mode": scoring_mode,
        "n_total_races_search": n_total_races,
        "n_total_races_full": PERFORMANCE_AUDIT_N_RACES,
        "warm_start": {
            "joint_gates_json": str(warm_start_json),
            "trial_number": warm_start_trial_number,
            "trial_meta": ref_meta,
            "focus_config_path": str(focus_config_path),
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
        "plateau": plateau,
        "trial_summaries": trial_summaries,
        "standard_defensive_gate_policy": "identity (fixed cache)",
    }

    artifact_path = output_root / DEFAULT_OUTPUT_JSON
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "l4_focus_milp_optuna_complete",
        best_trial=best_trial.number,
        search_score=best_score,
        scoring_mode=scoring_mode,
        full_window_pr=best_full_detail["purchase_rates"]["focus"],
        full_window_roi_overall=best_full_detail["overall_roi_pct"]["focus"],
        full_window_roi_year_2025=best_full_detail["year_2025_roi_pct"]["focus"],
        full_window_roi_q3_raw=best_full_detail["year_2025_q3_roi_pct"]["focus_raw"],
        full_window_roi_q3_gated=best_full_detail["year_2025_q3_roi_pct"]["focus_gated"],
        g_year_met=best_full_detail["g_year_met"],
        g_q3_met=best_full_detail["g_q3_met"],
        g_roi_met=best_full_detail["g_roi_met"],
        artifact_path=str(artifact_path),
    )
    return artifact
