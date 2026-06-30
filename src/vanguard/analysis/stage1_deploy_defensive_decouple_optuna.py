"""PG-7: 守備 preset decouple Optuna (G-CORR · 標準との直交化)."""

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
from vanguard.analysis.guide_comparison_statistics import (
    bet_overlap_metrics,
    bet_selection_keys,
    pearson_return_correlation,
)
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    portfolio_params_for_preset_milp,
)
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    ROI_TARGET_PCT,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    collect_baseline_defensive_purchased,
    collect_baseline_standard_purchased,
    collect_steady_standard_purchased,
    compute_purchase_rate,
    recovery_rate_pct_from_purchased,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    BetTypeProfile,
    DeployDefensiveParticipation,
    DeployPortfolioLevers,
    DeployRaceGateParams,
    DeployRemediationConfig,
    _prepare_audit_eval_paths,
    apply_portfolio_levers_to_params,
    defensive_participation_to_dict,
    gamble_spec_with_focus_gates,
    load_deploy_remediation_config,
    portfolio_levers_from_saved_dict,
    portfolio_levers_to_dict,
    race_gate_params_from_saved_dict,
    race_gate_params_to_dict,
    save_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_defensive_decouple")
DEFAULT_REMEDIATION_CONFIG = DEFAULT_REMEDIATION_ROOT / "deploy_remediation_config.json"
DEFAULT_REMEDIATION_EXPORT = "deploy_remediation_config_pg7_defensive.json"
DEFAULT_TRIALS = 80
DEFAULT_OPTUNA_SEED = 42
OPTUNA_STUDY_NAME = "stage1_deploy_defensive_decouple"
SEARCH_SPACE_VERSION = "pg7_v1"

MilpBase = Literal["gamble_sparse", "standard_greedy", "standard_milp_alt"]
WidePolicy = Literal["orthogonal_profile", "wide_only_post", "legacy_wide_exclude"]
SelectorMode = Literal["milp", "greedy"]
DecoupleTier = Literal["S", "A", "B", "—"]

PERFORMANCE_AUDIT_N_RACES = 4961

FPA009_BASELINE_CORR_STD_DEF = 0.9067
FPA009_BASELINE_OVERLAP_STD_DEF = 0.993

FPA009_BASELINE_PURCHASE_RATE = {
    "standard": 0.1372707115500907,
    "defensive": 0.08224148357186051,
}

FPA009_BASELINE_RECOVERY_PCT = {
    "standard": 93.77452197665757,
    "defensive": 92.54352898940944,
}

DEFENSIVE_PR_REFERENCE_BAND: tuple[float, float] = (0.10, 0.14)
MIN_PURCHASE_RATE_FLOOR = 0.03


@dataclass(frozen=True, slots=True)
class DeployDefensiveDecoupleKnobs:
    """PG-7: 守備 MILP 直交化レバー (標準コピー回避)."""

    milp_base: MilpBase
    wide_policy: WidePolicy
    min_expected_return_index: float
    max_tickets_total: int
    min_odds_wide: float
    gamble_min_eri_extra: float
    race_gates: DeployRaceGateParams
    portfolio_levers: DeployPortfolioLevers
    selector_mode: SelectorMode
    or_hit_weight: float


@dataclass(frozen=True, slots=True)
class DefensiveDecoupleMetrics:
    """守備 decouple 評価メトリクス."""

    purchase_rate: float
    n_bets: int
    n_races: int
    recovery_rate_pct: float | None
    return_correlation_vs_standard: float | None
    overlap_pct_of_defensive: float | None
    overlap_pct_of_standard: float | None


def only_wide_tickets(purchased: pd.DataFrame) -> pd.DataFrame:
    """購入行からワイド券種のみ残す (標準のワイド除外と直交)."""
    if purchased.empty or "bet_type" not in purchased.columns:
        return purchased.iloc[0:0].copy()
    return purchased.loc[purchased["bet_type"].astype(str) == "wide"].copy()


