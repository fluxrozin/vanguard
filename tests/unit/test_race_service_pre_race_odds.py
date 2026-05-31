"""race_service の pre-race 単勝オッズ取得のユニットテスト."""

import datetime

from pytest_mock import MockerFixture

from vanguard.repositories.race_repository import RacePreRaceWinOddsRow
from vanguard.services import race_service


def test_get_race_pre_race_win_odds_for_prediction_maps_rows(mocker: MockerFixture) -> None:
    """repository 行を馬番別オッズと参照分数に変換できること."""
    rows: list[RacePreRaceWinOddsRow] = [
        {
            "horse_number": 1,
            "odds_value": 6.2,
            "announcement_timestamp": datetime.datetime(2026, 5, 31, 9, 19, tzinfo=datetime.UTC),
            "minutes_before_start": 36,
        },
        {
            "horse_number": 2,
            "odds_value": 4.7,
            "announcement_timestamp": datetime.datetime(2026, 5, 31, 9, 25, tzinfo=datetime.UTC),
            "minutes_before_start": 30,
        },
    ]
    mocker.patch(
        "vanguard.services.race_service.fetch_race_pre_race_win_odds_from_history",
        return_value=rows,
    )

    odds_by_horse, applied_minutes_before, returned_rows = race_service.get_race_pre_race_win_odds_for_prediction(
        "202605310801"
    )

    assert odds_by_horse == {1: 6.2, 2: 4.7}
    assert applied_minutes_before == 30
    assert returned_rows == rows


def test_get_race_pre_race_win_odds_for_prediction_uses_zero_minutes_before_start(mocker: MockerFixture) -> None:
    """minutes_before_start が 0 のみでも参照分数 0 を返すこと (computed へのフォールバック不要)."""
    rows: list[RacePreRaceWinOddsRow] = [
        {
            "horse_number": 1,
            "odds_value": 6.2,
            "announcement_timestamp": datetime.datetime(2026, 5, 31, 10, 0, tzinfo=datetime.UTC),
            "minutes_before_start": 0,
        },
        {
            "horse_number": 2,
            "odds_value": 4.7,
            "announcement_timestamp": datetime.datetime(2026, 5, 31, 10, 0, tzinfo=datetime.UTC),
            "minutes_before_start": 0,
        },
    ]
    mocker.patch(
        "vanguard.services.race_service.fetch_race_pre_race_win_odds_from_history",
        return_value=rows,
    )

    odds_by_horse, applied_minutes_before, returned_rows = race_service.get_race_pre_race_win_odds_for_prediction(
        "202605310801"
    )

    assert odds_by_horse == {1: 6.2, 2: 4.7}
    assert applied_minutes_before == 0
    assert returned_rows == rows


def test_get_race_pre_race_win_odds_for_prediction_returns_empty_when_no_rows(mocker: MockerFixture) -> None:
    """history が空のとき空 dict と None を返すこと."""
    mocker.patch(
        "vanguard.services.race_service.fetch_race_pre_race_win_odds_from_history",
        return_value=[],
    )

    odds_by_horse, applied_minutes_before, returned_rows = race_service.get_race_pre_race_win_odds_for_prediction(
        "202605310801"
    )

    assert odds_by_horse == {}
    assert applied_minutes_before is None
    assert returned_rows == []
