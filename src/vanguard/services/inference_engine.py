"""リアルタイム ML 推論エンジン.

保存済み Stage 1 ツリー分類器 (LightGBM または XGBoost、`predict_proba` 互換) をロードし、
`stage1_tree_ensemble.json` がある場合は LGBM / CatBoost / XGBoost を同一重みでブレンドしてから
キャリブレーション・補助 rank ブレンドに渡す。prediction_service から呼ばれ、(horse_number, pred_proba) を返す。
補助 ranker は ``stage1_feature_columns.json`` の列名順と **完全一致** しない場合はロード時にブレンドを無効化する。
(列数のみ一致では不十分。)
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import BetTypeCalibrators, load_calibrators
from vanguard.analysis.features import get_target_encoding_keys
from vanguard.analysis.layer1_t6_market_features import infer_layer1_t6_market_stage_from_feature_columns
from vanguard.analysis.model import _softmax_by_race
from vanguard.services.realtime_features import build_single_race_features
from vanguard.services.stage1_calibration_layer import (
    EvalLomoPlattBundle,
    Stage1CalibrationLayerId,
    WfCalibratorBundle,
    apply_stage1_calibration_layers,
    apply_wf_calibration,
    load_eval_lomo_platt_bundle,
    load_wf_calibrator_bundle,
    resolve_active_layer_id,
)

logger = structlog.get_logger()

_FEATURE_MISSING_FAIL_RATIO = 0.05
_FEATURE_MISSING_FAIL_RATIO_ENV = "VANGUARD_INFERENCE_MISSING_FEATURE_FAIL_RATIO"

_MODELS_DIR_ENV_KEY = "VANGUARD_MODELS_DIR"


@dataclass(frozen=True, slots=True)
class RealtimeMlEngineResult:
    """リアルタイム ML 1 レース推論の結果. 失敗時も理由を保持する."""

    predictions: list[tuple[int, float]] | None
    failure_code: str | None = None
    failure_message: str | None = None
    failure_detail_code: str | None = None
    failure_detail_message: str | None = None


@dataclass(frozen=True, slots=True)
class RaceScoreLayers:
    """1 レース分の生スコアと校正後スコア (レース内未正規化)."""

    horse_numbers: list[int]
    raw_proba_by_horse: dict[int, float]
    calibrated_proba_by_horse: dict[int, float]
    calibration_method: str
    active_calibration_layer_id: str = "wf_default"
    alternate_calibrated_proba_by_horse: dict[int, float] | None = None
    alternate_calibration_method: str | None = None


_MODELS_DIR_DEFAULT = "artifacts/models"

_engine_lock = Lock()
_cached_engine: _InferenceEngineState | None = None
_cached_calibrators: BetTypeCalibrators | None = None

_TREE_BLEND_TOL = 1e-9


class _InferenceEngineState:
    """ロード済みモデルアーティファクトのキャッシュ."""

    def __init__(
        self,
        *,
        lgbm_model: Any,
        calibrator: Any,
        calibration_method: str,
        te_maps: dict[str, pd.Series],
        te_global_mean: float,
        feature_columns: list[str],
        ranking_ranker: Any | None = None,
        ranking_aux_weight: float = 0.0,
        ranking_aux_mode: str = "none",
        tree_blend_weights: tuple[float, float, float] | None = None,
        catboost_model: Any | None = None,
        xgboost_model: Any | None = None,
        stack_meta: Any | None = None,
        stack_meta_include_xgboost: bool = False,
        wf_calibrator_bundle: WfCalibratorBundle | None = None,
        calibration_layer_id: Stage1CalibrationLayerId = "wf_default",
        eval_lomo_bundle: EvalLomoPlattBundle | None = None,
    ) -> None:
        self.lgbm_model = lgbm_model
        self.calibrator = calibrator
        self.calibration_method = calibration_method
        self.te_maps = te_maps
        self.te_global_mean = te_global_mean
        self.feature_columns = feature_columns
        self.ranking_ranker = ranking_ranker
        self.ranking_aux_weight = ranking_aux_weight
        self.ranking_aux_mode = ranking_aux_mode
        self.tree_blend_weights = tree_blend_weights
        self.catboost_model = catboost_model
        self.xgboost_model = xgboost_model
        self.stack_meta = stack_meta
        self.stack_meta_include_xgboost = stack_meta_include_xgboost
        self.wf_calibrator_bundle = wf_calibrator_bundle or WfCalibratorBundle(
            calibrator=calibrator,
            method=calibration_method,
        )
        self.calibration_layer_id = calibration_layer_id
        self.eval_lomo_bundle = eval_lomo_bundle


def _lgbm_sklearn_feature_names(est: Any) -> list[str] | None:
    """LightGBM sklearn 推定器の学習時特徴名を返す (取得できなければ None)."""
    boost = getattr(est, "booster_", None)
    if boost is not None:
        try:
            raw = boost.feature_name()
            if isinstance(raw, list) and raw and all(isinstance(n, str) for n in raw):
                return [str(n) for n in raw]
        except Exception:
            pass
    names = getattr(est, "feature_names_in_", None)
    if names is not None:
        return [str(x) for x in list(names)]
    return None


def _ranking_ranker_aligns_stored_features(ranker: Any, feature_columns: list[str]) -> bool:
    """補助 ranker が分類器と同一の特徴列順で学習されているか."""
    if not feature_columns:
        return True
    expected_n = len(feature_columns)
    names = _lgbm_sklearn_feature_names(ranker)
    if names is not None:
        return names == feature_columns
    n_in = getattr(ranker, "n_features_in_", None)
    if n_in is not None:
        return int(n_in) == expected_n
    return False


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _to_te_maps(value: object) -> dict[str, pd.Series]:
    if not isinstance(value, dict):
        return {}
    te_maps: dict[str, pd.Series] = {}
    for key, map_value in value.items():
        if isinstance(key, str) and isinstance(map_value, pd.Series):
            te_maps[key] = map_value
    return te_maps


def _resolve_models_dir() -> Path:
    return Path(os.getenv(_MODELS_DIR_ENV_KEY, _MODELS_DIR_DEFAULT))


def _load_engine() -> _InferenceEngineState | None:
    """モデルアーティファクトをロードしてキャッシュする."""
    global _cached_engine
    with _engine_lock:
        if _cached_engine is not None:
            return _cached_engine
        models_dir = _resolve_models_dir()
        model_path = models_dir / "stage1_model.joblib"
        if not model_path.exists():
            logger.info("推論モデルが未保存のためスキップ", path=str(model_path))
            return None

        import joblib

        try:
            lgbm_model = joblib.load(model_path)
        except Exception:
            logger.error("stage1 モデルのロードに失敗", path=str(model_path), exc_info=True)
            return None

        calibrator_data: dict[str, object] = {"calibrator": None, "method": "none"}
        calibrator_path = models_dir / "stage1_calibrator.joblib"
        if calibrator_path.exists():
            calibrator_data = joblib.load(calibrator_path)

        wf_bundle = load_wf_calibrator_bundle(models_dir)
        layer_id = resolve_active_layer_id()
        eval_lomo_bundle = load_eval_lomo_platt_bundle(models_dir) if layer_id != "wf_default" else None
        effective_layer_id = layer_id
        if layer_id == "eval_lomo_platt" and eval_lomo_bundle is None:
            logger.warning(
                "eval_lomo_platt 成果物が無いため wf_default で起動",
                models_dir=str(models_dir),
            )
            effective_layer_id = "wf_default"

        te_data_raw: object = {"te_maps": {}, "global_mean": 0.0}
        te_path = models_dir / "stage1_te_maps.joblib"
        if te_path.exists():
            te_data_raw = joblib.load(te_path)
        te_data = te_data_raw if isinstance(te_data_raw, dict) else {}

        feature_columns: list[str] = []
        columns_path = models_dir / "stage1_feature_columns.json"
        if columns_path.exists():
            raw_cols = json.loads(columns_path.read_text(encoding="utf-8"))
            if isinstance(raw_cols, list) and all(isinstance(c, str) for c in raw_cols):
                feature_columns = raw_cols

        model_feature_names = _lgbm_sklearn_feature_names(lgbm_model)
        if model_feature_names:
            if feature_columns and feature_columns != model_feature_names:
                logger.warning(
                    "stage1_feature_columns.json が主分類器の学習時特徴名と不一致のためモデル側を採用した",
                    n_json=len(feature_columns),
                    n_model=len(model_feature_names),
                    json_path=str(columns_path),
                )
            feature_columns = model_feature_names

        ranking_ranker: Any | None = None
        ranking_aux_weight = 0.0
        ranking_aux_mode = "none"
        aux_json_path = models_dir / "stage1_ranking_aux.json"
        ranker_path = models_dir / "stage1_ranker.joblib"
        if aux_json_path.exists() and ranker_path.exists():
            try:
                aux_payload = json.loads(aux_json_path.read_text(encoding="utf-8"))
                ranking_aux_mode = str(aux_payload.get("ranking_aux_mode", "none"))
                ranking_aux_weight = float(aux_payload.get("ranking_aux_weight", 0.0))
                ranking_ranker = joblib.load(ranker_path)
                if ranking_ranker is not None and not _ranking_ranker_aligns_stored_features(
                    ranking_ranker, feature_columns
                ):
                    logger.warning(
                        "補助 ranker の特徴列が stage1_feature_columns.json と不一致のためブレンドを無効化",
                        n_stored=len(feature_columns),
                        ranker_features=_lgbm_sklearn_feature_names(ranking_ranker),
                    )
                    ranking_ranker = None
                    ranking_aux_weight = 0.0
                    ranking_aux_mode = "none"
            except Exception:
                logger.warning("補助 ranker の読込に失敗したため分類器のみ使用", exc_info=True)
                ranking_ranker = None
                ranking_aux_weight = 0.0
                ranking_aux_mode = "none"
        elif aux_json_path.exists() ^ ranker_path.exists():
            logger.warning(
                "stage1_ranking_aux.json と stage1_ranker.joblib の片方のみ存在するため補助ブレンドを無効化",
                has_json=aux_json_path.exists(),
                has_ranker=ranker_path.exists(),
            )

        tree_blend_weights: tuple[float, float, float] | None = None
        catboost_model: Any | None = None
        xgboost_model: Any | None = None
        ens_path = models_dir / "stage1_tree_ensemble.json"
        if ens_path.exists():
            try:
                raw_ens = json.loads(ens_path.read_text(encoding="utf-8"))
                schema_v = int(raw_ens.get("schema_version", 1))
                ens_mode = str(raw_ens.get("ensemble_mode", ""))
                if schema_v == 1 and ens_mode == "blend":
                    wl = float(raw_ens["w_lgb"])
                    wc = float(raw_ens["w_cat"])
                    wx = float(raw_ens["w_xgb"])
                    cat_path = models_dir / "stage1_catboost_model.joblib"
                    xgb_path = models_dir / "stage1_xgboost_model.joblib"
                    blend_ok = True
                    if wc > _TREE_BLEND_TOL:
                        if cat_path.exists():
                            catboost_model = joblib.load(cat_path)
                        else:
                            logger.warning(
                                "ツリーブレンド無効: w_cat>0 だが stage1_catboost_model.joblib が無い",
                                path=str(cat_path),
                            )
                            blend_ok = False
                    if wx > _TREE_BLEND_TOL:
                        if xgb_path.exists():
                            xgboost_model = joblib.load(xgb_path)
                        else:
                            logger.warning(
                                "ツリーブレンド無効: w_xgb>0 だが stage1_xgboost_model.joblib が無い",
                                path=str(xgb_path),
                            )
                            blend_ok = False
                    total = wl + wc + wx
                    if abs(total - 1.0) > 1e-4:
                        logger.error(
                            "ツリーブレンド重みの合計が 1.0 ではない",
                            w_lgb=wl,
                            w_cat=wc,
                            w_xgb=wx,
                            total=total,
                        )
                        blend_ok = False
                    if blend_ok:
                        tree_blend_weights = (wl, wc, wx)
                    else:
                        catboost_model = None
                        xgboost_model = None
            except Exception:
                logger.warning("stage1_tree_ensemble.json の読込に失敗したためツリーブレンドを無効化", exc_info=True)
                tree_blend_weights = None
                catboost_model = None
                xgboost_model = None

        stack_meta: Any | None = None
        stack_meta_include_xgboost = False
        stack_path = models_dir / "stage1_stack_meta.joblib"
        stack_json_path = models_dir / "stage1_stack_meta.json"
        if stack_path.exists():
            try:
                stack_meta = joblib.load(stack_path)
                if stack_json_path.exists():
                    meta_info = json.loads(stack_json_path.read_text(encoding="utf-8"))
                    if isinstance(meta_info, dict):
                        stack_meta_include_xgboost = bool(meta_info.get("include_xgboost", False))
                tree_blend_weights = None
                if catboost_model is None:
                    cat_path = models_dir / "stage1_catboost_model.joblib"
                    if cat_path.exists():
                        catboost_model = joblib.load(cat_path)
                    else:
                        logger.warning(
                            "OOF スタックメタ無効: stage1_catboost_model.joblib が無い",
                            path=str(cat_path),
                        )
                        stack_meta = None
                if stack_meta is not None and stack_meta_include_xgboost and xgboost_model is None:
                    xgb_path = models_dir / "stage1_xgboost_model.joblib"
                    if xgb_path.exists():
                        xgboost_model = joblib.load(xgb_path)
                    else:
                        logger.warning(
                            "OOF スタックメタ無効: include_xgboost だが stage1_xgboost_model.joblib が無い",
                            path=str(xgb_path),
                        )
                        stack_meta = None
            except Exception:
                logger.warning("stage1_stack_meta.joblib の読込に失敗したためスタックメタを無効化", exc_info=True)
                stack_meta = None

        _cached_engine = _InferenceEngineState(
            lgbm_model=lgbm_model,
            calibrator=calibrator_data.get("calibrator"),
            calibration_method=str(calibrator_data.get("method", "none")),
            te_maps=_to_te_maps(te_data.get("te_maps", {})),
            te_global_mean=_to_float(te_data.get("global_mean", 0.0)),
            feature_columns=feature_columns,
            ranking_ranker=ranking_ranker,
            ranking_aux_weight=ranking_aux_weight,
            ranking_aux_mode=ranking_aux_mode,
            tree_blend_weights=tree_blend_weights,
            catboost_model=catboost_model,
            xgboost_model=xgboost_model,
            stack_meta=stack_meta,
            stack_meta_include_xgboost=stack_meta_include_xgboost,
            wf_calibrator_bundle=wf_bundle,
            calibration_layer_id=effective_layer_id,
            eval_lomo_bundle=eval_lomo_bundle,
        )
        rank_blend_on = ranking_ranker is not None and ranking_aux_mode == "blend" and ranking_aux_weight > 0.01
        tree_blend_on = tree_blend_weights is not None
        stack_meta_on = stack_meta is not None
        logger.info(
            "推論エンジンをロード",
            model_path=str(model_path),
            n_features=len(feature_columns),
            calibration=_cached_engine.calibration_method,
            calibration_layer=_cached_engine.calibration_layer_id,
            ranking_aux_enabled=rank_blend_on,
            tree_blend_enabled=tree_blend_on,
            stack_meta_enabled=stack_meta_on,
        )
        return _cached_engine


def invalidate_cache() -> None:
    """キャッシュを無効化する (モデル更新時に呼ぶ)."""
    global _cached_engine, _cached_calibrators
    with _engine_lock:
        _cached_engine = None
        _cached_calibrators = None


def get_bet_type_calibrators() -> BetTypeCalibrators | None:
    """券種別校正モデルをロードしてキャッシュから返す."""
    global _cached_calibrators
    with _engine_lock:
        if _cached_calibrators is not None:
            return _cached_calibrators
        models_dir = _resolve_models_dir()
        _cached_calibrators = load_calibrators(models_dir)
        return _cached_calibrators


def predict_race(race_id: str) -> RealtimeMlEngineResult:
    """1 レースに対してリアルタイム ML 推論を実行する.

    Returns:
        成功時は predictions に (horse_number, pred_proba) のリスト。
        失敗時は predictions が None で failure_code / failure_message が埋まる。
    """
    layers = _infer_race_score_layers(race_id)
    if isinstance(layers, RealtimeMlEngineResult):
        return layers
    results = list(zip(layers.horse_numbers, layers.calibrated_proba_by_horse.values(), strict=True))
    logger.info("リアルタイム推論完了", race_id=race_id, n_entries=len(results))
    return RealtimeMlEngineResult(predictions=results, failure_code=None, failure_message=None)


def predict_race_score_layers(race_id: str) -> RaceScoreLayers | RealtimeMlEngineResult:
    """生スコアと校正後スコアを返す (監査・CAL-LIVE 再シミュ用)."""
    return _infer_race_score_layers(race_id)


def _infer_race_score_layers(race_id: str) -> RaceScoreLayers | RealtimeMlEngineResult:
    engine = _load_engine()
    if engine is None:
        model_path = _resolve_models_dir() / "stage1_model.joblib"
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="engine_unavailable",
            failure_message=(
                f"推論モデルが未配置または読み込めない。期待パス: {model_path} (VANGUARD_MODELS_DIR を確認すること)"
            ),
        )

    layer1_t6_market_stage = infer_layer1_t6_market_stage_from_feature_columns(engine.feature_columns)
    try:
        built = build_single_race_features(race_id, layer1_t6_market_stage=layer1_t6_market_stage)
    except Exception:
        logger.warning("特徴量生成に失敗", race_id=race_id, exc_info=True)
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="feature_build_failed",
            failure_message="特徴量生成中にエラーが発生した (DB 接続・レースデータ・出走表を確認すること)",
        )

    feat_df = built.frame
    if feat_df is None or feat_df.empty:
        logger.warning(
            "特徴量 DataFrame が空",
            race_id=race_id,
            empty_detail_code=built.empty_detail_code,
        )
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="empty_features",
            failure_message="特徴量が空のため推論できない (対象レースのデータ欠損の可能性がある)",
            failure_detail_code=built.empty_detail_code,
            failure_detail_message=built.empty_detail_message,
        )

    feat_df = _apply_target_encoding(feat_df, engine)

    available_cols = [c for c in engine.feature_columns if c in feat_df.columns]
    missing_cols = [c for c in engine.feature_columns if c not in feat_df.columns]
    if missing_cols:
        ratio = len(missing_cols) / max(len(engine.feature_columns), 1)
        fail_ratio = float(os.getenv(_FEATURE_MISSING_FAIL_RATIO_ENV, str(_FEATURE_MISSING_FAIL_RATIO)))
        logger.warning(
            "推論に欠損特徴列がある",
            race_id=race_id,
            missing_count=len(missing_cols),
            missing_ratio=round(ratio, 4),
            missing_sample=missing_cols[:5],
        )
        if ratio > fail_ratio:
            return RealtimeMlEngineResult(
                predictions=None,
                failure_code="missing_features",
                failure_message=(
                    f"必須特徴列の {len(missing_cols)}/{len(engine.feature_columns)} が欠損 "
                    f"(比率 {ratio:.2%} > 閾値 {fail_ratio:.2%})"
                ),
            )
        for col in missing_cols:
            feat_df[col] = np.nan
        available_cols = engine.feature_columns

    x = feat_df[available_cols]

    try:
        lgb_proba = engine.lgbm_model.predict_proba(x)[:, 1]
        if engine.stack_meta is not None:
            if engine.catboost_model is None:
                return RealtimeMlEngineResult(
                    predictions=None,
                    failure_code="engine_unavailable",
                    failure_message="OOF スタックメタ推論に CatBoost モデルが必要だが未配置",
                )
            cb_proba = engine.catboost_model.predict_proba(x)[:, 1]
            if engine.stack_meta_include_xgboost:
                if engine.xgboost_model is None:
                    return RealtimeMlEngineResult(
                        predictions=None,
                        failure_code="engine_unavailable",
                        failure_message="OOF スタックメタ推論に XGBoost モデルが必要だが未配置",
                    )
                xgb_proba = engine.xgboost_model.predict_proba(x)[:, 1]
                x_stack = np.column_stack([lgb_proba, cb_proba, xgb_proba])
            else:
                x_stack = np.column_stack([lgb_proba, cb_proba])
            raw_tree = engine.stack_meta.predict_proba(x_stack)[:, 1]
        elif engine.tree_blend_weights is not None:
            wl, wc, wx = engine.tree_blend_weights
            raw_tree = wl * lgb_proba
            if wc > _TREE_BLEND_TOL and engine.catboost_model is not None:
                raw_tree = raw_tree + wc * engine.catboost_model.predict_proba(x)[:, 1]
            if wx > _TREE_BLEND_TOL and engine.xgboost_model is not None:
                raw_tree = raw_tree + wx * engine.xgboost_model.predict_proba(x)[:, 1]
        else:
            raw_tree = lgb_proba
    except Exception:
        logger.warning("モデル推論に失敗", race_id=race_id, exc_info=True)
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="inference_failed",
            failure_message=("モデル推論 (predict_proba) に失敗した (特徴量列と学習時の不一致などを確認すること)"),
        )

    raw_proba = raw_tree
    if engine.ranking_ranker is not None and engine.ranking_aux_mode == "blend" and engine.ranking_aux_weight > 0.01:
        try:
            rank_scores = engine.ranking_ranker.predict(x)
            race_ids = feat_df["race_id"].astype(str).to_numpy()
            rank_probs = _softmax_by_race(race_ids, np.asarray(rank_scores, dtype=np.float64))
            w = float(engine.ranking_aux_weight)
            raw_proba = (1.0 - w) * raw_tree + w * rank_probs
        except Exception:
            logger.warning("補助 rank ブレンドに失敗したため分類器のみ使用", race_id=race_id, exc_info=True)
            raw_proba = raw_tree

    cal_result = apply_stage1_calibration_layers(
        raw_proba,
        layer_id=engine.calibration_layer_id,
        wf_bundle=engine.wf_calibrator_bundle,
        eval_lomo_bundle=engine.eval_lomo_bundle,
        race_id=race_id,
    )
    calibrated = cal_result.calibrated

    horse_numbers = feat_df["horse_number"].astype(int).tolist()
    raw_by_horse = {hn: float(p) for hn, p in zip(horse_numbers, raw_proba.tolist(), strict=True)}
    cal_by_horse = {hn: float(p) for hn, p in zip(horse_numbers, calibrated.tolist(), strict=True)}
    alt_by_horse: dict[int, float] | None = None
    if cal_result.alternate_calibrated is not None:
        alt_by_horse = {
            hn: float(p) for hn, p in zip(horse_numbers, cal_result.alternate_calibrated.tolist(), strict=True)
        }
    return RaceScoreLayers(
        horse_numbers=horse_numbers,
        raw_proba_by_horse=raw_by_horse,
        calibrated_proba_by_horse=cal_by_horse,
        calibration_method=cal_result.effective_method,
        active_calibration_layer_id=cal_result.active_layer_id,
        alternate_calibrated_proba_by_horse=alt_by_horse,
        alternate_calibration_method=cal_result.alternate_method,
    )


def _apply_target_encoding(df: pd.DataFrame, engine: _InferenceEngineState) -> pd.DataFrame:
    """保存済み TE マッピングを適用する."""
    out = df.copy()
    keys = get_target_encoding_keys(expanded=False)
    for key in keys:
        col_name = f"te_{key}"
        if key in engine.te_maps and key in out.columns:
            out[col_name] = out[key].map(engine.te_maps[key]).fillna(engine.te_global_mean)
        else:
            out[col_name] = engine.te_global_mean
    return out


def _apply_calibration(raw_proba: np.ndarray, engine: _InferenceEngineState) -> np.ndarray:
    """保存済みキャリブレーターで予測確率を補正する (後方互換ラッパー)."""
    return apply_wf_calibration(raw_proba, engine.wf_calibrator_bundle)
