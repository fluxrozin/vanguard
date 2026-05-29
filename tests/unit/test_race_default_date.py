"""既定開催日解決のサービス層テスト."""

import datetime

from pytest_mock import MockerFixture

from vanguard.services.race_service import get_default_race_date


def test_get_default_race_date_delegates_to_repository(mocker: MockerFixture) -> None:
    ref = datetime.date(2026, 5, 29)
    expected = datetime.date(2026, 5, 31)
    mock_fetch = mocker.patch(
        "vanguard.services.race_service.fetch_default_race_date",
        return_value=expected,
    )

    result = get_default_race_date(reference_date=ref)

    assert result.race_date == expected
    mock_fetch.assert_called_once_with(ref)


def test_get_default_race_date_uses_today_when_reference_omitted(
    mocker: MockerFixture,
) -> None:
    today = datetime.date(2026, 5, 29)
    mocker.patch(
        "vanguard.services.race_service.datetime.date",
        autospec=True,
        today=lambda: today,
    )
    mock_fetch = mocker.patch(
        "vanguard.services.race_service.fetch_default_race_date",
        return_value=today,
    )

    result = get_default_race_date()

    assert result.race_date == today
    mock_fetch.assert_called_once_with(today)
