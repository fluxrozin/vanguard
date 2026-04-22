"""Tests for netkeiba short-title -> grade_cd inference."""

import pytest

from vanguard.analysis.netkeiba_grade_infer import (
    infer_grade_cd_from_netkeiba_title,
    normalize_netkeiba_race_title,
    resolve_grade_cd,
)


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("3歳未勝利", "H"),
        ("３歳未勝利", "H"),
        ("2歳未勝利", "H"),
        ("3歳以上障害未勝利", "H"),
        ("2歳新馬", "L"),
        ("３歳新馬", "L"),
        ("3歳以上1勝クラス", "G"),
        ("4歳以上2勝クラス", "F"),
        ("3歳以上障害OP", "D"),
        ("G1マイルCS", "A"),
        ("G2日経賞", "B"),
        ("G3京都金杯", "C"),
        ("", None),
        (None, None),
        ("皐月賞", None),
    ],
)
def test_infer_grade_cd_from_netkeiba_title(title: str | None, expected: str | None) -> None:
    assert infer_grade_cd_from_netkeiba_title(title) == expected


def test_normalize_nfkc_digits() -> None:
    assert "3勝クラス" in normalize_netkeiba_race_title("３勝クラス")


def test_resolve_prefers_db() -> None:
    assert resolve_grade_cd("H", "3歳新馬") == "H"
    assert resolve_grade_cd(None, "3歳未勝利") == "H"
    assert resolve_grade_cd(" ", "3歳未勝利") == "H"
