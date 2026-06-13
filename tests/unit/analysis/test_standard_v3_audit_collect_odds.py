"""standard_v3_audit_collect の odds_at_decision テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.standard_v3_audit_collect import (
    _compute_clv,
    _enrich_ticket_rows,
    _horse_odds_from_race_df,
)
from vanguard.models.prediction import PredictionTicket


def _sample_ticket() -> PredictionTicket:
    return PredictionTicket(
        race_id="202501010101",
        horse_number=3,
        horse_name="テスト馬",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.1,
        recommended_bet_unit=100,
    )


def test_horse_odds_from_race_df_t6_and_settlement() -> None:
    race_df = pd.DataFrame(
        {
            "horse_number": [3],
            "pre_race_odds_t6": [4.5],
            "settlement_odds": [5.0],
        }
    )
    decision, final, source = _horse_odds_from_race_df(race_df, 3)
    assert decision == 4.5
    assert final == 5.0
    assert source == "t6"


def test_compute_clv_positive_when_decision_odds_higher() -> None:
    clv = _compute_clv(odds_at_decision=5.5, final_odds=5.0)
    assert clv is not None
    assert clv > 0.0


def test_enrich_ticket_rows_includes_odds_columns() -> None:
    race_df = pd.DataFrame(
        {
            "horse_number": [3],
            "pre_race_odds_t6": [4.0],
            "settlement_odds": [3.5],
        }
    )
    ticket = _sample_ticket()
    base_row: dict[str, object] = {
        "race_id": ticket.race_id,
        "bet_amount": 100,
        "profit": 50,
    }
    enriched = _enrich_ticket_rows([base_row], tickets=[ticket], purchase_status="purchased", race_df=race_df)
    row = enriched[0]
    assert row["odds_at_decision"] == 4.0
    assert row["final_odds"] == 3.5
    assert row["odds_at_decision_source"] == "t6"
    assert isinstance(row["clv"], float)
