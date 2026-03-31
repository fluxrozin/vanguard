from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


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
