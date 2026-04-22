"""P4-1 T1-5: ModelConfig のアンサンブル重み検証."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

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


class TestModelConfigDiverseEnsemble:
    def test_diverse_ridge_et_ok(self) -> None:
        ModelConfig(
            ensemble=False,
            ensemble_diverse_models=["ridge", "extra_trees"],
            ensemble_diverse_stacking=True,
            ensemble_diverse_meta_c=0.5,
            ensemble_diverse_ridge_c=2.0,
        )

    def test_diverse_ridge_mlp_ok(self) -> None:
        """P5-1 B1: D2 から ExtraTrees のみ除去した脚集合."""
        ModelConfig(
            ensemble=False,
            ensemble_diverse_models=["ridge", "mlp"],
            ensemble_diverse_stacking=True,
        )

    def test_diverse_extra_trees_mlp_ok(self) -> None:
        """P5-1 B1: D2 から Ridge のみ除去した脚集合."""
        ModelConfig(
            ensemble=False,
            ensemble_diverse_models=["extra_trees", "mlp"],
            ensemble_diverse_stacking=True,
        )

    def test_diverse_phase_b_ft_transformer_ok(self) -> None:
        ModelConfig(
            ensemble=False,
            ensemble_diverse_models=["ridge", "extra_trees", "mlp", "ft_transformer"],
            ensemble_diverse_stacking=True,
            ft_transformer_params={"d_model": 32, "nhead": 4},
        )

    def test_diverse_phase_b_node_ok(self) -> None:
        ModelConfig(
            ensemble=False,
            ensemble_diverse_models=["ridge", "extra_trees", "mlp", "node"],
            ensemble_diverse_stacking=True,
            node_params={"n_trees": 24, "dropout": 0.1},
        )

    def test_diverse_phase_b_tabnet_ok(self) -> None:
        ModelConfig(
            ensemble=False,
            ensemble_diverse_models=["ridge", "extra_trees", "mlp", "tabnet"],
            ensemble_diverse_stacking=True,
            tabnet_params={"n_steps": 3, "step_dim": 48},
        )

    def test_diverse_with_gbd_ensemble_rejected(self) -> None:
        with pytest.raises(ValueError, match="ensemble と ensemble_diverse"):
            ModelConfig(
                ensemble=True,
                ensemble_lgbm_weight=0.9,
                ensemble_include_xgboost=False,
                ensemble_diverse_models=["ridge"],
                ensemble_diverse_stacking=True,
            )

    def test_diverse_models_without_stacking_flag_rejected(self) -> None:
        with pytest.raises(ValueError, match="ensemble_diverse_stacking"):
            ModelConfig(ensemble=False, ensemble_diverse_models=["ridge"])

    def test_unknown_diverse_tag_rejected(self) -> None:
        with pytest.raises(ValueError, match="未知の ensemble_diverse_models"):
            ModelConfig(
                ensemble=False,
                ensemble_diverse_models=["unknown"],
                ensemble_diverse_stacking=True,
            )

    def test_meta_c_must_be_positive(self) -> None:
        with pytest.raises(ValidationError):
            ModelConfig(
                ensemble=False,
                ensemble_diverse_models=["ridge"],
                ensemble_diverse_stacking=True,
                ensemble_diverse_meta_c=0.0,
            )
