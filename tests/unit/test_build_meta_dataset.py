"""build_meta_dataset のユニットテスト."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from pytest_mock import MockerFixture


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


def test_build_meta_dataset_force_fallback_skips_snapshot_db_load(mocker: MockerFixture) -> None:
    """force-predictions-odds-fallback 時は T-30 スナップショット DB 読込を行わないこと."""
    import argparse
    import tempfile
    from pathlib import Path

    import pandas as pd

    module = _load_module(
        "build_meta_dataset_for_test_force_fallback",
        Path("src/vanguard/analysis/build_meta_dataset.py"),
    )
    load_mock = mocker.patch.object(
        module,
        "_load_snapshot_odds",
        side_effect=AssertionError("DB load must be skipped"),
    )

    with tempfile.TemporaryDirectory() as tmp:
        pred_path = Path(tmp) / "predictions.csv"
        out_path = Path(tmp) / "meta.csv"
        pd.DataFrame(
            [
                {
                    "race_id": "202501010101",
                    "horse_number": 1,
                    "race_date": "2025-01-01",
                    "target_win": 1,
                    "pred_proba": 0.2,
                    "odds": 5.0,
                }
            ]
        ).to_csv(pred_path, index=False)
        args = argparse.Namespace(
            predictions_path=str(pred_path),
            output_path=str(out_path),
            summary_path=None,
            config=None,
            return_clip_max=20.0,
            odds_data_kbn="3",
            fallback_odds_data_kbn=None,
            sc_top_n=5,
            allow_predictions_odds_fallback=False,
            force_predictions_odds_fallback=True,
            partial_predictions_odds_fallback=False,
            odds_snapshot="t6",
            secondary_odds_snapshot=None,
            confirmed_odds_source=None,
            no_exclude_partial_fallback_rows=False,
        )
        out_df, summary = module.build_meta_dataset(args)

    load_mock.assert_not_called()
    assert len(out_df) == 1
    assert summary.used_predictions_odds_fallback is True
