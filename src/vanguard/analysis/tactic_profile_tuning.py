"""保守・積極戦術プリセットの Optuna チューニング."""

from __future__ import annotations

from dataclasses import asdict, replace
from typing import Any, TypedDict

from vanguard.analysis.experimental_tactic_tuning import (
    OptunaSearchPhase,
    TacticTuneTarget,
    TacticTuningParams,
    make_apply_tactic_tuning_resolver,
    pro_race_tactic_for_tune,
    tactic_tuning_from_dict,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    portfolio_params_for_preset_milp,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    PresetExperimentMetrics,
    run_experiment_preset,
)
from vanguard.models.prediction import ProRaceTactic

ROI_HARD_FLOOR = 1.0
AGGRESSIVE_PURCHASE_RATE_TARGET = 0.70
CONSERVATIVE_LATE_WINDOW_KEY = "2024_2025"
CONSERVATIVE_LATE_WINDOW_ROI_FLOOR = 1.0
CONSERVATIVE_PURCHASE_RATE_FLOOR = 0.45
AGGRESSIVE_PEER_PRESETS: tuple[tuple[str, ProRaceTactic], ...] = (
    ("diversified", "diversify"),
    ("conservative", "conservative"),
)


class PeerPurchaseRates(TypedDict):
    diversified: float
    conservative: float


class ConservativeLateWindowMetrics(TypedDict):
    late_window_key: str
    late_window_roi: float
    late_window_n_races: int


class TacticTuningMetrics(PresetExperimentMetrics, total=False):
    """チューニング試行用: 購入率を補完したメトリクス."""

    n_bet_races: int
    oof_race_count: int
    purchase_rate: float
    late_window_key: str
    late_window_roi: float
    late_window_n_races: int


def count_oof_races(
    window_to_path: dict[Any, Any],
    *,
    max_races_per_window: int = 0,
) -> int:
    """OOF 予測 CSV のユニーク race_id 数 (2 窓合算)."""
    from vanguard.analysis.candidate_v3_tuning import count_oof_races as _count

    return _count(window_to_path, max_races_per_window=max_races_per_window)


def enrich_metrics_with_purchase_rate(
    metrics: PresetExperimentMetrics,
    *,
    total_oof_races: int,
) -> TacticTuningMetrics:
    """experiment preset の n_races から購入率を補完する."""
    n_bet_races = int(metrics.get("n_races") or 0)
    purchase_rate = float(n_bet_races) / float(total_oof_races) if total_oof_races > 0 else 0.0
    enriched: TacticTuningMetrics = {
        **metrics,
        "n_bet_races": n_bet_races,
        "oof_race_count": total_oof_races,
        "purchase_rate": purchase_rate,
    }
    return enriched


def score_aggressive_tuning_metrics(
    metrics: PresetExperimentMetrics,
    *,
    peer_purchase_rates: PeerPurchaseRates | None = None,
) -> float:
    """積極: 購入率 70% 以上を最優先し、回収率は二次ボーナスとする."""
    if not metrics.get("available"):
        return -1e9
    roi = float(metrics.get("roi") or 0.0)
    purchase_rate = float(metrics.get("purchase_rate") or 0.0)
    score = purchase_rate * 1200.0
    if purchase_rate >= AGGRESSIVE_PURCHASE_RATE_TARGET:
        score += 800.0
    elif purchase_rate >= 0.60:
        score += 300.0
    if roi >= ROI_HARD_FLOOR:
        score += (roi - ROI_HARD_FLOOR) * 150.0
    else:
        score -= (ROI_HARD_FLOOR - roi) * 350.0
    if peer_purchase_rates is not None:
        if purchase_rate > peer_purchase_rates["diversified"]:
            score += 40.0
        if purchase_rate > peer_purchase_rates["conservative"]:
            score += 25.0
    return score


