"""Phase T T0 Release C holdout 設計の単体テスト."""

from __future__ import annotations

from vanguard.analysis.phase_t_t0_release_c_holdout_design import (
    RELEASE_C_END,
    RELEASE_C_START,
    RELEASE_C_WINDOW_KEY,
    evaluate_seal_readiness,
    verify_release_c_overlaps,
)


def test_evaluate_seal_readiness_design_ok_when_db_pending() -> None:
    """DB 未到着でも歴史母数が十分なら設計 OK とする."""
    verdict, proceed = evaluate_seal_readiness(
        target_race_count=500,
        db_race_count=0,
        historical_median=900.0,
        non_overlap_ok=True,
    )
    assert verdict == "holdout_design_ok_db_pending"
    assert proceed is False


def test_evaluate_seal_readiness_ready_when_db_sufficient() -> None:
    """DB 母数が閾値以上なら封印準備 OK とする."""
    verdict, proceed = evaluate_seal_readiness(
        target_race_count=500,
        db_race_count=600,
        historical_median=900.0,
        non_overlap_ok=True,
    )
    assert verdict == "holdout_ready_for_seal"
    assert proceed is True


def test_verify_overlaps_empty_candidate() -> None:
    """候補 ID が空なら非重複 OK であること."""
    result = verify_release_c_overlaps(candidate_ids=set())
    assert result["non_overlap_ok"] is True


def test_release_c_window_constants() -> None:
    """Release C 窓定数が T0 設計と一致すること."""
    assert RELEASE_C_WINDOW_KEY == "sealed_2026Q3"
    assert RELEASE_C_START == "2026-07-01"
    assert RELEASE_C_END == "2026-09-30"
