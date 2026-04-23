"""run_walk_forward の layer1_pure ガード."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.model import run_walk_forward


def _minimal_wf_frame(*, n_days: int, rows_per_day: int) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows: list[dict[str, object]] = []
    base = pd.Timestamp("2024-01-01")
    for d in range(n_days):
        day = base + pd.Timedelta(days=d)
        for h in range(rows_per_day):
            rows.append(
                {
                    "race_date": day,
                    "race_id": f"R{d:04d}",
                    "horse_number": h + 1,
                    "target_win": int(rng.random() > 0.7),
                    "f1": float(rng.standard_normal()),
                    "f2": float(rng.standard_normal()),
                    "odds": 3.0 + float(rng.random() * 5),
                    "popularity": h + 1,
                    "post_final_position": h + 1,
                    "win_payout": 0.0,
                    "place_payout": 0.0,
                }
            )
    return pd.DataFrame(rows)


class TestRunWalkForwardLayer1Pure:
    def test_layer1_pure_rejects_include_odds(self, tmp_path: Path) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": [], "prefixes": []}), encoding="utf-8")
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="include_odds"),
        ):
            run_walk_forward(
                df,
                fold_size_days=5,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=True,
                layer1_pure=True,
                layer1_banned_features_json=ban,
            )

    def test_layer1_pure_requires_ban_json_path(self) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="layer1_banned_features_json"),
        ):
            run_walk_forward(
                df,
                fold_size_days=5,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=False,
                layer1_pure=True,
                layer1_banned_features_json=None,
            )

    def test_layer1_pure_raises_on_banned_column(self, tmp_path: Path) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["f1"], "prefixes": []}), encoding="utf-8")
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="layer1_pure"),
        ):
            run_walk_forward(
                df,
                fold_size_days=5,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=False,
                layer1_pure=True,
                layer1_banned_features_json=ban,
            )

    def test_layer1_pure_completes_when_clean(self, tmp_path: Path) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["log_odds"], "prefixes": ["implied_"]}), encoding="utf-8")
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
        ):
            wf = run_walk_forward(
                df,
                fold_size_days=5,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=False,
                layer1_pure=True,
                layer1_banned_features_json=ban,
                lgbm_params={"n_estimators": 16, "verbosity": -1},
            )
        assert not wf.predictions.empty
