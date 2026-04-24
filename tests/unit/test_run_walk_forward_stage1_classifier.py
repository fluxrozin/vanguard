"""P4-1 T1-2 / T1-3: run_walk_forward の XGBoost 分岐と 3 モデル blend."""

from __future__ import annotations

from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.model import _build_xgb_classifier, _ensemble_tree_weights, run_walk_forward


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


class TestBuildXgbClassifier:
    def test_fit_predict(self) -> None:
        rng = np.random.default_rng(0)
        x = pd.DataFrame(rng.standard_normal((40, 3)), columns=["f1", "f2", "f3"])
        y = (rng.random(40) > 0.5).astype(int)
        clf = _build_xgb_classifier({"n_estimators": 8}, random_state=0)
        clf.fit(x, y)
        p = clf.predict_proba(x)[:, 1]
        assert p.shape == (40,)
        assert bool(np.all((p >= 0) & (p <= 1)))


class TestEnsembleTreeWeights:
    def test_two_model_matches_legacy_split(self) -> None:
        w_lgb, w_cat, w_xgb = _ensemble_tree_weights(
            ensemble_lgbm_weight=0.6,
            ensemble_catboost_share_of_secondary=0.5,
            ensemble_include_xgboost=False,
        )
        assert w_lgb == pytest.approx(0.6)
        assert w_cat == pytest.approx(0.4)
        assert w_xgb == pytest.approx(0.0)

    def test_three_model_split(self) -> None:
        w_lgb, w_cat, w_xgb = _ensemble_tree_weights(
            ensemble_lgbm_weight=0.5,
            ensemble_catboost_share_of_secondary=0.5,
            ensemble_include_xgboost=True,
        )
        assert w_lgb == pytest.approx(0.5)
        assert w_cat == pytest.approx(0.25)
        assert w_xgb == pytest.approx(0.25)


class TestRunWalkForwardStage1Classifier:
    def test_ensemble_include_xgboost_requires_ensemble(self) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="ensemble_include_xgboost"),
        ):
            run_walk_forward(
                df,
                fold_size_days=5,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=False,
                ensemble=False,
                ensemble_include_xgboost=True,
            )

    @pytest.mark.timeout(120)
    def test_three_model_blend_completes(self) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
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
                ensemble=True,
                ensemble_include_xgboost=True,
                ensemble_lgbm_weight=0.5,
                ensemble_catboost_share_of_secondary=0.5,
                ensemble_mode="blend",
                lgbm_params={"n_estimators": 24, "verbosity": -1},
                catboost_params={"iterations": 8, "verbose": False},
                xgboost_params={"n_estimators": 8, "max_depth": 3},
            )
        assert not wf.predictions.empty
        assert "pred_proba_raw" in wf.predictions.columns

    def test_ensemble_oof_stacking_requires_ensemble(self) -> None:
        df = _minimal_wf_frame(n_days=30, rows_per_day=4)
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="ensemble_oof_stacking"),
        ):
            run_walk_forward(
                df,
                fold_size_days=5,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=False,
                ensemble=False,
                ensemble_oof_stacking=True,
            )

    @pytest.mark.timeout(120)
    def test_three_model_oof_stacking_completes(self) -> None:
        df = _minimal_wf_frame(n_days=55, rows_per_day=4)
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
        ):
            wf = run_walk_forward(
                df,
                fold_size_days=10,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=False,
                ensemble=True,
                ensemble_include_xgboost=True,
                ensemble_lgbm_weight=0.5,
                ensemble_catboost_share_of_secondary=0.5,
                ensemble_mode="blend",
                ensemble_oof_stacking=True,
                ensemble_oof_stacking_inner_splits=2,
                lgbm_params={"n_estimators": 24, "verbosity": -1},
                catboost_params={"iterations": 8, "verbose": False},
                xgboost_params={"n_estimators": 8, "max_depth": 3},
            )
        assert not wf.predictions.empty
        assert "pred_proba_raw" in wf.predictions.columns
        assert wf.model_artifacts is not None
        assert wf.model_artifacts.tree_ensemble_blend is None

    def test_ensemble_with_stage1_xgb_raises(self) -> None:
        df = _minimal_wf_frame(n_days=35, rows_per_day=4)
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="stage1_classifier=lightgbm"),
        ):
            run_walk_forward(
                df,
                fold_size_days=5,
                calibration_method="none",
                tier2=False,
                include_burden=False,
                include_odds=False,
                ensemble=True,
                stage1_classifier="xgboost",
            )

    @pytest.mark.timeout(120)
    def test_xgboost_branch_completes(self) -> None:
        df = _minimal_wf_frame(n_days=40, rows_per_day=4)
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
                stage1_classifier="xgboost",
                xgboost_params={"n_estimators": 12, "max_depth": 3},
            )
        assert not wf.predictions.empty
        assert wf.model_artifacts is not None
        assert hasattr(wf.model_artifacts.lgbm_model, "predict_proba")