def apply_wide_policy(purchased: pd.DataFrame, policy: WidePolicy) -> pd.DataFrame:
    """券種ポリシーを購入行に後処理適用する."""
    if policy == "wide_only_post":
        return only_wide_tickets(purchased)
    return purchased.copy()


def defensive_decouple_knobs_to_dict(knobs: DeployDefensiveDecoupleKnobs) -> dict[str, object]:
    """DeployDefensiveDecoupleKnobs を JSON 保存可能な dict に変換する."""
    return {
        "milp_base": knobs.milp_base,
        "wide_policy": knobs.wide_policy,
        "min_expected_return_index": knobs.min_expected_return_index,
        "max_tickets_total": knobs.max_tickets_total,
        "min_odds_wide": knobs.min_odds_wide,
        "gamble_min_eri_extra": knobs.gamble_min_eri_extra,
        "race_gates": race_gate_params_to_dict(knobs.race_gates),
        "portfolio_levers": portfolio_levers_to_dict(knobs.portfolio_levers),
        "selector_mode": knobs.selector_mode,
        "or_hit_weight": knobs.or_hit_weight,
    }


def defensive_decouple_knobs_from_dict(data: Mapping[str, object]) -> DeployDefensiveDecoupleKnobs:
    """保存済み dict から DeployDefensiveDecoupleKnobs を復元する."""
    milp_raw = str(data.get("milp_base", "gamble_sparse"))
    milp_choices = {"gamble_sparse", "standard_greedy", "standard_milp_alt"}
    milp_base = cast(MilpBase, milp_raw if milp_raw in milp_choices else "gamble_sparse")
    wide_raw = str(data.get("wide_policy", "orthogonal_profile"))
    wide_choices = {"orthogonal_profile", "wide_only_post", "legacy_wide_exclude"}
    wide_policy = cast(
        WidePolicy,
        wide_raw if wide_raw in wide_choices else "orthogonal_profile",
    )
    selector_raw = str(data.get("selector_mode", "milp"))
    selector_mode = cast(SelectorMode, selector_raw if selector_raw in {"milp", "greedy"} else "milp")
    race_gates_raw = data.get("race_gates")
    race_gates_map = cast(Mapping[str, object], race_gates_raw) if isinstance(race_gates_raw, dict) else None
    race_gates = race_gate_params_from_saved_dict(race_gates_map) or DeployRaceGateParams()
    portfolio_raw = data.get("portfolio_levers")
    portfolio_map = cast(Mapping[str, object], portfolio_raw) if isinstance(portfolio_raw, dict) else None
    portfolio_levers = portfolio_levers_from_saved_dict(portfolio_map) or DeployPortfolioLevers()
    return DeployDefensiveDecoupleKnobs(
        milp_base=milp_base,
        wide_policy=wide_policy,
        min_expected_return_index=as_float(data.get("min_expected_return_index")) or 1.06,
        max_tickets_total=as_int(data.get("max_tickets_total")) or 3,
        min_odds_wide=as_float(data.get("min_odds_wide")) or 4.0,
        gamble_min_eri_extra=as_float(data.get("gamble_min_eri_extra")) or 0.0,
        race_gates=race_gates,
        portfolio_levers=portfolio_levers,
        selector_mode=selector_mode,
        or_hit_weight=as_float(data.get("or_hit_weight")) or 0.0,
    )


