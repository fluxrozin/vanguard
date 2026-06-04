"""Phase R0 新 holdout 封印判定の単体テスト."""

from __future__ import annotations

from vanguard.analysis.phase_r0_new_holdout_seal import evaluate_r0_seal


def test_r0_seal_ok_when_count_settlement_and_overlap_pass() -> None:
    verdict, proceed = evaluate_r0_seal(
        holdout_race_count=600,
        settlement_coverage_pct=100.0,
        non_overlap_ok=True,
        june_oof_pending=True,
    )
    assert verdict == "holdout_sealed_ok"
    assert proceed is True


def test_r0_seal_ng_when_race_count_below_threshold() -> None:
    verdict, proceed = evaluate_r0_seal(
        holdout_race_count=400,
        settlement_coverage_pct=100.0,
        non_overlap_ok=True,
        june_oof_pending=False,
    )
    assert verdict == "holdout_race_count_ng"
    assert proceed is False


def test_r0_seal_ng_when_overlap_with_q1() -> None:
    verdict, proceed = evaluate_r0_seal(
        holdout_race_count=600,
        settlement_coverage_pct=100.0,
        non_overlap_ok=False,
        june_oof_pending=False,
    )
    assert verdict == "holdout_overlap_ng"
    assert proceed is False


def test_r0_seal_ng_when_settlement_incomplete() -> None:
    verdict, proceed = evaluate_r0_seal(
        holdout_race_count=600,
        settlement_coverage_pct=48.0,
        non_overlap_ok=True,
        june_oof_pending=False,
    )
    assert verdict == "holdout_settlement_ng"
    assert proceed is False
