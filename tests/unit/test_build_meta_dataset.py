"""build_meta_dataset のユニットテスト."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


def _load_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        msg = f"モジュールをロードできない: {file_path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_extend_output_columns_with_runtime_minutes_adds_available_columns() -> None:
    """runtime 分前列が利用可能なら output 列へ追加すること."""
    module = _load_module(
        "build_meta_dataset_for_test_runtime_columns",
        Path("src/vanguard/analysis/build_meta_dataset.py"),
    )
    output_cols = ["race_id", "horse_number", "pred_proba"]

    result = module._extend_output_columns_with_runtime_minutes(
        output_cols,
        available_columns={"race_id", "computed_minutes_before", "applied_minutes_before"},
    )

    assert result[-2:] == ["computed_minutes_before", "applied_minutes_before"]


def test_extend_output_columns_with_runtime_minutes_keeps_columns_when_unavailable() -> None:
    """runtime 分前列が無い場合は output 列を変更しないこと."""
    module = _load_module(
        "build_meta_dataset_for_test_runtime_columns_missing",
        Path("src/vanguard/analysis/build_meta_dataset.py"),
    )
    output_cols = ["race_id", "horse_number", "pred_proba"]

    result = module._extend_output_columns_with_runtime_minutes(
        output_cols,
        available_columns={"race_id", "odds_t30"},
    )

    assert result == output_cols


def test_resolve_runtime_minutes_columns_prefers_upstream_then_snapshot() -> None:
    """runtime 分前列は upstream 値を優先し、欠損時は snapshot 分前を使うこと."""
    import pandas as pd

    module = _load_module(
        "build_meta_dataset_for_test_runtime_resolution",
        Path("src/vanguard/analysis/build_meta_dataset.py"),
    )
    frame = pd.DataFrame(
        [
            {"computed_minutes_before": 12, "applied_minutes_before": 15, "snapshot_minutes_before": 30},
            {"computed_minutes_before": None, "applied_minutes_before": None, "snapshot_minutes_before": 45},
            {"computed_minutes_before": None, "applied_minutes_before": 22, "snapshot_minutes_before": 40},
        ]
    )

    resolved = module._resolve_runtime_minutes_columns(frame)

    assert int(resolved.loc[0, "computed_minutes_before"]) == 12
    assert int(resolved.loc[0, "applied_minutes_before"]) == 15
    assert int(resolved.loc[1, "computed_minutes_before"]) == 45
    assert int(resolved.loc[1, "applied_minutes_before"]) == 45
    assert int(resolved.loc[2, "computed_minutes_before"]) == 22
    assert int(resolved.loc[2, "applied_minutes_before"]) == 22
