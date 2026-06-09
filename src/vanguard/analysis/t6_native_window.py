"""Phase G: t6-native 評価窓定義・カバレッジ検証."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import numpy as np
import pandas as pd

from vanguard.analysis.oof_odds_contract import (
    DEFAULT_T6_SNAPSHOT_KEY,
    PRE_RACE_ODDS_T6_COLUMN,
    apply_t6_snapshot_to_predictions,
)

T6NativeSeriesId = Literal["t6_native_v1"]
T6NativeWindowRole = Literal["source", "warmup", "evaluation"]

APPROACH = "t6_native_window"
APPROACH_VERSION = "t6_native_window_v1"

DEFAULT_MIN_T6_COVERAGE = 0.95

# Phase G 仮固定. 正本: docs/history/plans/phase-remediation/v31_phase_g_t6_native_evaluation.md
DEFAULT_SOURCE_START = "2025-01-05"
DEFAULT_SOURCE_END = "2026-05-31"
DEFAULT_WARMUP_START = "2025-01-05"
DEFAULT_WARMUP_END = "2025-06-30"


@dataclass(frozen=True)
class T6NativeDateWindow:
    """日付 inclusive 窓."""

    key: str
    start: str
    end: str
    role: T6NativeWindowRole
    label: str

    def filter_dataframe(self, df: pd.DataFrame, *, date_column: str = "race_date") -> pd.DataFrame:
        work = df.copy()
        work[date_column] = pd.to_datetime(work[date_column], errors="coerce")
        start = pd.Timestamp(self.start)
        end = pd.Timestamp(self.end)
        return work[(work[date_column] >= start) & (work[date_column] <= end)].copy()


DEFAULT_T6_NATIVE_WINDOWS: tuple[T6NativeDateWindow, ...] = (
    T6NativeDateWindow(
        key="source",
        start=DEFAULT_SOURCE_START,
        end=DEFAULT_SOURCE_END,
        role="source",
        label="t6_native_source_period",
    ),
    T6NativeDateWindow(
        key="warmup",
        start=DEFAULT_WARMUP_START,
        end=DEFAULT_WARMUP_END,
        role="warmup",
        label="warmup_training_seed",
    ),
    T6NativeDateWindow(
        key="eval_2025H2",
        start="2025-07-01",
        end="2025-12-31",
        role="evaluation",
        label="evaluation_window_1",
    ),
    T6NativeDateWindow(
        key="eval_2026H1",
        start="2026-01-01",
        end="2026-05-31",
        role="evaluation",
        label="evaluation_window_2",
    ),
)

DEFAULT_EVALUATION_WINDOWS: tuple[T6NativeDateWindow, ...] = tuple(
    w for w in DEFAULT_T6_NATIVE_WINDOWS if w.role == "evaluation"
)

DEFAULT_T6_NATIVE_BASELINE_ROOT = Path("artifacts/baseline_t6_native")


class T6NativeWindowStats(TypedDict):
    window_key: str
    role: str
    start: str
    end: str
    rows: int
    races: int
    runners: int
    t6_coverage_rate: float
    t6_coverage_passed: bool


class T6NativeWindowArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    series_id: T6NativeSeriesId
    min_t6_coverage: float
    note: str
    windows: list[T6NativeWindowStats]
    all_evaluation_windows_passed: bool


def get_t6_native_window(key: str) -> T6NativeDateWindow:
    for window in DEFAULT_T6_NATIVE_WINDOWS:
        if window.key == key:
            return window
    msg = f"未知の t6-native 窓: {key}"
    raise KeyError(msg)


def _count_stats(df: pd.DataFrame) -> tuple[int, int, int]:
    if df.empty:
        return 0, 0, 0
    races = int(df["race_id"].nunique()) if "race_id" in df.columns else 0
    return len(df), races, len(df)


def measure_t6_coverage_for_dataframe(
    df: pd.DataFrame,
    *,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
) -> float:
    """t6 join カバレッジを測定する.

    凍結済み t6 OOF (``pre_race_odds_t6`` 列) の場合は DB 再 join せず列充足率を返す。
    """
    if df.empty:
        return 0.0
    if PRE_RACE_ODDS_T6_COLUMN in df.columns:
        pre = pd.to_numeric(df[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
        valid = np.isfinite(pre.to_numpy(dtype=np.float64, copy=False)) & (
            pre.to_numpy(dtype=np.float64, copy=False) > 0.0
        )
        return float(valid.mean()) if len(valid) else 0.0
    _, summary = apply_t6_snapshot_to_predictions(
        df,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
        strict=False,
        min_t6_coverage=0.0,
    )
    return float(summary["t6_coverage_rate"])


def verify_t6_coverage_for_window(
    df: pd.DataFrame,
    window: T6NativeDateWindow,
    *,
    min_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
) -> T6NativeWindowStats:
    scoped = window.filter_dataframe(df)
    coverage = measure_t6_coverage_for_dataframe(
        scoped,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
    )
    rows, races, _ = _count_stats(scoped)
    passed = coverage >= min_coverage
    if window.role == "evaluation" and not passed:
        msg = f"t6 カバレッジ不足: window={window.key} coverage={coverage:.4f} < {min_coverage:.4f}"
        raise ValueError(msg)
    return {
        "window_key": window.key,
        "role": window.role,
        "start": window.start,
        "end": window.end,
        "rows": rows,
        "races": races,
        "runners": rows,
        "t6_coverage_rate": coverage,
        "t6_coverage_passed": passed,
    }


def build_t6_native_window_artifact(
    df: pd.DataFrame,
    *,
    series_id: T6NativeSeriesId = "t6_native_v1",
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
) -> T6NativeWindowArtifact:
    stats: list[T6NativeWindowStats] = []
    for window in DEFAULT_T6_NATIVE_WINDOWS:
        stats.append(
            verify_t6_coverage_for_window(
                df,
                window,
                min_coverage=min_t6_coverage if window.role == "evaluation" else 0.0,
                snapshot_key=snapshot_key,
                statement_timeout_ms=statement_timeout_ms,
            )
        )
    eval_passed = all(row["t6_coverage_passed"] for row in stats if row["role"] == "evaluation")
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "series_id": series_id,
        "min_t6_coverage": min_t6_coverage,
        "note": ("t6-native v1 評価窓。legacy 2 窓 BT とは別系列。採用判断は G2-full 通過後のみ。"),
        "windows": stats,
        "all_evaluation_windows_passed": eval_passed,
    }


def write_t6_native_window_artifact(
    df: pd.DataFrame,
    path: Path,
    *,
    series_id: T6NativeSeriesId = "t6_native_v1",
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
) -> T6NativeWindowArtifact:
    artifact = build_t6_native_window_artifact(
        df,
        series_id=series_id,
        min_t6_coverage=min_t6_coverage,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def filter_evaluation_union(df: pd.DataFrame) -> pd.DataFrame:
    """評価窓 eval_2025H2 + eval_2026H1 の union を返す."""
    parts = [window.filter_dataframe(df) for window in DEFAULT_EVALUATION_WINDOWS]
    if not parts:
        return df.iloc[0:0].copy()
    return pd.concat(parts, ignore_index=True)


def default_output_paths(*, mode: str) -> dict[str, Path]:
    root = DEFAULT_T6_NATIVE_BASELINE_ROOT / mode
    return {window.key: root / f"oof_predictions_{window.key}.csv" for window in DEFAULT_EVALUATION_WINDOWS}
