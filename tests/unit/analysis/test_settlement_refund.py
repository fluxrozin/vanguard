"""settlement_refund のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.settlement_refund import (
    build_refund_context_from_race_df,
    classify_ticket_settlement_outcome,
)
from vanguard.models.prediction import PredictionTicket


def _win_ticket(*, horse: int = 3) -> PredictionTicket:
    return PredictionTicket(
        race_id="r1",
        horse_number=horse,
        horse_name="a",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.1,
        recommended_bet_unit=100,
        reason="test",
    )


def test_build_refund_context_detects_race_cancelled() -> None:
    """race_cancelled 列が True のとき race_cancelled コンテキストになること."""
    df = pd.DataFrame({"horse_number": [1, 2], "race_cancelled": [True, True]})
    ctx = build_refund_context_from_race_df(df)
    assert ctx.race_cancelled is True


def test_classify_horse_scratched_for_win_ticket() -> None:
    """取消馬を含む win 券が horse_scratched になること."""
    df = pd.DataFrame({"horse_number": [3, 4], "is_cancelled": [True, False]})
    ctx = build_refund_context_from_race_df(df)
    assert classify_ticket_settlement_outcome(_win_ticket(horse=3), ctx) == "horse_scratched"
    assert classify_ticket_settlement_outcome(_win_ticket(horse=4), ctx) is None
