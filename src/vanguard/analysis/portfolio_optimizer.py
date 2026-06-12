"""フェーズ1: 予測固定ポートフォリオ最適化CLI."""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import cast

import optuna
import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import BetTypeCalibrators, load_calibrators
from vanguard.analysis.data_loader import load_quinella_bracket_odds_for_prediction_csvs
from vanguard.analysis.p4_holdout_window import HOLDOUT_WINDOW_LABEL, resolve_holdout_predictions_path
from vanguard.analysis.phase_t_u_production_promotion import write_adoption_gate_late_window_summary
from vanguard.analysis.portfolio_simulator import (
    ALL_BET_TYPES,
    NoBetConfig,
    PortfolioParams,
    WindowSimulationResult,
    compute_metrics_by_bet_type,
    compute_zone_share,
    save_results,
    simulate_windows,
)
from vanguard.analysis.zone import ZoneLabel, kl_zone_multiplier

logger = structlog.get_logger()

DOCTRINE_BOUNDS: dict[str, float] = {
    "w_quinella_min": 0.10,
    "w_trio_min": 0.10,
    "w_show_min": 0.05,
    "w_exacta_max": 0.30,
    "w_trifecta_max": 0.30,
    "w_frame_quinella_max": 0.20,
}

DOCTRINE_ALPHA_STAGES: dict[str, list[float]] = {
    "baseline": [0.0],
    "soft": [0.0, 0.05],
    "firm": [0.10],
    "hard": [0.20],
}


def resolve_doctrine_alpha_search(stage: str) -> list[float]:
    """doctrine_alpha 探索段階に応じた Optuna categorical 候補を返す."""
    return list(DOCTRINE_ALPHA_STAGES.get(stage, DOCTRINE_ALPHA_STAGES["baseline"]))


# `portfolio_trials.csv` の行から `_params_from_dict` へ渡す平面キー (監査用 user_attr は除外)
_PORTFOLIO_OPT_CSV_PARAM_KEYS: frozenset[str] = frozenset(
    {
        "w_win",
        "w_show",
        "w_wide",
        "w_frame_quinella",
        "w_quinella",
        "w_exacta",
        "w_trio",
        "w_trifecta",
        "ev_threshold_win",
        "ev_threshold_show",
        "ev_threshold_wide",
        "ev_threshold_frame_quinella",
        "ev_threshold_quinella",
        "ev_threshold_exacta",
        "ev_threshold_trio",
        "ev_threshold_trifecta",
        "min_odds_win",
        "max_odds_win",
        "min_odds_show",
        "max_odds_show",
        "min_odds_wide",
        "max_odds_wide",
        "min_odds_frame_quinella",
        "max_odds_frame_quinella",
        "min_odds_quinella",
        "max_odds_quinella",
        "min_odds_exacta",
        "max_odds_exacta",
        "min_odds_trio",
        "max_odds_trio",
        "min_odds_trifecta",
        "max_odds_trifecta",
        "fixed_bet_amount",
        "max_bet_per_race",
        "max_bet_per_day",
        "max_tickets_per_race_per_type",
        "high_odds_threshold",
        "high_odds_decay",
        "wide_pair_topk",
        "wide_odds_multiplier",
        "quinella_pair_topk",
        "frame_quinella_pair_topk",
        "quinella_odds_multiplier",
        "exacta_odds_multiplier",
        "quinella_prob_multiplier",
        "exacta_prob_multiplier",
        "trio_topk",
        "trio_odds_multiplier",
        "trio_prob_multiplier",
        "trifecta_topk",
        "trifecta_odds_multiplier",
        "trifecta_prob_multiplier",
        "odds_slippage_rate_trio",
        "odds_slippage_rate_trifecta",
        "enable_domain_decay_odds5to10_pop4to6",
        "domain_decay_odds5to10_pop4to6",
        "skip_if_odds_drop_gt",
        "skip_if_volatility_gt",
        "skip_if_feature_missing_rate_gt",
        "min_race_ev",
        "min_confidence_gap",
        "show_prob_multiplier",
        "show_prob_cap",
        "show_odds_slope",
        "show_odds_intercept",
        "cooccurrence_top3",
        "cooccurrence_mid",
        "cooccurrence_low",
        "tau_win",
        "tau_show",
        "tau_wide",
        "tau_frame_quinella",
        "tau_quinella",
        "tau_exacta",
        "tau_trio",
        "tau_trifecta",
        "use_robust_ev",
        "use_linear_show_odds_when_floored",
    }
)


