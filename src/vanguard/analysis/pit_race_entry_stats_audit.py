"""race_entry_stats PiT 監査の純粋ロジック (M-9 · PR-P2-8)."""

from __future__ import annotations

from typing import Literal, TypedDict

PitViolationKind = Literal["decrease", "gap_gt_1"]
FinishScope = Literal["total", "jra"]

# CK 累計と整合する監査対象: レース前離脱 (1-3) のみ除外。中止・失格等 (4-7) は含む。
# 正本: upstream ETL 22 件 follow-up (2026-06-13) · docs_jvstable/database/views.md
PIT_AUDIT_EXCEPTION_CODES: tuple[str, ...] = ("0", "4", "5", "6", "7")

FINISH_JSON_COLUMN: dict[FinishScope, str] = {
    "total": "horse_finish_total",
    "jra": "horse_finish_jra",
}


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


def finish_starts_expr(*, finish_scope: FinishScope) -> str:
    """着回数 JSON から累計出走数を算出する SQL 式."""
    column = FINISH_JSON_COLUMN[finish_scope]
    return f"""
        COALESCE((res.{column}->>0)::int, 0)
            + COALESCE((res.{column}->>1)::int, 0)
            + COALESCE((res.{column}->>2)::int, 0)
            + COALESCE((res.{column}->>3)::int, 0)
            + COALESCE((res.{column}->>4)::int, 0)
            + COALESCE((res.{column}->>5)::int, 0)
    """.strip()


def pit_audit_exception_cd_sql_in() -> str:
    """PiT 監査 WHERE 句用 exception_cd IN リスト."""
    quoted = ", ".join(f"'{code}'" for code in PIT_AUDIT_EXCEPTION_CODES)
    return f"({quoted})"


def build_pit_audit_sql(*, finish_scope: FinishScope) -> str:
    """PiT 監査用 SQL (sample_limit は %(sample_limit)s でバインド)."""
    starts_expr = finish_starts_expr(finish_scope=finish_scope)
    exception_in = pit_audit_exception_cd_sql_in()
    return f"""
WITH ordered AS (
    SELECT
        res.horse_cd,
        re.race_date,
        ({starts_expr}) AS horse_total_starts,
        LAG(({starts_expr})) OVER (
            PARTITION BY res.horse_cd ORDER BY re.race_date, re.race_id
        ) AS prev_starts
    FROM race_entry_stats res
    JOIN race_entries re ON res.race_id = re.race_id AND res.horse_cd = re.horse_cd
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd IN {exception_in}
      AND res.horse_cd IS NOT NULL
),
sample_horses AS (
    SELECT horse_cd
    FROM ordered
    GROUP BY horse_cd
    HAVING COUNT(*) >= 2
    ORDER BY RANDOM()
    LIMIT %(sample_limit)s
)
SELECT o.horse_cd, o.race_date, o.horse_total_starts, o.prev_starts
FROM ordered o
JOIN sample_horses s ON s.horse_cd = o.horse_cd
ORDER BY o.horse_cd, o.race_date
"""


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
