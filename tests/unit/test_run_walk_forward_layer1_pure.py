"""run_walk_forward の layer1_pure ガード."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
from pytest_mock import MockerFixture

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


# MIN_TRAIN_DAYS=30 超の最小日数。fold 1 回に抑えて CPU 競合下でも 30s 以内に収める。
_LAYER1_PURE_WF_DAYS = 35
_FAST_LGBM_PARAMS: dict[str, int | float] = {
    "n_estimators": 8,
    "num_leaves": 8,
    "verbosity": -1,
    "min_data_in_leaf": 1,
}


class TestRunWalkForwardLayer1Pure:
    def test_layer1_pure_rejects_include_odds(self, tmp_path: Path, mocker: MockerFixture) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": [], "prefixes": []}), encoding="utf-8")
        mocker.patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"])
        mocker.patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[])
        with pytest.raises(ValueError, match="include_odds"):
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

    def test_layer1_pure_requires_ban_json_path(self, mocker: MockerFixture) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        mocker.patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"])
        mocker.patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[])
        with pytest.raises(ValueError, match="layer1_banned_features_json"):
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

    def test_layer1_pure_raises_on_banned_column(self, tmp_path: Path, mocker: MockerFixture) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["f1"], "prefixes": []}), encoding="utf-8")
        mocker.patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"])
        mocker.patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[])
        with pytest.raises(ValueError, match="layer1_pure"):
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

    @pytest.mark.slow
    @pytest.mark.timeout(120)
    def test_layer1_pure_completes_when_clean(self, tmp_path: Path, mocker: MockerFixture) -> None:
        df = _minimal_wf_frame(n_days=_LAYER1_PURE_WF_DAYS, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["log_odds"], "prefixes": ["implied_"]}), encoding="utf-8")
        mocker.patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"])
        mocker.patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[])
        wf = run_walk_forward(
            df,
            fold_size_days=5,
            calibration_method="none",
            tier2=False,
            include_burden=False,
            include_odds=False,
            layer1_pure=True,
            layer1_banned_features_json=ban,
            lgbm_params=_FAST_LGBM_PARAMS,
        )
        assert not wf.predictions.empty

    @pytest.mark.slow
    @pytest.mark.timeout(120)
    def test_ranking_aux_fit_receives_same_columns_as_classifier_under_layer1_pure(
        self,
        tmp_path: Path,
        mocker: MockerFixture,
    ) -> None:
        """補助 LambdaRank は主分類器と同一 all_feature_cols (純粋レーン) を使う."""
        df = _minimal_wf_frame(n_days=_LAYER1_PURE_WF_DAYS, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["log_odds"], "prefixes": ["implied_"]}), encoding="utf-8")
        ranker_fit_columns: list[list[str]] = []

        mock_ranker = MagicMock()

        def _capture_rank_fit(*args: object, **kwargs: object) -> None:
            x0 = args[0]
            assert isinstance(x0, pd.DataFrame)
            ranker_fit_columns.append(list(x0.columns))

        mock_ranker.fit.side_effect = _capture_rank_fit
        mock_ranker.predict.side_effect = lambda x: np.zeros(len(x))

        mocker.patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"])
        mocker.patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[])
        mocker.patch("vanguard.analysis.model._build_lgbm_ranker", return_value=mock_ranker)
        run_walk_forward(
            df,
            fold_size_days=5,
            calibration_method="none",
            tier2=False,
            include_burden=False,
            include_odds=False,
            layer1_pure=True,
            layer1_banned_features_json=ban,
            lgbm_params=_FAST_LGBM_PARAMS,
            ranking_aux_mode="blend",
            ranking_aux_weight=0.5,
        )
        assert ranker_fit_columns
        assert all(c == ["f1", "f2"] for c in ranker_fit_columns), ranker_fit_columns
