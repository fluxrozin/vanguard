"""P4-1 T1-5: ModelConfig のアンサンブル重み検証."""

from __future__ import annotations

import pytest

from vanguard.analysis.profitability_runner import ModelConfig


class TestModelConfigEnsembleWeights:
    def test_two_model_equal_half_ok(self) -> None:
        ModelConfig(ensemble=True, ensemble_lgbm_weight=0.5, ensemble_include_xgboost=False)

    def test_two_model_lgbm_heavier_ok(self) -> None:
        ModelConfig(ensemble=True, ensemble_lgbm_weight=0.98, ensemble_include_xgboost=False)

    def test_two_model_cat_heavier_rejected(self) -> None:
        with pytest.raises(ValueError, match="CatBoost"):
            ModelConfig(ensemble=True, ensemble_lgbm_weight=0.4, ensemble_include_xgboost=False)

    def test_three_model_balanced_secondary_ok(self) -> None:
        ModelConfig(
            ensemble=True,
            ensemble_lgbm_weight=0.5,
            ensemble_include_xgboost=True,
            ensemble_catboost_share_of_secondary=0.5,
        )

    def test_three_model_xgb_dominant_rejected(self) -> None:
        with pytest.raises(ValueError, match="XGBoost"):
            ModelConfig(
                ensemble=True,
                ensemble_lgbm_weight=0.2,
                ensemble_include_xgboost=True,
                ensemble_catboost_share_of_secondary=0.0,
            )

    def test_three_model_cat_secondary_dominant_rejected(self) -> None:
        with pytest.raises(ValueError, match="CatBoost"):
            ModelConfig(
                ensemble=True,
                ensemble_lgbm_weight=0.2,
                ensemble_include_xgboost=True,
                ensemble_catboost_share_of_secondary=1.0,
            )

    def test_ensemble_false_skips_weight_validation(self) -> None:
        ModelConfig(ensemble=False, ensemble_lgbm_weight=0.1)

    def test_ensemble_include_without_ensemble_rejected(self) -> None:
        with pytest.raises(ValueError, match="ensemble_include_xgboost"):
            ModelConfig(ensemble=False, ensemble_include_xgboost=True)
