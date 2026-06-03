"""single_race_backtest_settlement のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.single_race_backtest_settlement import (
    load_payout_supplement_csv,
    normalize_horse_numbers_for_settlement_csv,
    payout_rows_from_predictions_race_dataframe,
    try_settle_tickets_with_predictions_csv,
)
from vanguard.models.prediction import PredictionTicket


def test_payout_rows_from_predictions_race_dataframe_builds_win_place() -> None:
    df = pd.DataFrame(
        {
            "horse_number": [3, 7],
            "win_payout": [0, 450],
            "place_payout": [180, 0],
        }
    )
    rows = payout_rows_from_predictions_race_dataframe(race_id="202401010101", race_df=df)
    assert len(rows) == 2
    assert rows[0]["payout_type"] == "place"
    assert rows[0]["horse_numbers"] == "3"
    assert rows[0]["payout_amount"] == 180
    assert rows[1]["payout_type"] == "win"
    assert rows[1]["horse_numbers"] == "7"
    assert rows[1]["payout_amount"] == 450


def test_try_settle_win_ticket_hit() -> None:
    df = pd.DataFrame(
        {
            "horse_number": [1, 2],
            "win_payout": [0, 500],
            "place_payout": [0, 0],
        }
    )
    tickets = [
        PredictionTicket(
            race_id="r1",
            horse_number=2,
            horse_name="b",
            bet_type="win",
            confidence=0.2,
            expected_return_index=1.5,
            recommended_bet_unit=100,
            reason="test",
        )
    ]
    summary, skip = try_settle_tickets_with_predictions_csv(race_id="r1", race_df=df, tickets=tickets)
    assert skip is None
    assert summary is not None
    assert summary.total_stake_jpy == 100
    assert summary.total_return_jpy == 500
    assert summary.total_profit_jpy == 400
    assert summary.n_hits == 1


def test_try_settle_wide_fails_without_supplement() -> None:
    df = pd.DataFrame({"horse_number": [1], "win_payout": [100], "place_payout": [0]})
    tickets = [
        PredictionTicket(
            race_id="r1",
            horse_number=1,
            horse_name="a",
            horse_number_2=2,
            horse_name_2="b",
            bet_type="wide",
            confidence=0.1,
            expected_return_index=1.2,
            recommended_bet_unit=100,
            reason="test",
        )
    ]
    summary, skip = try_settle_tickets_with_predictions_csv(race_id="r1", race_df=df, tickets=tickets)
    assert summary is None
    assert skip == "skipped_missing_wide_payout_rows"


def test_try_settle_wide_with_supplement_hit(tmp_path) -> None:
    sup_path = tmp_path / "payouts.csv"
    sup_path.write_text(
        "race_id,payout_type,horse_numbers,payout_amount\nr1,wide,1-2,888\n",
        encoding="utf-8",
    )
    supplement = load_payout_supplement_csv(sup_path)
    df = pd.DataFrame({"horse_number": [1], "win_payout": [0], "place_payout": [0]})
    tickets = [
        PredictionTicket(
            race_id="r1",
            horse_number=1,
            horse_name="a",
            horse_number_2=2,
            horse_name_2="b",
            bet_type="wide",
            confidence=0.1,
            expected_return_index=1.2,
            recommended_bet_unit=100,
            reason="test",
        )
    ]
    summary, skip = try_settle_tickets_with_predictions_csv(
        race_id="r1",
        race_df=df,
        tickets=tickets,
        supplement_payout_rows=supplement,
    )
    assert skip is None
    assert summary is not None
    assert summary.n_hits == 1
    assert summary.total_return_jpy == 888


def test_try_settle_race_cancelled_zero_profit() -> None:
    """レース取消時は stake 返還・profit=0 となること."""
    df = pd.DataFrame(
        {
            "horse_number": [2],
            "win_payout": [500],
            "place_payout": [0],
            "race_cancelled": [True],
        }
    )
    tickets = [
        PredictionTicket(
            race_id="r1",
            horse_number=2,
            horse_name="b",
            bet_type="win",
            confidence=0.2,
            expected_return_index=1.5,
            recommended_bet_unit=100,
            reason="test",
        )
    ]
    summary, skip = try_settle_tickets_with_predictions_csv(race_id="r1", race_df=df, tickets=tickets)
    assert skip is None
    assert summary is not None
    assert summary.total_stake_jpy == 100
    assert summary.total_return_jpy == 100
    assert summary.total_profit_jpy == 0
    assert summary.n_race_cancelled == 1
    assert summary.n_hits == 0


def test_normalize_horse_numbers_for_settlement_csv() -> None:
    assert normalize_horse_numbers_for_settlement_csv(None) == ""
    assert normalize_horse_numbers_for_settlement_csv("3-5") == "3-5"
    assert normalize_horse_numbers_for_settlement_csv([1, 2, 3]) == "1-2-3"


def test_load_payout_supplement_csv_parses_rows(tmp_path) -> None:
    p = tmp_path / "s.csv"
    p.write_text(
        "race_id,payout_type,horse_numbers,payout_amount\nx,quinella,3-5,1200\n",
        encoding="utf-8",
    )
    rows = load_payout_supplement_csv(p)
    assert len(rows) == 1
    assert rows[0]["race_id"] == "x"
    assert rows[0]["payout_type"] == "quinella"
    assert rows[0]["horse_numbers"] == "3-5"
    assert rows[0]["payout_amount"] == 1200
