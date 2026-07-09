"""リアルタイム ML 推論パイプラインのユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
from pytest_mock import MockerFixture
from sklearn.linear_model import LogisticRegression

from vanguard.analysis.features import extract_target_encoding_maps
from vanguard.analysis.model import ModelArtifacts, TreeEnsembleBlendConfig, _fit_calibrator
from vanguard.analysis.profitability_runner import save_model_artifacts


class TestExtractTargetEncodingMaps:
    """extract_target_encoding_maps のテスト."""

    def test_basic_extraction(self) -> None:
        train_df = pd.DataFrame(
            {
                "jockey_cd": ["J1", "J1", "J2", "J2", "J2"],
                "trainer_cd": ["T1", "T1", "T1", "T2", "T2"],
                "target_win": [1, 0, 0, 1, 0],
            }
        )
        maps, global_mean = extract_target_encoding_maps(train_df, "target_win")
        assert "jockey_cd" in maps
        assert "trainer_cd" in maps
        assert abs(global_mean - 0.4) < 1e-9
        assert isinstance(maps["jockey_cd"], pd.Series)
        assert "J1" in maps["jockey_cd"].index
        assert "J2" in maps["jockey_cd"].index

    def test_empty_training_data(self) -> None:
        train_df = pd.DataFrame(columns=["jockey_cd", "trainer_cd", "target_win"])
        maps, _global_mean = extract_target_encoding_maps(train_df, "target_win")
        assert len(maps) == 0 or all(m.empty for m in maps.values())


class TestFitCalibrator:
    """_fit_calibrator のテスト."""

    def test_isotonic(self) -> None:
        rng = np.random.default_rng(42)
        calib_pred = rng.random(100)
        calib_y = (calib_pred > 0.5).astype(float)
        calibrator = _fit_calibrator("isotonic", calib_pred, calib_y)
        assert calibrator is not None
        result = calibrator.predict(np.array([0.3, 0.7]))
        assert len(result) == 2

    def test_platt(self) -> None:
        rng = np.random.default_rng(42)
        calib_pred = rng.random(100)
        calib_y = (calib_pred > 0.5).astype(float)
        calibrator = _fit_calibrator("platt", calib_pred, calib_y)
        assert calibrator is not None
        assert isinstance(calibrator, LogisticRegression)
        result = calibrator.predict_proba(np.array([[0.3], [0.7]]))
        assert result.shape == (2, 2)

    def test_none_method(self) -> None:
        calibrator = _fit_calibrator("none", np.array([0.5]), np.array([1.0]))
        assert calibrator is None


class TestSaveModelArtifacts:
    """save_model_artifacts のテスト."""

    def test_saves_all_files(self, tmp_path: Path) -> None:
        import lightgbm as lgb

        model = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
        rng = np.random.default_rng(42)
        x = pd.DataFrame(rng.random((50, 3)), columns=["f1", "f2", "f3"])
        y = (rng.random(50) > 0.5).astype(int)
        model.fit(x, y)

        te_maps = {"jockey_cd": pd.Series([0.1, 0.2], index=["J1", "J2"])}
        artifacts = ModelArtifacts(
            lgbm_model=model,
            calibrator=None,
            calibration_method="none",
            te_maps=te_maps,
            te_global_mean=0.15,
            feature_columns=["f1", "f2", "f3"],
        )
        out_dir = save_model_artifacts(artifacts, tmp_path / "models")
        assert (out_dir / "stage1_model.joblib").exists()
        assert (out_dir / "stage1_calibrator.joblib").exists()
        assert (out_dir / "stage1_te_maps.joblib").exists()
        assert (out_dir / "stage1_feature_columns.json").exists()

        columns = json.loads((out_dir / "stage1_feature_columns.json").read_text())
        assert columns == ["f1", "f2", "f3"]

    def test_saves_ranker_when_ranking_aux_bundle(self, tmp_path: Path) -> None:
        import lightgbm as lgb

        rng = np.random.default_rng(7)
        x = pd.DataFrame(rng.random((60, 3)), columns=["f1", "f2", "f3"])
        y = (rng.random(60) > 0.5).astype(int)
        clf = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
        clf.fit(x, y)

        x_rank = pd.DataFrame(rng.random((12, 3)), columns=["f1", "f2", "f3"])
        y_rank = np.array([1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0])
        groups = np.array([3, 3, 2, 2, 2])
        ranker = lgb.LGBMRanker(n_estimators=5, verbosity=-1, objective="lambdarank")
        ranker.fit(x_rank, y_rank, group=groups)

        te_maps = {"jockey_cd": pd.Series([0.1], index=["J1"])}
        artifacts = ModelArtifacts(
            lgbm_model=clf,
            calibrator=None,
            calibration_method="none",
            te_maps=te_maps,
            te_global_mean=0.1,
            feature_columns=["f1", "f2", "f3"],
            ranking_ranker=ranker,
            ranking_aux_weight=0.2,
            ranking_aux_mode="blend",
        )
        out_dir = save_model_artifacts(artifacts, tmp_path / "models2")
        assert (out_dir / "stage1_ranker.joblib").exists()
        assert (out_dir / "stage1_ranking_aux.json").exists()
        aux = json.loads((out_dir / "stage1_ranking_aux.json").read_text(encoding="utf-8"))
        assert aux["ranking_aux_mode"] == "blend"
        assert abs(float(aux["ranking_aux_weight"]) - 0.2) < 1e-9

    def test_rejects_tree_blend_when_cat_required_but_missing(self, tmp_path: Path) -> None:
        import lightgbm as lgb

        rng = np.random.default_rng(1)
        x = pd.DataFrame(rng.random((40, 3)), columns=["f1", "f2", "f3"])
        y = (rng.random(40) > 0.5).astype(int)
        clf = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
        clf.fit(x, y)
        te_maps = {"jockey_cd": pd.Series([0.1], index=["J1"])}
        blend = TreeEnsembleBlendConfig(w_lgb=0.5, w_cat=0.5, w_xgb=0.0)
        artifacts = ModelArtifacts(
            lgbm_model=clf,
            calibrator=None,
            calibration_method="none",
            te_maps=te_maps,
            te_global_mean=0.1,
            feature_columns=["f1", "f2", "f3"],
            tree_ensemble_blend=blend,
            catboost_model=None,
        )
        with pytest.raises(ValueError, match="w_cat"):
            save_model_artifacts(artifacts, tmp_path / "models_bad_blend")

    def test_saves_tree_ensemble_lgb_cat_only(self, tmp_path: Path) -> None:
        import catboost as cb
        import lightgbm as lgb

        rng = np.random.default_rng(2)
        x = pd.DataFrame(rng.random((50, 3)), columns=["f1", "f2", "f3"])
        y = (rng.random(50) > 0.5).astype(int)
        lgb_m = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
        lgb_m.fit(x, y)
        cat_m = cb.CatBoostClassifier(iterations=5, verbose=False, random_seed=2)
        cat_m.fit(x, y)
        te_maps = {"jockey_cd": pd.Series([0.1], index=["J1"])}
        blend = TreeEnsembleBlendConfig(w_lgb=0.6, w_cat=0.4, w_xgb=0.0)
        artifacts = ModelArtifacts(
            lgbm_model=lgb_m,
            calibrator=None,
            calibration_method="none",
            te_maps=te_maps,
            te_global_mean=0.1,
            feature_columns=["f1", "f2", "f3"],
            tree_ensemble_blend=blend,
            catboost_model=cat_m,
        )
        out_dir = save_model_artifacts(artifacts, tmp_path / "models_blend")
        assert (out_dir / "stage1_tree_ensemble.json").exists()
        assert (out_dir / "stage1_catboost_model.joblib").exists()
        assert not (out_dir / "stage1_xgboost_model.joblib").exists()
        ens = json.loads((out_dir / "stage1_tree_ensemble.json").read_text(encoding="utf-8"))
        assert ens["schema_version"] == 1
        assert ens["ensemble_mode"] == "blend"
        assert abs(float(ens["w_lgb"]) - 0.6) < 1e-9
        assert abs(float(ens["w_cat"]) - 0.4) < 1e-9
        assert abs(float(ens["w_xgb"])) < 1e-9


class TestInferenceEngine:
    """inference_engine のテスト."""

    def test_predict_race_returns_none_when_no_model(self, tmp_path: Path, mocker: MockerFixture) -> None:
        from vanguard.services.inference_engine import invalidate_cache, predict_race

        invalidate_cache()
        mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=tmp_path)
        result = predict_race("test_race_001")
        assert result.predictions is None
        assert result.failure_code == "engine_unavailable"

    def test_predict_race_with_mock_model(self, tmp_path: Path, mocker: MockerFixture) -> None:
        import joblib
        import lightgbm as lgb

        from vanguard.services.inference_engine import invalidate_cache, predict_race
        from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

        invalidate_cache()

        rng = np.random.default_rng(42)
        model = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
        x_train = pd.DataFrame(rng.random((50, 3)), columns=["f1", "f2", "f3"])
        y_train = (rng.random(50) > 0.5).astype(int)
        model.fit(x_train, y_train)

        models_dir = tmp_path / "models"
        models_dir.mkdir()
        joblib.dump(model, models_dir / "stage1_model.joblib")
        joblib.dump({"calibrator": None, "method": "none"}, models_dir / "stage1_calibrator.joblib")
        joblib.dump({"te_maps": {}, "global_mean": 0.1}, models_dir / "stage1_te_maps.joblib")
        (models_dir / "stage1_feature_columns.json").write_text(json.dumps(["f1", "f2", "f3"]))

        mock_feat_df = pd.DataFrame(
            {
                "race_id": ["R1"] * 3,
                "horse_number": [1, 2, 3],
                "horse_cd": ["H1", "H2", "H3"],
                "f1": rng.random(3),
                "f2": rng.random(3),
                "f3": rng.random(3),
            }
        )

        mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=models_dir)
        mocker.patch(
            "vanguard.services.inference_engine.build_single_race_features",
            return_value=SingleRaceFeaturesBuildResult(mock_feat_df),
        )
        result = predict_race("R1")

        assert result.predictions is not None
        assert len(result.predictions) == 3
        for hn, prob in result.predictions:
            assert isinstance(hn, int)
            assert 0 <= prob <= 1

    def test_predict_race_prefers_lgbm_feature_names_over_mismatched_json(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """stage1_feature_columns.json が主モデルより列が多い場合でも predict_proba が成功すること."""
        import joblib
        import lightgbm as lgb

        from vanguard.services.inference_engine import invalidate_cache, predict_race
        from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

        invalidate_cache()

        rng = np.random.default_rng(42)
        model = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
        x_train = pd.DataFrame(rng.random((50, 2)), columns=["f1", "f2"])
        y_train = (rng.random(50) > 0.5).astype(int)
        model.fit(x_train, y_train)

        models_dir = tmp_path / "models"
        models_dir.mkdir()
        joblib.dump(model, models_dir / "stage1_model.joblib")
        joblib.dump({"calibrator": None, "method": "none"}, models_dir / "stage1_calibrator.joblib")
        joblib.dump({"te_maps": {}, "global_mean": 0.1}, models_dir / "stage1_te_maps.joblib")
        (models_dir / "stage1_feature_columns.json").write_text(json.dumps(["f1", "f2", "phantom"]))

        mock_feat_df = pd.DataFrame(
            {
                "race_id": ["R1"] * 3,
                "horse_number": [1, 2, 3],
                "horse_cd": ["H1", "H2", "H3"],
                "f1": rng.random(3),
                "f2": rng.random(3),
                "phantom": rng.random(3),
            }
        )

        mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=models_dir)
        mocker.patch(
            "vanguard.services.inference_engine.build_single_race_features",
            return_value=SingleRaceFeaturesBuildResult(mock_feat_df),
        )
        result = predict_race("R1")

        assert result.predictions is not None
        assert result.failure_code is None
        assert len(result.predictions) == 3

    def test_predict_race_applies_ranking_aux_blend(self, tmp_path: Path, mocker: MockerFixture) -> None:
        import joblib
        import lightgbm as lgb

        from vanguard.services.inference_engine import invalidate_cache, predict_race
        from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

        invalidate_cache()
        rng = np.random.default_rng(99)

        x_train = pd.DataFrame(rng.random((80, 3)), columns=["f1", "f2", "f3"])
        y_train = (rng.random(80) > 0.5).astype(int)
        clf = lgb.LGBMClassifier(n_estimators=8, verbosity=-1)
        clf.fit(x_train, y_train)

        x_rank = x_train.iloc[:12].copy()
        y_rank = np.array([1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0])
        ranker = lgb.LGBMRanker(n_estimators=8, verbosity=-1, objective="lambdarank")
        ranker.fit(x_rank, y_rank, group=np.array([3, 3, 2, 2, 2]))

        models_dir = tmp_path / "models_rank"
        models_dir.mkdir()
        joblib.dump(clf, models_dir / "stage1_model.joblib")
        joblib.dump({"calibrator": None, "method": "none"}, models_dir / "stage1_calibrator.joblib")
        joblib.dump({"te_maps": {}, "global_mean": 0.1}, models_dir / "stage1_te_maps.joblib")
        (models_dir / "stage1_feature_columns.json").write_text(json.dumps(["f1", "f2", "f3"]))
        joblib.dump(ranker, models_dir / "stage1_ranker.joblib")
        (models_dir / "stage1_ranking_aux.json").write_text(
            json.dumps({"ranking_aux_mode": "blend", "ranking_aux_weight": 0.5}),
            encoding="utf-8",
        )

        mock_feat_df = pd.DataFrame(
            {
                "race_id": ["R1"] * 3,
                "horse_number": [1, 2, 3],
                "horse_cd": ["H1", "H2", "H3"],
                "f1": rng.random(3),
                "f2": rng.random(3),
                "f3": rng.random(3),
            }
        )

        mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=models_dir)
        mocker.patch(
            "vanguard.services.inference_engine.build_single_race_features",
            return_value=SingleRaceFeaturesBuildResult(mock_feat_df),
        )
        blended = predict_race("R1")

        invalidate_cache()
        (models_dir / "stage1_ranker.joblib").unlink()
        (models_dir / "stage1_ranking_aux.json").unlink()

        plain = predict_race("R1")

        assert blended.predictions is not None
        assert plain.predictions is not None
        b_probs = np.array([p for _hn, p in blended.predictions])
        p_probs = np.array([p for _hn, p in plain.predictions])
        assert not np.allclose(b_probs, p_probs, rtol=1e-6, atol=1e-6)

    def test_predict_race_honors_calibration_layer_env(self, tmp_path: Path, mocker: MockerFixture) -> None:
        """eval_lomo_platt レイヤ指定時に校正経路が切り替わること."""
        import joblib
        import lightgbm as lgb

        from vanguard.services.inference_engine import (
            RaceScoreLayers,
            RealtimeMlEngineResult,
            invalidate_cache,
            predict_race_score_layers,
        )
        from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

        invalidate_cache()
        rng = np.random.default_rng(55)
        model = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
        x_train = pd.DataFrame(rng.random((50, 3)), columns=["f1", "f2", "f3"])
        y_train = (rng.random(50) > 0.5).astype(int)
        model.fit(x_train, y_train)

        models_dir = tmp_path / "models_layer"
        models_dir.mkdir()
        joblib.dump(model, models_dir / "stage1_model.joblib")
        joblib.dump({"calibrator": None, "method": "none"}, models_dir / "stage1_calibrator.joblib")
        joblib.dump({"te_maps": {}, "global_mean": 0.1}, models_dir / "stage1_te_maps.joblib")
        (models_dir / "stage1_feature_columns.json").write_text(json.dumps(["f1", "f2", "f3"]))

        from sklearn.linear_model import LogisticRegression

        platt = LogisticRegression(C=1e10, solver="lbfgs", max_iter=200)
        platt.fit(np.array([[0.2], [0.8]]), np.array([0, 1]))
        eval_payload = {
            "schema_version": 1,
            "layer_id": "eval_lomo_platt",
            "method": "platt_by_month",
            "default_calibrator": platt,
            "month_calibrators": {"2026-07": platt},
            "metadata": {},
        }
        joblib.dump(eval_payload, models_dir / "stage1_calibrator_eval_lomo_platt.joblib")

        mock_feat_df = pd.DataFrame(
            {
                "race_id": ["202607040201"] * 3,
                "horse_number": [1, 2, 3],
                "horse_cd": ["H1", "H2", "H3"],
                "f1": rng.random(3),
                "f2": rng.random(3),
                "f3": rng.random(3),
            }
        )

        mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=models_dir)
        mocker.patch(
            "vanguard.services.inference_engine.build_single_race_features",
            return_value=SingleRaceFeaturesBuildResult(mock_feat_df),
        )
        mocker.patch.dict("os.environ", {"VANGUARD_STAGE1_CALIBRATION_LAYER": "shadow_dual"})

        invalidate_cache()
        layers = predict_race_score_layers("202607040201")
        assert not isinstance(layers, RealtimeMlEngineResult)
        assert isinstance(layers, RaceScoreLayers)
        assert layers.active_calibration_layer_id == "shadow_dual"
        assert layers.alternate_calibrated_proba_by_horse is not None
        assert layers.alternate_calibration_method == "eval_lomo_platt:2026-07"

    def test_predict_race_disables_ranker_when_column_names_mismatch(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        import joblib
        import lightgbm as lgb

        from vanguard.services.inference_engine import invalidate_cache, predict_race
        from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

        invalidate_cache()
        rng = np.random.default_rng(202)
        x_train = pd.DataFrame(rng.random((80, 3)), columns=["f1", "f2", "f3"])
        y_train = (rng.random(80) > 0.5).astype(int)
        clf = lgb.LGBMClassifier(n_estimators=8, verbosity=-1, random_state=202)
        clf.fit(x_train, y_train)

        x_rank = pd.DataFrame(rng.random((12, 3)), columns=["x", "y", "z"])
        y_rank = np.array([1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0])
        ranker = lgb.LGBMRanker(n_estimators=8, verbosity=-1, objective="lambdarank", random_state=202)
        ranker.fit(x_rank, y_rank, group=np.array([3, 3, 2, 2, 2]))

        mismatch_dir = tmp_path / "models_rank_mis"
        mismatch_dir.mkdir()
        joblib.dump(clf, mismatch_dir / "stage1_model.joblib")
        joblib.dump({"calibrator": None, "method": "none"}, mismatch_dir / "stage1_calibrator.joblib")
        joblib.dump({"te_maps": {}, "global_mean": 0.1}, mismatch_dir / "stage1_te_maps.joblib")
        (mismatch_dir / "stage1_feature_columns.json").write_text(json.dumps(["f1", "f2", "f3"]))
        joblib.dump(ranker, mismatch_dir / "stage1_ranker.joblib")
        (mismatch_dir / "stage1_ranking_aux.json").write_text(
            json.dumps({"ranking_aux_mode": "blend", "ranking_aux_weight": 0.5}),
            encoding="utf-8",
        )

        plain_dir = tmp_path / "models_rank_plain"
        plain_dir.mkdir()
        joblib.dump(clf, plain_dir / "stage1_model.joblib")
        joblib.dump({"calibrator": None, "method": "none"}, plain_dir / "stage1_calibrator.joblib")
        joblib.dump({"te_maps": {}, "global_mean": 0.1}, plain_dir / "stage1_te_maps.joblib")
        (plain_dir / "stage1_feature_columns.json").write_text(json.dumps(["f1", "f2", "f3"]))

        mock_feat_df = pd.DataFrame(
            {
                "race_id": ["R1"] * 3,
                "horse_number": [1, 2, 3],
                "horse_cd": ["H1", "H2", "H3"],
                "f1": rng.random(3),
                "f2": rng.random(3),
                "f3": rng.random(3),
            }
        )
        mock_wrapped = SingleRaceFeaturesBuildResult(mock_feat_df)
        mocker.patch(
            "vanguard.services.inference_engine.build_single_race_features",
            return_value=mock_wrapped,
        )
        resolve_models_dir = mocker.patch("vanguard.services.inference_engine._resolve_models_dir")

        invalidate_cache()
        resolve_models_dir.return_value = mismatch_dir
        mis = predict_race("R1")

        invalidate_cache()
        resolve_models_dir.return_value = plain_dir
        plain = predict_race("R1")

        assert mis.predictions is not None
        assert plain.predictions is not None
        mis_probs = np.array([p for _hn, p in mis.predictions])
        plain_probs = np.array([p for _hn, p in plain.predictions])
        np.testing.assert_allclose(mis_probs, plain_probs, rtol=1e-6, atol=1e-6)

    def test_predict_race_applies_tree_ensemble_blend(self, tmp_path: Path, mocker: MockerFixture) -> None:
        import catboost as cb
        import joblib
        import lightgbm as lgb

        from vanguard.services.inference_engine import invalidate_cache, predict_race
        from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

        invalidate_cache()
        rng = np.random.default_rng(11)
        x_train = pd.DataFrame(rng.random((60, 3)), columns=["f1", "f2", "f3"])
        y_train = (rng.random(60) > 0.5).astype(int)
        lgb_m = lgb.LGBMClassifier(n_estimators=8, verbosity=-1, random_state=11)
        lgb_m.fit(x_train, y_train)
        cat_m = cb.CatBoostClassifier(iterations=8, verbose=False, random_seed=11)
        cat_m.fit(x_train, y_train)

        models_dir = tmp_path / "models_tree_blend"
        models_dir.mkdir()
        joblib.dump(lgb_m, models_dir / "stage1_model.joblib")
        joblib.dump({"calibrator": None, "method": "none"}, models_dir / "stage1_calibrator.joblib")
        joblib.dump({"te_maps": {}, "global_mean": 0.1}, models_dir / "stage1_te_maps.joblib")
        (models_dir / "stage1_feature_columns.json").write_text(json.dumps(["f1", "f2", "f3"]))
        joblib.dump(cat_m, models_dir / "stage1_catboost_model.joblib")
        (models_dir / "stage1_tree_ensemble.json").write_text(
            json.dumps(
                {"schema_version": 1, "ensemble_mode": "blend", "w_lgb": 0.5, "w_cat": 0.5, "w_xgb": 0.0},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        mock_feat_df = pd.DataFrame(
            {
                "race_id": ["R1"] * 3,
                "horse_number": [1, 2, 3],
                "horse_cd": ["H1", "H2", "H3"],
                "f1": rng.random(3),
                "f2": rng.random(3),
                "f3": rng.random(3),
            }
        )
        x_infer = mock_feat_df[["f1", "f2", "f3"]]
        expected = 0.5 * lgb_m.predict_proba(x_infer)[:, 1] + 0.5 * cat_m.predict_proba(x_infer)[:, 1]

        mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=models_dir)
        mocker.patch(
            "vanguard.services.inference_engine.build_single_race_features",
            return_value=SingleRaceFeaturesBuildResult(mock_feat_df),
        )
        result = predict_race("R1")

        assert result.predictions is not None
        got = np.array([p for _hn, p in sorted(result.predictions, key=lambda t: t[0])])
        np.testing.assert_allclose(got, expected, rtol=1e-5, atol=1e-5)


def test_ranking_blend_matches_saved_predictions_csv() -> None:
    """`predictions.csv` の pred_proba が (1-w)*model + w*rank と一致すること (オフライン整合)."""
    aux_path = Path("artifacts/models/stage1_ranking_aux.json")
    if not aux_path.exists():
        pytest.skip("artifacts/models/stage1_ranking_aux.json が無い")
    aux = json.loads(aux_path.read_text(encoding="utf-8"))
    w = float(aux["ranking_aux_weight"])
    bt_root = Path("artifacts/backtest/unified_opt_best_t67_fsd21")
    candidates = sorted(bt_root.glob("*/predictions.csv"))
    if not candidates:
        pytest.skip("artifacts/backtest/unified_opt_best_t67_fsd21/*/predictions.csv が無い")
    need = {"pred_proba", "pred_proba_model_raw", "pred_proba_rank_aux"}
    sample = pd.read_csv(candidates[-1], nrows=1)
    if not need.issubset(sample.columns):
        pytest.skip("predictions.csv に ranking 補助列が無い")
    df = pd.read_csv(candidates[-1], usecols=sorted(need))
    expected = (1.0 - w) * df["pred_proba_model_raw"] + w * df["pred_proba_rank_aux"]
    np.testing.assert_allclose(expected.to_numpy(), df["pred_proba"].to_numpy(), rtol=1e-5, atol=1e-6)


class TestBuildRealtimeCandidates:
    """prediction_service の _build_realtime_candidates のテスト."""

    def test_returns_none_when_predict_returns_none(self, mocker: MockerFixture) -> None:
        from vanguard.analysis.portfolio_simulator import PortfolioParams
        from vanguard.services.inference_engine import RealtimeMlEngineResult
        from vanguard.services.prediction_service import _build_realtime_candidates

        detail = MagicMock()
        detail.race_id = "R1"
        detail.entries = []
        params = PortfolioParams()

        engine_out = RealtimeMlEngineResult(
            predictions=None,
            failure_code="engine_unavailable",
            failure_message="test",
        )
        mocker.patch("vanguard.services.prediction_service.ml_predict_race", return_value=engine_out)
        tickets, diag, ml_probs = _build_realtime_candidates(detail, params=params)
        assert tickets is None
        assert diag.failure_code == "engine_unavailable"
        assert ml_probs is None

    def test_returns_candidates_with_predictions(self, mocker: MockerFixture) -> None:
        from vanguard.analysis.portfolio_simulator import PortfolioParams
        from vanguard.services.inference_engine import RealtimeMlEngineResult
        from vanguard.services.prediction_service import _build_realtime_candidates

        entry1 = MagicMock()
        entry1.horse_number = 1
        entry1.horse_name = "Horse1"
        entry1.odds = 5.0
        entry1.popularity = 1

        entry2 = MagicMock()
        entry2.horse_number = 2
        entry2.horse_name = "Horse2"
        entry2.odds = 10.0
        entry2.popularity = 2

        detail = MagicMock()
        detail.race_id = "R1"
        detail.entries = [entry1, entry2]
        params = PortfolioParams()

        predictions = [(1, 0.3), (2, 0.2)]
        engine_ok = RealtimeMlEngineResult(predictions=predictions, failure_code=None, failure_message=None)
        mocker.patch("vanguard.services.prediction_service.ml_predict_race", return_value=engine_ok)
        result, diag, ml_probs = _build_realtime_candidates(detail, params=params)

        assert result is not None
        assert len(result) > 0
        assert diag.success is True
        assert ml_probs is not None
        assert abs(ml_probs[1] - 0.6) < 1e-9
        assert abs(ml_probs[2] - 0.4) < 1e-9