def portfolio_trials_csv_row_to_params_dict(row: Mapping[str, object]) -> dict[str, int | float | bool]:
    """`portfolio_trials.csv` の 1 行から `_params_from_dict` 用の平面辞書を抽出する."""
    out: dict[str, int | float | bool] = {}
    for key in _PORTFOLIO_OPT_CSV_PARAM_KEYS:
        if key not in row:
            continue
        val = row[key]
        if pd.isna(val):
            continue
        if isinstance(val, (bool, int, float)):
            out[key] = val
        else:
            item_method = getattr(val, "item", None)
            if not callable(item_method):
                continue
            try:
                py = item_method()
            except Exception:
                continue
            if isinstance(py, (bool, int, float)):
                out[key] = py
    return out


def _to_toml_value(v: object) -> str:
    """Python の値を TOML リテラルに変換する."""
    if v is None:
        return '""'
    if isinstance(v, set | frozenset):
        inner = ", ".join(_to_toml_value(x) for x in sorted(v, key=str))
        return "[" + inner + "]"
    if isinstance(v, dict):
        inner = ", ".join(f"{k} = {_to_toml_value(val)}" for k, val in v.items())
        return "{" + inner + "}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    return repr(v)


def _doctrine_penalty(
    params: PortfolioParams,
    *,
    zone_share_actual: dict[str, float] | None = None,
    kl_violation: float = 0.0,
    alpha: float = 0.0,
    beta_zone: float = 1.0,
    beta_kl: float = 1.0,
) -> float:
    """段階的に強める penalty。alpha=0 で現行と同じ挙動 (リグレッションなし)."""
    if alpha <= 0.0:
        return 0.0
    penalty = 0.0
    penalty += beta_zone * max(0.0, DOCTRINE_BOUNDS["w_quinella_min"] - params.w_quinella) ** 2
    penalty += beta_zone * max(0.0, DOCTRINE_BOUNDS["w_trio_min"] - params.w_trio) ** 2
    penalty += beta_zone * max(0.0, DOCTRINE_BOUNDS["w_show_min"] - params.w_show) ** 2
    penalty += beta_zone * max(0.0, params.w_exacta - DOCTRINE_BOUNDS["w_exacta_max"]) ** 2
    penalty += beta_zone * max(0.0, params.w_trifecta - DOCTRINE_BOUNDS["w_trifecta_max"]) ** 2
    penalty += beta_zone * max(0.0, params.w_frame_quinella - DOCTRINE_BOUNDS["w_frame_quinella_max"]) ** 2
    if zone_share_actual is not None:
        for zone_label, share in zone_share_actual.items():
            lo = params.zone_share_min.get(zone_label, 0.0)
            hi = params.zone_share_max.get(zone_label, 1.0)
            penalty += beta_zone * max(0.0, lo - share) ** 2
            penalty += beta_zone * max(0.0, share - hi) ** 2
    penalty += beta_kl * max(0.0, kl_violation) ** 2
    return alpha * penalty


def _doctrine_interior_penalty(
    params: PortfolioParams,
    *,
    zone_share_actual: dict[str, float],
    kl_violation: float,
    beta_zone: float = 1.0,
    beta_kl: float = 1.0,
) -> float:
    """bounds 内でも zone 中心乖離と KL 曝露を常時ペナルティする (P4-OPT-3)."""
    penalty = 0.0
    for label in ("A", "B", "C"):
        share = zone_share_actual.get(label, 0.0)
        lo = params.zone_share_min.get(label, 0.0)
        hi = params.zone_share_max.get(label, 1.0)
        mid = (lo + hi) / 2.0
        penalty += beta_zone * (share - mid) ** 2
    penalty += beta_kl * max(0.0, kl_violation) ** 2
    return penalty


def compute_kl_violation_from_tickets(*, tickets: pd.DataFrame, params: PortfolioParams) -> float:
    """ticket の zone / signed_kl から KL 規律違反度 (0〜1 付近) を算出する."""
    if tickets.empty or "zone" not in tickets.columns or "signed_kl" not in tickets.columns:
        return 0.0
    total_bet = float(tickets["bet_amount"].sum())
    if total_bet <= 0:
        return 0.0
    penalty_mass = 0.0
    for _, row in tickets.iterrows():
        zone_raw = str(row["zone"])
        if zone_raw not in ("A", "B", "C"):
            continue
        zone = cast(ZoneLabel, zone_raw)
        skl = float(row["signed_kl"])
        bet_amount = float(row["bet_amount"])
        mult = kl_zone_multiplier(zone, skl, theta_high=params.kl_theta_high)
        if mult < 1.0:
            penalty_mass += bet_amount * (1.0 - mult)
        elif zone == "C" and skl < params.kl_theta_high:
            penalty_mass += bet_amount * 0.5
    return penalty_mass / total_bet


