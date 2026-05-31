"""race_service — 自動予測向けヘルパーの単体テスト."""

from __future__ import annotations

import datetime

from pytest_mock import MockerFixture

from vanguard.services import race_service


def test_compute_minutes_before_start_invalid_time() -> None:
    """不正な start_time は None."""
    assert race_service.compute_minutes_before_start(race_date=datetime.date(2026, 5, 29), start_time="") is None
    assert race_service.compute_minutes_before_start(race_date=datetime.date(2026, 5, 29), start_time="99:00") is None


def test_compute_minutes_before_start_with_fixed_now(mocker: MockerFixture) -> None:
    """固定 now から発走までの分数を算出できること."""
    jst = datetime.timezone(datetime.timedelta(hours=9))
    fixed_now = datetime.datetime(2026, 5, 29, 14, 0, tzinfo=jst)
    mocker.patch.object(race_service.datetime, "datetime", wraps=datetime.datetime)
    mocker.patch.object(race_service.datetime.datetime, "now", return_value=fixed_now)

    minutes = race_service.compute_minutes_before_start(
        race_date=datetime.date(2026, 5, 29),
        start_time="14:30",
    )
    assert minutes == 30


def test_is_t6_odds_ready_below_threshold(mocker: MockerFixture) -> None:
    """t6 カバレッジが閾値未満なら ready=False."""
    mocker.patch(
        "vanguard.services.race_service.fetch_race_entry_odds_anomaly",
        return_value=[
            {"odds_anomaly": {"snapshots": {"t6": 3.5}}},
            {"odds_anomaly": {"snapshots": {"t6": 0}}},
        ],
    )
    ready, ratio = race_service.is_t6_odds_ready(race_id="r1", starter_count=4, coverage_ratio=0.8)
    assert ready is False
    assert ratio == 0.25


def test_is_t6_odds_ready_meets_threshold(mocker: MockerFixture) -> None:
    """t6 カバレッジが閾値以上なら ready=True."""
    mocker.patch(
        "vanguard.services.race_service.fetch_race_entry_odds_anomaly",
        return_value=[
            {"odds_anomaly": {"snapshots": {"t6": 3.5}}},
            {"odds_anomaly": {"snapshots": {"t6": 4.0}}},
            {"odds_anomaly": {"snapshots": {"t6": 5.0}}},
            {"odds_anomaly": {"snapshots": {"t6": 6.0}}},
        ],
    )
    ready, ratio = race_service.is_t6_odds_ready(race_id="r1", starter_count=4, coverage_ratio=0.8)
    assert ready is True
    assert ratio == 1.0


def test_is_t6_odds_ready_falls_back_to_history(mocker: MockerFixture) -> None:
    """odds_anomaly.t6 が無くても odds_win_history が閾値以上なら ready=True."""
    mocker.patch(
        "vanguard.services.race_service.fetch_race_entry_odds_anomaly",
        return_value=[
            {"odds_anomaly": {"snapshots": {}}},
            {"odds_anomaly": {"snapshots": {}}},
            {"odds_anomaly": {"snapshots": {}}},
            {"odds_anomaly": {"snapshots": {}}},
        ],
    )
    mocker.patch(
        "vanguard.services.race_service.fetch_race_pre_race_win_odds_from_history",
        return_value=[
            {"horse_number": 1, "odds_value": 3.5, "announcement_timestamp": None, "minutes_before_start": 20},
            {"horse_number": 2, "odds_value": 4.0, "announcement_timestamp": None, "minutes_before_start": 20},
            {"horse_number": 3, "odds_value": 5.0, "announcement_timestamp": None, "minutes_before_start": 20},
            {"horse_number": 4, "odds_value": 6.0, "announcement_timestamp": None, "minutes_before_start": 20},
        ],
    )
    ready, ratio = race_service.is_t6_odds_ready(race_id="r1", starter_count=4, coverage_ratio=0.8)
    assert ready is True
    assert ratio == 1.0