def score_conservative_tuning_metrics(metrics: PresetExperimentMetrics) -> float:
    """保守: 合算・購入率 45% 超を前提に後半窓 ROI を最大化する.

    後半窓 100% 超は購入率とトレードオフのためハード制約にしない。
    合算 100% 未満・購入率 45% 未満のみ強いペナルティとする。
    """
    if not metrics.get("available"):
        return -1e9
    roi = float(metrics.get("roi") or 0.0)
    purchase_rate = float(metrics.get("purchase_rate") or 0.0)
    late_raw = metrics.get("late_window_roi")
    if late_raw is not None:
        late_roi = float(late_raw)
        if roi < ROI_HARD_FLOOR:
            return -1e9 + roi * 200.0 + late_roi * 120.0 + purchase_rate * 60.0
        if purchase_rate < CONSERVATIVE_PURCHASE_RATE_FLOOR:
            return -1e9 + purchase_rate * 400.0 + late_roi * 80.0 + roi * 40.0
        score = late_roi * 1000.0 + roi * 200.0 + purchase_rate * 80.0
        if late_roi >= CONSERVATIVE_LATE_WINDOW_ROI_FLOOR:
            score += 200.0
        return score
    if roi < ROI_HARD_FLOOR:
        return -1e9 + roi * 200.0
    if purchase_rate < CONSERVATIVE_PURCHASE_RATE_FLOOR:
        return -1e9 + purchase_rate * 300.0 + roi * 80.0
    return (roi - ROI_HARD_FLOOR) * 900.0 + purchase_rate * 40.0


def score_tactic_tuning_metrics(
    metrics: PresetExperimentMetrics,
    *,
    tactic: TacticTuneTarget,
    peer_purchase_rates: PeerPurchaseRates | None = None,
) -> float:
    if tactic == "aggressive":
        return score_aggressive_tuning_metrics(metrics, peer_purchase_rates=peer_purchase_rates)
    return score_conservative_tuning_metrics(metrics)


def _build_tactic_tuning_spec(tuning: TacticTuningParams) -> ExperimentPresetRunSpec:
    tactic = tuning.tactic
    return ExperimentPresetRunSpec(
        key=f"tactic_tune_{tactic}",
        label=f"戦術チューニング {tactic}",
        pro_race_tactic=pro_race_tactic_for_tune(tactic),
        resolve_params=make_apply_tactic_tuning_resolver(tactic, tuning),
        enforce_tactic_gates=False,
        scale_stakes_to_budget=False,
    )