def aggregate_doctrine_penalty_inputs(
    results: list[WindowSimulationResult],
    *,
    params: PortfolioParams,
) -> tuple[dict[str, float], float]:
    """simulate 結果から zone_share_actual と kl_violation を集約する."""
    ticket_frames = [r.tickets for r in results if not r.tickets.empty]
    if not ticket_frames:
        empty_zone = {"A": 0.0, "B": 0.0, "C": 0.0}
        return empty_zone, 0.0
    all_tickets = pd.concat(ticket_frames, ignore_index=True)
    zone_share = compute_zone_share(all_tickets)
    kl_violation = compute_kl_violation_from_tickets(tickets=all_tickets, params=params)
    return zone_share, kl_violation


def _objective_value(
    metrics_df: pd.DataFrame,
    *,
    params: PortfolioParams | None = None,
    lambda_dd: float,
    mu_sharpe: float,
    nu_turnover: float,
    dd_limit: float,
    min_bets: int,
    doctrine_alpha: float = 0.0,
    beta_zone: float = 1.0,
    beta_kl: float = 1.0,
    zone_share_actual: dict[str, float] | None = None,
    kl_violation: float = 0.0,
    use_interior_penalty: bool = False,
) -> float:
    if metrics_df.empty:
        return -1e9
    roi = float(metrics_df["roi_slippage_3pct"].mean())
    sharpe = float(metrics_df["sharpe_ratio"].mean())
    turnover = float(metrics_df["turnover"].mean())
    min_dd = float(metrics_df["max_drawdown"].min())
    dd_penalty = max(0.0, dd_limit - min_dd)
    bets_penalty = 0.0 if int(metrics_df["n_bets"].sum()) >= min_bets else 0.5
    base = roi - lambda_dd * dd_penalty + mu_sharpe * sharpe - nu_turnover * turnover - bets_penalty
    if params is None:
        return base
    penalty = _doctrine_penalty(
        params,
        zone_share_actual=zone_share_actual,
        kl_violation=kl_violation,
        alpha=doctrine_alpha,
        beta_zone=beta_zone,
        beta_kl=beta_kl,
    )
    if use_interior_penalty and doctrine_alpha > 0.0 and zone_share_actual is not None:
        penalty += _doctrine_interior_penalty(
            params,
            zone_share_actual=zone_share_actual,
            kl_violation=kl_violation,
            beta_zone=beta_zone,
            beta_kl=beta_kl,
        )
    return base - penalty


