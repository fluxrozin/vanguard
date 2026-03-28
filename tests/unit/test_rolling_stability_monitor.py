"""ローリング安定性モニタ (_compute_rolling_stability) のユニットテスト."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest


def _load_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        msg = f"モジュールをロードできない: {file_path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def compute_fn():
    module = _load_module(
        "mvp_weekly_summary_rolling_test",
        Path("scripts/mvp_weekly_summary.py"),
    )
    return module._compute_rolling_stability


def _make_entries(roi_values: list[float | None] | list[float]) -> list[dict[str, object]]:
    """roi_proxy_corrected のリストからエントリ列を生成する."""
    entries: list[dict[str, object]] = []
    for i, roi in enumerate(roi_values):
        entry: dict[str, object] = {"week_label": f"2026w{i + 1:02d}"}
        if roi is not None:
            entry["roi_proxy_corrected"] = roi
        entries.append(entry)
    return entries


class TestComputeRollingStability:
    """_compute_rolling_stability の各種パターンをテストする."""

    def test_normal_8_entries(self, compute_fn) -> None:
        """8 件以上のエントリで Sharpe / 平均 ROI が正しく算出される."""
        rois = [1.05, 1.10, 0.95, 1.02, 1.08, 0.98, 1.03, 1.01]
        result = compute_fn(_make_entries(rois))

        assert result["rolling_8w_available"] is True
        assert result["rolling_8w_n_weeks"] == 8
        expected_mean_roi = sum(rois) / len(rois)
        assert abs(result["rolling_8w_mean_roi"] - round(expected_mean_roi, 4)) < 1e-6

        returns = [r - 1.0 for r in rois]
        mean_ret = sum(returns) / len(returns)
        std_ret = (sum((r - mean_ret) ** 2 for r in returns) / len(returns)) ** 0.5
        expected_sharpe = mean_ret / std_ret
        assert abs(result["rolling_8w_sharpe"] - round(expected_sharpe, 4)) < 1e-6

    def test_fewer_than_3_returns_unavailable(self, compute_fn) -> None:
        """有効データが 3 件未満の場合 rolling_8w_available=False を返す."""
        result = compute_fn(_make_entries([1.05, 1.10]))
        assert result["rolling_8w_available"] is False

    def test_none_entries_excluded(self, compute_fn) -> None:
        """roi_proxy_corrected が None のエントリは除外される."""
        rois: list[float | None] = [1.05, None, None, None, None, None, 1.10, None]
        result = compute_fn(_make_entries(rois))
        assert result["rolling_8w_available"] is False

    def test_all_above_1_no_warn(self, compute_fn) -> None:
        """roi_proxy_corrected が全て 1.0 超の場合、警告が出ない."""
        rois = [1.05, 1.10, 1.02, 1.08, 1.03, 1.01, 1.07, 1.04]
        result = compute_fn(_make_entries(rois))

        assert result["rolling_8w_available"] is True
        assert result["rolling_8w_warn"] is False
        assert result["rolling_8w_warn_reasons"] == []

    def test_all_below_threshold_warns(self, compute_fn) -> None:
        """全て 0.8 の場合、ROI 警告 + Sharpe 警告が出る."""
        rois = [0.8] * 8
        result = compute_fn(_make_entries(rois))

        assert result["rolling_8w_available"] is True
        assert result["rolling_8w_warn"] is True
        assert result["rolling_8w_mean_roi"] == 0.8
        assert any("rolling_mean_roi" in r for r in result["rolling_8w_warn_reasons"])

    def test_constant_returns_sharpe_zero(self, compute_fn) -> None:
        """全て同一値の場合 std=0 となり Sharpe は 0.0 を返す."""
        rois = [0.8] * 8
        result = compute_fn(_make_entries(rois))

        assert result["rolling_8w_sharpe"] == 0.0

    def test_window_limits_to_last_8(self, compute_fn) -> None:
        """10 件のエントリでも末尾 8 件だけが使われる."""
        rois = [0.5, 0.5] + [1.10] * 8
        result = compute_fn(_make_entries(rois))

        assert result["rolling_8w_n_weeks"] == 8
        assert result["rolling_8w_mean_roi"] == 1.1
        assert result["rolling_8w_warn"] is False

    def test_negative_sharpe_warns(self, compute_fn) -> None:
        """平均リターンが負の場合、Sharpe 警告が出る."""
        rois = [0.90, 0.95, 0.88, 0.92, 0.91, 0.89, 0.93, 0.87]
        result = compute_fn(_make_entries(rois))

        assert result["rolling_8w_available"] is True
        assert result["rolling_8w_sharpe"] < 0.0
        assert result["rolling_8w_warn"] is True
        assert any("rolling_sharpe" in r for r in result["rolling_8w_warn_reasons"])

    def test_exactly_3_entries_available(self, compute_fn) -> None:
        """有効データがちょうど 3 件の場合は算出可能."""
        rois: list[float | None] = [1.05, None, None, None, None, 1.10, None, 1.02]
        result = compute_fn(_make_entries(rois))

        assert result["rolling_8w_available"] is True
        assert result["rolling_8w_n_weeks"] == 3