def defensive_decouple_knobs_from_trial(trial: object) -> DeployDefensiveDecoupleKnobs:
    """Optuna trial から DeployDefensiveDecoupleKnobs を構築する."""
    import optuna

    t = cast(optuna.Trial, trial)
    milp_raw = t.suggest_categorical("def_milp_base", ["gamble_sparse", "standard_greedy", "standard_milp_alt"])
    wide_raw = t.suggest_categorical(
        "def_wide_policy",
        ["orthogonal_profile", "wide_only_post", "legacy_wide_exclude"],
    )
    selector_raw = t.suggest_categorical("def_selector_mode", ["milp", "greedy"])
    profile_raw = t.suggest_categorical("def_bet_type_profile", ["default", "win_heavy", "exacta_only", "no_trio"])
    race_gates = DeployRaceGateParams(
        min_total_expected_profit_jpy=int(
            t.suggest_categorical("def_min_total_expected_profit_jpy", [0, 80, 120, 2500, 5000])
        ),
        gate_min_profit_p10_jpy=float(
            t.suggest_categorical("def_gate_min_profit_p10_jpy", [-1_000_000.0, -50_000.0, -10_000.0, 0.0])
        ),
        gate_max_concentration_share=float(
            t.suggest_categorical("def_gate_max_concentration_share", [0.45, 0.55, 0.65, 0.75, 0.85])
        ),
        gate_min_ticket_count=int(t.suggest_categorical("def_gate_min_ticket_count", [1, 2, 3])),
        min_distinct_horses=int(t.suggest_categorical("def_min_distinct_horses", [1, 2, 3])),
    )
    portfolio_levers = DeployPortfolioLevers(
        normalize_budget_jpy=int(t.suggest_categorical("def_normalize_budget_jpy", [1500, 2000, 2500, 3000])),
        single_race_max_tickets_total=int(t.suggest_categorical("def_max_tickets_total", [2, 3, 4, 5])),
        ev_threshold_bump=float(t.suggest_categorical("def_ev_threshold_bump", [0.0, 0.02, 0.04, 0.06, 0.08])),
        bet_type_profile=cast(
            BetTypeProfile,
            profile_raw if profile_raw in {"default", "win_heavy", "exacta_only", "no_trio"} else "default",
        ),
    )
    return DeployDefensiveDecoupleKnobs(
        milp_base=cast(MilpBase, milp_raw),
        wide_policy=cast(WidePolicy, wide_raw),
        min_expected_return_index=float(
            t.suggest_categorical("def_min_expected_return_index", [1.04, 1.06, 1.08, 1.10, 1.12])
        ),
        max_tickets_total=portfolio_levers.single_race_max_tickets_total,
        min_odds_wide=float(t.suggest_categorical("def_min_odds_wide", [3.0, 3.5, 4.0, 4.5, 5.0])),
        gamble_min_eri_extra=float(t.suggest_float("def_gamble_min_eri_extra", 0.02, 0.18)),
        race_gates=race_gates,
        portfolio_levers=portfolio_levers,
        selector_mode=cast(SelectorMode, selector_raw),
        or_hit_weight=float(t.suggest_categorical("def_or_hit_weight", [0.0, 0.15, 0.25, 0.35])),
    )


def _resolve_standard_alt_params(
    base_params: PortfolioParams,
    knobs: DeployDefensiveDecoupleKnobs,
) -> PortfolioParams:
    """標準ベースだが doctrine なし · PG-7 レバー付き params を構築する."""
    params = portfolio_params_for_preset_milp(base_params, "standard", force_milp=True)
    params = apply_portfolio_levers_to_params(params, knobs.portfolio_levers)
    updates: dict[str, object] = {
        "single_race_min_expected_return_index": knobs.min_expected_return_index,
        "single_race_max_tickets_total": knobs.max_tickets_total,
        "single_race_min_total_expected_profit_jpy": knobs.race_gates.min_total_expected_profit_jpy,
        "single_race_gate_min_profit_p10_jpy": knobs.race_gates.gate_min_profit_p10_jpy,
        "single_race_gate_max_concentration_share": knobs.race_gates.gate_max_concentration_share,
        "single_race_gate_min_ticket_count": knobs.race_gates.gate_min_ticket_count,
        "single_race_min_distinct_horses": knobs.race_gates.min_distinct_horses,
        "single_race_selector_mode": knobs.selector_mode,
    }
    if knobs.wide_policy == "legacy_wide_exclude":
        updates["min_odds_wide"] = knobs.min_odds_wide
        updates["wide_min_odds_exclude_enabled"] = True
    if knobs.or_hit_weight > 0.0:
        updates["single_race_objective_or_hit_weight"] = knobs.or_hit_weight
        updates["single_race_objective_concentration_penalty_weight"] = max(
            0.35,
            1.0 - knobs.or_hit_weight,
        )
    return params.model_copy(update=updates)


