"""OTP-E 週次カレンダーの単体テスト."""

from __future__ import annotations

import datetime

import pytest

from vanguard.analysis.otp_e_week_calendar import parse_week_label, union_week_ranges


def test_parse_week_label_w19_w21() -> None:
    w19 = parse_week_label("2026w19")
    assert w19.week_start == datetime.date(2026, 5, 4)
    assert w19.week_end == datetime.date(2026, 5, 10)
    w21 = parse_week_label("2026w21")
    assert w21.week_start == datetime.date(2026, 5, 18)
    assert w21.week_end == datetime.date(2026, 5, 24)


def test_union_week_ranges_w19_w21() -> None:
    start, end = union_week_ranges(["2026w19", "2026w20", "2026w21"])
    assert start == datetime.date(2026, 5, 4)
    assert end == datetime.date(2026, 5, 24)


def test_parse_week_label_invalid() -> None:
    with pytest.raises(ValueError, match="週ラベル形式が不正"):
        parse_week_label("invalid")
