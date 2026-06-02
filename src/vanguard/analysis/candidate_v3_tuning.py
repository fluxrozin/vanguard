"""候補標準 v3 のチューニングスコアと試行実行."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_TARGET_TICKETS_MAX,
    CANDIDATE_TARGET_TICKETS_MIN,
    CandidateTuningParams,
    make_apply_candidate_resolver,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    PresetExperimentMetrics,
    run_experiment_preset,
)

# 参照用: 標準 OOF 比較の v2 @3k (計画 §6.2)
BASELINE_V2_ROI_FLOOR = 0.82
BASELINE_V2_DD_FLOOR = -2.8


def score_candidate_experiment_metrics(
    metrics: PresetExperimentMetrics,
    *,
    roi_floor: float = BASELINE_V2_ROI_FLOOR,
    dd_floor: float = BASELINE_V2_DD_FLOOR,
) -> float:
    """Optuna/grid 最大化用。構造 KPI と ROI/DD ハード下限を併用する."""
    if not metrics.get("available"):
        return -1e9
    roi = float(metrics.get("roi") or 0.0)
    dd = float(metrics.get("max_drawdown") or -1e9)
    if roi < roi_floor or dd < dd_floor:
        return -1e9 + roi * 50.0 + dd * 5.0

    mean_t = float(metrics.get("mean_tickets_per_bet_race") or 0.0)
    util = float(metrics.get("mean_budget_utilization") or 0.0)
    pct_target = float(metrics.get("pct_races_in_target_tickets") or 0.0)

    if mean_t < CANDIDATE_TARGET_TICKETS_MIN:
        ticket_term = mean_t - float(CANDIDATE_TARGET_TICKETS_MIN)
    elif mean_t > CANDIDATE_TARGET_TICKETS_MAX:
        ticket_term = float(CANDIDATE_TARGET_TICKETS_MAX) - mean_t
    else:
        ticket_term = 1.0

    util_penalty = -abs(util - 0.85) * 30.0
    return ticket_term * 20.0 + util_penalty + pct_target * 80.0 + (roi - 0.84) * 150.0 + dd * 3.0


def run_candidate_tuning_metrics(
    *,
    tuning: CandidateTuningParams,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None = None,
    max_races_per_window: int = 0,
    normalize_budget_jpy: int | None = 3000,
) -> PresetExperimentMetrics:
    """候補 1 組のみ OOF 決済 BT (4 戦術なし・チューニング試行用)."""
    spec = ExperimentPresetRunSpec(
        key="candidate_tune_trial",
        label="候補チューニング試行",
        pro_race_tactic="standard",
        resolve_params=make_apply_candidate_resolver(tuning),
        candidate_tuning=tuning,
        enforce_tactic_gates=True,
        scale_stakes_to_budget=True,
    )
    return run_experiment_preset(
        spec=spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
        target_tickets_min=CANDIDATE_TARGET_TICKETS_MIN,
        target_tickets_max=CANDIDATE_TARGET_TICKETS_MAX,
    )


def grid_search_tuning_specs() -> list[tuple[str, CandidateTuningParams]]:
    """Tier A 手動格子 (v3 初期周辺)."""
    base = CandidateTuningParams.v3_defaults()
    specs: list[tuple[str, CandidateTuningParams]] = []
    for slot in (320, 340, 360):
        for gate in (3, 4):
            for or_hit in (320.0, 380.0, 450.0):
                for ticket_w in (0.48, 0.55, 0.62):
                    name = f"slot{slot}_g{gate}_or{int(or_hit)}_tc{int(ticket_w * 100)}"
                    specs.append(
                        (
                            name,
                            replace(
                                base,
                                ticket_slot_jpy=slot,
                                min_tickets_gate=gate,
                                objective_or_hit_weight=or_hit,
                                objective_ticket_count_weight=ticket_w,
                            ),
                        )
                    )
    return specs


def grid_search_tuning_specs_quick() -> list[tuple[str, CandidateTuningParams]]:
    """スモーク用の狭い格子."""
    base = CandidateTuningParams.v3_defaults()
    specs: list[tuple[str, CandidateTuningParams]] = [("v3_defaults", base)]
    for slot in (320, 340, 360):
        for gate in (3, 4):
            name = f"slot{slot}_g{gate}"
            specs.append(
                (
                    name,
                    replace(base, ticket_slot_jpy=slot, min_tickets_gate=gate),
                )
            )
    return specs


def tuning_from_optuna_trial(trial: Any) -> CandidateTuningParams:
    """Optuna Trial から CandidateTuningParams を構築する."""
    base = CandidateTuningParams.v3_defaults()
    slot = trial.suggest_int("ticket_slot_jpy", 300, 380, step=20)
    gate = trial.suggest_int("min_tickets_gate", 2, 5)
    or_hit = trial.suggest_float("objective_or_hit_weight", 280.0, 520.0, step=20.0)
    ticket_w = trial.suggest_float("objective_ticket_count_weight", 0.40, 0.70, step=0.02)
    conc_w = trial.suggest_float("objective_concentration_penalty_weight", 0.18, 0.36, step=0.02)
    share_bt = trial.suggest_float("max_share_per_bet_type", 0.34, 0.46, step=0.02)
    share_h = trial.suggest_float("max_share_per_horse", 0.38, 0.50, step=0.02)
    kelly_target = trial.suggest_int("target_tickets_for_kelly", 6, 10)
    kelly_frac = trial.suggest_float("kelly_fraction", 0.12, 0.28, step=0.02)
    return replace(
        base,
        ticket_slot_jpy=slot,
        min_tickets_gate=gate,
        objective_or_hit_weight=or_hit,
        objective_ticket_count_weight=ticket_w,
        objective_concentration_penalty_weight=conc_w,
        max_share_per_bet_type=share_bt,
        max_share_per_horse=share_h,
        target_tickets_for_kelly=kelly_target,
        kelly_max_mode="budget_div_target",
        kelly_fraction=kelly_frac,
    )
