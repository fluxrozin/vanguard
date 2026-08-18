"""ライブ予測向け portfolio NO_BET ゲート (batch sim ``_race_no_bet_reasons`` 相当)."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.maiden_race import append_race_exclusion_reasons
from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _apply_grade_special_no_bet_relaxation,
    _race_no_bet_reasons,
)
from vanguard.analysis.race_type import classify_race_type_from_df
from vanguard.models.prediction import PredictionTicket
from vanguard.models.race import RaceDetail


def filter_live_tickets_for_confidence_gap_scope(
    *,
    candidate_tickets: list[PredictionTicket],
    win_probs_by_horse: dict[int, float] | None,
    params: PortfolioParams,
) -> list[PredictionTicket]:
    """差不足時、スコープ指定券種だけ候補から落とす(閾値数値は不変)."""
    raw = params.no_bet.confidence_gap_applies_to_bet_types
    if raw is None or not candidate_tickets or not win_probs_by_horse:
        return candidate_tickets
    scope = {str(x).strip() for x in raw if str(x).strip()}
    if not scope or len(win_probs_by_horse) < 2:
        return candidate_tickets
    ordered = sorted(win_probs_by_horse.values(), reverse=True)
    gap = float(ordered[0] - ordered[1])
    if gap >= float(params.no_bet.min_confidence_gap):
        return candidate_tickets
    return [ticket for ticket in candidate_tickets if str(ticket.bet_type) not in scope]


def evaluate_live_race_portfolio_no_bet_gates(
    *,
    detail: RaceDetail,
    candidate_tickets: list[PredictionTicket],
    win_probs_by_horse: dict[int, float] | None,
    feature_missing_rate: float | None,
    params: PortfolioParams,
    grade_special_target: bool = False,
) -> list[str]:
    """batch sim と同様のレース単位 NO_BET ゲートを評価する."""
    early_exclusion: list[str] = []
    append_race_exclusion_reasons(
        early_exclusion,
        params=params,
        race_id=detail.race_id,
        eligibility_codes=detail.eligibility_codes or None,
        condition_line=detail.condition_line,
        race_name=detail.race_name,
    )
    if "race_type_skip" in early_exclusion:
        return early_exclusion

    if params.staking_mode == "halt":
        return ["staking_halt"]

    if not win_probs_by_horse:
        return []

    rows: list[dict[str, object]] = []
    for entry in detail.entries:
        horse_number = int(entry.horse_number)
        row: dict[str, object] = {
            "race_id": detail.race_id,
            "horse_number": horse_number,
            "pred_proba": float(win_probs_by_horse.get(horse_number, 0.0)),
            "odds": float(entry.odds) if entry.odds is not None and entry.odds > 0 else 9999.0,
            "popularity": float(entry.popularity) if entry.popularity is not None else 9.0,
            "race_date": detail.race_date,
        }
        if feature_missing_rate is not None:
            row["feature_missing_rate"] = feature_missing_rate
        rows.append(row)

    if not rows:
        return ["insufficient_runners"]

    race_df = pd.DataFrame(rows)
    scoped_tickets = filter_live_tickets_for_confidence_gap_scope(
        candidate_tickets=candidate_tickets,
        win_probs_by_horse=win_probs_by_horse,
        params=params,
    )
    gap_scope_emptied = bool(candidate_tickets) and not scoped_tickets
    candidate_rows = [
        {"ev_adj": float(ticket.expected_return_index), "bet_type": ticket.bet_type} for ticket in scoped_tickets
    ]
    race_candidates = pd.DataFrame(candidate_rows) if candidate_rows else pd.DataFrame()

    reasons = _race_no_bet_reasons(race_df, race_candidates, params)
    if gap_scope_emptied and "min_confidence_gap" not in reasons:
        reasons.append("min_confidence_gap")
    race_type_label = classify_race_type_from_df(race_df)
    append_race_exclusion_reasons(
        reasons,
        params=params,
        race_id=detail.race_id,
        race_type_label=race_type_label,
        eligibility_codes=detail.eligibility_codes or None,
        condition_line=detail.condition_line,
        race_name=detail.race_name,
    )
    if grade_special_target:
        reasons = _apply_grade_special_no_bet_relaxation(reasons, params)
    return reasons
