"""候補標準 v3 のチューニングスコアと試行実行."""

from __future__ import annotations

from dataclasses import asdict, fields, replace
from typing import Any, Literal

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

OptunaSearchPhase = Literal["wide", "narrow"]

# 参照用: 標準 OOF 比較の v2 @3k (計画 §6.2)
BASELINE_V2_ROI_FLOOR = 0.82
BASELINE_V2_DD_FLOOR = -2.8
UTIL_TARGET = 0.85
UTIL_MIN_FOR_SCORE = 0.72


def score_candidate_experiment_metrics(
    metrics: PresetExperimentMetrics,
    *,
    roi_floor: float = BASELINE_V2_ROI_FLOOR,
    dd_floor: float = BASELINE_V2_DD_FLOOR,
    util_target: float = UTIL_TARGET,
    util_min: float = UTIL_MIN_FOR_SCORE,
) -> float:
    """Optuna/grid 最大化用。構造 KPI と ROI/DD・消化下限を併用する (util 寄せ ON 前提)."""
    if not metrics.get("available"):
        return -1e9
    roi = float(metrics.get("roi") or 0.0)
    dd = float(metrics.get("max_drawdown") or -1e9)
    if roi < roi_floor or dd < dd_floor:
        return -1e9 + roi * 50.0 + dd * 5.0

    mean_t = float(metrics.get("mean_tickets_per_bet_race") or 0.0)
    util = float(metrics.get("mean_budget_utilization") or 0.0)
    pct_target = float(metrics.get("pct_races_in_target_tickets") or 0.0)

    if util < util_min:
        return -1e9 + util * 200.0 + roi * 20.0

    if mean_t < CANDIDATE_TARGET_TICKETS_MIN:
        ticket_term = mean_t - float(CANDIDATE_TARGET_TICKETS_MIN)
    elif mean_t > CANDIDATE_TARGET_TICKETS_MAX:
        ticket_term = float(CANDIDATE_TARGET_TICKETS_MAX) - mean_t
    else:
        ticket_term = 1.0

    util_penalty = -abs(util - util_target) * 55.0
    util_bonus = 15.0 if util >= util_target - 0.03 else 0.0
    return ticket_term * 20.0 + util_penalty + util_bonus + pct_target * 80.0 + (roi - 0.84) * 150.0 + dd * 3.0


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


def tuning_from_optuna_trial(
    trial: Any,
    *,
    phase: Literal["wide", "narrow"] = "wide",
    anchor: CandidateTuningParams | None = None,
) -> CandidateTuningParams:
    """Optuna Trial から CandidateTuningParams を構築する."""
    base = CandidateTuningParams.v3_defaults()
    ref = anchor or base

    if phase == "wide":
        slot = trial.suggest_int("ticket_slot_jpy", 280, 360, step=20)
        gate = trial.suggest_int("min_tickets_gate", 3, 5)
        or_hit = trial.suggest_float("objective_or_hit_weight", 360.0, 520.0, step=20.0)
        ticket_w = trial.suggest_float("objective_ticket_count_weight", 0.36, 0.52, step=0.02)
        conc_w = trial.suggest_float("objective_concentration_penalty_weight", 0.20, 0.34, step=0.02)
        share_bt = trial.suggest_float("max_share_per_bet_type", 0.32, 0.42, step=0.02)
        share_h = trial.suggest_float("max_share_per_horse", 0.36, 0.46, step=0.02)
        kelly_target = trial.suggest_int("target_tickets_for_kelly", 7, 9)
        kelly_frac = trial.suggest_float("kelly_fraction", 0.14, 0.24, step=0.02)
    else:
        slot_lo = max(260, ref.ticket_slot_jpy - 30)
        slot_hi = min(340, ref.ticket_slot_jpy + 30)
        slot = trial.suggest_int("ticket_slot_jpy", slot_lo, slot_hi, step=10)
        gate = trial.suggest_int(
            "min_tickets_gate",
            max(3, ref.min_tickets_gate - 1),
            min(5, ref.min_tickets_gate + 1),
        )
        or_lo = max(400.0, ref.objective_or_hit_weight - 80.0)
        or_hi = min(540.0, ref.objective_or_hit_weight + 80.0)
        or_hit = trial.suggest_float("objective_or_hit_weight", or_lo, or_hi, step=20.0)
        ticket_w = trial.suggest_float(
            "objective_ticket_count_weight",
            max(0.34, ref.objective_ticket_count_weight - 0.08),
            min(0.48, ref.objective_ticket_count_weight + 0.08),
            step=0.02,
        )
        conc_w = trial.suggest_float(
            "objective_concentration_penalty_weight",
            max(0.20, ref.objective_concentration_penalty_weight - 0.06),
            min(0.32, ref.objective_concentration_penalty_weight + 0.06),
            step=0.02,
        )
        share_bt = trial.suggest_float(
            "max_share_per_bet_type",
            max(0.32, ref.max_share_per_bet_type - 0.04),
            min(0.42, ref.max_share_per_bet_type + 0.04),
            step=0.02,
        )
        share_h = trial.suggest_float(
            "max_share_per_horse",
            max(0.36, ref.max_share_per_horse - 0.04),
            min(0.46, ref.max_share_per_horse + 0.04),
            step=0.02,
        )
        kelly_target = trial.suggest_int(
            "target_tickets_for_kelly",
            max(7, ref.target_tickets_for_kelly - 1),
            min(9, ref.target_tickets_for_kelly + 1),
        )
        kelly_frac = trial.suggest_float(
            "kelly_fraction",
            max(0.14, (ref.kelly_fraction or 0.18) - 0.04),
            min(0.24, (ref.kelly_fraction or 0.18) + 0.04),
            step=0.02,
        )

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
        budget_util_target=base.budget_util_target,
        scale_stakes_to_util_target=base.scale_stakes_to_util_target,
    )


