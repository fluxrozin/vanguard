"""出馬表 entry_marks 導出の単体テスト."""

from vanguard.models.prediction import PredictionTicket
from vanguard.services.prediction_service import _build_entry_marks_from_candidates


def _win_ticket(
    *,
    horse_number: int,
    expected_return_index: float,
    horse_name: str = "Test",
) -> PredictionTicket:
    return PredictionTicket(
        race_id="202605010101",
        horse_number=horse_number,
        horse_name=horse_name,
        bet_type="win",
        confidence=0.5,
        expected_return_index=expected_return_index,
        recommended_bet_unit=100,
    )


def test_build_entry_marks_honmei_tie_breaks_by_lower_horse_number() -> None:
    """同一 ERI のとき horse_number 昇順で ◎ を 1 頭に決定すること."""
    executable = [
        _win_ticket(horse_number=5, expected_return_index=1.20),
        _win_ticket(horse_number=2, expected_return_index=1.20),
        _win_ticket(horse_number=8, expected_return_index=1.15),
    ]
    marks = _build_entry_marks_from_candidates(
        executable_candidates=executable,
        reference_candidates=[],
    )
    assert marks == {2: "honmei", 5: "aite", 8: "aite"}


def test_build_entry_marks_uses_max_eri_per_horse_for_win() -> None:
    """同一馬番に複数 win 候補がある場合は max ERI を代表値とすること."""
    executable = [
        _win_ticket(horse_number=3, expected_return_index=1.05),
        _win_ticket(horse_number=3, expected_return_index=1.25),
        _win_ticket(horse_number=7, expected_return_index=1.10),
    ]
    marks = _build_entry_marks_from_candidates(
        executable_candidates=executable,
        reference_candidates=[],
    )
    assert marks == {3: "honmei", 7: "aite"}


def test_build_entry_marks_sankou_for_reference_only_horses() -> None:
    """reference のみに含まれる win 馬を △ とすること."""
    executable = [_win_ticket(horse_number=1, expected_return_index=1.30)]
    reference = [
        _win_ticket(horse_number=4, expected_return_index=0.95),
        _win_ticket(horse_number=6, expected_return_index=0.90),
    ]
    marks = _build_entry_marks_from_candidates(
        executable_candidates=executable,
        reference_candidates=reference,
    )
    assert marks == {1: "honmei", 4: "sankou", 6: "sankou"}


def test_build_entry_marks_executable_takes_precedence_over_reference() -> None:
    """executable と reference の両方に現れる馬は ◎/○ 側に分類すること."""
    executable = [_win_ticket(horse_number=2, expected_return_index=1.10)]
    reference = [_win_ticket(horse_number=2, expected_return_index=0.80)]
    marks = _build_entry_marks_from_candidates(
        executable_candidates=executable,
        reference_candidates=reference,
    )
    assert marks == {2: "honmei"}


def test_build_entry_marks_ignores_non_win_tickets() -> None:
    """複式券は印導出に使わないこと."""
    executable = [
        PredictionTicket(
            race_id="202605010101",
            horse_number=1,
            horse_name="A",
            horse_number_2=2,
            bet_type="quinella",
            confidence=0.5,
            expected_return_index=1.50,
            recommended_bet_unit=100,
        ),
        _win_ticket(horse_number=3, expected_return_index=1.20),
    ]
    reference = [
        PredictionTicket(
            race_id="202605010101",
            horse_number=4,
            horse_name="D",
            horse_number_2=5,
            bet_type="wide",
            confidence=0.4,
            expected_return_index=0.95,
            recommended_bet_unit=100,
        ),
        _win_ticket(horse_number=6, expected_return_index=0.85),
    ]
    marks = _build_entry_marks_from_candidates(
        executable_candidates=executable,
        reference_candidates=reference,
    )
    assert marks == {3: "honmei", 6: "sankou"}


def test_build_entry_marks_empty_candidates_returns_empty_dict() -> None:
    """候補が空のとき entry_marks も空 dict であること."""
    marks = _build_entry_marks_from_candidates(
        executable_candidates=[],
        reference_candidates=[],
    )
    assert marks == {}