def _params_from_trial(
    trial: optuna.Trial,
    *,
    has_calibrators: bool = False,
    enforce_doctrine_bounds_sampling: bool = False,
) -> PortfolioParams:
    show_prob_multiplier = 2.1
    show_prob_cap = 0.98
    show_odds_slope = 0.42
    show_odds_intercept = 0.70
    cooccurrence_top3 = 1.10
    cooccurrence_mid = 0.95
    cooccurrence_low = 0.80

    if not has_calibrators:
        show_prob_multiplier = trial.suggest_float("show_prob_multiplier", 1.5, 3.0)
        show_prob_cap = trial.suggest_float("show_prob_cap", 0.90, 0.99)
        show_odds_slope = trial.suggest_float("show_odds_slope", 0.25, 0.60)
        show_odds_intercept = trial.suggest_float("show_odds_intercept", 0.3, 1.2)
        cooccurrence_top3 = trial.suggest_float("cooccurrence_top3", 0.9, 1.3)
        cooccurrence_mid = trial.suggest_float("cooccurrence_mid", 0.7, 1.1)
        cooccurrence_low = trial.suggest_float("cooccurrence_low", 0.5, 1.0)

    use_robust_ev = trial.suggest_categorical("use_robust_ev", [True, False]) if has_calibrators else False

    w_frame_quinella_hi = DOCTRINE_BOUNDS["w_frame_quinella_max"] if enforce_doctrine_bounds_sampling else 0.5
    w_exacta_hi = DOCTRINE_BOUNDS["w_exacta_max"] if enforce_doctrine_bounds_sampling else 0.5
    w_trifecta_hi = DOCTRINE_BOUNDS["w_trifecta_max"] if enforce_doctrine_bounds_sampling else 0.3

    return PortfolioParams(
        w_win=trial.suggest_float("w_win", 0.2, 0.8),
        w_show=trial.suggest_float("w_show", 0.1, 0.6),
        w_wide=trial.suggest_float("w_wide", 0.0, 0.5),
        w_frame_quinella=trial.suggest_float("w_frame_quinella", 0.0, w_frame_quinella_hi),
        w_quinella=trial.suggest_float("w_quinella", 0.0, 0.5),
        w_exacta=trial.suggest_float("w_exacta", 0.0, w_exacta_hi),
        w_trio=trial.suggest_float("w_trio", 0.0, 0.4),
        w_trifecta=trial.suggest_float("w_trifecta", 0.0, w_trifecta_hi),
        ev_threshold_win=trial.suggest_float("ev_threshold_win", -0.02, 0.10),
        ev_threshold_show=trial.suggest_float("ev_threshold_show", -0.02, 0.08),
        ev_threshold_wide=trial.suggest_float("ev_threshold_wide", -0.03, 0.12),
        ev_threshold_frame_quinella=trial.suggest_float("ev_threshold_frame_quinella", -0.03, 0.12),
        ev_threshold_quinella=trial.suggest_float("ev_threshold_quinella", -0.03, 0.12),
        ev_threshold_exacta=trial.suggest_float("ev_threshold_exacta", -0.03, 0.15),
        ev_threshold_trio=trial.suggest_float("ev_threshold_trio", -0.05, 0.20),
        ev_threshold_trifecta=trial.suggest_float("ev_threshold_trifecta", -0.05, 0.30),
        min_odds_win=trial.suggest_float("min_odds_win", 1.1, 3.0),
        max_odds_win=trial.suggest_float("max_odds_win", 8.0, 30.0),
        min_odds_show=trial.suggest_float("min_odds_show", 1.1, 2.0),
        max_odds_show=trial.suggest_float("max_odds_show", 4.0, 18.0),
        min_odds_wide=trial.suggest_float("min_odds_wide", 1.1, 2.0),
        max_odds_wide=trial.suggest_float("max_odds_wide", 4.0, 25.0),
        min_odds_frame_quinella=trial.suggest_float("min_odds_frame_quinella", 1.1, 3.0),
        max_odds_frame_quinella=trial.suggest_float("max_odds_frame_quinella", 6.0, 60.0),
        min_odds_quinella=trial.suggest_float("min_odds_quinella", 1.1, 3.0),
        max_odds_quinella=trial.suggest_float("max_odds_quinella", 6.0, 60.0),
        min_odds_exacta=trial.suggest_float("min_odds_exacta", 1.1, 3.0),
        max_odds_exacta=trial.suggest_float("max_odds_exacta", 8.0, 80.0),
        min_odds_trio=trial.suggest_float("min_odds_trio", 3.0, 10.0),
        max_odds_trio=trial.suggest_float("max_odds_trio", 50.0, 500.0),
        min_odds_trifecta=trial.suggest_float("min_odds_trifecta", 5.0, 20.0),
        max_odds_trifecta=trial.suggest_float("max_odds_trifecta", 100.0, 2000.0),
        fixed_bet_amount=trial.suggest_int("fixed_bet_amount", 50, 300, step=10),
        max_bet_per_race=trial.suggest_int("max_bet_per_race", 800, 5000, step=200),
        max_bet_per_day=trial.suggest_int("max_bet_per_day", 6000, 50000, step=1000),
        max_tickets_per_race_per_type=trial.suggest_int("max_tickets_per_race_per_type", 1, 4),
        high_odds_threshold=trial.suggest_float("high_odds_threshold", 8.0, 25.0),
        high_odds_decay=trial.suggest_float("high_odds_decay", 0.3, 1.0),
        wide_pair_topk=trial.suggest_int("wide_pair_topk", 3, 8),
        wide_odds_multiplier=trial.suggest_float("wide_odds_multiplier", 0.3, 0.9),
        quinella_pair_topk=trial.suggest_int("quinella_pair_topk", 3, 8),
        frame_quinella_pair_topk=trial.suggest_int("frame_quinella_pair_topk", 3, 8),
        quinella_odds_multiplier=trial.suggest_float("quinella_odds_multiplier", 0.6, 1.8),
        exacta_odds_multiplier=trial.suggest_float("exacta_odds_multiplier", 0.8, 2.4),
        quinella_prob_multiplier=trial.suggest_float("quinella_prob_multiplier", 3.0, 12.0),
        exacta_prob_multiplier=trial.suggest_float("exacta_prob_multiplier", 1.5, 8.0),
        trio_topk=trial.suggest_int("trio_topk", 3, 8),
        trio_odds_multiplier=trial.suggest_float("trio_odds_multiplier", 1.5, 6.0),
        trio_prob_multiplier=trial.suggest_float("trio_prob_multiplier", 10.0, 40.0),
        trifecta_topk=trial.suggest_int("trifecta_topk", 3, 8),
        trifecta_odds_multiplier=trial.suggest_float("trifecta_odds_multiplier", 2.0, 10.0),
        trifecta_prob_multiplier=trial.suggest_float("trifecta_prob_multiplier", 5.0, 20.0),
        odds_slippage_rate_trio=trial.suggest_float("odds_slippage_rate_trio", 0.02, 0.10),
        odds_slippage_rate_trifecta=trial.suggest_float("odds_slippage_rate_trifecta", 0.04, 0.15),
        enable_domain_decay_odds5to10_pop4to6=True,
        domain_decay_odds5to10_pop4to6=trial.suggest_float("domain_decay_odds5to10_pop4to6", 0.3, 1.0),
        no_bet=NoBetConfig(
            skip_if_odds_drop_gt=trial.suggest_float("skip_if_odds_drop_gt", 0.05, 0.30),
            skip_if_volatility_gt=trial.suggest_float("skip_if_volatility_gt", 0.05, 0.40),
            skip_if_feature_missing_rate_gt=trial.suggest_float("skip_if_feature_missing_rate_gt", 0.10, 0.50),
            min_race_ev=trial.suggest_float("min_race_ev", -0.02, 0.10),
            min_confidence_gap=trial.suggest_float("min_confidence_gap", 0.0, 0.10),
        ),
        show_prob_multiplier=show_prob_multiplier,
        show_prob_cap=show_prob_cap,
        show_odds_slope=show_odds_slope,
        show_odds_intercept=show_odds_intercept,
        cooccurrence_top3=cooccurrence_top3,
        cooccurrence_mid=cooccurrence_mid,
        cooccurrence_low=cooccurrence_low,
        tau_win=trial.suggest_float("tau_win", 0.0, 0.05) if use_robust_ev else 0.0,
        tau_show=trial.suggest_float("tau_show", 0.0, 0.05) if use_robust_ev else 0.0,
        tau_wide=trial.suggest_float("tau_wide", 0.0, 0.05) if use_robust_ev else 0.0,
        tau_frame_quinella=trial.suggest_float("tau_frame_quinella", 0.0, 0.05) if use_robust_ev else 0.0,
        tau_quinella=trial.suggest_float("tau_quinella", 0.0, 0.05) if use_robust_ev else 0.0,
        tau_exacta=trial.suggest_float("tau_exacta", 0.0, 0.05) if use_robust_ev else 0.0,
        tau_trio=trial.suggest_float("tau_trio", 0.0, 0.05) if use_robust_ev else 0.0,
        tau_trifecta=trial.suggest_float("tau_trifecta", 0.0, 0.05) if use_robust_ev else 0.0,
        use_robust_ev=use_robust_ev,
    )


