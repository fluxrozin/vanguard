"""race_feature_gap_diagnosis_from_aggregate のユニットテスト."""

from __future__ import annotations

from vanguard.repositories.race_repository import race_feature_gap_diagnosis_from_aggregate


def test_races_row_missing() -> None:
    """races に行が無い場合は races_row_missing とする."""
    d = race_feature_gap_diagnosis_from_aggregate(
        n_races=0,
        n_entries=0,
        n_eligible=0,
        n_active_any_div=0,
        n_cancelled=0,
        picked_division="7",
        divisions_present=None,
    )
    assert d.detail_code == "races_row_missing"


def test_race_entries_empty_when_race_exists() -> None:
    """races はあるが race_entries が空の場合."""
    d = race_feature_gap_diagnosis_from_aggregate(
        n_races=1,
        n_entries=0,
        n_eligible=0,
        n_active_any_div=0,
        n_cancelled=0,
        picked_division="7",
        divisions_present=None,
    )
    assert d.detail_code == "race_entries_empty"


def test_data_division_mismatch() -> None:
    """取消・例外を除く出走はあるが参照区分に無い場合."""
    d = race_feature_gap_diagnosis_from_aggregate(
        n_races=1,
        n_entries=8,
        n_eligible=0,
        n_active_any_div=5,
        n_cancelled=0,
        picked_division="7",
        divisions_present="2, 4",
    )
    assert d.detail_code == "data_division_mismatch"
    assert "7" in d.detail_message
    assert "2, 4" in d.detail_message


def test_all_entries_cancelled() -> None:
    """全頭取消の場合."""
    d = race_feature_gap_diagnosis_from_aggregate(
        n_races=1,
        n_entries=6,
        n_eligible=0,
        n_active_any_div=0,
        n_cancelled=6,
        picked_division="7",
        divisions_present="7",
    )
    assert d.detail_code == "all_entries_cancelled"


def test_entries_excluded_by_exception() -> None:
    """取消以外で全頭対象外の場合."""
    d = race_feature_gap_diagnosis_from_aggregate(
        n_races=1,
        n_entries=4,
        n_eligible=0,
        n_active_any_div=0,
        n_cancelled=1,
        picked_division="7",
        divisions_present="7",
    )
    assert d.detail_code == "entries_excluded_by_exception_or_filter"
