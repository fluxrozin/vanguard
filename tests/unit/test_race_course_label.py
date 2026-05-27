"""レースコース表示ラベル(回り・幅)の単体テスト."""

import pytest

from vanguard.services.race_service import (
    _build_course_label,
    _resolve_course_width,
    _resolve_track_rotation,
)


@pytest.mark.parametrize(
    ("track_cd", "expected"),
    [
        ("11", "左"),
        ("17", "右"),
        ("24", "右"),
        ("10", "直"),
        ("29", "直"),
        ("53", "左"),
        ("51", ""),
        ("", ""),
        ("xx", ""),
    ],
)
def test_resolve_track_rotation(track_cd: str, expected: str) -> None:
    """track_cd から左/右/直を判定できること."""
    assert _resolve_track_rotation(track_cd) == expected


@pytest.mark.parametrize(
    ("course_type_cd", "expected"),
    [
        ("B ", "B"),
        ("A", "A"),
        ("  ", ""),
        (None, ""),
    ],
)
def test_resolve_course_width(course_type_cd: str | None, expected: str) -> None:
    """course_type_cd からコース幅 A-E を抽出できること."""
    assert _resolve_course_width(course_type_cd) == expected


@pytest.mark.parametrize(
    ("track_cd", "course_type_cd", "expected"),
    [
        ("17", "B ", "(右 B)"),
        ("11", None, "(左)"),
        ("10", None, "(直)"),
        ("51", "C", "(C)"),
        ("99", None, ""),
    ],
)
def test_build_course_label(track_cd: str, course_type_cd: str | None, expected: str) -> None:
    """コース括弧表記を組み立てられること."""
    assert _build_course_label(track_cd, course_type_cd) == expected
