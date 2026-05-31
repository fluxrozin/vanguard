"""ライブ予測向け portfolio NO_BET ゲート (batch sim ``_race_no_bet_reasons`` 相当)."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _apply_grade_special_no_bet_relaxation,
    _race_no_bet_reasons,
)
from vanguard.models.prediction import PredictionTicket
from vanguard.models.race import RaceDetail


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
    candidate_rows = [
        {"ev_adj": float(ticket.expected_return_index), "bet_type": ticket.bet_type} for ticket in candidate_tickets
    ]
    race_candidates = pd.DataFrame(candidate_rows) if candidate_rows else pd.DataFrame()

    reasons = _race_no_bet_reasons(race_df, race_candidates, params)
    if grade_special_target:
        reasons = _apply_grade_special_no_bet_relaxation(reasons, params)
    return reasons
