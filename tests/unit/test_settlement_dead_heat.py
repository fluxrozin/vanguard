"""同着デッドヒート決済のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.data_loader import _merge_place_payouts, _merge_win_payouts
from vanguard.analysis.single_race_backtest_settlement import try_settle_tickets_with_predictions_csv
from vanguard.models.prediction import PredictionTicket


def _base_race_df(*, horse_numbers: list[int]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["202401010101"] * len(horse_numbers),
            "horse_number": horse_numbers,
        }
    )


def test_merge_win_payouts_dead_heat_assigns_each_winner() -> None:
    """同着 2 頭の単勝払戻が各馬行へ結合されること."""
    df = _base_race_df(horse_numbers=[1, 3, 5, 7, 9])
    win_payouts = pd.DataFrame(
        {
            "race_id": ["202401010101", "202401010101"],
            "horse_numbers": [[3], [7]],
            "payout_amount": [380, 420],
        }
    )
    merged = _merge_win_payouts(df, win_payouts)
    by_horse = merged.set_index("horse_number")["win_payout"].astype(int).to_dict()
    assert by_horse[3] == 380
    assert by_horse[7] == 420
    assert by_horse[1] == 0
    assert len(merged) == 5


def test_merge_place_payouts_sums_duplicate_rows_for_same_horse() -> None:
    """複勝払戻の同一馬重複行は合算されること. 同着按分の DB 表現."""
    df = _base_race_df(horse_numbers=[3, 5, 7])
    place_payouts = pd.DataFrame(
        {
            "race_id": ["202401010101", "202401010101"],
            "horse_numbers": [[3], [3]],
            "payout_amount": [110, 90],
        }
    )
    merged = _merge_place_payouts(df, place_payouts)
    assert int(merged.loc[merged["horse_number"] == 3, "place_payout"].iloc[0]) == 200
    assert int(merged.loc[merged["horse_number"] == 5, "place_payout"].iloc[0]) == 0


def test_dead_heat_win_settlement_two_target_win_rows() -> None:
    """同着 2 頭 1 着: target_win 2 行・単勝チケット 2 枚の払戻が整合すること."""
    race_df = pd.DataFrame(
        {
            "horse_number": [3, 5, 7],
            "target_win": [1, 0, 1],
            "win_payout": [380, 0, 420],
            "place_payout": [150, 80, 160],
        }
    )
    assert int(race_df["target_win"].sum()) == 2
    tickets = [
        PredictionTicket(
            race_id="202401010101",
            horse_number=3,
            horse_name="a",
            bet_type="win",
            confidence=0.2,
            expected_return_index=1.5,
            recommended_bet_unit=100,
            reason="test",
        ),
        PredictionTicket(
            race_id="202401010101",
            horse_number=7,
            horse_name="c",
            bet_type="win",
            confidence=0.2,
            expected_return_index=1.4,
            recommended_bet_unit=100,
            reason="test",
        ),
    ]
    summary, skip = try_settle_tickets_with_predictions_csv(
        race_id="202401010101",
        race_df=race_df,
        tickets=tickets,
    )
    assert skip is None
    assert summary is not None
    assert summary.n_hits == 2
    assert summary.total_stake_jpy == 200
    assert summary.total_return_jpy == 800
    assert summary.total_profit_jpy == 600


def test_dead_heat_place_settlement_both_placers_hit() -> None:
    """同着 1 着 2 頭でも複勝は各馬行の place_payout で個別決済されること."""
    race_df = pd.DataFrame(
        {
            "horse_number": [3, 5, 7],
            "target_win": [1, 0, 1],
            "win_payout": [380, 0, 420],
            "place_payout": [150, 80, 160],
        }
    )
    tickets = [
        PredictionTicket(
            race_id="202401010101",
            horse_number=3,
            horse_name="a",
            bet_type="show",
            confidence=0.2,
            expected_return_index=1.1,
            recommended_bet_unit=100,
            reason="test",
        ),
        PredictionTicket(
            race_id="202401010101",
            horse_number=7,
            horse_name="c",
            bet_type="show",
            confidence=0.2,
            expected_return_index=1.1,
            recommended_bet_unit=100,
            reason="test",
        ),
    ]
    summary, skip = try_settle_tickets_with_predictions_csv(
        race_id="202401010101",
        race_df=race_df,
        tickets=tickets,
    )
    assert skip is None
    assert summary is not None
    assert summary.n_hits == 2
    assert summary.total_return_jpy == 310
    assert summary.total_profit_jpy == 110
