"""レース条件行ラベルの単体テスト."""

import pytest

from vanguard.services.race_condition_label import build_race_condition_line


def test_build_condition_line_open_international_filly() -> None:
    """重賞相当の条件行を組み立てられること."""
    line = build_race_condition_line(
        race_type_cd="12",
        qualification_cd="N21",
        weight_class_cd="3",
        eligibility_codes=["999", "000", "000", "000", "000"],
        eligibility_name=None,
    )
    assert line == "サラ系3歳 オープン (国際) 牝(指) 馬齢"


def test_build_condition_line_maiden() -> None:
    """未勝利戦の条件行を組み立てられること."""
    line = build_race_condition_line(
        race_type_cd="13",
        qualification_cd="000",
        weight_class_cd="3",
        eligibility_codes=["703", "000", "000", "000", "000"],
        eligibility_name=None,
    )
    assert line == "サラ系3歳上 未勝利 馬齢"


def test_build_condition_line_falls_back_to_eligibility_name() -> None:
    """コードから組み立てられないとき eligibility_name を使うこと."""
    line = build_race_condition_line(
        race_type_cd=None,
        qualification_cd=None,
        weight_class_cd=None,
        eligibility_codes=None,
        eligibility_name="3歳以上障害未勝利",
    )
    assert line == "3歳以上障害未勝利"


def test_build_condition_line_empty() -> None:
    """条件データが無いとき空文字を返すこと."""
    assert (
        build_race_condition_line(
            race_type_cd=None,
            qualification_cd=None,
            weight_class_cd=None,
            eligibility_codes=None,
            eligibility_name=None,
        )
        == ""
    )


@pytest.mark.parametrize(
    ("qualification_cd", "expected_fragment"),
    [
        ("020", "牝"),
        ("A20", "(混合) 牝"),
        ("N00", "(国際)"),
    ],
)
def test_qualification_fragments(qualification_cd: str, expected_fragment: str) -> None:
    """競走記号の主要パターンが含まれること."""
    line = build_race_condition_line(
        race_type_cd="12",
        qualification_cd=qualification_cd,
        weight_class_cd=None,
        eligibility_codes=["999"],
        eligibility_name=None,
    )
    assert expected_fragment in line