def defensive_decouple_spec(knobs: DeployDefensiveDecoupleKnobs) -> ExperimentPresetRunSpec:
    """PG-7 守備 spec を構築する (標準コピー禁止 · 戦術直交)."""

    if knobs.milp_base == "gamble_sparse":

        def _resolve_gamble(base_params: PortfolioParams) -> PortfolioParams:
            spec = gamble_spec_with_focus_gates(
                knobs.gamble_min_eri_extra,
                race_gates=knobs.race_gates,
                portfolio_levers=knobs.portfolio_levers,
            )
            params = spec.resolve_params(base_params)
            updates: dict[str, object] = {
                "single_race_min_expected_return_index": max(
                    float(params.single_race_min_expected_return_index),
                    knobs.min_expected_return_index,
                ),
                "single_race_max_tickets_total": knobs.max_tickets_total,
                "single_race_selector_mode": knobs.selector_mode,
            }
            if knobs.or_hit_weight > 0.0:
                updates["single_race_objective_or_hit_weight"] = knobs.or_hit_weight
            return params.model_copy(update=updates)

        return ExperimentPresetRunSpec(
            key="defensive_pg7",
            label="守備 (PG-7 gamble_sparse)",
            pro_race_tactic="gamble",
            resolve_params=_resolve_gamble,
            enforce_tactic_gates=False,
            scale_stakes_to_budget=False,
            force_milp=True,
        )

    def _resolve_standard_alt(base_params: PortfolioParams) -> PortfolioParams:
        return _resolve_standard_alt_params(base_params, knobs)

    label = "守備 (PG-7 standard_greedy)" if knobs.milp_base == "standard_greedy" else "守備 (PG-7 standard_milp_alt)"
    return ExperimentPresetRunSpec(
        key="defensive_pg7",
        label=label,
        pro_race_tactic="standard",
        resolve_params=_resolve_standard_alt,
        enforce_tactic_gates=False,
        scale_stakes_to_budget=False,
        force_milp=knobs.selector_mode == "milp",
    )


def collect_defensive_decouple_purchased(
    knobs: DeployDefensiveDecoupleKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """PG-7 レバー付き守備購入済み行を収集する."""
    base_params = load_params_from_toml(params_toml)
    spec = defensive_decouple_spec(knobs)
    purchased, _, _ = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=knobs.portfolio_levers.normalize_budget_jpy,
    )
    return apply_wide_policy(purchased, knobs.wide_policy)


def compute_def_vs_std_pairwise(
    defensive: pd.DataFrame,
    standard: pd.DataFrame,
) -> dict[str, object]:
    """守備 vs 標準の I01 重複 · I02 相関を算出する."""
    def_keys = bet_selection_keys(defensive)
    std_keys = bet_selection_keys(standard)
    overlap = bet_overlap_metrics(def_keys, std_keys)
    corr = pearson_return_correlation(defensive, standard)
    return {
        "return_correlation": corr,
        "bet_overlap": overlap,
        "overlap_pct_of_defensive": overlap.get("overlap_pct_of_a"),
        "overlap_pct_of_standard": overlap.get("overlap_pct_of_b"),
    }


def compute_def_vs_focus_pairwise(
    defensive: pd.DataFrame,
    focus: pd.DataFrame,
) -> dict[str, object]:
    """守備 vs 利益最大の I01 重複 · I02 相関を算出する."""
    def_keys = bet_selection_keys(defensive)
    foc_keys = bet_selection_keys(focus)
    overlap = bet_overlap_metrics(def_keys, foc_keys)
    corr = pearson_return_correlation(defensive, focus)
    return {
        "return_correlation": corr,
        "bet_overlap": overlap,
        "overlap_pct_of_defensive": overlap.get("overlap_pct_of_a"),
        "overlap_pct_of_focus": overlap.get("overlap_pct_of_b"),
    }


