"""inventory_loader_reference / loader_merged_column_sets の軽量検証."""

from pathlib import Path

from vanguard.analysis.inventory_loader_reference import (
    inventory_column_match_in_loader,
    load_data_loader_source,
    race_entry_stats_column_referenced_in_loader_sql,
)
from vanguard.analysis.loader_merged_column_sets import ENTRY_STATS_LOADER_OUTPUT_COLUMNS


def test_entry_stats_loader_output_has_core_rates() -> None:
    assert "horse_win_rate" in ENTRY_STATS_LOADER_OUTPUT_COLUMNS
    assert "jockey_course_win_rate" in ENTRY_STATS_LOADER_OUTPUT_COLUMNS


def test_race_entry_stats_horse_finish_total_referenced_in_data_loader() -> None:
    root = Path(__file__).resolve().parents[2]
    src = load_data_loader_source(root)
    assert race_entry_stats_column_referenced_in_loader_sql("horse_finish_total", loader_source=src)


def test_race_entry_stats_fake_column_not_referenced() -> None:
    root = Path(__file__).resolve().parents[2]
    src = load_data_loader_source(root)
    assert not race_entry_stats_column_referenced_in_loader_sql("zzzz_nonexistent_column_xyz", loader_source=src)


def test_race_entries_column_referenced_via_re_alias() -> None:
    root = Path(__file__).resolve().parents[2]
    src = load_data_loader_source(root)
    matched, detail = inventory_column_match_in_loader("race_entries", "race_id", loader_source=src)
    assert matched
    assert detail == "alias:re"


def test_courses_column_in_sql_const_block() -> None:
    root = Path(__file__).resolve().parents[2]
    src = load_data_loader_source(root)
    matched, detail = inventory_column_match_in_loader("courses", "straight_distance", loader_source=src)
    assert matched
    assert detail.startswith("sql_const:")


def test_payouts_payout_amount_in_sql_const() -> None:
    root = Path(__file__).resolve().parents[2]
    src = load_data_loader_source(root)
    matched, detail = inventory_column_match_in_loader("payouts", "payout_amount", loader_source=src)
    assert matched
    assert detail.startswith("sql_const:")


def test_race_entries_bare_column_in_previous_races_subquery() -> None:
    """target サブクエリ内の未修飾 race_entries 列が照合される (re エイリアス無しの合成 SQL)."""
    src = '''
_SQL_PREVIOUS_RACES = """
SELECT 1
FROM v_horse_previous_races vhp
JOIN (
    SELECT DISTINCT horse_cd, race_date
    FROM race_entries
    WHERE data_division = '7'
      AND is_cancelled = false
      AND exception_cd = '0'
) target
  ON vhp.horse_cd = target.horse_cd
"""
'''
    matched, detail = inventory_column_match_in_loader("race_entries", "data_division", loader_source=src)
    assert matched
    assert detail == "bare_subquery:_SQL_PREVIOUS_RACES"
