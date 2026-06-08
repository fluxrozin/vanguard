"""Phase Q2 calibration ユニットテスト."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from vanguard.analysis.layer1_t6_q2_calibration import (
    Q2_EVAL_WINDOWS,
    Q2_OOF_EXPORT_COLUMNS,
    _fit_pool_for_target,
    apply_q2_holdout_calibration,
    compute_calibration_bin_table,
    export_oof_predictions_csv,
)


def _two_window_pool() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for window in Q2_EVAL_WINDOWS:
        for race_idx in range(8):
            race_id = f"{window}_R{race_idx}"
            for horse in range(1, 5):
                rows.append(
                    {
                        "race_id": race_id,
                        "horse_number": horse,
                        "race_date": "2023-08-01" if window == "2023_2024" else "2024-08-01",
                        "target_win": 1 if horse == 1 else 0,
                        "target_show": 0,
                        "odds": float(horse * 2),
                        "pre_race_odds_t6": float(horse * 2),
                        "popularity": horse,
                        "pre_race_popularity_t6": horse,
                        "win_payout": 300.0 if horse == 1 else 0.0,
                        "pred_proba_raw": 0.3 / horse,
                        "pred_proba": 0.3 / horse,
                        "window": window,
                    }
                )
    return pd.DataFrame(rows)


def test_q2_holdout_fit_excludes_target_window() -> None:
    """calibrator fit に評価窓自身を含めないこと."""
    pool = _two_window_pool()
    for target in Q2_EVAL_WINDOWS:
        fit = _fit_pool_for_target(pool, target)
        assert (fit["window"] == target).sum() == 0
        assert len(fit) > 0


def test_q2_holdout_calibration_finite() -> None:
    """LOO 校正後の確率が有限であること."""
    pool = _two_window_pool()
    for method in ("c2n_isotonic", "c_low_proba_band", "c8_race_wise_popularity_band"):
        out = apply_q2_holdout_calibration(pool, method)  # type: ignore[arg-type]
        assert len(out) == len(pool)
        assert np.all(np.isfinite(out))


def test_calibration_bin_table_low_bins() -> None:
    """5 分位ビン表と低ビン gap が算出できること."""
    pool = _two_window_pool()
    proba = apply_q2_holdout_calibration(pool, "c3_beta")
    table = compute_calibration_bin_table(pool, proba)
    assert table.get("available") is True
    assert table.get("low_bins_mean_abs_gap_pct") is not None


def test_export_oof_predictions_csv_includes_bracket_number(tmp_path: Path, monkeypatch) -> None:
    """OOF エクスポート時に bracket_number 列が出力されること."""

    def _fake_merge(df: pd.DataFrame, *, statement_timeout_ms: int = 300_000) -> pd.DataFrame:
        out = df.copy()
        out["bracket_number"] = out["horse_number"].astype(int)
        return out

    monkeypatch.setattr(
        "vanguard.analysis.data_loader.merge_bracket_numbers_into_predictions_dataframe",
        _fake_merge,
    )
    frame = pd.DataFrame(
        {
            "race_id": ["202403010101"],
            "horse_number": [1],
            "race_date": ["2024-03-01"],
            "pred_proba": [0.3],
            "target_win": [1],
            "target_show": [1],
            "odds": [3.0],
            "popularity": [1],
            "post_final_position": [1],
            "win_payout": [300],
            "place_payout": [120],
        }
    )
    out_path = tmp_path / "oof.csv"
    export_oof_predictions_csv(out_path, frame)
    written = pd.read_csv(out_path)
    assert "bracket_number" in written.columns
    assert int(written["bracket_number"].iloc[0]) == 1
    assert list(written.columns) == [c for c in Q2_OOF_EXPORT_COLUMNS if c in written.columns]
