"""PG-8 standard_u4_volume_v2: 標準 MILP アーキテクチャ変更 Optuna (G-PR · 参戦引上げ)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    load_performance_audit_oof,
)
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    portfolio_params_for_preset_milp,
)
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.phase_t_u4_preset_helpers import exclude_wide_tickets
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    DEFAULT_FOCUS_THROTTLE_EXPORT,
    FocusThrottleKnobs,
    PresetKey,
    PresetParticipationMetrics,
    assign_participation_tier,
    collect_focus_purchased_with_throttle_knobs,
    compute_purchase_rate,
    compute_standard_uplift_score,
    focus_throttle_knobs_from_remediation_config,
    focus_throttle_knobs_to_dict,
    metrics_to_dict,
    recovery_rate_pct_from_purchased,
    standard_uplift_success,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    DEFAULT_OUTPUT_ROOT as PG8_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_remediation import (
    _EV_THRESHOLD_FIELDS,
    DEFAULT_CALIBRATED_V3_OOF,
    BetTypeProfile,
    DeployPortfolioLevers,
    DeployRaceGateParams,
    DeployRemediationConfig,
    DeployStandardParticipation,
    _prepare_audit_eval_paths,
    apply_portfolio_levers_to_params,
    load_deploy_remediation_config,
    portfolio_levers_from_saved_dict,
    portfolio_levers_to_dict,
    race_gate_params_from_saved_dict,
    race_gate_params_to_dict,
    save_deploy_remediation_config,
    standard_participation_to_dict,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.services.tactical_policy import (
    _OBJECTIVE_BY_MODE,
    TacticalObjectiveMode,
    apply_standard_bt_doctrine_policy,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_standard_volume_v2")
DEFAULT_FOCUS_CONFIG = PG8_OUTPUT_ROOT / DEFAULT_FOCUS_THROTTLE_EXPORT
DEFAULT_REMEDIATION_CONFIG = DEFAULT_REMEDIATION_ROOT / "deploy_remediation_config.json"
DEFAULT_REMEDIATION_EXPORT = "deploy_remediation_config_pg8_standard_volume_v2.json"
DEFAULT_TRIALS = 50
DEFAULT_OPTUNA_SEED = 42
OPTUNA_STUDY_NAME = "stage1_deploy_standard_volume_v2"
SEARCH_SPACE_VERSION = "standard_u4_volume_v2_v1"

DoctrineMode = Literal["full_bt_doctrine", "doctrine_volume_override", "greedy_volume", "free_bet_types"]
WidePostPolicy = Literal["exclude_wide", "keep_all"]
SelectorMode = Literal["milp", "greedy"]

PERFORMANCE_AUDIT_N_RACES = 4961

_OBJECTIVE_MODES: tuple[TacticalObjectiveMode, ...] = (
    "min_drawdown",
    "max_expected_profit",
    "max_hit_frequency",
)


@dataclass(frozen=True, slots=True)
class DeployStandardVolumeV2Knobs:
    """standard_u4_volume_v2 探索レバー (doctrine / 目的関数 / ゲート / portfolio)."""

    doctrine_mode: DoctrineMode
    objective_mode: TacticalObjectiveMode
    wide_post_policy: WidePostPolicy
    selector_mode: SelectorMode
    min_eri_delta: float
    max_tickets_total: int
    ev_threshold_relief: float
    or_hit_weight: float
    ticket_count_weight: float
    race_gates: DeployRaceGateParams
    portfolio_levers: DeployPortfolioLevers


def volume_v2_knobs_to_dict(knobs: DeployStandardVolumeV2Knobs) -> dict[str, object]:
    """DeployStandardVolumeV2Knobs を JSON 保存可能な dict に変換する."""
    return {
        "doctrine_mode": knobs.doctrine_mode,
        "objective_mode": knobs.objective_mode,
        "wide_post_policy": knobs.wide_post_policy,
        "selector_mode": knobs.selector_mode,
        "min_eri_delta": knobs.min_eri_delta,
        "max_tickets_total": knobs.max_tickets_total,
        "ev_threshold_relief": knobs.ev_threshold_relief,
        "or_hit_weight": knobs.or_hit_weight,
        "ticket_count_weight": knobs.ticket_count_weight,
        "race_gates": race_gate_params_to_dict(knobs.race_gates),
        "portfolio_levers": portfolio_levers_to_dict(knobs.portfolio_levers),
        "search_space_version": SEARCH_SPACE_VERSION,
    }


def volume_v2_knobs_from_dict(data: Mapping[str, object]) -> DeployStandardVolumeV2Knobs:
    """保存済み dict から DeployStandardVolumeV2Knobs を復元する."""
    doctrine_raw = str(data.get("doctrine_mode", "doctrine_volume_override"))
    doctrine_choices = {"full_bt_doctrine", "doctrine_volume_override", "greedy_volume", "free_bet_types"}
    doctrine_mode = cast(
        DoctrineMode,
        doctrine_raw if doctrine_raw in doctrine_choices else "doctrine_volume_override",
    )
    objective_raw = str(data.get("objective_mode", "max_expected_profit"))
    objective_mode = cast(
        TacticalObjectiveMode,
        objective_raw if objective_raw in _OBJECTIVE_MODES else "max_expected_profit",
    )
    wide_raw = str(data.get("wide_post_policy", "keep_all"))
    wide_post_policy = cast(WidePostPolicy, wide_raw if wide_raw in {"exclude_wide", "keep_all"} else "keep_all")
    selector_raw = str(data.get("selector_mode", "milp"))
    selector_mode = cast(SelectorMode, selector_raw if selector_raw in {"milp", "greedy"} else "milp")
    race_gates_raw = data.get("race_gates")
    race_gates_map = cast(Mapping[str, object], race_gates_raw) if isinstance(race_gates_raw, dict) else None
    race_gates = race_gate_params_from_saved_dict(race_gates_map) or DeployRaceGateParams()
    portfolio_raw = data.get("portfolio_levers")
    portfolio_map = cast(Mapping[str, object], portfolio_raw) if isinstance(portfolio_raw, dict) else None
    portfolio_levers = portfolio_levers_from_saved_dict(portfolio_map) or DeployPortfolioLevers()
    return DeployStandardVolumeV2Knobs(
        doctrine_mode=doctrine_mode,
        objective_mode=objective_mode,
        wide_post_policy=wide_post_policy,
        selector_mode=selector_mode,
        min_eri_delta=as_float(data.get("min_eri_delta")) or 0.0,
        max_tickets_total=as_int(data.get("max_tickets_total")) or 20,
        ev_threshold_relief=as_float(data.get("ev_threshold_relief")) or 0.0,
        or_hit_weight=as_float(data.get("or_hit_weight")) or 0.0,
        ticket_count_weight=as_float(data.get("ticket_count_weight")) or 0.0,
        race_gates=race_gates,
        portfolio_levers=portfolio_levers,
    )


def _objective_param_updates(mode: TacticalObjectiveMode) -> dict[str, float]:
    """目的関数モードに対応する PortfolioParams 更新 dict を返す."""
    return dict(_OBJECTIVE_BY_MODE[mode])


def _apply_volume_v2_participation(
    params: PortfolioParams,
    knobs: DeployStandardVolumeV2Knobs,
) -> PortfolioParams:
    """参戦率レバー (ERI · EV relief · 点数) を PortfolioParams に反映する."""
    updates: dict[str, object] = {
        "single_race_max_tickets_total": knobs.max_tickets_total,
        "single_race_gate_min_ticket_count": knobs.race_gates.gate_min_ticket_count,
        "single_race_min_expected_return_index": round(
            float(params.single_race_min_expected_return_index) + knobs.min_eri_delta,
            4,
        ),
        "single_race_min_total_expected_profit_jpy": knobs.race_gates.min_total_expected_profit_jpy,
        "single_race_gate_min_profit_p10_jpy": knobs.race_gates.gate_min_profit_p10_jpy,
        "single_race_gate_max_concentration_share": knobs.race_gates.gate_max_concentration_share,
        "single_race_min_distinct_horses": knobs.race_gates.min_distinct_horses,
        "single_race_selector_mode": knobs.selector_mode,
    }
    if knobs.ev_threshold_relief > 0.0:
        for field in _EV_THRESHOLD_FIELDS:
            current = float(getattr(params, field))
            updates[field] = max(0.0, round(current - knobs.ev_threshold_relief, 4))
    objective_updates = _objective_param_updates(knobs.objective_mode)
    if knobs.or_hit_weight > 0.0:
        objective_updates["single_race_objective_or_hit_weight"] = knobs.or_hit_weight
        objective_updates["single_race_objective_concentration_penalty_weight"] = max(
            0.05,
            float(objective_updates.get("single_race_objective_concentration_penalty_weight", 0.4))
            - knobs.or_hit_weight * 0.5,
        )
    if knobs.ticket_count_weight > 0.0:
        objective_updates["single_race_objective_ticket_count_weight"] = knobs.ticket_count_weight
    return params.model_copy(update={**updates, **objective_updates})


def _resolve_volume_v2_params(base_params: PortfolioParams, knobs: DeployStandardVolumeV2Knobs) -> PortfolioParams:
    """standard_u4_volume_v2 レバーを PortfolioParams に適用する."""
    if knobs.doctrine_mode == "free_bet_types":
        from vanguard.services.tactic_profile import extract_standard_surface

        params = extract_standard_surface(base_params)
        params = params.model_copy(update={"single_race_selector_mode": "milp"})
    elif knobs.doctrine_mode == "greedy_volume":
        params = portfolio_params_for_preset_milp(base_params, "standard", force_milp=True)
    elif knobs.doctrine_mode == "full_bt_doctrine":
        params = portfolio_params_for_preset_milp(base_params, "standard")
        params = apply_standard_bt_doctrine_policy(params=params)
    else:
        params = portfolio_params_for_preset_milp(base_params, "standard")
        params = apply_standard_bt_doctrine_policy(params=params)

    params = apply_portfolio_levers_to_params(params, knobs.portfolio_levers)
    params = _apply_volume_v2_participation(params, knobs)
    return params


def standard_volume_v2_spec(knobs: DeployStandardVolumeV2Knobs) -> ExperimentPresetRunSpec:
    """standard_u4_volume_v2 preset spec を構築する."""

    def _resolve(base_params: PortfolioParams) -> PortfolioParams:
        return _resolve_volume_v2_params(base_params, knobs)

    label = f"標準 (volume_v2 · {knobs.doctrine_mode} · {knobs.objective_mode})"
    return ExperimentPresetRunSpec(
        key="standard_volume_v2",
        label=label,
        pro_race_tactic="standard",
        resolve_params=_resolve,
        enforce_tactic_gates=False,
        scale_stakes_to_budget=False,
        force_milp=knobs.selector_mode == "milp",
    )


def apply_wide_post_policy(purchased: pd.DataFrame, policy: WidePostPolicy) -> pd.DataFrame:
    """収集後のワイド除外ポリシーを適用する."""
    if policy == "exclude_wide":
        return exclude_wide_tickets(purchased)
    return purchased.copy()


def collect_standard_volume_v2_purchased(
    knobs: DeployStandardVolumeV2Knobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """volume_v2 レバー付き標準購入済み行を収集する."""
    base_params = load_params_from_toml(params_toml)
    spec = standard_volume_v2_spec(knobs)
    purchased, _, _ = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=knobs.portfolio_levers.normalize_budget_jpy,
    )
    return apply_wide_post_policy(purchased, knobs.wide_post_policy)


def volume_v2_knobs_from_trial(trial: object) -> DeployStandardVolumeV2Knobs:
    """Optuna trial から DeployStandardVolumeV2Knobs を構築する."""
    import optuna

    t = cast(optuna.Trial, trial)
    doctrine_raw = t.suggest_categorical(
        "vol_doctrine_mode",
        ["doctrine_volume_override", "greedy_volume", "full_bt_doctrine", "free_bet_types"],
    )
    objective_raw = t.suggest_categorical(
        "vol_objective_mode",
        ["max_expected_profit", "max_hit_frequency", "min_drawdown"],
    )
    wide_raw = t.suggest_categorical("vol_wide_post_policy", ["keep_all", "exclude_wide"])
    selector_raw = t.suggest_categorical("vol_selector_mode", ["milp", "greedy"])
    profile_raw = t.suggest_categorical(
        "vol_bet_type_profile",
        ["default", "win_heavy", "exacta_only", "no_trio", "show_heavy", "wide_heavy", "all_adopt"],
    )
    race_gates = DeployRaceGateParams(
        min_total_expected_profit_jpy=int(
            t.suggest_categorical("vol_min_total_expected_profit_jpy", [0, 80, 120, 500, 2500])
        ),
        gate_min_profit_p10_jpy=float(
            t.suggest_categorical("vol_gate_min_profit_p10_jpy", [-1_000_000.0, -50_000.0, -10_000.0, 0.0])
        ),
        gate_max_concentration_share=float(
            t.suggest_categorical("vol_gate_max_concentration_share", [0.5, 0.65, 0.8, 0.95, 1.0])
        ),
        gate_min_ticket_count=int(t.suggest_int("vol_gate_min_ticket_count", 1, 2)),
        min_distinct_horses=int(t.suggest_int("vol_min_distinct_horses", 1, 3)),
    )
    portfolio_levers = DeployPortfolioLevers(
        normalize_budget_jpy=int(t.suggest_categorical("vol_normalize_budget_jpy", [2000, 2500, 3000, 3500])),
        single_race_max_tickets_total=int(t.suggest_categorical("vol_max_tickets_total", [12, 16, 20, 24, 28, 32, 35])),
        ev_threshold_bump=float(t.suggest_categorical("vol_ev_threshold_bump", [0.0, 0.02, 0.04, 0.06, 0.08, 0.10])),
        bet_type_profile=cast(
            BetTypeProfile,
            profile_raw
            if profile_raw
            in {
                "default",
                "win_heavy",
                "exacta_only",
                "no_trio",
                "show_heavy",
                "wide_heavy",
                "all_adopt",
            }
            else "default",
        ),
    )
    return DeployStandardVolumeV2Knobs(
        doctrine_mode=cast(DoctrineMode, doctrine_raw),
        objective_mode=cast(TacticalObjectiveMode, objective_raw),
        wide_post_policy=cast(WidePostPolicy, wide_raw),
        selector_mode=cast(SelectorMode, selector_raw),
        min_eri_delta=float(t.suggest_float("vol_min_eri_delta", -0.40, -0.02)),
        max_tickets_total=portfolio_levers.single_race_max_tickets_total,
        ev_threshold_relief=float(
            t.suggest_categorical("vol_ev_threshold_relief", [0.0, 0.04, 0.08, 0.12, 0.16, 0.20, 0.24, 0.28])
        ),
        or_hit_weight=float(t.suggest_categorical("vol_or_hit_weight", [0.0, 0.15, 0.25, 0.35, 0.45])),
        ticket_count_weight=float(t.suggest_categorical("vol_ticket_count_weight", [0.0, 0.1, 0.2, 0.3])),
        race_gates=race_gates,
        portfolio_levers=portfolio_levers,
    )


def evaluate_volume_v2_knobs(
    knobs: DeployStandardVolumeV2Knobs,
    fixed_focus: FocusThrottleKnobs,
    fixed_focus_purchased: pd.DataFrame,
    baseline_defensive: PresetParticipationMetrics,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> tuple[dict[PresetKey, PresetParticipationMetrics], float, bool]:
    """標準 volume_v2 再収集 · 集中固定 · 守備 baseline 固定で G-PR スコアを返す."""
    std_purchased = collect_standard_volume_v2_purchased(
        knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    metrics: dict[PresetKey, PresetParticipationMetrics] = {
        "standard": PresetParticipationMetrics(
            preset_key="standard",
            purchase_rate=compute_purchase_rate(std_purchased, n_total_races),
            n_bets=len(std_purchased),
            n_races=int(std_purchased["race_id"].nunique()) if not std_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(std_purchased),
        ),
        "focus": PresetParticipationMetrics(
            preset_key="focus",
            purchase_rate=compute_purchase_rate(fixed_focus_purchased, n_total_races),
            n_bets=len(fixed_focus_purchased),
            n_races=int(fixed_focus_purchased["race_id"].nunique()) if not fixed_focus_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(fixed_focus_purchased),
        ),
        "defensive": baseline_defensive,
    }
    score = compute_standard_uplift_score(metrics)
    success = standard_uplift_success(metrics)
    return metrics, score, success


def volume_v2_to_standard_participation(knobs: DeployStandardVolumeV2Knobs) -> DeployStandardParticipation:
    """remediation config 互換の DeployStandardParticipation を生成する."""
    return DeployStandardParticipation(
        min_eri_delta=knobs.min_eri_delta,
        max_tickets_total=knobs.max_tickets_total,
        ev_threshold_relief=knobs.ev_threshold_relief,
        gate_min_ticket_count=knobs.race_gates.gate_min_ticket_count,
    )


def knobs_to_volume_v2_remediation_config(
    knobs: DeployStandardVolumeV2Knobs,
    *,
    base: DeployRemediationConfig | None,
    oof_path: Path,
) -> DeployRemediationConfig:
    """best volume_v2 knobs を remediation config の標準ブロックへ反映する."""
    standard = volume_v2_to_standard_participation(knobs)
    notes = (
        "PG-8 standard_u4_volume_v2 · "
        f"doctrine={knobs.doctrine_mode} · objective={knobs.objective_mode} · "
        f"selector={knobs.selector_mode}"
    )
    if base is None:
        return DeployRemediationConfig(
            standard=standard,
            calibrated_oof_path=oof_path,
            generated_at=datetime.now(tz=UTC).isoformat(),
            notes=notes,
        )
    return DeployRemediationConfig(
        focus=base.focus,
        standard=standard,
        defensive=base.defensive,
        calibrated_oof_path=base.calibrated_oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes=notes,
    )


def remediation_standard_block_extended(knobs: DeployStandardVolumeV2Knobs) -> dict[str, object]:
    """remediation JSON 用の拡張標準ブロック (volume_v2 全レバー)."""
    block = standard_participation_to_dict(volume_v2_to_standard_participation(knobs))
    block.update(volume_v2_knobs_to_dict(knobs))
    return block


def describe_volume_v2_search_space() -> dict[str, object]:
    """standard_u4_volume_v2 探索空間メタデータ."""
    return {
        "version": SEARCH_SPACE_VERSION,
        "candidate": "standard_u4_volume_v2",
        "objective": "maximize_standard_pr_under_g_pr_margin_and_recovery",
        "study_name": OPTUNA_STUDY_NAME,
        "doctrine_mode_choices": ["full_bt_doctrine", "doctrine_volume_override", "greedy_volume", "free_bet_types"],
        "objective_mode_choices": list(_OBJECTIVE_MODES),
        "wide_post_policy_choices": ["exclude_wide", "keep_all"],
        "note": (
            "doctrine / 目的関数 / greedy / ワイド後処理を変更 · 集中は Stage 1 固定 · 守備は FPA009 baseline 固定"
        ),
    }


def run_standard_volume_v2_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fixed_focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    remediation_export_root: Path = DEFAULT_REMEDIATION_ROOT,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = OPTUNA_STUDY_NAME,
    max_races_per_window: int = 0,
    remediation_export_name: str = DEFAULT_REMEDIATION_EXPORT,
) -> dict[str, Any]:
    """PG-8 standard_u4_volume_v2 Optuna を実行する."""
    import optuna

    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        _collect_baseline_preset_metrics,
    )

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    output_root.mkdir(parents=True, exist_ok=True)

    if not fixed_focus_config_path.is_file():
        msg = f"Stage 1 focus remediation が無い: {fixed_focus_config_path}"
        raise FileNotFoundError(msg)

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    fixed_focus = focus_throttle_knobs_from_remediation_config(fixed_focus_config_path)

    resolved_work = work_root or (output_root / "_work_volume_v2")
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

    baseline_partial = _collect_baseline_preset_metrics(
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    baseline_defensive = baseline_partial["defensive"]

    fixed_focus_purchased = collect_focus_purchased_with_throttle_knobs(
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )

    trial_summaries: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        knobs = volume_v2_knobs_from_trial(trial)
        metrics, score, success = evaluate_volume_v2_knobs(
            knobs,
            fixed_focus,
            fixed_focus_purchased,
            baseline_defensive,
            eval_paths=eval_paths,
            supplements=supplements,
            n_total_races=n_total_races,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "standard_uplift_success": success,
                "params": volume_v2_knobs_to_dict(knobs),
                "fixed_focus": focus_throttle_knobs_to_dict(fixed_focus),
                "per_preset_metrics": metrics_to_dict(metrics),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        study_name=study_name,
        sampler=sampler,
    )
    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_knobs = volume_v2_knobs_from_trial(best_trial)
    best_metrics, best_score, best_success = evaluate_volume_v2_knobs(
        best_knobs,
        fixed_focus,
        fixed_focus_purchased,
        baseline_defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    tier = assign_participation_tier(best_metrics)
    success_trials = [row for row in trial_summaries if bool(row.get("standard_uplift_success"))]

    output_root.mkdir(parents=True, exist_ok=True)
    remediation_export_root.mkdir(parents=True, exist_ok=True)

    remediation_cfg = knobs_to_volume_v2_remediation_config(
        best_knobs,
        base=base_remediation,
        oof_path=oof_path,
    )
    remediation_path = remediation_export_root / remediation_export_name
    save_deploy_remediation_config(remediation_path, remediation_cfg)

    extended_path = output_root / "pg8_standard_volume_v2_block_extended.json"
    extended_path.write_text(
        json.dumps(remediation_standard_block_extended(best_knobs), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "standard_u4_volume_v2_optuna",
        "study_mode": "standard_volume_v2",
        "search_space": describe_volume_v2_search_space(),
        "oof_path": str(oof_path),
        "fixed_focus_config_path": str(fixed_focus_config_path),
        "n_trials": n_trials,
        "seed": seed,
        "max_races_per_window": max_races_per_window,
        "n_total_races": n_total_races,
        "study_name": study_name,
        "plateau": plateau,
        "best_trial": {
            "trial": best_trial.number,
            "score": best_score,
            "standard_uplift_success": best_success,
            "params": volume_v2_knobs_to_dict(best_knobs),
            "per_preset_metrics": metrics_to_dict(best_metrics),
        },
        "success_trials_count": len(success_trials),
        "trial_summaries": trial_summaries,
        "participation_tier": tier,
        "g_pr_order": best_success,
        "remediation_export_path": str(remediation_path),
        "extended_block_path": str(extended_path),
    }

    json_path = output_root / "standard_volume_v2_optuna.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "standard_volume_v2_optuna_complete",
        best_trial=best_trial.number,
        standard_uplift_success=best_success,
        tier=tier,
        success_trials=len(success_trials),
    )
    return artifact