def roi_penalty(roi_pct: float | None, target: float = ROI_TARGET_PCT) -> float:
    """回収率未達ペナルティ."""
    if roi_pct is None:
        return 25.0
    if roi_pct >= target:
        return 0.0
    ratio = max(0.0, roi_pct / target)
    return (1.0 - ratio) ** 2 * 12.0


def fpa009_recovery_penalty(roi_pct: float | None) -> float:
    """FPA009 守備ベースライン未達ペナルティ."""
    baseline = FPA009_BASELINE_RECOVERY_PCT["defensive"]
    if roi_pct is None:
        return 15.0
    if roi_pct >= baseline:
        return 0.0
    return (baseline - roi_pct) * 0.25


def legacy_copy_penalty(knobs: DeployDefensiveDecoupleKnobs) -> float:
    """標準ワイド除外コピー疑いのペナルティ."""
    if knobs.wide_policy == "legacy_wide_exclude" and knobs.milp_base in {"standard_greedy", "standard_milp_alt"}:
        return 25.0
    if knobs.wide_policy == "legacy_wide_exclude" and knobs.milp_base == "gamble_sparse":
        return 8.0
    return 0.0


def compute_decouple_objective_score(
    metrics: DefensiveDecoupleMetrics,
    knobs: DeployDefensiveDecoupleKnobs,
) -> tuple[float, bool]:
    """G-CORR 直交化スコア (大きいほど良い) と success 判定を返す."""
    corr = metrics.return_correlation_vs_standard
    overlap = metrics.overlap_pct_of_defensive
    abs_corr = abs(float(corr)) if isinstance(corr, (int, float)) else 1.0
    overlap_val = float(overlap) if isinstance(overlap, (int, float)) else 1.0

    decouple_core = (1.0 - min(abs_corr, 1.0)) * 55.0 + (1.0 - min(overlap_val, 1.0)) * 35.0
    bonus = 0.0
    if abs_corr < CORR_THRESHOLD:
        bonus += 20.0
    if overlap_val < OVERLAP_THRESHOLD:
        bonus += 20.0

    roi = metrics.recovery_rate_pct
    penalty = roi_penalty(roi) + fpa009_recovery_penalty(roi) + legacy_copy_penalty(knobs)
    if metrics.purchase_rate < MIN_PURCHASE_RATE_FLOOR:
        penalty += (MIN_PURCHASE_RATE_FLOOR - metrics.purchase_rate) * 80.0
    if roi is not None and roi >= ROI_TARGET_PCT:
        bonus += 8.0

    score = decouple_core + bonus - penalty
    success = (
        abs_corr < CORR_THRESHOLD
        and overlap_val < OVERLAP_THRESHOLD
        and (roi is None or roi >= FPA009_BASELINE_RECOVERY_PCT["defensive"])
    )
    return score, success


def assign_decouple_tier(metrics: DefensiveDecoupleMetrics) -> DecoupleTier:
    """G-CORR 達成度に応じた Tier を返す."""
    corr = metrics.return_correlation_vs_standard
    overlap = metrics.overlap_pct_of_defensive
    roi = metrics.recovery_rate_pct
    abs_corr = abs(float(corr)) if isinstance(corr, (int, float)) else 1.0
    overlap_val = float(overlap) if isinstance(overlap, (int, float)) else 1.0
    g_corr = abs_corr < CORR_THRESHOLD and overlap_val < OVERLAP_THRESHOLD
    g_roi = roi is not None and roi >= ROI_TARGET_PCT
    if g_corr and g_roi:
        return "S"
    if g_corr:
        return "A"
    if abs_corr < 0.7 or overlap_val < 0.7:
        return "B"
    return "—"


