"""Meta モデルの本番デプロイ成果物を保存する."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from sklearn.decomposition import PCA

from vanguard.analysis.meta_selection_weights import fit_meta_softmax_temperature, persist_meta_softmax_temperature

logger = structlog.get_logger()

_MODELS_DIR_ENV_KEY = "VANGUARD_MODELS_DIR"
_META_MODEL_FILE = "meta_model.joblib"
_META_FEATURE_COLUMNS_FILE = "meta_feature_columns.json"
_META_FEATURE_FILL_FILE = "meta_feature_fill_values.json"
_META_DEPLOYMENT_META_FILE = "meta_deployment_meta.json"
_META_PCA_FILE = "meta_embedding_pca.joblib"


def _resolve_models_dir() -> Path:
    return Path(os.getenv(_MODELS_DIR_ENV_KEY, "artifacts/models"))


def persist_meta_deployment_artifacts(
    *,
    scoped_df: pd.DataFrame,
    cfg: Any,
    models_dir: Path | None = None,
) -> Path | None:
    """Walk-Forward 完了後、全期間データで再学習し Meta live 用成果物を書き出す.

    Args:
        scoped_df: メタ学習入力 embedding 列付与前でも可。
        cfg: メタ TOML 設定。
        models_dir: 出力先。省略時は ``VANGUARD_MODELS_DIR``。

    Returns:
        書き出し先ディレクトリ。失敗時は None。
    """
    target_dir = models_dir if models_dir is not None else _resolve_models_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    from vanguard.analysis.meta_model_runner import (
        _apply_feature_control,
        _attach_comment_embeddings,
        _build_feature_columns,
    )

    # 循環 import 経路では isinstance(MetaModelConfig) が偽になり得るため属性で判定する。
    if not (hasattr(cfg, "data") and hasattr(cfg, "strategy") and hasattr(cfg, "model")):
        logger.warning("Meta デプロイ成果物をスキップ: メタ学習設定オブジェクトでない")
        return None

    df = _attach_comment_embeddings(scoped_df.copy(), emb_cfg=cfg.text_embedding)
    feature_cols = _build_feature_columns(
        df,
        target_col=cfg.data.target_column,
        aux_target_col=cfg.data.aux_target_column,
    )
    feature_cols = _apply_feature_control(feature_cols, cfg.feature_control)
    if not feature_cols:
        logger.warning("Meta デプロイ成果物をスキップ: 学習可能な特徴量列が空")
        return None

    pca_model: PCA | None = None
    pca_feature_cols: list[str] = []
    if cfg.text_embedding.enabled:
        pca_feature_cols = [f"{cfg.text_embedding.pca_prefix}_{i + 1}" for i in range(cfg.text_embedding.n_components)]
        for col in pca_feature_cols:
            if col not in df.columns:
                df[col] = 0.0
        train_vectors = df["embedding_vector"].dropna().tolist()
        valid_dims = [v.shape[0] for v in train_vectors if isinstance(v, np.ndarray)]
        enough = len(train_vectors) >= max(
            cfg.text_embedding.min_samples_for_pca,
            cfg.text_embedding.n_components,
        )
        if enough and len(set(valid_dims)) == 1:
            pca_model = PCA(n_components=cfg.text_embedding.n_components, random_state=cfg.run.seed)
            pca_model.fit(np.vstack(train_vectors))
            mask = df["embedding_vector"].notna()
            if bool(mask.any()):
                matrix = np.vstack(df.loc[mask, "embedding_vector"].tolist())
                df.loc[mask, pca_feature_cols] = pca_model.transform(matrix)
        else:
            for col in pca_feature_cols:
                df[col] = 0.0

    all_feature_cols = feature_cols + (pca_feature_cols if cfg.text_embedding.enabled else [])
    model_cfg = cfg.model

    unique_dates = sorted(df["race_date"].unique())
    if len(unique_dates) < 3:
        logger.warning("Meta デプロイ成果物をスキップ: 学習日数が不足", n_dates=len(unique_dates))
        return None

    n_valid = max(1, int(len(unique_dates) * 0.2))
    valid_dates = set(unique_dates[-n_valid:])
    fit_df = df[~df["race_date"].isin(valid_dates)].copy()
    valid_df = df[df["race_date"].isin(valid_dates)].copy()
    if len(fit_df) < 100:
        fit_df = df
        valid_df = df

    model = lgb.LGBMRegressor(
        objective=model_cfg.objective,
        metric=model_cfg.metric,
        n_estimators=model_cfg.n_estimators,
        learning_rate=model_cfg.learning_rate,
        max_depth=model_cfg.max_depth,
        num_leaves=model_cfg.num_leaves,
        min_child_samples=model_cfg.min_child_samples,
        min_child_weight=model_cfg.min_child_weight,
        subsample=model_cfg.subsample,
        colsample_bytree=model_cfg.colsample_bytree,
        reg_alpha=model_cfg.reg_alpha,
        reg_lambda=model_cfg.reg_lambda,
        random_state=cfg.run.seed,
        n_jobs=-1,
        verbosity=-1,
    )
    model.fit(
        fit_df[all_feature_cols],
        fit_df[cfg.data.target_column],
        eval_set=[(valid_df[all_feature_cols], valid_df[cfg.data.target_column])],
        eval_metric="l1",
        callbacks=[
            lgb.early_stopping(stopping_rounds=model_cfg.early_stopping_rounds, verbose=False),
            lgb.log_evaluation(period=0),
        ],
    )

    fill_values: dict[str, float] = {}
    for col in all_feature_cols:
        series = pd.to_numeric(df[col], errors="coerce")
        fill_values[col] = float(series.median()) if series.notna().any() else 0.0

    joblib.dump(model, target_dir / _META_MODEL_FILE)
    (target_dir / _META_FEATURE_COLUMNS_FILE).write_text(
        json.dumps(all_feature_cols, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (target_dir / _META_FEATURE_FILL_FILE).write_text(
        json.dumps(fill_values, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    deployment_meta: dict[str, Any] = {
        "schema_version": 1,
        "run_name": cfg.run.name,
        "target_column": cfg.data.target_column,
        "text_embedding_enabled": cfg.text_embedding.enabled,
        "n_feature_columns": len(all_feature_cols),
    }
    (target_dir / _META_DEPLOYMENT_META_FILE).write_text(
        json.dumps(deployment_meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if pca_model is not None:
        joblib.dump(pca_model, target_dir / _META_PCA_FILE)

    if "target_win" in valid_df.columns and len(valid_df) >= 50:
        valid_pred = np.asarray(model.predict(valid_df[all_feature_cols]), dtype=np.float64)
        fit_result = fit_meta_softmax_temperature(
            valid_df["race_id"].to_numpy(),
            valid_pred,
            valid_df["target_win"].astype(int).to_numpy(),
        )
        persist_meta_softmax_temperature(fit=fit_result, models_dir=target_dir)
        deployment_meta["meta_softmax_temperature"] = fit_result.temperature
        deployment_meta["meta_softmax_oof_logloss"] = fit_result.logloss
        (target_dir / _META_DEPLOYMENT_META_FILE).write_text(
            json.dumps(deployment_meta, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    logger.info(
        "Meta デプロイ成果物を保存",
        models_dir=str(target_dir.resolve()),
        n_features=len(all_feature_cols),
        run_name=cfg.run.name,
    )
    return target_dir
