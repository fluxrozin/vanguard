"""OTP-E 用: 週次ラベル (``2026w19``) と ISO カレンダー日の対応."""

from __future__ import annotations

import datetime
import re
from collections.abc import Sequence
from dataclasses import dataclass

_WEEK_LABEL_RE = re.compile(r"^(?P<year>\d{4})w(?P<week>\d{2})$")


@dataclass(frozen=True, slots=True)
class IsoWeekRange:
    """ISO 週の inclusive 日付範囲 (月曜始まり)."""

    week_label: str
    iso_year: int
    iso_week: int
    week_start: datetime.date
    week_end: datetime.date


def parse_week_label(week_label: str) -> IsoWeekRange:
    """``2026w19`` 形式の週ラベルを ISO 週の日付範囲へ解釈する.

    正本は ``artifacts/monitoring/mvp_weekly/{week_label}.json`` の
    ``traceability.target_week`` と一致する (``date.fromisocalendar``)。
    """
    text = week_label.strip()
    match = _WEEK_LABEL_RE.match(text)
    if match is None:
        msg = f"週ラベル形式が不正である: {week_label!r} (例: 2026w19)"
        raise ValueError(msg)
    year = int(match.group("year"))
    week = int(match.group("week"))
    if week < 1 or week > 53:
        msg = f"ISO 週番号が範囲外である: {week}"
        raise ValueError(msg)
    week_start = datetime.date.fromisocalendar(year, week, 1)
    week_end = datetime.date.fromisocalendar(year, week, 7)
    return IsoWeekRange(
        week_label=text,
        iso_year=year,
        iso_week=week,
        week_start=week_start,
        week_end=week_end,
    )


def union_week_ranges(week_labels: Sequence[str]) -> tuple[datetime.date, datetime.date]:
    """複数週ラベルの inclusive 結合範囲 (最小 week_start .. 最大 week_end)."""
    if not week_labels:
        msg = "week_labels が空である"
        raise ValueError(msg)
    ranges = [parse_week_label(label) for label in week_labels]
    return min(r.week_start for r in ranges), max(r.week_end for r in ranges)