def evaluate_defensive_decouple_knobs(
    knobs: DeployDefensiveDecoupleKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    standard_purchased: pd.DataFrame,
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> tuple[DefensiveDecoupleMetrics, float, bool, dict[str, object]]:
    """1 trial 分の守備 decouple 評価."""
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
    score, success = compute_decouple_objective_score(metrics, knobs)
    return metrics, score, success, pairwise


def metrics_to_dict(metrics: DefensiveDecoupleMetrics) -> dict[str, object]:
    """DefensiveDecoupleMetrics を JSON 向け dict に変換する."""
    return {
        "purchase_rate": metrics.purchase_rate,
        "n_bets": metrics.n_bets,
        "n_races": metrics.n_races,
        "recovery_rate_pct": metrics.recovery_rate_pct,
        "return_correlation_vs_standard": metrics.return_correlation_vs_standard,
        "overlap_pct_of_defensive": metrics.overlap_pct_of_defensive,
        "overlap_pct_of_standard": metrics.overlap_pct_of_standard,
    }


def knobs_to_defensive_remediation_config(
    knobs: DeployDefensiveDecoupleKnobs,
    *,
    base: DeployRemediationConfig | None,
    oof_path: Path,
) -> DeployRemediationConfig:
    """PG-7 best knobs を remediation config の守備ブロックへ反映する."""
    defensive_legacy = DeployDefensiveParticipation(
        min_expected_return_index=knobs.min_expected_return_index,
        max_tickets_total=knobs.max_tickets_total,
        min_odds_wide=knobs.min_odds_wide,
    )
    notes = (
        "PG-7 defensive decouple · "
        f"milp_base={knobs.milp_base} · wide_policy={knobs.wide_policy} · "
        f"selector={knobs.selector_mode}"
    )
    if base is None:
        return DeployRemediationConfig(
            defensive=defensive_legacy,
            calibrated_oof_path=oof_path,
            generated_at=datetime.now(tz=UTC).isoformat(),
            notes=notes,
        )
    return DeployRemediationConfig(
        focus=base.focus,
        standard=base.standard,
        defensive=defensive_legacy,
        calibrated_oof_path=base.calibrated_oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes=notes,
    )


def remediation_defensive_block_extended(knobs: DeployDefensiveDecoupleKnobs) -> dict[str, object]:
    """remediation JSON 用の拡張守備ブロック (PG-7 全レバー)."""
    block = defensive_participation_to_dict(
        DeployDefensiveParticipation(
            min_expected_return_index=knobs.min_expected_return_index,
            max_tickets_total=knobs.max_tickets_total,
            min_odds_wide=knobs.min_odds_wide,
        )
    )
    block.update(defensive_decouple_knobs_to_dict(knobs))
    block["pg7_search_space_version"] = SEARCH_SPACE_VERSION
    return block


def describe_decouple_search_space() -> dict[str, object]:
    """PG-7 探索空間メタデータ."""
    return {
        "version": SEARCH_SPACE_VERSION,
        "objective": "minimize_defensive_vs_standard_correlation_and_overlap",
        "study_name": OPTUNA_STUDY_NAME,
        "corr_threshold": CORR_THRESHOLD,
        "overlap_threshold": OVERLAP_THRESHOLD,
        "fpa009_baseline_corr_std_def": FPA009_BASELINE_CORR_STD_DEF,
        "fpa009_baseline_overlap_std_def": FPA009_BASELINE_OVERLAP_STD_DEF,
        "fpa009_baseline_recovery_pct_defensive": FPA009_BASELINE_RECOVERY_PCT["defensive"],
        "defensive_pr_reference_band": list(DEFENSIVE_PR_REFERENCE_BAND),
        "forbidden": "標準ワイド除外ロジックの丸コピー (legacy_wide_exclude は soft penalty)",
        "milp_base_choices": ["gamble_sparse", "standard_greedy", "standard_milp_alt"],
        "wide_policy_choices": ["orthogonal_profile", "wide_only_post", "legacy_wide_exclude"],
    }


def _collect_fpa009_baseline_pairwise(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path,
    max_races_per_window: int,
    n_total_races: int,
) -> dict[str, object]:
    """FPA009 経路の守備 vs 標準ベースライン相関を算出する."""
    std_purchased = collect_baseline_standard_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    def_purchased = collect_baseline_defensive_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    pairwise = compute_def_vs_std_pairwise(def_purchased, std_purchased)
    return {
        "standard": {
            "purchase_rate": compute_purchase_rate(std_purchased, n_total_races),
            "recovery_rate_pct": recovery_rate_pct_from_purchased(std_purchased),
            "n_bets": len(std_purchased),
        },
        "defensive_fpa009": {
            "purchase_rate": compute_purchase_rate(def_purchased, n_total_races),
            "recovery_rate_pct": recovery_rate_pct_from_purchased(def_purchased),
            "n_bets": len(def_purchased),
        },
        "pairwise": pairwise,
    }


def run_defensive_decouple_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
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
    """PG-7: 守備 decouple Optuna を実行する."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    resolved_work = work_root or (output_root / "_work_pg7")
    eval_paths, supplements, _oof_grouped = _prepare_audit_eval_paths(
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
    baseline_pairwise = _collect_fpa009_baseline_pairwise(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
        n_total_races=n_total_races,
    )

    trial_summaries: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        knobs = defensive_decouple_knobs_from_trial(trial)
        metrics, score, success, pairwise = evaluate_defensive_decouple_knobs(
            knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            standard_purchased=standard_purchased,
            n_total_races=n_total_races,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "decouple_success": success,
                "tier": assign_decouple_tier(metrics),
                "params": defensive_decouple_knobs_to_dict(knobs),
                "metrics": metrics_to_dict(metrics),
                "pairwise_vs_standard": pairwise,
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
    best_knobs = defensive_decouple_knobs_from_trial(best_trial)
    best_metrics, best_score, best_success, best_pairwise = evaluate_defensive_decouple_knobs(
        best_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        standard_purchased=standard_purchased,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )

    success_trials = [row for row in trial_summaries if bool(row.get("decouple_success"))]
    success_trials = sorted(success_trials, key=lambda r: float(r.get("score", 0.0)), reverse=True)

    remediation_export_path = remediation_export_root / remediation_export_name
    remediation_export_root.mkdir(parents=True, exist_ok=True)
    pg7_cfg = knobs_to_defensive_remediation_config(
        best_knobs,
        base=base_remediation,
        oof_path=oof_path,
    )
    save_deploy_remediation_config(remediation_export_path, pg7_cfg)
    extended_block_path = output_root / "pg7_defensive_block_extended.json"
    extended_block_path.write_text(
        json.dumps(remediation_defensive_block_extended(best_knobs), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "study_name": study_name,
        "search_space": describe_decouple_search_space(),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
        "remediation_export_path": str(remediation_export_path),
        "extended_defensive_block_path": str(extended_block_path),
        "output_root": str(output_root),
        "n_trials": n_trials,
        "max_races_per_window": max_races_per_window,
        "n_total_races_effective": n_total_races,
        "fpa009_baseline_pairwise": baseline_pairwise,
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "decouple_success": best_success,
            "tier": assign_decouple_tier(best_metrics),
            "knobs": defensive_decouple_knobs_to_dict(best_knobs),
            "metrics": metrics_to_dict(best_metrics),
            "pairwise_vs_standard": best_pairwise,
        },
        "plateau": plateau,
        "success_trials": success_trials[:10],
        "trial_summaries": trial_summaries,
    }

    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "defensive_decouple_optuna.json"
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    artifact["artifact_path"] = str(artifact_path)

    logger.info(
        "pg7_defensive_decouple_complete",
        artifact_path=str(artifact_path),
        best_score=best_score,
        best_tier=assign_decouple_tier(best_metrics),
        best_corr=best_metrics.return_correlation_vs_standard,
        best_overlap=best_metrics.overlap_pct_of_defensive,
        best_recovery=best_metrics.recovery_rate_pct,
    )
    return artifact
