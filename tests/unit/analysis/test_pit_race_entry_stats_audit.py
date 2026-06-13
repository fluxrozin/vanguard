"""PiT race_entry_stats 監査ロジックの単体テスト."""

from __future__ import annotations

from vanguard.analysis.pit_race_entry_stats_audit import (
    PIT_AUDIT_EXCEPTION_CODES,
    build_pit_audit_sql,
    build_pit_violation,
    classify_pit_transition,
    finish_starts_expr,
    pit_audit_exception_cd_sql_in,
    summarize_pit_violations,
)


def test_classify_pit_transition_ok() -> None:
    assert classify_pit_transition(10, 10) is None
    assert classify_pit_transition(10, 11) is None


def test_classify_pit_transition_decrease() -> None:
    assert classify_pit_transition(12, 11) == "decrease"


def test_classify_pit_transition_gap_gt_1() -> None:
    assert classify_pit_transition(37, 39) == "gap_gt_1"


def test_build_pit_violation_includes_kind_and_delta() -> None:
    row = build_pit_violation(
        horse_cd="H001",
        race_date="2026-01-01",
        prev_starts=7,
        horse_total_starts=11,
    )
    assert row is not None
    assert row["violation_kind"] == "gap_gt_1"
    assert row["delta"] == 4


def test_summarize_pit_violations() -> None:
    rows = [
        build_pit_violation(
            horse_cd="H001",
            race_date="2026-01-01",
            prev_starts=7,
            horse_total_starts=11,
        ),
        build_pit_violation(
            horse_cd="H002",
            race_date="2026-02-01",
            prev_starts=5,
            horse_total_starts=4,
        ),
    ]
    assert rows[0] is not None
    assert rows[1] is not None
    summary = summarize_pit_violations([rows[0], rows[1]])
    assert summary["gap_gt_1"] == 1
    assert summary["decrease"] == 1
    assert summary["max_delta"] == 4


def test_finish_starts_expr_uses_jra_column() -> None:
    expr = finish_starts_expr(finish_scope="jra")
    assert "horse_finish_jra" in expr
    assert "horse_finish_total" not in expr


def test_build_pit_audit_sql_includes_sample_limit_bind() -> None:
    sql = build_pit_audit_sql(finish_scope="total")
    assert "horse_finish_total" in sql
    assert "%(sample_limit)s" in sql
    assert "exception_cd IN ('0', '4', '5', '6', '7')" in sql


def test_pit_audit_exception_codes_match_etl_followup() -> None:
    assert PIT_AUDIT_EXCEPTION_CODES == ("0", "4", "5", "6", "7")
    assert pit_audit_exception_cd_sql_in() == "('0', '4', '5', '6', '7')"