def _params_from_dict(params: dict[str, int | float | bool]) -> PortfolioParams:
    return PortfolioParams(
        w_win=float(params["w_win"]),
        w_show=float(params["w_show"]),
        w_wide=float(params["w_wide"]),
        w_frame_quinella=float(params.get("w_frame_quinella", 0.0)),
        w_quinella=float(params.get("w_quinella", 0.0)),
        w_exacta=float(params.get("w_exacta", 0.0)),
        w_trio=float(params.get("w_trio", 0.0)),
        w_trifecta=float(params.get("w_trifecta", 0.0)),
        ev_threshold_win=float(params["ev_threshold_win"]),
        ev_threshold_show=float(params["ev_threshold_show"]),
        ev_threshold_wide=float(params["ev_threshold_wide"]),
        ev_threshold_frame_quinella=float(params.get("ev_threshold_frame_quinella", 0.0)),
        ev_threshold_quinella=float(params.get("ev_threshold_quinella", 0.0)),
        ev_threshold_exacta=float(params.get("ev_threshold_exacta", 0.0)),
        ev_threshold_trio=float(params.get("ev_threshold_trio", 0.0)),
        ev_threshold_trifecta=float(params.get("ev_threshold_trifecta", 0.0)),
        min_odds_win=float(params["min_odds_win"]),
        max_odds_win=float(params["max_odds_win"]),
        min_odds_show=float(params["min_odds_show"]),
        max_odds_show=float(params["max_odds_show"]),
        min_odds_wide=float(params["min_odds_wide"]),
        max_odds_wide=float(params["max_odds_wide"]),
        min_odds_frame_quinella=float(params.get("min_odds_frame_quinella", 1.1)),
        max_odds_frame_quinella=float(params.get("max_odds_frame_quinella", 80.0)),
        min_odds_quinella=float(params.get("min_odds_quinella", 1.1)),
        max_odds_quinella=float(params.get("max_odds_quinella", 80.0)),
        min_odds_exacta=float(params.get("min_odds_exacta", 1.1)),
        max_odds_exacta=float(params.get("max_odds_exacta", 120.0)),
        min_odds_trio=float(params.get("min_odds_trio", 5.0)),
        max_odds_trio=float(params.get("max_odds_trio", 500.0)),
        min_odds_trifecta=float(params.get("min_odds_trifecta", 10.0)),
        max_odds_trifecta=float(params.get("max_odds_trifecta", 2000.0)),
        fixed_bet_amount=int(params["fixed_bet_amount"]),
        max_bet_per_race=int(params["max_bet_per_race"]),
        max_bet_per_day=int(params["max_bet_per_day"]),
        max_tickets_per_race_per_type=int(params["max_tickets_per_race_per_type"]),
        high_odds_threshold=float(params["high_odds_threshold"]),
        high_odds_decay=float(params["high_odds_decay"]),
        wide_pair_topk=int(params["wide_pair_topk"]),
        wide_odds_multiplier=float(params["wide_odds_multiplier"]),
        quinella_pair_topk=int(params.get("quinella_pair_topk", 6)),
        frame_quinella_pair_topk=int(params.get("frame_quinella_pair_topk", 6)),
        quinella_odds_multiplier=float(params.get("quinella_odds_multiplier", 1.2)),
        exacta_odds_multiplier=float(params.get("exacta_odds_multiplier", 1.6)),
        quinella_prob_multiplier=float(params.get("quinella_prob_multiplier", 7.0)),
        exacta_prob_multiplier=float(params.get("exacta_prob_multiplier", 3.5)),
        trio_topk=int(params.get("trio_topk", 6)),
        trio_odds_multiplier=float(params.get("trio_odds_multiplier", 3.0)),
        trio_prob_multiplier=float(params.get("trio_prob_multiplier", 20.0)),
        trifecta_topk=int(params.get("trifecta_topk", 6)),
        trifecta_odds_multiplier=float(params.get("trifecta_odds_multiplier", 5.0)),
        trifecta_prob_multiplier=float(params.get("trifecta_prob_multiplier", 10.0)),
        odds_slippage_rate_trio=float(params.get("odds_slippage_rate_trio", 0.05)),
        odds_slippage_rate_trifecta=float(params.get("odds_slippage_rate_trifecta", 0.08)),
        enable_domain_decay_odds5to10_pop4to6=bool(params.get("enable_domain_decay_odds5to10_pop4to6", True)),
        domain_decay_odds5to10_pop4to6=float(params.get("domain_decay_odds5to10_pop4to6", 1.0)),
        no_bet=NoBetConfig(
            skip_if_odds_drop_gt=float(params["skip_if_odds_drop_gt"]),
            skip_if_volatility_gt=float(params["skip_if_volatility_gt"]),
            skip_if_feature_missing_rate_gt=float(params["skip_if_feature_missing_rate_gt"]),
            min_race_ev=float(params["min_race_ev"]),
            min_confidence_gap=float(params["min_confidence_gap"]),
        ),
        show_prob_multiplier=float(params.get("show_prob_multiplier", 2.1)),
        show_prob_cap=float(params.get("show_prob_cap", 0.98)),
        show_odds_slope=float(params.get("show_odds_slope", 0.42)),
        show_odds_intercept=float(params.get("show_odds_intercept", 0.70)),
        cooccurrence_top3=float(params.get("cooccurrence_top3", 1.10)),
        cooccurrence_mid=float(params.get("cooccurrence_mid", 0.95)),
        cooccurrence_low=float(params.get("cooccurrence_low", 0.80)),
        tau_win=float(params.get("tau_win", 0.0)),
        tau_show=float(params.get("tau_show", 0.0)),
        tau_wide=float(params.get("tau_wide", 0.0)),
        tau_frame_quinella=float(params.get("tau_frame_quinella", 0.0)),
        tau_quinella=float(params.get("tau_quinella", 0.0)),
        tau_exacta=float(params.get("tau_exacta", 0.0)),
        tau_trio=float(params.get("tau_trio", 0.0)),
        tau_trifecta=float(params.get("tau_trifecta", 0.0)),
        use_robust_ev=bool(params.get("use_robust_ev", False)),
        use_linear_show_odds_when_floored=bool(params.get("use_linear_show_odds_when_floored", False)),
    )


