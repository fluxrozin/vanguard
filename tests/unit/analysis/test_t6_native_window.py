"""Phase G t6-native 窓定義のユニットテスト."""

from __future__ import annotations

from unittest.mock import patch

import pandas as pd
import pytest

from vanguard.analysis.t6_native_window import (
    DEFAULT_EVALUATION_WINDOWS,
    T6NativeDateWindow,
    build_t6_native_window_artifact,
    filter_evaluation_union,
    get_t6_native_window,
    verify_t6_coverage_for_window,
)


def _sample_pool() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R2", "R3"],
            "horse_number": [1, 1, 1],
            "race_date": ["2025-08-01", "2025-11-15", "2026-03-01"],
            "pred_proba": [0.4, 0.5, 0.6],
        }
    )


def test_get_t6_native_window_keys() -> None:
    w = get_t6_native_window("eval_2025H2")
    assert w.start == "2025-07-01"
    assert w.end == "2025-12-31"
    assert w.role == "evaluation"


def test_filter_dataframe_inclusive() -> None:
    window = T6NativeDateWindow(
        key="test",
        start="2025-07-01",
        end="2025-12-31",
        role="evaluation",
        label="test",
    )
    scoped = window.filter_dataframe(_sample_pool())
    assert len(scoped) == 2
    assert set(scoped["race_id"]) == {"R1", "R2"}


def test_filter_evaluation_union() -> None:
    union = filter_evaluation_union(_sample_pool())
    assert len(union) == 3


def test_verify_raises_on_low_eval_coverage() -> None:
    window = DEFAULT_EVALUATION_WINDOWS[0]
    with (
        patch(
            "vanguard.analysis.t6_native_window.measure_t6_coverage_for_dataframe",
            return_value=0.5,
        ),
        pytest.raises(ValueError, match="t6 カバレッジ不足"),
    ):
        verify_t6_coverage_for_window(_sample_pool(), window, min_coverage=0.95)


def test_build_window_artifact_marks_eval_passed() -> None:
    with patch(
        "vanguard.analysis.t6_native_window.measure_t6_coverage_for_dataframe",
        return_value=1.0,
    ):
        artifact = build_t6_native_window_artifact(_sample_pool())
    assert artifact["series_id"] == "t6_native_v1"
    assert artifact["all_evaluation_windows_passed"] is True
    eval_rows = [row for row in artifact["windows"] if row["role"] == "evaluation"]
    assert len(eval_rows) == 2
