from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        msg = f"failed to load module: {path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_build_expected_weeks_crosses_year_boundary() -> None:
    module = _load_module(
        "check_backtest_data_readiness_for_test_weeks",
        Path("scripts/check_backtest_data_readiness.py"),
    )
    start = module._parse_date("2025-12-29")
    end = module._parse_date("2026-01-04")
    weeks = module._build_expected_weeks(start, end)
    assert weeks == {"2026w01"}


def test_parse_required_columns_rejects_empty() -> None:
    module = _load_module(
        "check_backtest_data_readiness_for_test_columns",
        Path("scripts/check_backtest_data_readiness.py"),
    )
    try:
        module._parse_required_columns(" , , ")
    except ValueError:
        pass
    else:
        msg = "ValueError が送出されない"
        raise AssertionError(msg)


def test_odds_anomaly_onset_from_weekly_df_chronological_order() -> None:
    """iso_year / iso_week で並べたときの最初・最後の週が正しく求まること."""
    module = _load_module(
        "check_backtest_data_readiness_onset",
        Path("scripts/check_backtest_data_readiness.py"),
    )
    df = pd.DataFrame(
        [
            {"iso_year": 2026, "iso_week": 2, "week_label": "2026w02", "snapshot_filled": 0, "snapshot_cov": 0.0},
            {"iso_year": 2025, "iso_week": 50, "week_label": "2025w50", "snapshot_filled": 10, "snapshot_cov": 0.5},
            {"iso_year": 2025, "iso_week": 51, "week_label": "2025w51", "snapshot_filled": 100, "snapshot_cov": 0.97},
            {"iso_year": 2026, "iso_week": 1, "week_label": "2026w01", "snapshot_filled": 20, "snapshot_cov": 0.8},
        ]
    )
    out = module._odds_anomaly_onset_from_weekly_df(df, min_snapshot_cov=0.95)
    assert out["first_week_label_any_snapshot"] == "2025w50"
    assert out["first_week_label_snapshot_cov_ge_threshold"] == "2025w51"
    assert out["last_week_label_any_snapshot"] == "2026w01"
    assert out["min_snapshot_cov_threshold"] == 0.95


def test_odds_anomaly_onset_from_weekly_df_empty() -> None:
    module = _load_module(
        "check_backtest_data_readiness_onset_empty",
        Path("scripts/check_backtest_data_readiness.py"),
    )
    out = module._odds_anomaly_onset_from_weekly_df(pd.DataFrame(), min_snapshot_cov=0.9)
    assert out["first_week_label_any_snapshot"] is None
    assert out["first_week_label_snapshot_cov_ge_threshold"] is None
    assert out["last_week_label_any_snapshot"] is None
