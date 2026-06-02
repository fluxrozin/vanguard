"""候補標準 v3 のチューニングスコアと試行実行."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, fields, replace
from typing import Any, Literal

from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_TARGET_TICKETS_MAX,
    CANDIDATE_TARGET_TICKETS_MIN,
    CandidateTuningParams,
    make_apply_candidate_resolver,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int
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
# rebalance 用: 購入率・ROI 維持・DD 浅化を構造 KPI と並べる
ROI_SOFT_FLOOR = 1.0
DD_SOFT_CAP = -0.80
PURCHASE_RATE_SOFT_TARGET = 0.28


def count_oof_races(
    window_to_path: dict[Any, Any],
    *,
    max_races_per_window: int = 0,
) -> int:
    """OOF 予測 CSV のユニーク race_id 数 (2 窓合算)."""
    from pathlib import Path

    from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions

    total = 0
    for raw_path in window_to_path.values():
        df = _load_oof_predictions(Path(raw_path))
        if df.empty or "race_id" not in df.columns:
            continue
        n_unique = int(df["race_id"].nunique())
        if max_races_per_window > 0:
            n_unique = min(n_unique, int(max_races_per_window))
        total += n_unique
    return total


def score_candidate_experiment_metrics(
    metrics: PresetExperimentMetrics,
    *,
    roi_floor: float = BASELINE_V2_ROI_FLOOR,
    dd_floor: float = BASELINE_V2_DD_FLOOR,
    util_target: float = UTIL_TARGET,
    util_min: float = UTIL_MIN_FOR_SCORE,
    total_oof_races: int = 0,
    rebalance: bool = False,
) -> float:
    """Optuna/grid 最大化用。構造 KPI と ROI/DD・消化下限を併用する (util 寄せ ON 前提)."""
    if not metrics.get("available"):
        return -1e9
    roi = float(metrics.get("roi") or 0.0)
    dd = float(metrics.get("max_drawdown") or -1e9)
    if rebalance:
        if roi < ROI_SOFT_FLOOR or dd < dd_floor:
            return -1e9 + roi * 80.0 + dd * 10.0
    elif roi < roi_floor or dd < dd_floor:
        return -1e9 + roi * 50.0 + dd * 5.0

    mean_t = float(metrics.get("mean_tickets_per_bet_race") or 0.0)
    util = float(metrics.get("mean_budget_utilization") or 0.0)
    pct_target = float(metrics.get("pct_races_in_target_tickets") or 0.0)
    n_races = int(metrics.get("n_races") or 0)

    if util < util_min:
        return -1e9 + util * 200.0 + roi * 20.0

    if rebalance:
        if mean_t < 5.0:
            ticket_term = mean_t - 5.0
        elif mean_t < float(CANDIDATE_TARGET_TICKETS_MIN):
            ticket_term = (mean_t - 5.0) * 0.4
        elif mean_t > CANDIDATE_TARGET_TICKETS_MAX:
            ticket_term = float(CANDIDATE_TARGET_TICKETS_MAX) - mean_t
        else:
            ticket_term = 1.0
        if total_oof_races > 0:
            purchase_rate = float(n_races) / float(total_oof_races)
            race_term = min(purchase_rate / PURCHASE_RATE_SOFT_TARGET, 1.2) * 50.0
        else:
            race_term = min(float(n_races) / 350.0, 1.0) * 40.0
        dd_term = dd * 15.0
        if dd < DD_SOFT_CAP:
            dd_term += (dd - DD_SOFT_CAP) * 90.0
        roi_term = (roi - 1.01) * 280.0
        util_penalty = -abs(util - util_target) * 42.0
        util_bonus = 8.0 if util >= util_target - 0.05 else 0.0
        return ticket_term * 14.0 + util_penalty + util_bonus + pct_target * 55.0 + roi_term + dd_term + race_term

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


def grid_search_tuning_specs_rebalance() -> list[tuple[str, CandidateTuningParams]]:
    """購入レース増・DD 浅化・ROI 維持向けの格子 (v3 正本周辺)."""
    base = CandidateTuningParams.v3_defaults()
    specs: list[tuple[str, CandidateTuningParams]] = []
    for gate in (3, 4):
        for util_tgt in (0.78, 0.80, 0.82, 0.85):
            for slot in (320, 340, 360):
                for min_horses in (2, 3):
                    name = f"g{gate}_u{int(util_tgt * 100)}_s{slot}_h{min_horses}"
                    specs.append(
                        (
                            name,
                            replace(
                                base,
                                ticket_slot_jpy=slot,
                                min_tickets_gate=gate,
                                min_distinct_horses=min_horses,
                                budget_util_target=util_tgt,
                                scale_stakes_to_util_target=True,
                            ),
                        )
                    )
    return specs


def grid_search_or_hit_track() -> list[tuple[str, CandidateTuningParams]]:
    """gate=5 固定・or_hit 主軸 (期待値寄り選抜・DD 浅化)."""
    base = CandidateTuningParams.v3_defaults()
    specs: list[tuple[str, CandidateTuningParams]] = []
    for or_hit in (220.0, 240.0, 260.0, 280.0, 300.0, 320.0, 340.0, 360.0):
        for util_tgt in (0.78, 0.80, 0.82, 0.85):
            name = f"or{int(or_hit)}_u{int(util_tgt * 100)}"
            specs.append(
                (
                    name,
                    replace(
                        base,
                        min_tickets_gate=5,
                        objective_or_hit_weight=or_hit,
                        budget_util_target=util_tgt,
                    ),
                )
            )
    return specs


def grid_search_gate4_strict_track() -> list[tuple[str, CandidateTuningParams]]:
    """gate=4 + 期待利益フロア + or_hit 高め (購入増・ROI 維持)."""
    base = replace(
        CandidateTuningParams.v3_defaults(),
        min_tickets_gate=4,
        objective_or_hit_weight=440.0,
    )
    specs: list[tuple[str, CandidateTuningParams]] = []
    for min_profit in (0.0, 200.0, 400.0, 800.0, 1200.0, 2000.0):
        for or_hit in (360.0, 420.0, 480.0, 540.0):
            for util_tgt in (0.78, 0.82):
                name = f"p{int(min_profit)}_or{int(or_hit)}_u{int(util_tgt * 100)}"
                specs.append(
                    (
                        name,
                        replace(
                            base,
                            min_total_expected_profit_jpy=min_profit,
                            objective_or_hit_weight=or_hit,
                            budget_util_target=util_tgt,
                        ),
                    )
                )
    return specs


def grid_search_ev_offset_track() -> list[tuple[str, CandidateTuningParams]]:
    """gate=5・v3 正本周辺・週次 EV 一括オフセット緩和."""
    base = CandidateTuningParams.v3_defaults()
    specs: list[tuple[str, CandidateTuningParams]] = []
    for ev_shift in (0.0, -0.01, -0.02, -0.03, -0.04, -0.05, -0.06):
        for util_tgt in (0.78, 0.82, 0.85):
            name = f"ev{ev_shift:+.2f}_u{int(util_tgt * 100)}".replace("+", "p").replace("-", "m")
            specs.append(
                (
                    name,
                    replace(
                        base,
                        ev_threshold_shift=ev_shift,
                        budget_util_target=util_tgt,
                    ),
                )
            )
    return specs


def _row_metrics(row: dict[str, object]) -> dict[str, object]:
    return as_dict(row.get("metrics"))


def pick_best_tuning_result(
    results: list[dict[str, object]],
    *,
    roi_floor: float = ROI_SOFT_FLOOR,
) -> dict[str, object] | None:
    """ROI 下限を満たす試行のうち rebalance スコア最大を返す."""
    ok = [
        row
        for row in results
        if _row_metrics(row).get("available") and as_float(_row_metrics(row).get("roi")) >= roi_floor
    ]
    if not ok:
        return None
    return max(ok, key=lambda row: float(row["score"]))


def run_three_track_grid(
    *,
    run_one_fn: Callable[[str, CandidateTuningParams], dict[str, object]],
) -> dict[str, object]:
    """3 トラック格子を順に実行し、トラック別 best を返す."""
    tracks: dict[str, object] = {}
    for track_key, spec_fn in (
        ("or_hit", grid_search_or_hit_track),
        ("gate4_strict", grid_search_gate4_strict_track),
        ("ev_offset", grid_search_ev_offset_track),
    ):
        specs = spec_fn()
        rows: list[dict[str, object]] = []
        for name, tuning in specs:
            rows.append(run_one_fn(name, tuning))
        rows.sort(key=lambda row: float(row["score"]), reverse=True)
        best = pick_best_tuning_result(rows)
        roi_ok = [
            row
            for row in rows
            if _row_metrics(row).get("available") and as_float(_row_metrics(row).get("roi")) >= ROI_SOFT_FLOOR
        ]
        best_n_races: dict[str, object] | None = None
        if roi_ok:
            best_n_races = max(
                roi_ok,
                key=lambda row: (
                    as_int(_row_metrics(row).get("n_races")),
                    as_float(_row_metrics(row).get("max_drawdown")),
                    as_float(_row_metrics(row).get("roi")),
                ),
            )
        tracks[track_key] = {
            "n_specs": len(specs),
            "best": best,
            "best_by_n_races": best_n_races,
            "best_roi_ok": best is not None,
            "results": rows,
        }
    return tracks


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
        util_tgt = trial.suggest_float("budget_util_target", 0.76, 0.85, step=0.02)
        min_horses = trial.suggest_int("min_distinct_horses", 2, 3)
    else:
        slot_lo = max(260, ref.ticket_slot_jpy - 30)
        slot_hi = min(340, ref.ticket_slot_jpy + 30)
        slot = trial.suggest_int("ticket_slot_jpy", slot_lo, slot_hi, step=10)
        gate = trial.suggest_int(
            "min_tickets_gate",
            max(3, ref.min_tickets_gate - 1),
            min(5, ref.min_tickets_gate + 1),
        )
        or_lo = max(280.0, ref.objective_or_hit_weight - 80.0)
        or_hi = min(520.0, ref.objective_or_hit_weight + 80.0)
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
        util_lo = max(0.74, ref.budget_util_target - 0.06)
        util_hi = min(0.86, ref.budget_util_target + 0.04)
        util_tgt = trial.suggest_float("budget_util_target", util_lo, util_hi, step=0.02)
        min_horses = trial.suggest_int(
            "min_distinct_horses",
            max(2, ref.min_distinct_horses - 1),
            min(3, ref.min_distinct_horses),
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
        min_distinct_horses=min_horses,
        budget_util_target=util_tgt,
        scale_stakes_to_util_target=True,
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
    oof_races = count_oof_races(window_to_path, max_races_per_window=max_races_per_window)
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
        score = score_candidate_experiment_metrics(
            metrics,
            util_target=tuning.budget_util_target,
            total_oof_races=oof_races,
            rebalance=True,
        )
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
        score = score_candidate_experiment_metrics(
            metrics,
            util_target=tuning.budget_util_target,
            total_oof_races=oof_races,
            rebalance=True,
        )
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
    if as_float(best_narrow.value) >= as_float(best_wide.value):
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
        "oof_race_count": oof_races,
        "score_rebalance": True,
        "trials": wide_rows + narrow_rows,
    }