def candidate_tuning_from_dict(raw: dict[str, object]) -> CandidateTuningParams:
    """artifact JSON の tuning 辞書を CandidateTuningParams に復元する."""
    base = CandidateTuningParams.v3_defaults()
    field_names = {f.name for f in fields(base)}
    kwargs = {k: v for k, v in raw.items() if k in field_names}
    return replace(base, **kwargs)


def run_optuna_two_stage(
    *,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
    trials_wide: int = 80,
    trials_narrow: int = 40,
    seed: int = 42,
) -> dict[str, object]:
    """広探索 -> 第1段最良周辺の狭探索 (util 寄せ ON)."""
    import optuna

    norm = normalize_budget_jpy
    wide_rows: list[dict[str, object]] = []

    def objective_wide(trial: optuna.Trial) -> float:
        tuning = tuning_from_optuna_trial(trial, phase="wide")
        metrics = run_candidate_tuning_metrics(
            tuning=tuning,
            base_params=base_params,
            window_to_path=window_to_path,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window,
            normalize_budget_jpy=norm,
        )
        score = score_candidate_experiment_metrics(metrics)
        trial.set_user_attr("metrics", dict(metrics))
        trial.set_user_attr("tuning", asdict(tuning))
        wide_rows.append({"trial": trial.number, "score": score, "phase": "wide", "metrics": dict(metrics)})
        return score

    study_wide = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=seed),
        study_name="candidate_v3_wide",
    )
    study_wide.optimize(objective_wide, n_trials=trials_wide, show_progress_bar=False)
    anchor_raw = study_wide.best_trial.user_attrs.get("tuning", {})
    if isinstance(anchor_raw, dict):
        anchor = candidate_tuning_from_dict(anchor_raw)
    else:
        anchor = CandidateTuningParams.v3_defaults()

    narrow_rows: list[dict[str, object]] = []

    def objective_narrow(trial: optuna.Trial) -> float:
        tuning = tuning_from_optuna_trial(trial, phase="narrow", anchor=anchor)
        metrics = run_candidate_tuning_metrics(
            tuning=tuning,
            base_params=base_params,
            window_to_path=window_to_path,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window,
            normalize_budget_jpy=norm,
        )
        score = score_candidate_experiment_metrics(metrics)
        trial.set_user_attr("metrics", dict(metrics))
        trial.set_user_attr("tuning", asdict(tuning))
        narrow_rows.append({"trial": trial.number, "score": score, "phase": "narrow", "metrics": dict(metrics)})
        return score

    study_narrow = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=seed + 1),
        study_name="candidate_v3_narrow",
    )
    study_narrow.optimize(objective_narrow, n_trials=trials_narrow, show_progress_bar=False)

    best_wide = study_wide.best_trial
    best_narrow = study_narrow.best_trial
    if float(best_narrow.value) >= float(best_wide.value):
        final = best_narrow
        final_phase = "narrow"
    else:
        final = best_wide
        final_phase = "wide"

    return {
        "mode": "optuna_2stage",
        "trials_wide": trials_wide,
        "trials_narrow": trials_narrow,
        "seed": seed,
        "wide_best_trial": best_wide.number,
        "wide_best_score": best_wide.value,
        "narrow_best_trial": best_narrow.number,
        "narrow_best_score": best_narrow.value,
        "final_phase": final_phase,
        "best_trial": final.number,
        "best_score": final.value,
        "best_tuning": final.user_attrs.get("tuning"),
        "best_metrics": final.user_attrs.get("metrics"),
        "anchor_after_wide": asdict(anchor),
        "trials": wide_rows + narrow_rows,
    }
