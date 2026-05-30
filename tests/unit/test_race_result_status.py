"""race_result_status のユニットテスト."""

from __future__ import annotations

from pytest_mock import MockerFixture

from vanguard.services.race_result_status import (
    compute_result_confirmed,
    compute_result_confirmed_for_races,
    is_data_division_result_confirmed,
)


def test_is_data_division_result_confirmed() -> None:
    """data_division 3-7 のみ true であること."""
    assert is_data_division_result_confirmed("3") is True
    assert is_data_division_result_confirmed("7") is True
    assert is_data_division_result_confirmed("2") is False
    assert is_data_division_result_confirmed(None) is False


def test_compute_result_confirmed_by_payouts() -> None:
    """div=2 でも払戻フラグがあれば true であること."""
    assert (
        compute_result_confirmed(
            race_id="202605310501",
            data_division="2",
            has_finish_position=False,
            has_payouts=True,
        )
        is True
    )


def test_compute_result_confirmed_by_finish_position() -> None:
    """着順があれば div=2 でも true であること."""
    assert (
        compute_result_confirmed(
            race_id="202605310501",
            data_division="2",
            has_finish_position=True,
            has_payouts=False,
        )
        is True
    )


def test_compute_result_confirmed_for_races_batch(mocker: MockerFixture) -> None:
    """一覧向けバッチ判定が race_id ごとに返ること."""
    mocker.patch(
        "vanguard.services.race_result_status.fetch_race_ids_with_payouts",
        return_value=frozenset({"202605310501"}),
    )
    mocker.patch(
        "vanguard.services.race_result_status.fetch_race_ids_with_finish_positions",
        return_value=frozenset({"202605310502"}),
    )
    result = compute_result_confirmed_for_races(
        [
            ("202605310501", "2"),
            ("202605310502", "2"),
            ("202605310503", "1"),
        ],
    )
    assert result["202605310501"] is True
    assert result["202605310502"] is True
    assert result["202605310503"] is False
