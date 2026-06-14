"""標準/v3 実験 BT の購入・見送り候補を決済付きで収集する (指南書拡張指標用)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.oof_odds_contract import (
    LEGACY_ODDS_COLUMN,
    PRE_RACE_ODDS_T6_COLUMN,
    SETTLEMENT_ODDS_COLUMN,
)
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _apply_cover_pass_if_enabled,
    _apply_stake_policy_for_preset_backtest,
    _bracket_by_horse_for_race,
    _build_runners_for_race,
    _load_oof_predictions,
    _ticket_rows_from_settled_race,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    _apply_normalize_budget,
    _select_for_experiment,
)
from vanguard.analysis.single_race_optimizer import (
    SingleRaceOptimizationResult,
    build_single_race_result_from_tickets,
    resolve_single_race_budget,
    scale_single_race_selected_stakes,
    scale_single_race_selected_stakes_to_util_target,
)
from vanguard.models.prediction import BetType, PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates, _ev_threshold_eri
from vanguard.services.tactic_profile import is_pro_tactic_profile_key

logger = structlog.get_logger()

EV_BANDS: tuple[tuple[str, float | None, float | None], ...] = (
    ("0.80未満", None, 0.80),
    ("0.80-1.00", 0.80, 1.00),
    ("1.00-1.10", 1.00, 1.10),
    ("1.10-1.25", 1.10, 1.25),
    ("1.25以上", 1.25, None),
)


def _ticket_identity(ticket: PredictionTicket) -> tuple[str, int, int, int]:
    return (
        str(ticket.bet_type),
        int(ticket.horse_number),
        int(ticket.horse_number_2 or 0),
        int(ticket.horse_number_3 or 0),
    )


def _implied_odds(ticket: PredictionTicket) -> float:
    if ticket.confidence > 1e-9:
        return float(min(ticket.expected_return_index / ticket.confidence, 9999.0))
    return 0.0


def assign_ev_band(eri: float) -> str:
    for label, lo, hi in EV_BANDS:
        if lo is None and hi is not None and eri < hi:
            return label
        if hi is None and lo is not None and eri >= lo:
            return label
        if lo is not None and hi is not None and lo <= eri < hi:
            return label
    return "その他"


SKIP_PURCHASE_STATUS_BELOW_EV = "skipped_below_ev"
SKIP_PURCHASE_STATUS_EXECUTABLE = "skipped_executable"
SKIP_REASON_BELOW_EV = "期待値不足"
SKIP_REASON_EXECUTABLE_NOT_SELECTED = "選抜未採用"


def filter_skipped_below_ev(skipped_df: pd.DataFrame) -> pd.DataFrame:
    """EV 閾値未達 (below_ev) で見送った候補のみ."""
    if skipped_df.empty:
        return skipped_df
    if "purchase_status" in skipped_df.columns:
        return skipped_df.loc[skipped_df["purchase_status"] == SKIP_PURCHASE_STATUS_BELOW_EV].copy()
    if "skip_reason" in skipped_df.columns:
        return skipped_df.loc[skipped_df["skip_reason"] == SKIP_REASON_BELOW_EV].copy()
    return skipped_df.iloc[0:0].copy()


def filter_skipped_executable_not_selected(skipped_df: pd.DataFrame) -> pd.DataFrame:
    """EV 閾値通過後に選抜されなかった候補 (executable_not_selected) のみ."""
    if skipped_df.empty:
        return skipped_df
    if "purchase_status" in skipped_df.columns:
        return skipped_df.loc[skipped_df["purchase_status"] == SKIP_PURCHASE_STATUS_EXECUTABLE].copy()
    if "skip_reason" in skipped_df.columns:
        return skipped_df.loc[skipped_df["skip_reason"] == SKIP_REASON_EXECUTABLE_NOT_SELECTED].copy()
    return skipped_df.iloc[0:0].copy()


def _positive_odds(raw: object) -> float | None:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    if pd.isna(raw):
        return None
    val = float(raw)  # ty: ignore[invalid-argument-type]
    return val if val > 0.0 else None


def _horse_odds_from_race_df(
    race_df: pd.DataFrame,
    horse_number: int,
) -> tuple[float | None, float | None, str]:
    """判断時オッズ · 確定オッズ · 出所を race_df から取得する."""
    match = race_df.loc[race_df["horse_number"] == horse_number]
    if match.empty:
        return None, None, "unavailable"
    row = match.iloc[0]
    decision: float | None = None
    source = "unavailable"
    if PRE_RACE_ODDS_T6_COLUMN in race_df.columns:
        decision = _positive_odds(row.get(PRE_RACE_ODDS_T6_COLUMN))
        if decision is not None:
            source = "t6"
    if decision is None and "_purchase_odds" in race_df.columns:
        decision = _positive_odds(row.get("_purchase_odds"))
        if decision is not None:
            source = "legacy"
    if decision is None and LEGACY_ODDS_COLUMN in race_df.columns:
        decision = _positive_odds(row.get(LEGACY_ODDS_COLUMN))
        if decision is not None:
            source = "legacy"
    final: float | None = None
    if SETTLEMENT_ODDS_COLUMN in race_df.columns:
        final = _positive_odds(row.get(SETTLEMENT_ODDS_COLUMN))
    if final is None and LEGACY_ODDS_COLUMN in race_df.columns:
        final = _positive_odds(row.get(LEGACY_ODDS_COLUMN))
    return decision, final, source


def _compute_clv(*, odds_at_decision: float | None, final_odds: float | None) -> float | None:
    if odds_at_decision is None or final_odds is None or final_odds <= 0.0:
        return None
    return (odds_at_decision - final_odds) / final_odds


def _enrich_ticket_rows(
    rows: list[dict[str, object]],
    *,
    tickets: list[PredictionTicket],
    purchase_status: str,
    race_df: pd.DataFrame,
) -> list[dict[str, object]]:
    enriched: list[dict[str, object]] = []
    for row, ticket in zip(rows, tickets, strict=True):
        implied = _implied_odds(ticket)
        odds_at_decision, final_odds, odds_source = _horse_odds_from_race_df(race_df, int(ticket.horse_number))
        if odds_at_decision is None and implied > 0.0:
            odds_at_decision = implied
            odds_source = "implied_eri"
        enriched.append(
            {
                **row,
                "predicted_probability": float(ticket.confidence),
                "expected_return_index": float(ticket.expected_return_index),
                "implied_odds": implied,
                "odds_at_decision": odds_at_decision,
                "final_odds": final_odds,
                "odds_at_decision_source": odds_source,
                "clv": _compute_clv(odds_at_decision=odds_at_decision, final_odds=final_odds),
                "ev_band": assign_ev_band(float(ticket.expected_return_index)),
                "odds_band": _assign_odds_band(implied),
                "purchase_status": purchase_status,
            }
        )
    return enriched


def _finalize_selected_like_pipeline(
    *,
    selected: SingleRaceOptimizationResult,
    executable: list[PredictionTicket],
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    spec: ExperimentPresetRunSpec,
    ev_thresholds: dict[BetType, float],
) -> SingleRaceOptimizationResult:
    """preset_experiment_pipeline と同型の stake / cover 適用."""
    if not selected.tickets:
        return selected
    staked = list(selected.tickets)
    if spec.scale_stakes_to_budget:
        budget_cap = resolve_single_race_budget(params=params)
        tuning = spec.candidate_tuning
        if tuning is not None and tuning.scale_stakes_to_util_target and tuning.budget_util_target > 0.0:
            staked = scale_single_race_selected_stakes_to_util_target(
                staked,
                params=params,
                budget_cap=budget_cap,
                util_target=tuning.budget_util_target,
            )
        else:
            staked = scale_single_race_selected_stakes(staked, params=params, budget_cap=budget_cap)
        selected = build_single_race_result_from_tickets(selected=staked, params=params)
    elif is_pro_tactic_profile_key(spec.pro_race_tactic):
        staked = _apply_stake_policy_for_preset_backtest(
            tickets=staked,
            params=params,
            pro_race_tactic=spec.pro_race_tactic,
        )
        selected = build_single_race_result_from_tickets(selected=staked, params=params)
    elif spec.pro_race_tactic == "standard":
        budget_cap = resolve_single_race_budget(params=params)
        staked = scale_single_race_selected_stakes(staked, params=params, budget_cap=budget_cap)
        selected = build_single_race_result_from_tickets(selected=staked, params=params)

    return _apply_cover_pass_if_enabled(
        selected=selected,
        candidates=candidates,
        ev_thresholds=ev_thresholds,
        params=params,
        pro_race_tactic=spec.pro_race_tactic,
    )


def collect_preset_audit_frames(
    *,
    spec: ExperimentPresetRunSpec,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None = None,
    max_races_per_window: int = 0,
    normalize_budget_jpy: int | None = None,
    excluded_odds_bands: frozenset[str] | None = None,
    halt_months: frozenset[int] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """購入済み・見送り候補の決済 DataFrame を返す.

    見送り候補は ``below_ev`` (期待値不足) と ``executable_not_selected`` (選抜未採用) を
    ``purchase_status`` / ``skip_reason`` で区別する。S04 仮想回収は後者のみが正本である。
    """
    params = spec.resolve_params(base_params)
    if normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

        params = sync_candidate_from_budget(params, spec.candidate_tuning)
    ev_thresholds = _ev_threshold_eri(params)
    purchased_rows: list[dict[str, object]] = []
    skipped_rows: list[dict[str, object]] = []
    counters = {
        "n_candidates_total": 0,
        "n_below_ev_threshold": 0,
        "n_executable": 0,
        "n_executable_skipped": 0,
        "n_purchased_bets": 0,
    }
    supplements = settlement_supplements or {}
    odds_exclusions = excluded_odds_bands or frozenset()
    month_halts = halt_months or frozenset()

    def _ticket_allowed(ticket: PredictionTicket) -> bool:
        if not odds_exclusions:
            return True
        implied = _implied_odds(ticket)
        return _assign_odds_band(implied) not in odds_exclusions

    for window_key, pred_path in window_to_path.items():
        df = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = supplements.get(window_key)
        if supplement_path is not None and supplement_path.is_file():
            from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

            supplement_rows = load_payout_supplement_csv(supplement_path)
        grouped = df.groupby("race_id", sort=False)
        for idx, (race_id, race_df) in enumerate(grouped):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            runners = _build_runners_for_race(race_df)
            if not runners:
                continue
            race_date_raw = race_df["race_date"].iloc[0]
            race_date = str(race_date_raw)[:10] if race_date_raw is not None else ""
            if month_halts and race_date:
                month = pd.Timestamp(race_date).month
                if month in month_halts:
                    continue
            candidates = _build_ticket_candidates(
                race_id=str(race_id),
                runners=runners,
                reason_suffix=f"audit/{spec.key}",
                params=params,
                bracket_by_horse=_bracket_by_horse_for_race(race_df),
            )
            counters["n_candidates_total"] += len(candidates)
            if odds_exclusions:
                candidates = [t for t in candidates if _ticket_allowed(t)]
            below_ev = [t for t in candidates if t.expected_return_index < ev_thresholds[t.bet_type]]
            executable = [t for t in candidates if t.expected_return_index >= ev_thresholds[t.bet_type]]
            counters["n_below_ev_threshold"] += len(below_ev)
            counters["n_executable"] += len(executable)
            selected = _select_for_experiment(executable=executable, params=params, spec=spec)
            if not isinstance(selected, SingleRaceOptimizationResult):
                continue
            final = _finalize_selected_like_pipeline(
                selected=selected,
                executable=executable,
                candidates=candidates,
                params=params,
                spec=spec,
                ev_thresholds=ev_thresholds,
            )
            purchased_keys: set[tuple[str, int, int, int]] = set()
            if final.tickets:
                purchased_keys = {_ticket_identity(t) for t in final.tickets}
                settled = _ticket_rows_from_settled_race(
                    race_id=str(race_id),
                    race_date=race_date,
                    tickets=list(final.tickets),
                    race_df=race_df,
                    supplement_payout_rows=supplement_rows,
                )
                for row in _enrich_ticket_rows(
                    settled,
                    tickets=list(final.tickets),
                    purchase_status="purchased",
                    race_df=race_df,
                ):
                    row["window"] = window_key
                    purchased_rows.append(row)
                counters["n_purchased_bets"] += len(final.tickets)
            if below_ev:
                settled_below = _ticket_rows_from_settled_race(
                    race_id=str(race_id),
                    race_date=race_date,
                    tickets=below_ev,
                    race_df=race_df,
                    supplement_payout_rows=supplement_rows,
                )
                for row in _enrich_ticket_rows(
                    settled_below,
                    tickets=below_ev,
                    purchase_status="skipped_below_ev",
                    race_df=race_df,
                ):
                    row["window"] = window_key
                    row["skip_reason"] = "期待値不足"
                    skipped_rows.append(row)

            skipped_tickets = [t for t in executable if _ticket_identity(t) not in purchased_keys]
            counters["n_executable_skipped"] += len(skipped_tickets)
            if skipped_tickets:
                settled_skip = _ticket_rows_from_settled_race(
                    race_id=str(race_id),
                    race_date=race_date,
                    tickets=skipped_tickets,
                    race_df=race_df,
                    supplement_payout_rows=supplement_rows,
                )
                for row in _enrich_ticket_rows(
                    settled_skip,
                    tickets=skipped_tickets,
                    purchase_status="skipped_executable",
                    race_df=race_df,
                ):
                    row["window"] = window_key
                    row["skip_reason"] = "選抜未採用"
                    skipped_rows.append(row)

    purchased_df = pd.DataFrame(purchased_rows) if purchased_rows else pd.DataFrame()
    skipped_df = pd.DataFrame(skipped_rows) if skipped_rows else pd.DataFrame()
    if not purchased_df.empty:
        purchased_df["window"] = purchased_df.get("window", "")
    if not skipped_df.empty:
        skipped_df["window"] = skipped_df.get("window", "")
    counters["n_executable_not_selected"] = counters["n_executable_skipped"]
    counters["n_skipped_bets_total"] = counters["n_below_ev_threshold"] + counters["n_executable_skipped"]
    logger.info(
        "監査フレーム収集完了",
        preset=spec.key,
        purchased=len(purchased_df),
        skipped=len(skipped_df),
        **counters,
    )
    return purchased_df, skipped_df, counters