def _rebuild_trial_rows(study: optuna.Study) -> list[dict[str, object]]:
    """完了済み trial から trial_rows を復元する(レジューム用)."""
    rows: list[dict[str, object]] = []
    for t in study.trials:
        if t.state != optuna.trial.TrialState.COMPLETE:
            continue
        row: dict[str, object] = {"trial": t.number, "score": t.value, **t.params}
        for key, val in t.user_attrs.items():
            row[key] = val
        rows.append(row)
    return rows


def run_optimization(
    *,
    input_2024: Path,
    input_2023: Path,
    output_root: Path,
    n_trials: int,
    seed: int,
    lambda_dd: float,
    mu_sharpe: float,
    nu_turnover: float,
    dd_limit: float,
    min_bets: int,
    models_dir: Path | None = None,
    n_jobs: int = 1,
    doctrine_alpha_stage: str = "baseline",
    enforce_doctrine_bounds_sampling: bool = False,
    holdout_week_labels: list[str] | None = None,
    doctrine_interior_penalty: bool = False,
) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    db_path = output_root / "optuna_study.db"
    storage = f"sqlite:///{db_path}"
    study = optuna.create_study(
        study_name="portfolio_opt_fixed_prediction",
        storage=storage,
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=seed),
        load_if_exists=True,
    )

    completed = len([t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE])
    remaining = max(0, n_trials - completed)
    if completed > 0:
        logger.info("既存の完了済み trial を検出(レジューム)", completed=completed, remaining=remaining)
    if remaining == 0:
        logger.info("全 trial 完了済みのためスキップ", n_trials=n_trials)
    trial_rows = _rebuild_trial_rows(study)

    calibrators: BetTypeCalibrators | None = None
    effective_models_dir = models_dir or Path("artifacts/models")
    if effective_models_dir.exists():
        calibrators = load_calibrators(effective_models_dir)
    has_calibrators = calibrators is not None
    if has_calibrators:
        logger.info("校正モデルをロードして最適化に使用", models_dir=str(effective_models_dir))
    else:
        logger.info("校正モデル未検出のためフォールバックパラメータを探索")

    window_to_path: dict[str, Path] = {"2024_2025": input_2024, "2023_2024": input_2023}
    holdout_path: Path | None = None
    if holdout_week_labels:
        holdout_path = resolve_holdout_predictions_path(
            week_labels=holdout_week_labels,
            cache_dir=output_root / "holdout_cache",
        )
        window_to_path[HOLDOUT_WINDOW_LABEL] = holdout_path
        logger.info(
            "holdout 窓を objective に追加",
            window=HOLDOUT_WINDOW_LABEL,
            weeks=holdout_week_labels,
            path=str(holdout_path),
        )

    prediction_csvs: list[Path] = [input_2024, input_2023]
    if holdout_path is not None:
        prediction_csvs.append(holdout_path)

    qb_odds_df: pd.DataFrame | None = None
    try:
        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            tuple(prediction_csvs),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したためポートフォリオ最適化は近似オッズで継続", exc_info=True)

    use_interior_penalty = doctrine_interior_penalty or doctrine_alpha_stage == "hard"
    if use_interior_penalty:
        logger.info("doctrine interior penalty (P4-OPT-3) を有効化", stage=doctrine_alpha_stage)

    def objective(trial: optuna.Trial) -> float:
        params = _params_from_trial(
            trial,
            has_calibrators=has_calibrators,
            enforce_doctrine_bounds_sampling=enforce_doctrine_bounds_sampling,
        )
        doctrine_alpha = trial.suggest_categorical(
            "doctrine_alpha",
            resolve_doctrine_alpha_search(doctrine_alpha_stage),
        )
        results = simulate_windows(
            window_to_path,
            params=params,
            calibrators=calibrators,
            quinella_bracket_odds=qb_odds_df,
        )
        metrics_df = pd.DataFrame([{"window": r.window, **asdict(r.metrics)} for r in results])
        zone_share_actual, kl_violation = aggregate_doctrine_penalty_inputs(results, params=params)
        score = _objective_value(
            metrics_df,
            params=params,
            lambda_dd=lambda_dd,
            mu_sharpe=mu_sharpe,
            nu_turnover=nu_turnover,
            dd_limit=dd_limit,
            min_bets=min_bets,
            doctrine_alpha=doctrine_alpha,
            zone_share_actual=zone_share_actual,
            kl_violation=kl_violation,
            use_interior_penalty=use_interior_penalty,
        )
        for r in results:
            window = r.window
            by_bt = compute_metrics_by_bet_type(r.tickets)
            for bt in ALL_BET_TYPES:
                m = by_bt.get(bt, {})
                trial.set_user_attr(f"{window}_n_bets_{bt}", int(m.get("n_bets", 0)))
                trial.set_user_attr(f"{window}_roi_{bt}", float(m.get("roi", 0.0)))
        for _, metric_row in metrics_df.iterrows():
            window = str(metric_row["window"])
            trial.set_user_attr(f"{window}_roi3", float(metric_row["roi_slippage_3pct"]))
            trial.set_user_attr(f"{window}_dd", float(metric_row["max_drawdown"]))
            trial.set_user_attr(f"{window}_sharpe", float(metric_row["sharpe_ratio"]))
            trial.set_user_attr(f"{window}_n_bets", int(metric_row["n_bets"]))
        trial.set_user_attr("zone_share_a", float(zone_share_actual.get("A", 0.0)))
        trial.set_user_attr("zone_share_b", float(zone_share_actual.get("B", 0.0)))
        trial.set_user_attr("zone_share_c", float(zone_share_actual.get("C", 0.0)))
        trial.set_user_attr("kl_violation", float(kl_violation))
        trial.set_user_attr("doctrine_interior_penalty", use_interior_penalty)
        row: dict[str, object] = {"trial": trial.number, "score": score, **trial.params}
        for key, val in trial.user_attrs.items():
            row[key] = val
        trial_rows.append(row)
        logger.info("trial 完了", trial=trial.number, score=round(score, 4), completed=completed + len(trial_rows))
        return score

    if remaining > 0:
        study.optimize(objective, n_trials=remaining, n_jobs=max(1, n_jobs))

    trials_df = pd.DataFrame(trial_rows).sort_values("score", ascending=False)
    trials_df.to_csv(output_root / "portfolio_trials.csv", index=False)

    best = study.best_trial
    best_params = _params_from_dict({k: v for k, v in best.params.items() if isinstance(v, (int, float, bool))})
    best_results = simulate_windows(
        window_to_path,
        params=best_params,
        calibrators=calibrators,
        quinella_bracket_odds=qb_odds_df,
    )
    save_results(best_results, params=best_params, output_dir=output_root)
    best_doctrine_alpha = float(best.params.get("doctrine_alpha", 0.0))
    toml_lines = [
        f"{k} = {_to_toml_value(v)}"
        for k, v in best_params.model_dump().items()
        if v is not None or k not in {"decision_model_path"}
    ]
    toml_lines.append(f"doctrine_alpha = {best_doctrine_alpha}")
    (output_root / "best_portfolio_config.toml").write_text(
        "# generated by portfolio_optimizer.py\n" + "\n".join(toml_lines) + "\n",
        encoding="utf-8",
    )
    best_value = float(best.value) if best.value is not None else float("-inf")
    summary_path = write_adoption_gate_late_window_summary(output_root)
    logger.info(
        "ポートフォリオ最適化が完了",
        output=str(output_root),
        best_score=best_value,
        adoption_gate_summary=str(summary_path) if summary_path else None,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="予測固定ポートフォリオ最適化")
    parser.add_argument(
        "--input-2024",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
        help="2024-2025 OOF予測CSV",
    )
    parser.add_argument(
        "--input-2023",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
        help="2023-2024 OOF予測CSV",
    )
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/portfolio_opt"), help="出力ルート")
    parser.add_argument("--trials", type=int, default=50, help="試行数")
    parser.add_argument("--seed", type=int, default=42, help="乱数シード")
    parser.add_argument("--lambda-dd", type=float, default=2.0, help="DDペナルティ係数")
    parser.add_argument("--mu-sharpe", type=float, default=0.15, help="Sharpe加点係数")
    parser.add_argument("--nu-turnover", type=float, default=0.02, help="売買回転ペナルティ係数")
    parser.add_argument("--dd-limit", type=float, default=-0.20, help="DD下限制約")
    parser.add_argument("--min-bets", type=int, default=150, help="最低ベット件数")
    parser.add_argument("--jobs", type=int, default=1, help="Optuna trial 並列数")
    parser.add_argument(
        "--doctrine-alpha-stage",
        choices=tuple(DOCTRINE_ALPHA_STAGES.keys()),
        default="baseline",
        help="doctrine_alpha 探索段階 (baseline=0 only, soft=0/0.05, firm=0.10, hard=0.20)",
    )
    parser.add_argument(
        "--enforce-doctrine-bounds-sampling",
        action="store_true",
        help="w_exacta / w_trifecta / w_frame_quinella の探索上限を DOCTRINE_BOUNDS に合わせる",
    )
    parser.add_argument(
        "--holdout-weeks",
        default="",
        help="P4-OPT-1: 層 B holdout 窓に使う mvp_weekly 週ラベル (カンマ区切り。例: 2026w10,2026w11,2026w12,2026w13)",
    )
    parser.add_argument(
        "--doctrine-interior-penalty",
        action="store_true",
        help="P4-OPT-3: bounds 内でも zone/KL 常時ペナルティ (hard 段階では既定 ON)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    holdout_week_labels = [w.strip() for w in str(args.holdout_weeks).split(",") if w.strip()]
    run_optimization(
        input_2024=args.input_2024,
        input_2023=args.input_2023,
        output_root=args.output_root,
        n_trials=args.trials,
        seed=args.seed,
        lambda_dd=args.lambda_dd,
        mu_sharpe=args.mu_sharpe,
        nu_turnover=args.nu_turnover,
        dd_limit=args.dd_limit,
        min_bets=args.min_bets,
        n_jobs=args.jobs,
        doctrine_alpha_stage=str(args.doctrine_alpha_stage),
        enforce_doctrine_bounds_sampling=bool(args.enforce_doctrine_bounds_sampling),
        holdout_week_labels=holdout_week_labels or None,
        doctrine_interior_penalty=bool(args.doctrine_interior_penalty),
    )


if __name__ == "__main__":
    main()