def _late_window_metrics_for_conservative(
    *,
    spec: ExperimentPresetRunSpec,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
) -> ConservativeLateWindowMetrics | None:
    """保守チューニング用: 後半 eval 窓のみの ROI を測る."""
    if spec.pro_race_tactic != "conservative":
        return None
    late_path = window_to_path.get(CONSERVATIVE_LATE_WINDOW_KEY)
    if late_path is None:
        return None
    late_metrics = run_experiment_preset(
        spec=spec,
        window_to_path={CONSERVATIVE_LATE_WINDOW_KEY: late_path},
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    if not late_metrics.get("available"):
        return None
    return {
        "late_window_key": CONSERVATIVE_LATE_WINDOW_KEY,
        "late_window_roi": float(late_metrics.get("roi") or 0.0),
        "late_window_n_races": int(late_metrics.get("n_races") or 0),
    }


def run_tactic_tuning_metrics(
    *,
    tuning: TacticTuningParams,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None = None,
    max_races_per_window: int = 0,
    normalize_budget_jpy: int | None = 3000,
) -> TacticTuningMetrics:
    """1 戦術チューニング試行の OOF 決済 BT."""
    spec = _build_tactic_tuning_spec(tuning)
    metrics = run_experiment_preset(
        spec=spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    total_oof = count_oof_races(window_to_path, max_races_per_window=max_races_per_window)
    enriched: TacticTuningMetrics = enrich_metrics_with_purchase_rate(metrics, total_oof_races=total_oof)
    late = _late_window_metrics_for_conservative(
        spec=spec,
        base_params=base_params,
        window_to_path=window_to_path,
        settlement_supplements=settlement_supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    if late is not None:
        enriched["late_window_key"] = late["late_window_key"]
        enriched["late_window_roi"] = late["late_window_roi"]
        enriched["late_window_n_races"] = late["late_window_n_races"]
    return enriched


def run_baseline_peer_purchase_rates(
    *,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
) -> PeerPurchaseRates:
    """積極スコア用: 分散・保守の基準購入率を計測する."""
    rates: dict[str, float] = {}
    for preset_key, pro_tactic in AGGRESSIVE_PEER_PRESETS:

        def _resolve(base: PortfolioParams, pk: str = preset_key) -> PortfolioParams:
            return portfolio_params_for_preset_milp(base, pk)

        spec = ExperimentPresetRunSpec(
            key=preset_key,
            label=preset_key,
            pro_race_tactic=pro_tactic,
            resolve_params=_resolve,
            enforce_tactic_gates=False,
            scale_stakes_to_budget=False,
        )
        metrics = run_experiment_preset(
            spec=spec,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window,
            normalize_budget_jpy=normalize_budget_jpy,
        )
        total_oof = count_oof_races(window_to_path, max_races_per_window=max_races_per_window)
        enriched = enrich_metrics_with_purchase_rate(metrics, total_oof_races=total_oof)
        rates[preset_key] = float(enriched.get("purchase_rate") or 0.0)
    return PeerPurchaseRates(
        diversified=rates.get("diversified", 0.0),
        conservative=rates.get("conservative", 0.0),
    )


def tuning_from_optuna_trial(
    trial: Any,
    *,
    tactic: TacticTuneTarget,
    phase: OptunaSearchPhase = "wide",
    anchor: TacticTuningParams | None = None,
) -> TacticTuningParams:
    """Optuna Trial から TacticTuningParams を構築する."""
    if tactic == "aggressive":
        return _aggressive_tuning_from_trial(trial, phase=phase, anchor=anchor)
    return _conservative_tuning_from_trial(trial, phase=phase, anchor=anchor)


def _aggressive_tuning_from_trial(
    trial: Any,
    *,
    phase: OptunaSearchPhase,
    anchor: TacticTuningParams | None,
) -> TacticTuningParams:
    base = TacticTuningParams.aggressive_defaults()
    ref = anchor or base
    if phase == "wide":
        min_eri = trial.suggest_float("min_eri_add", -0.12, 0.02, step=0.02)
        gate = trial.suggest_int("min_tickets_gate", 1, 2)
        slot = trial.suggest_int("ticket_slot_jpy", 200, 320, step=20)
        ceiling = trial.suggest_int("max_tickets_ceiling", 16, 28)
        conc_gate = trial.suggest_float("gate_max_concentration", 0.62, 0.88, step=0.02)
        min_profit = trial.suggest_int("min_total_expected_profit_jpy", 0, 40, step=10)
        ticket_w = trial.suggest_float("objective_ticket_count_weight", 0.36, 0.56, step=0.02)
        ev_shift = trial.suggest_float("ev_primary_adopt_shift", -0.10, 0.02, step=0.01)
        show_ev = trial.suggest_float("show_ev_threshold_add", 0.0, 0.08, step=0.02)
        wide_ev = trial.suggest_float("wide_ev_threshold_add", 0.0, 0.08, step=0.02)
        show_w = trial.suggest_float("show_bet_weight", 0.12, 0.32, step=0.02)
        wide_w = trial.suggest_float("wide_bet_weight", 0.10, 0.28, step=0.02)
        min_horses = trial.suggest_int("min_distinct_horses", 1, 2)
    else:
        min_eri = trial.suggest_float(
            "min_eri_add",
            max(-0.10, (ref.min_eri_add or 0.0) - 0.04),
            min(0.06, (ref.min_eri_add or 0.0) + 0.04),
            step=0.01,
        )
        gate = trial.suggest_int(
            "min_tickets_gate",
            max(1, (ref.min_tickets_gate or 2) - 1),
            min(3, (ref.min_tickets_gate or 2) + 1),
        )
        slot_lo = max(200, (ref.ticket_slot_jpy or 300) - 40)
        slot_hi = min(380, (ref.ticket_slot_jpy or 300) + 40)
        slot = trial.suggest_int("ticket_slot_jpy", slot_lo, slot_hi, step=10)
        ceiling = trial.suggest_int(
            "max_tickets_ceiling",
            max(8, (ref.max_tickets_ceiling or 14) - 3),
            min(22, (ref.max_tickets_ceiling or 14) + 3),
        )
        conc_gate = trial.suggest_float(
            "gate_max_concentration",
            max(0.38, (ref.gate_max_concentration or 0.5) - 0.08),
            min(0.72, (ref.gate_max_concentration or 0.5) + 0.08),
            step=0.02,
        )
        min_profit = trial.suggest_int(
            "min_total_expected_profit_jpy",
            max(0, (ref.min_total_expected_profit_jpy or 0) - 40),
            min(160, (ref.min_total_expected_profit_jpy or 0) + 40),
            step=10,
        )
        ticket_w = trial.suggest_float(
            "objective_ticket_count_weight",
            max(0.18, (ref.objective_ticket_count_weight or 0.3) - 0.08),
            min(0.52, (ref.objective_ticket_count_weight or 0.3) + 0.08),
            step=0.02,
        )
        ev_shift = trial.suggest_float(
            "ev_primary_adopt_shift",
            max(-0.12, (ref.ev_primary_adopt_shift or 0.0) - 0.04),
            min(0.04, (ref.ev_primary_adopt_shift or 0.0) + 0.03),
            step=0.01,
        )
        show_ev = trial.suggest_float(
            "show_ev_threshold_add",
            max(0.0, (ref.show_ev_threshold_add or 0.0) - 0.04),
            min(0.10, (ref.show_ev_threshold_add or 0.0) + 0.04),
            step=0.01,
        )
        wide_ev = trial.suggest_float(
            "wide_ev_threshold_add",
            max(0.0, (ref.wide_ev_threshold_add or 0.0) - 0.04),
            min(0.10, (ref.wide_ev_threshold_add or 0.0) + 0.04),
            step=0.01,
        )
        show_w = trial.suggest_float(
            "show_bet_weight",
            max(0.10, (ref.show_bet_weight or 0.22) - 0.06),
            min(0.36, (ref.show_bet_weight or 0.22) + 0.06),
            step=0.02,
        )
        wide_w = trial.suggest_float(
            "wide_bet_weight",
            max(0.08, (ref.wide_bet_weight or 0.18) - 0.06),
            min(0.32, (ref.wide_bet_weight or 0.18) + 0.06),
            step=0.02,
        )
        min_horses = trial.suggest_int(
            "min_distinct_horses",
            max(1, (ref.min_distinct_horses or 1) - 1),
            min(2, (ref.min_distinct_horses or 1) + 1),
        )
    return replace(
        base,
        min_eri_add=min_eri,
        min_distinct_horses=min_horses,
        min_tickets_gate=gate,
        ticket_slot_jpy=slot,
        max_tickets_ceiling=ceiling,
        gate_max_concentration=conc_gate,
        min_total_expected_profit_jpy=min_profit,
        objective_ticket_count_weight=ticket_w,
        ev_primary_adopt_shift=ev_shift,
        show_ev_threshold_add=show_ev,
        wide_ev_threshold_add=wide_ev,
        show_bet_weight=show_w,
        wide_bet_weight=wide_w,
    )


def _conservative_tuning_from_trial(
    trial: Any,
    *,
    phase: OptunaSearchPhase,
    anchor: TacticTuningParams | None,
) -> TacticTuningParams:
    base = TacticTuningParams.conservative_defaults()
    ref = anchor or base
    if phase == "wide":
        min_eri = trial.suggest_float("min_eri_add", 0.14, 0.26, step=0.02)
        gate = trial.suggest_int("min_tickets_gate", 1, 2)
        slot = trial.suggest_int("ticket_slot_jpy", 450, 600, step=25)
        ceiling = trial.suggest_int("max_tickets_ceiling", 3, 6)
        conc_gate = trial.suggest_float("gate_max_concentration", 0.58, 0.74, step=0.02)
        min_profit = trial.suggest_int("min_total_expected_profit_jpy", 20, 140, step=10)
        show_ev = trial.suggest_float("show_ev_threshold_add", 0.02, 0.12, step=0.02)
        wide_ev = trial.suggest_float("wide_ev_threshold_add", 0.04, 0.14, step=0.02)
        frame_ev = trial.suggest_float("frame_quinella_ev_threshold_add", 0.08, 0.18, step=0.02)
    else:
        min_eri = trial.suggest_float(
            "min_eri_add",
            max(0.08, (ref.min_eri_add or 0.15) - 0.04),
            min(0.36, (ref.min_eri_add or 0.15) + 0.04),
            step=0.01,
        )
        gate = trial.suggest_int(
            "min_tickets_gate",
            max(1, (ref.min_tickets_gate or 1) - 1),
            min(2, (ref.min_tickets_gate or 1) + 1),
        )
        slot_lo = max(350, (ref.ticket_slot_jpy or 570) - 80)
        slot_hi = min(650, (ref.ticket_slot_jpy or 570) + 80)
        slot = trial.suggest_int("ticket_slot_jpy", slot_lo, slot_hi, step=25)
        ceiling = trial.suggest_int(
            "max_tickets_ceiling",
            max(2, (ref.max_tickets_ceiling or 4) - 1),
            min(7, (ref.max_tickets_ceiling or 4) + 1),
        )
        conc_gate = trial.suggest_float(
            "gate_max_concentration",
            max(0.48, (ref.gate_max_concentration or 0.62) - 0.06),
            min(0.78, (ref.gate_max_concentration or 0.62) + 0.06),
            step=0.02,
        )
        min_profit = trial.suggest_int(
            "min_total_expected_profit_jpy",
            max(0, (ref.min_total_expected_profit_jpy or 45) - 80),
            min(400, (ref.min_total_expected_profit_jpy or 45) + 80),
            step=20,
        )
        show_ev = trial.suggest_float(
            "show_ev_threshold_add",
            max(0.02, (ref.show_ev_threshold_add or 0.05) - 0.04),
            min(0.20, (ref.show_ev_threshold_add or 0.05) + 0.04),
            step=0.01,
        )
        wide_ev = trial.suggest_float(
            "wide_ev_threshold_add",
            max(0.04, (ref.wide_ev_threshold_add or 0.05) - 0.04),
            min(0.22, (ref.wide_ev_threshold_add or 0.05) + 0.04),
            step=0.01,
        )
        frame_ev = trial.suggest_float(
            "frame_quinella_ev_threshold_add",
            max(0.02, (ref.frame_quinella_ev_threshold_add or 0.14) - 0.03),
            min(0.16, (ref.frame_quinella_ev_threshold_add or 0.14) + 0.03),
            step=0.01,
        )
    return replace(
        base,
        min_eri_add=min_eri,
        min_tickets_gate=gate,
        ticket_slot_jpy=slot,
        max_tickets_ceiling=ceiling,
        gate_max_concentration=conc_gate,
        min_total_expected_profit_jpy=min_profit,
        show_ev_threshold_add=show_ev,
        wide_ev_threshold_add=wide_ev,
        frame_quinella_ev_threshold_add=frame_ev,
    )


def run_optuna_tactic_tuning(
    *,
    tactic: TacticTuneTarget,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
    n_trials: int = 30,
    seed: int = 42,
    peer_purchase_rates: PeerPurchaseRates | None = None,
) -> dict[str, object]:
    """単段 Optuna 探索."""
    import optuna

    trial_rows: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        tuning = tuning_from_optuna_trial(trial, tactic=tactic, phase="wide")
        metrics = run_tactic_tuning_metrics(
            tuning=tuning,
            base_params=base_params,
            window_to_path=window_to_path,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window,
            normalize_budget_jpy=normalize_budget_jpy,
        )
        score = score_tactic_tuning_metrics(
            metrics,
            tactic=tactic,
            peer_purchase_rates=peer_purchase_rates,
        )
        trial.set_user_attr("metrics", dict(metrics))
        trial.set_user_attr("tuning", asdict(tuning))
        trial_rows.append(
            {
                "trial": trial.number,
                "score": score,
                "tuning": asdict(tuning),
                "metrics": dict(metrics),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        sampler=sampler,
        study_name=f"tactic_tune_{tactic}",
    )
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    best = study.best_trial
    return {
        "mode": "optuna",
        "tactic": tactic,
        "best_trial": best.number,
        "best_score": best.value,
        "best_tuning": best.user_attrs.get("tuning"),
        "best_metrics": best.user_attrs.get("metrics"),
        "trials": trial_rows,
        "peer_purchase_rates": dict(peer_purchase_rates) if peer_purchase_rates else None,
    }


def run_optuna_tactic_two_stage(
    *,
    tactic: TacticTuneTarget,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None,
    max_races_per_window_wide: int,
    max_races_per_window_narrow: int,
    normalize_budget_jpy: int | None,
    trials_wide: int = 40,
    trials_narrow: int = 20,
    seed: int = 42,
    peer_purchase_rates: PeerPurchaseRates | None = None,
) -> dict[str, object]:
    """広探索 (レース数制限) -> 狭探索 (全件または多め)."""
    import optuna

    wide_rows: list[dict[str, object]] = []

    def objective_wide(trial: optuna.Trial) -> float:
        tuning = tuning_from_optuna_trial(trial, tactic=tactic, phase="wide")
        metrics = run_tactic_tuning_metrics(
            tuning=tuning,
            base_params=base_params,
            window_to_path=window_to_path,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window_wide,
            normalize_budget_jpy=normalize_budget_jpy,
        )
        score = score_tactic_tuning_metrics(
            metrics,
            tactic=tactic,
            peer_purchase_rates=peer_purchase_rates,
        )
        trial.set_user_attr("metrics", dict(metrics))
        trial.set_user_attr("tuning", asdict(tuning))
        wide_rows.append({"trial": trial.number, "phase": "wide", "score": score, "metrics": dict(metrics)})
        return score

    study_wide = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=seed),
        study_name=f"tactic_tune_{tactic}_wide",
    )
    study_wide.optimize(objective_wide, n_trials=trials_wide, show_progress_bar=False)

    anchor_raw = study_wide.best_trial.user_attrs.get("tuning", {})
    if isinstance(anchor_raw, dict):
        anchor = tactic_tuning_from_dict(anchor_raw)
    elif tactic == "conservative":
        anchor = TacticTuningParams.conservative_defaults()
    else:
        anchor = TacticTuningParams.aggressive_defaults()

    narrow_rows: list[dict[str, object]] = []

    def objective_narrow(trial: optuna.Trial) -> float:
        tuning = tuning_from_optuna_trial(trial, tactic=tactic, phase="narrow", anchor=anchor)
        metrics = run_tactic_tuning_metrics(
            tuning=tuning,
            base_params=base_params,
            window_to_path=window_to_path,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window_narrow,
            normalize_budget_jpy=normalize_budget_jpy,
        )
        score = score_tactic_tuning_metrics(
            metrics,
            tactic=tactic,
            peer_purchase_rates=peer_purchase_rates,
        )
        trial.set_user_attr("metrics", dict(metrics))
        trial.set_user_attr("tuning", asdict(tuning))
        narrow_rows.append({"trial": trial.number, "phase": "narrow", "score": score, "metrics": dict(metrics)})
        return score

    study_narrow = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=seed + 1),
        study_name=f"tactic_tune_{tactic}_narrow",
    )
    study_narrow.optimize(objective_narrow, n_trials=trials_narrow, show_progress_bar=False)
    best = study_narrow.best_trial
    return {
        "mode": "optuna-2stage",
        "tactic": tactic,
        "wide_best_trial": study_wide.best_trial.number,
        "wide_best_score": study_wide.best_value,
        "best_trial": best.number,
        "best_score": best.value,
        "best_tuning": best.user_attrs.get("tuning"),
        "best_metrics": best.user_attrs.get("metrics"),
        "trials_wide": wide_rows,
        "trials_narrow": narrow_rows,
        "peer_purchase_rates": dict(peer_purchase_rates) if peer_purchase_rates else None,
    }


def run_baseline_tactic_metrics(
    *,
    tactic: TacticTuneTarget,
    base_params: PortfolioParams,
    window_to_path: dict[Any, Any],
    settlement_supplements: dict[str, Any] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
) -> dict[str, object]:
    """正本プロファイル (チューニングなし) の BT."""
    if tactic == "conservative":
        tuning = TacticTuningParams.conservative_defaults()
    else:
        tuning = TacticTuningParams.aggressive_defaults()
    metrics = run_tactic_tuning_metrics(
        tuning=tuning,
        base_params=base_params,
        window_to_path=window_to_path,
        settlement_supplements=settlement_supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    score = score_tactic_tuning_metrics(metrics, tactic=tactic)
    return {
        "mode": "baseline",
        "tactic": tactic,
        "score": score,
        "tuning": asdict(tuning),
        "metrics": dict(metrics),
    }
