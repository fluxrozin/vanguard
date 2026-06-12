"""race_entry_stats PiT 監査の純粋ロジック (M-9 · PR-P2-8)."""

from __future__ import annotations

from typing import Literal, TypedDict

PitViolationKind = Literal["decrease", "gap_gt_1"]


class PitTransitionViolation(TypedDict):
    horse_cd: str
    race_date: str
    prev_starts: int
    horse_total_starts: int
    violation_kind: PitViolationKind
    delta: int


class PitViolationSummary(TypedDict):
    decrease: int
    gap_gt_1: int
    max_delta: int


def classify_pit_transition(prev: int, current: int) -> PitViolationKind | None:
    """隣接走の horse_total_starts 遷移が PiT 単調性 (+1 以内) に違反するか."""
    if current < prev:
        return "decrease"
    if current - prev > 1:
        return "gap_gt_1"
    return None


def build_pit_violation(
    *,
    horse_cd: str,
    race_date: str,
    prev_starts: int,
    horse_total_starts: int,
) -> PitTransitionViolation | None:
    """違反行を構築する。違反が無ければ None."""
    kind = classify_pit_transition(prev_starts, horse_total_starts)
    if kind is None:
        return None
    return PitTransitionViolation(
        horse_cd=horse_cd,
        race_date=race_date,
        prev_starts=prev_starts,
        horse_total_starts=horse_total_starts,
        violation_kind=kind,
        delta=horse_total_starts - prev_starts,
    )


def summarize_pit_violations(violations: list[PitTransitionViolation]) -> PitViolationSummary:
    """違反種別の件数と最大ジャンプ幅を集計する."""
    decrease = 0
    gap_gt_1 = 0
    max_delta = 0
    for row in violations:
        kind = row["violation_kind"]
        delta = row["delta"]
        if kind == "decrease":
            decrease += 1
        else:
            gap_gt_1 += 1
        max_delta = max(max_delta, abs(delta))
    return PitViolationSummary(decrease=decrease, gap_gt_1=gap_gt_1, max_delta=max_delta)
