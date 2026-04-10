"""Phase 2/2.5-3.0: LightGBM + CatBoost アンサンブル + Walk-Forward 検証モジュール.

時系列順にデータを分割し、過去データで学習 → 未来データで予測する
Walk-Forward 方式でモデルを評価する。

Phase 2.5: Isotonic Regression キャリブレーション + LambdaRank
Phase 2.6-2.8: オッズ特徴量 + 交互作用 + Target Encoding
Phase 2.9: 条件マッチ拡張特徴量 + 血統 TE
Phase 3.0: CatBoost アンサンブル
Tier 3(B): キャリブレーション手法の比較(Isotonic / Platt / None)
"""

import time
from dataclasses import dataclass, field
from typing import Any, Literal, cast

import catboost as cb
import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
import xgboost as xgb
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss

from vanguard.analysis.features import (
    compute_target_encoding,
    extract_target_encoding_maps,
    get_feature_columns,
    get_target_encoding_columns,
)

logger = structlog.get_logger()

# ---------------------------------------------------------------------------
# モデル設定
# ---------------------------------------------------------------------------

_N_ESTIMATORS = 500
_LEARNING_RATE = 0.05
_MAX_DEPTH = 6
_NUM_LEAVES = 31
_MIN_CHILD_SAMPLES = 50
_SUBSAMPLE = 0.8
_COLSAMPLE_BYTREE = 0.8
_REG_ALPHA = 0.1
_REG_LAMBDA = 1.0
_RANDOM_STATE = 42

_CALIB_SPLIT_RATIO = 0.2
"""学習データのうちキャリブレーション用に確保する割合."""

MIN_TRAIN_DAYS = 30
"""Walk-Forward で最低限必要な学習用レース日数."""

CalibrationMethod = Literal["isotonic", "platt", "none"]
"""キャリブレーション手法の選択肢."""

RoiProxyWeightMode = Literal["none", "linear", "sqrt"]
"""ROI Proxy sample_weight の算出モード."""

EnsembleMode = Literal["blend", "independent"]
"""アンサンブル時の出力モード。blend=加重平均、independent=個別カラム出力."""

Stage1Classifier = Literal["lightgbm", "xgboost"]
"""Walk-Forward 第1段のツリー分類器。CatBoost アンサンブルは lightgbm のみ対応."""

RankingAuxMode = Literal["none", "blend"]
"""補助 Ranking の利用モード。blend=確率ブレンド."""


@dataclass(frozen=True, slots=True)
class TreeEnsembleBlendConfig:
    """推論バンドル用のツリー加重ブレンド設定 (Walk-Forward の blend 脚と一致).

    現行の `inference_engine` は **blend** のみマルチ脚対応とする (`independent` は従来どおり LGBM のみ保存)。
    """

    w_lgb: float
    w_cat: float
    w_xgb: float


@dataclass
class FoldResult:
    """Walk-Forward の 1 フォールドの結果."""

    fold_id: int
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    n_train: int
    n_test: int
    logloss: float
    logloss_calibrated: float = 0.0
    feature_importances: dict[str, float] = field(default_factory=dict)
    permutation_importances: dict[str, float] = field(default_factory=dict)
    shap_importances: dict[str, float] = field(default_factory=dict)


@dataclass
class ModelArtifacts:
    """リアルタイム推論用に永続化するモデルアーティファクト."""

    lgbm_model: lgb.LGBMClassifier | xgb.XGBClassifier
    calibrator: IsotonicRegression | LogisticRegression | None
    calibration_method: CalibrationMethod
    te_maps: dict[str, pd.Series]
    te_global_mean: float
    feature_columns: list[str]
    ranking_ranker: lgb.LGBMRanker | None = None
    ranking_aux_weight: float = 0.0
    ranking_aux_mode: RankingAuxMode = "none"
    catboost_model: cb.CatBoostClassifier | None = None
    xgboost_model: xgb.XGBClassifier | None = None
    tree_ensemble_blend: TreeEnsembleBlendConfig | None = None


@dataclass
class WalkForwardResult:
    """Walk-Forward 全体の結果."""

    predictions: pd.DataFrame
    fold_results: list[FoldResult]
    mean_logloss: float
    mean_logloss_calibrated: float
    feature_importances: dict[str, float]
    permutation_importances: dict[str, float] = field(default_factory=dict)
    shap_importances: dict[str, float] = field(default_factory=dict)
    model_artifacts: ModelArtifacts | None = None


def _compute_permutation_importance(
    model: Any,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    *,
    baseline_logloss: float,
    feature_names: list[str],
    n_repeats: int,
) -> dict[str, float]:
    """単純置換による logloss 悪化量ベース重要度を計算する."""
    if x_test.empty or not feature_names:
        return {}

    rng = np.random.default_rng(_RANDOM_STATE)
    y = y_test.to_numpy()
    out: dict[str, float] = {}
    repeats = max(1, n_repeats)
    for feat in feature_names:
        losses: list[float] = []
        col_values = x_test[feat].to_numpy(copy=True)
        for _ in range(repeats):
            shuffled = col_values.copy()
            rng.shuffle(shuffled)
            x_perm = x_test.copy()
            x_perm[feat] = shuffled
            pred_perm = model.predict_proba(x_perm)[:, 1]
            losses.append(float(log_loss(y, pred_perm)))
        out[feat] = float(np.mean(losses) - baseline_logloss)
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def _compute_shap_importance(
    model: lgb.LGBMClassifier,
    x_test: pd.DataFrame,
    *,
    feature_names: list[str],
    sample_size: int,
) -> dict[str, float]:
    """SHAP(mean absolute contribution) を算出する."""
    if x_test.empty or not feature_names:
        return {}
    sample_n = max(1, min(sample_size, len(x_test)))
    sample_df = x_test if sample_n == len(x_test) else x_test.sample(sample_n, random_state=_RANDOM_STATE)
    contrib = model.predict(sample_df, pred_contrib=True)
    contrib_arr = np.asarray(contrib, dtype=float)
    if contrib_arr.ndim != 2 or contrib_arr.shape[1] < len(feature_names):
        return {}
    # 末尾は base_value のため除外する。
    main_contrib = contrib_arr[:, : len(feature_names)]
    abs_mean = np.mean(np.abs(main_contrib), axis=0)
    out = {feature_names[idx]: float(abs_mean[idx]) for idx in range(len(feature_names))}
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def _build_lgbm_classifier(
    params: dict[str, int | float] | None = None,
    *,
    random_state: int = _RANDOM_STATE,
) -> lgb.LGBMClassifier:
    """LightGBM 分類器を生成する.

    Args:
        params: ハイパーパラメータの上書き辞書。None の場合はデフォルト値を使用する。
        random_state: 乱数シード。
    """
    defaults: dict[str, Any] = {
        "objective": "binary",
        "metric": "binary_logloss",
        "verbosity": -1,
        "n_estimators": _N_ESTIMATORS,
        "learning_rate": _LEARNING_RATE,
        "max_depth": _MAX_DEPTH,
        "num_leaves": _NUM_LEAVES,
        "min_child_samples": _MIN_CHILD_SAMPLES,
        "subsample": _SUBSAMPLE,
        "colsample_bytree": _COLSAMPLE_BYTREE,
        "reg_alpha": _REG_ALPHA,
        "reg_lambda": _REG_LAMBDA,
        "random_state": random_state,
        "n_jobs": -1,
    }
    if params:
        defaults.update(params)
    return lgb.LGBMClassifier(**defaults)


def _build_xgb_classifier(
    params: dict[str, int | float] | None = None,
    *,
    random_state: int = _RANDOM_STATE,
) -> xgb.XGBClassifier:
    """XGBoost 分類器を生成する.

    既定は LightGBM 分類器に概ね対応する数値を置く。詳細は T1-5 で TOML 正本化する。

    Args:
        params: ハイパーパラメータの上書き辞書。None の場合はデフォルト値を使用する。
        random_state: 乱数シード。
    """
    defaults: dict[str, Any] = {
        "objective": "binary:logistic",
        "eval_metric": "logloss",
        "n_estimators": _N_ESTIMATORS,
        "learning_rate": _LEARNING_RATE,
        "max_depth": _MAX_DEPTH,
        "min_child_weight": max(1, _MIN_CHILD_SAMPLES // 10),
        "subsample": _SUBSAMPLE,
        "colsample_bytree": _COLSAMPLE_BYTREE,
        "reg_alpha": _REG_ALPHA,
        "reg_lambda": _REG_LAMBDA,
        "random_state": random_state,
        "n_jobs": -1,
        "tree_method": "hist",
        "verbosity": 0,
    }
    if params:
        defaults.update(params)
    return xgb.XGBClassifier(**defaults)


def _ensemble_tree_weights(
    *,
    ensemble_lgbm_weight: float,
    ensemble_catboost_share_of_secondary: float,
    ensemble_include_xgboost: bool,
) -> tuple[float, float, float]:
    """LGBM / CatBoost / XGBoost のブレンド重み (和 1) を返す.

    - `ensemble_lgbm_weight` を LGBM の重みとし、残り `1 - w_lgb` を副系に配分する。
    - XGB を含む場合、副系のうち CatBoost が占める割合を `ensemble_catboost_share_of_secondary` とする。
    """
    w_lgb = float(ensemble_lgbm_weight)
    if not 0.0 <= w_lgb <= 1.0:
        msg = f"ensemble_lgbm_weight は 0.0 以上 1.0 以下が必要: {w_lgb}"
        raise ValueError(msg)
    share = float(ensemble_catboost_share_of_secondary)
    if not 0.0 <= share <= 1.0:
        msg = f"ensemble_catboost_share_of_secondary は 0.0 以上 1.0 以下が必要: {share}"
        raise ValueError(msg)
    secondary = 1.0 - w_lgb
    if ensemble_include_xgboost:
        return (w_lgb, secondary * share, secondary * (1.0 - share))
    return (w_lgb, secondary, 0.0)


def _build_lgbm_ranker(*, random_state: int = _RANDOM_STATE) -> lgb.LGBMRanker:
    """LightGBM ランキング学習器(LambdaRank)を生成する.

    Args:
        random_state: 乱数シード。
    """
    return lgb.LGBMRanker(
        objective="lambdarank",
        metric="ndcg",
        verbosity=-1,
        n_estimators=_N_ESTIMATORS,
        learning_rate=_LEARNING_RATE,
        max_depth=_MAX_DEPTH,
        num_leaves=_NUM_LEAVES,
        min_child_samples=_MIN_CHILD_SAMPLES,
        subsample=_SUBSAMPLE,
        colsample_bytree=_COLSAMPLE_BYTREE,
        reg_alpha=_REG_ALPHA,
        reg_lambda=_REG_LAMBDA,
        random_state=random_state,
        n_jobs=-1,
        label_gain=[0, 1],
    )


def _compute_roi_proxy_sample_weight(
    *,
    y_true: pd.Series,
    odds: pd.Series,
    mode: RoiProxyWeightMode,
    max_odds_clip: float,
    normalize_weights: bool,
) -> np.ndarray | None:
    """ROI Proxy 用の sample_weight を算出する.

    - mode=none: 重み付けなし (None)
    - mode=linear: `y*(clip(odds)-1) + (1-y)*1`
    """
    if mode == "none":
        return None
    if mode not in {"linear", "sqrt"}:
        msg = f"未知の ROI Proxy 重みモード: {mode}"
        raise ValueError(msg)
    if max_odds_clip < 1.0:
        msg = f"max_odds_clip は 1.0 以上が必要: {max_odds_clip}"
        raise ValueError(msg)

    y_arr = pd.to_numeric(y_true, errors="coerce").to_numpy(dtype=float)
    valid_mask = np.isin(y_arr, [0.0, 1.0])
    if not np.all(valid_mask):
        msg = "target_col は 0/1 の二値である必要がある"
        raise ValueError(msg)

    odds_arr = pd.to_numeric(odds, errors="coerce").to_numpy(dtype=float)
    odds_arr = np.nan_to_num(odds_arr, nan=1.0, posinf=max_odds_clip, neginf=1.0)
    clipped_odds = np.clip(odds_arr, a_min=1.0, a_max=max_odds_clip)

    returns = np.sqrt(clipped_odds) - 1.0 if mode == "sqrt" else clipped_odds - 1.0
    weights = np.where(y_arr == 1.0, returns, 1.0)
    weights = np.clip(weights.astype(float), a_min=1e-6, a_max=None)

    if normalize_weights:
        mean_w = float(np.mean(weights))
        if mean_w > 0.0:
            weights = weights / mean_w

    return weights


def _split_train_calib(
    train_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """学習データを「学習用」と「キャリブレーション用」に時系列分割する.

    学習期間の末尾を Isotonic Regression のフィッティングに使用する。

    Returns:
        (学習用 DataFrame, キャリブレーション用 DataFrame)。
    """
    dates = sorted(train_df["race_date"].unique())
    n_calib = max(1, int(len(dates) * _CALIB_SPLIT_RATIO))
    calib_dates = set(dates[-n_calib:])
    fit_mask = ~train_df["race_date"].isin(calib_dates)
    calib_mask = train_df["race_date"].isin(calib_dates)
    return train_df[fit_mask], train_df[calib_mask]


def _fit_ensemble_oof_stack_logistic(
    *,
    raw_fit_aligned: pd.DataFrame,
    fit_df: pd.DataFrame,
    all_feature_cols: list[str],
    target_col: str,
    lgbm_params: dict[str, int | float] | None,
    catboost_params: dict[str, int | float] | None,
    xgboost_params: dict[str, int | float] | None,
    ensemble_include_xgboost: bool,
    sample_weight: np.ndarray | None,
    random_state: int,
    inner_splits: int,
) -> LogisticRegression | None:
    """fold 内学習データで OOF の基礎モデル予測を作り、ロジスティックでスタックする.

    各 inner split では inner_train のみから Target Encoding を再計算し、
    inner_val に適用する (メタ学習へのテストラベルリークを防ぐ)。

    Returns:
        学習済みメタ分類器。データ不足等で失敗したときは None。
    """
    if len(raw_fit_aligned) != len(fit_df) or not raw_fit_aligned.index.equals(fit_df.index):
        msg = "raw_fit_aligned と fit_df は同一 index・同一長である必要がある"
        raise ValueError(msg)

    u_dates = sorted(raw_fit_aligned["race_date"].unique())
    n_sp = int(inner_splits)
    if n_sp < 2 or len(u_dates) < n_sp + 2:
        return None

    chunks = np.array_split(np.array(u_dates, dtype=object), n_sp)
    n_fit = len(fit_df)
    oof_lgb = np.full(n_fit, np.nan, dtype=np.float64)
    oof_cb = np.full(n_fit, np.nan, dtype=np.float64)
    oof_xgb = np.full(n_fit, np.nan, dtype=np.float64)
    y_fit = fit_df[target_col].to_numpy(dtype=np.int64)

    rs_base = int(random_state)
    for k, val_dates_arr in enumerate(chunks):
        val_dates = set(val_dates_arr.tolist())
        tr_mask = ~raw_fit_aligned["race_date"].isin(val_dates)
        va_mask = raw_fit_aligned["race_date"].isin(val_dates)
        inner_train_raw = raw_fit_aligned.loc[tr_mask]
        inner_val_raw = raw_fit_aligned.loc[va_mask]
        if len(inner_train_raw) < 80 or len(inner_val_raw) < 4:
            return None

        enc_tr = compute_target_encoding(inner_train_raw, inner_train_raw, target_col)
        enc_va = compute_target_encoding(inner_train_raw, inner_val_raw, target_col)
        x_tr = enc_tr[all_feature_cols]
        y_tr = inner_train_raw[target_col]
        x_va = enc_va[all_feature_cols]
        sw_tr: np.ndarray | None = None
        if sample_weight is not None:
            sw_tr = np.asarray(sample_weight, dtype=np.float64)[np.asarray(tr_mask)]

        rs = rs_base + k * 17
        lgb_inner = _build_lgbm_classifier(lgbm_params, random_state=rs)
        if sw_tr is not None:
            lgb_inner.fit(
                x_tr,
                y_tr,
                sample_weight=sw_tr,
                eval_set=[(x_va, inner_val_raw[target_col])],
                callbacks=[lgb.log_evaluation(period=0)],
            )
        else:
            lgb_inner.fit(
                x_tr,
                y_tr,
                eval_set=[(x_va, inner_val_raw[target_col])],
                callbacks=[lgb.log_evaluation(period=0)],
            )

        cb_inner = _build_catboost_classifier(catboost_params)
        if sw_tr is not None:
            cb_pool_tr = cb.Pool(x_tr, y_tr, weight=sw_tr)
            cb_pool_va = cb.Pool(x_va, inner_val_raw[target_col])
            cb_inner.fit(cb_pool_tr, eval_set=cb_pool_va)
        else:
            cb_inner.fit(x_tr, y_tr, eval_set=(x_va, inner_val_raw[target_col]))

        xgb_inner: xgb.XGBClassifier | None = None
        if ensemble_include_xgboost:
            xgb_inner = _build_xgb_classifier(xgboost_params, random_state=rs)
            xgb_kw: dict[str, Any] = {"eval_set": [(x_va, inner_val_raw[target_col])], "verbose": False}
            if sw_tr is not None:
                xgb_inner.fit(x_tr, y_tr, sample_weight=sw_tr, **xgb_kw)
            else:
                xgb_inner.fit(x_tr, y_tr, **xgb_kw)

        pos = fit_df.index.get_indexer(inner_val_raw.index)
        if np.any(pos < 0):
            return None
        oof_lgb[pos] = lgb_inner.predict_proba(enc_va[all_feature_cols])[:, 1]
        oof_cb[pos] = cb_inner.predict_proba(enc_va[all_feature_cols])[:, 1]
        if xgb_inner is not None:
            oof_xgb[pos] = xgb_inner.predict_proba(enc_va[all_feature_cols])[:, 1]

    if not (np.all(np.isfinite(oof_lgb)) and np.all(np.isfinite(oof_cb))):
        return None
    if ensemble_include_xgboost and not np.all(np.isfinite(oof_xgb)):
        return None

    if ensemble_include_xgboost:
        x_stack = np.column_stack([oof_lgb, oof_cb, oof_xgb])
    else:
        x_stack = np.column_stack([oof_lgb, oof_cb])

    meta = LogisticRegression(solver="lbfgs", max_iter=2000, random_state=rs_base)
    try:
        meta.fit(x_stack, y_fit)
    except ValueError:
        return None
    return meta


def _fit_calibrator(
    method: CalibrationMethod,
    calib_pred: np.ndarray,
    calib_y: np.ndarray,
) -> IsotonicRegression | LogisticRegression | None:
    """キャリブレーターを学習して返す."""
    if method == "none":
        return None
    if method == "isotonic":
        iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")
        iso.fit(calib_pred, calib_y)
        return iso
    if method == "platt":
        lr = LogisticRegression(C=1e10, solver="lbfgs", max_iter=1000)
        lr.fit(calib_pred.reshape(-1, 1), calib_y)
        return lr
    return None


def _apply_calibration(
    method: CalibrationMethod,
    calib_pred: np.ndarray,
    calib_y: np.ndarray,
    test_pred: np.ndarray,
) -> np.ndarray:
    """キャリブレーション手法を適用して補正済み予測確率を返す.

    Args:
        method: キャリブレーション手法("isotonic", "platt", "none")。
        calib_pred: キャリブレーション用データの生予測確率。
        calib_y: キャリブレーション用データの正解ラベル。
        test_pred: テストデータの生予測確率。

    Returns:
        補正済み予測確率の配列。
    """
    if method == "none":
        return test_pred

    if method == "isotonic":
        iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")
        iso.fit(calib_pred, calib_y)
        return iso.predict(test_pred)

    if method == "platt":
        lr = LogisticRegression(C=1e10, solver="lbfgs", max_iter=1000)
        lr.fit(calib_pred.reshape(-1, 1), calib_y)
        return lr.predict_proba(test_pred.reshape(-1, 1))[:, 1]

    msg = f"未知のキャリブレーション手法: {method}"
    raise ValueError(msg)


# ---------------------------------------------------------------------------
# Walk-Forward: Classification + Calibration
# ---------------------------------------------------------------------------


def run_walk_forward(
    df: pd.DataFrame,
    target_col: str = "target_win",
    fold_size_days: int = 5,
    *,
    calibration_method: CalibrationMethod = "isotonic",
    include_odds: bool = False,
    tier2: bool = False,
    include_structured_comment: bool = False,
    include_structured_comment_split: bool = False,
    include_mining: bool = False,
    include_burden: bool = True,
    include_expanded: bool = False,
    include_cross: bool = False,
    include_sire_stats: bool = False,
    include_synthetic: bool = False,
    include_prev_k_pilot: bool = False,
    importance_audit_enabled: bool = False,
    importance_audit_top_n: int = 20,
    permutation_n_repeats: int = 3,
    shap_sample_size: int = 5000,
    lgbm_params: dict[str, int | float] | None = None,
    roi_proxy_weight_mode: RoiProxyWeightMode = "none",
    roi_proxy_max_odds_clip: float = 30.0,
    roi_proxy_normalize_weights: bool = True,
    ensemble: bool = False,
    ensemble_lgbm_weight: float = 0.5,
    ensemble_mode: EnsembleMode = "blend",
    catboost_params: dict[str, int | float] | None = None,
    stage1_classifier: Stage1Classifier = "lightgbm",
    xgboost_params: dict[str, int | float] | None = None,
    ensemble_include_xgboost: bool = False,
    ensemble_catboost_share_of_secondary: float = 0.5,
    ranking_aux_mode: RankingAuxMode = "none",
    ranking_aux_weight: float = 0.0,
    ensemble_oof_stacking: bool = False,
    ensemble_oof_stacking_inner_splits: int = 3,
    random_state: int = _RANDOM_STATE,
) -> WalkForwardResult:
    """Walk-Forward 検証を実行する(キャリブレーション補正付き).

    Target Encoding は各 fold で学習期間の train のみから統計を作り test に適用する。
    キャリブレーション用に学習期間を日付分割する場合、TE の統計は fit 側の行のみから計算し、
    キャリブレーション用ホールドアウトのラベルが TE に混入しないようにする。

    Args:
        df: build_features() で特徴量を生成済みの DataFrame。
        target_col: ターゲットカラム名。
        fold_size_days: テスト期間のレース日数。
        calibration_method: キャリブレーション手法("isotonic", "platt", "none")。
        include_odds: オッズ関連特徴量を含めるか(デフォルト False)。
        tier2: Tier 2 特徴量を含めるか(デフォルト False)。
        include_structured_comment: 構造化コメント特徴量を含めるか(デフォルト False)。
        include_structured_comment_split: `kb_sc_*` / `nk_sc_*` 分離特徴量を含めるか。
        include_mining: DM/TM マイニング予測特徴量を含めるか(デフォルト False)。
        include_burden: 物理負荷比率特徴量を含めるか(デフォルト True、3-seed 検証済み)。
        include_expanded: 条件マッチ拡張特徴量を含めるか(デフォルト False)。
        include_cross: 条件適性信頼性+枠順展開クロス特徴量を含めるか(デフォルト False)。
        include_sire_stats: 種牡馬 PiT 産駒成績特徴量を含めるか(デフォルト False)。
        include_synthetic: 合成特徴量(天候/脚質/市場コンセンサス等)を含めるか(デフォルト False)。
        include_prev_k_pilot: 前走順位パイロット列を含めるか(デフォルト False)。
        importance_audit_enabled: Permutation/SHAP 監査を実行するか。
        importance_audit_top_n: 監査対象特徴量数(各 fold の Gain 上位)。
        permutation_n_repeats: Permutation の繰り返し回数。
        shap_sample_size: SHAP 計算時のサンプリング上限。
        lgbm_params: LightGBM ハイパーパラメータの上書き(Optuna 用)。
        roi_proxy_weight_mode: ROI Proxy sample_weight モード。
        roi_proxy_max_odds_clip: ROI Proxy のオッズ上限クリップ値。
        roi_proxy_normalize_weights: True の場合、fold 内で重み平均を 1.0 に正規化する。
        ensemble: True の場合、LightGBM + CatBoost (+ 任意で XGB) のアンサンブル予測を行う。
        ensemble_lgbm_weight: アンサンブル時の LightGBM 重み(0-1)。副系は `1 - weight`。
        ensemble_mode: "blend" は加重平均。"independent" は各脚の確率を個別列へ
            (3 脚時は `pred_proba_xgb` も出力)。
        catboost_params: CatBoost ハイパーパラメータの上書き。
        stage1_classifier: 第1段ツリー分類器。`ensemble=True` 時は `lightgbm` のみ。
            XGB を足す場合は `ensemble_include_xgboost`。
        xgboost_params: XGBoost の上書き。単体 `stage1_classifier="xgboost"` または 3 脚アンサンブル時。
        ensemble_include_xgboost: True で XGB を第3脚として学習し blend に含める (`ensemble=True` 必須)。
        ensemble_catboost_share_of_secondary: 3 脚時、副系 `1-w_lgb` のうち Cat が占める割合(0-1)。残りは XGB。
        ranking_aux_mode: 補助 Ranking の利用モード("none", "blend")。
        ranking_aux_weight: ranking_aux_mode="blend" 時の重み(0-1)。0 は無効。
        ensemble_oof_stacking: True のとき fold 内で日付ブロック OOF を取り、基礎モデルの OOF 予測で
            ロジスティックメタを学習して blend する (T1-3 第二候補)。`ensemble_mode=blend` のみ。
            推論バンドル (T1-6) は出力しない。
        ensemble_oof_stacking_inner_splits: OOF 用日付ブロック数 (2〜8)。
        random_state: LightGBM の乱数シード(デフォルト 42)。

    Returns:
        WalkForwardResult(予測値・フォールド結果・特徴量重要度)。
    """
    # 静的特徴量 + Target Encoding カラム
    static_cols = get_feature_columns(
        include_odds=include_odds,
        expanded=include_expanded,
        tier2=tier2,
        include_structured_comment=include_structured_comment,
        include_structured_comment_split=include_structured_comment_split,
        include_mining=include_mining,
        include_burden=include_burden,
        include_cross=include_cross,
        include_sire_stats=include_sire_stats,
        include_synthetic=include_synthetic,
        include_prev_k_pilot=include_prev_k_pilot,
    )
    te_cols = get_target_encoding_columns()
    available_static = [c for c in static_cols if c in df.columns]

    df = df.sort_values("race_date").reset_index(drop=True)
    unique_dates = sorted(df["race_date"].unique())
    n_dates = len(unique_dates)

    # 全特徴量(静的 + TE)
    all_feature_cols = available_static + te_cols

    do_calibrate = calibration_method != "none"
    if not 0.0 <= ranking_aux_weight <= 1.0:
        msg = f"ranking_aux_weight は 0.0 以上 1.0 以下が必要: {ranking_aux_weight}"
        raise ValueError(msg)
    use_ranking_aux = ranking_aux_mode == "blend" and ranking_aux_weight > 0.0

    if ensemble_include_xgboost and not ensemble:
        msg = "ensemble_include_xgboost は ensemble=True のときのみ指定できる"
        raise ValueError(msg)
    if ensemble and stage1_classifier != "lightgbm":
        msg = (
            "ensemble=True のとき第1段は LightGBM である必要がある (stage1_classifier=lightgbm)。"
            "単体 XGB は ensemble=False と stage1_classifier=xgboost を使うこと。"
            "XGB をアンサンブルに含めるには ensemble_include_xgboost=True とする。"
        )
        raise ValueError(msg)
    if ensemble_oof_stacking:
        if not ensemble:
            msg = "ensemble_oof_stacking は ensemble=True のときのみ指定できる"
            raise ValueError(msg)
        if ensemble_mode != "blend":
            msg = "ensemble_oof_stacking は ensemble_mode=blend のときのみ指定できる"
            raise ValueError(msg)
        if not 2 <= ensemble_oof_stacking_inner_splits <= 8:
            msg = f"ensemble_oof_stacking_inner_splits は 2〜8 である必要がある: {ensemble_oof_stacking_inner_splits}"
            raise ValueError(msg)

    logger.info(
        "Walk-Forward 開始",
        n_dates=n_dates,
        n_static=len(available_static),
        n_te=len(te_cols),
        target=target_col,
        fold_size=fold_size_days,
        calibration=calibration_method,
        ensemble=ensemble,
        ensemble_lgbm_weight=ensemble_lgbm_weight if ensemble else None,
        ensemble_mode=ensemble_mode if ensemble else None,
        stage1_classifier=stage1_classifier,
        ensemble_include_xgboost=ensemble_include_xgboost if ensemble else False,
        ensemble_catboost_share_of_secondary=(
            ensemble_catboost_share_of_secondary if ensemble and ensemble_include_xgboost else None
        ),
        ranking_aux_mode=ranking_aux_mode,
        ranking_aux_weight=ranking_aux_weight if use_ranking_aux else 0.0,
        ensemble_oof_stacking=ensemble_oof_stacking,
        ensemble_oof_stacking_inner_splits=(ensemble_oof_stacking_inner_splits if ensemble_oof_stacking else None),
    )

    all_preds: list[pd.DataFrame] = []
    fold_results: list[FoldResult] = []
    importance_accum: dict[str, float] = {c: 0.0 for c in all_feature_cols}
    permutation_accum: dict[str, float] = {}
    shap_accum: dict[str, float] = {}

    last_lgbm_model: lgb.LGBMClassifier | xgb.XGBClassifier | None = None
    last_ranker: lgb.LGBMRanker | None = None
    last_calibrator: IsotonicRegression | LogisticRegression | None = None
    last_te_maps: dict[str, pd.Series] = {}
    last_te_global_mean: float = 0.0
    last_cb_model: cb.CatBoostClassifier | None = None
    last_xgb_model: xgb.XGBClassifier | None = None
    last_tree_ensemble_blend: TreeEnsembleBlendConfig | None = None

    fold_id = 0
    test_start_idx = MIN_TRAIN_DAYS

    while test_start_idx < n_dates:
        test_end_idx = min(test_start_idx + fold_size_days, n_dates)

        train_dates = unique_dates[:test_start_idx]
        test_dates = unique_dates[test_start_idx:test_end_idx]
        fold_total = max(1, (max(n_dates - MIN_TRAIN_DAYS, 0) + fold_size_days - 1) // fold_size_days)
        fold_started_at = time.perf_counter()

        logger.info(
            "Fold 開始",
            fold_id=fold_id,
            fold_seq=fold_id + 1,
            fold_total=fold_total,
            progress_ratio=f"{(fold_id + 1) / fold_total:.1%}",
            train_start=str(train_dates[0]),
            train_end=str(train_dates[-1]),
            test_start=str(test_dates[0]),
            test_end=str(test_dates[-1]),
        )

        train_mask = df["race_date"].isin(train_dates)
        test_mask = df["race_date"].isin(test_dates)

        full_train_df = df[train_mask]
        test_df = df[test_mask]
        train_before_te = full_train_df.copy()

        if len(full_train_df) < 100 or len(test_df) == 0:
            logger.info(
                "Fold スキップ",
                fold_id=fold_id,
                reason="insufficient_train_or_test",
                n_train=len(full_train_df),
                n_test=len(test_df),
            )
            test_start_idx = test_end_idx
            continue

        # Phase 2.8: Target Encoding - テストは学習期間のみの統計。キャリブ分割時は fit 行の統計のみを使用し、
        # キャリブ行のラベルが TE に混入しないようにする。
        te_train_for_artifacts: pd.DataFrame
        fit_raw_for_stack: pd.DataFrame
        if do_calibrate:
            fit_raw, calib_raw = _split_train_calib(full_train_df)
            if len(fit_raw) >= 100:
                fit_df = compute_target_encoding(fit_raw, fit_raw, target_col)
                calib_df = compute_target_encoding(fit_raw, calib_raw, target_col)
                test_df = compute_target_encoding(fit_raw, test_df, target_col)
                te_train_for_artifacts = fit_raw
                fit_raw_for_stack = fit_raw
            else:
                full_train_df = compute_target_encoding(full_train_df, full_train_df, target_col)
                test_df = compute_target_encoding(full_train_df, test_df, target_col)
                fit_df, calib_df = _split_train_calib(full_train_df)
                if len(fit_df) < 100:
                    fit_df = full_train_df
                    calib_df = full_train_df
                te_train_for_artifacts = train_before_te
                fit_raw_for_stack = train_before_te.reindex(fit_df.index)
        else:
            fit_df = compute_target_encoding(full_train_df, full_train_df, target_col)
            test_df = compute_target_encoding(full_train_df, test_df, target_col)
            calib_df = pd.DataFrame()
            te_train_for_artifacts = train_before_te
            fit_raw_for_stack = train_before_te.reindex(fit_df.index)

        x_fit = fit_df[all_feature_cols]
        y_fit = fit_df[target_col]
        x_test = test_df[all_feature_cols]
        y_test = test_df[target_col]
        ranking_pred_arr: np.ndarray | None = None
        ranking_calib_arr: np.ndarray | None = None

        # LightGBM 学習
        train_started_at = time.perf_counter()
        logger.info(
            "Fold 学習開始",
            fold_id=fold_id,
            n_train=len(fit_df),
            n_test=len(test_df),
            n_features=len(all_feature_cols),
            calibration=calibration_method,
            roi_proxy_weight_mode=roi_proxy_weight_mode,
            stage1_classifier=stage1_classifier,
        )
        if "odds" not in fit_df.columns and roi_proxy_weight_mode != "none":
            msg = "ROI Proxy 重み付けには odds 列が必要である"
            raise ValueError(msg)
        sample_weight = _compute_roi_proxy_sample_weight(
            y_true=y_fit,
            odds=fit_df["odds"] if "odds" in fit_df.columns else pd.Series(dtype=float),
            mode=roi_proxy_weight_mode,
            max_odds_clip=roi_proxy_max_odds_clip,
            normalize_weights=roi_proxy_normalize_weights,
        )
        if stage1_classifier == "lightgbm":
            model = _build_lgbm_classifier(lgbm_params, random_state=random_state)
            if sample_weight is not None:
                model.fit(
                    x_fit,
                    y_fit,
                    sample_weight=sample_weight,
                    eval_set=[(x_test, y_test)],
                    callbacks=[lgb.log_evaluation(period=0)],
                )
            else:
                model.fit(
                    x_fit,
                    y_fit,
                    eval_set=[(x_test, y_test)],
                    callbacks=[lgb.log_evaluation(period=0)],
                )
        else:
            model = _build_xgb_classifier(xgboost_params, random_state=random_state)
            fit_kw: dict[str, Any] = {"eval_set": [(x_test, y_test)], "verbose": False}
            if sample_weight is not None:
                model.fit(x_fit, y_fit, sample_weight=sample_weight, **fit_kw)
            else:
                model.fit(x_fit, y_fit, **fit_kw)
        train_elapsed_sec = time.perf_counter() - train_started_at

        # 補助 Ranking 学習(有効時のみ)
        if use_ranking_aux:
            rank_train_df = fit_df.sort_values(["race_id", "horse_number"])
            rank_test_df = test_df.sort_values(["race_id", "horse_number"])
            x_train_rank = rank_train_df[all_feature_cols]
            y_train_rank = rank_train_df[target_col]
            x_test_rank = rank_test_df[all_feature_cols]
            y_test_rank = rank_test_df[target_col]
            train_groups = rank_train_df.groupby("race_id", sort=False).size().to_numpy()
            test_groups = rank_test_df.groupby("race_id", sort=False).size().to_numpy()

            ranker = _build_lgbm_ranker(random_state=random_state)
            ranker.fit(
                x_train_rank,
                y_train_rank,
                group=train_groups,
                eval_set=[(x_test_rank, y_test_rank)],
                eval_group=[test_groups],
                callbacks=[lgb.log_evaluation(period=0)],
            )

            rank_test_scores = ranker.predict(x_test_rank)
            rank_test_probs = _softmax_by_race(rank_test_df["race_id"].to_numpy(), rank_test_scores)
            ranking_pred_arr = (
                pd.Series(rank_test_probs, index=rank_test_df.index).reindex(test_df.index).to_numpy(dtype=float)
            )

            if len(calib_df) > 0:
                rank_calib_df = calib_df.sort_values(["race_id", "horse_number"])
                rank_calib_scores = ranker.predict(rank_calib_df[all_feature_cols])
                rank_calib_probs = _softmax_by_race(rank_calib_df["race_id"].to_numpy(), rank_calib_scores)
                ranking_calib_arr = (
                    pd.Series(rank_calib_probs, index=rank_calib_df.index).reindex(calib_df.index).to_numpy(dtype=float)
                )

            last_ranker = ranker

        # CatBoost 学習(アンサンブル時のみ)
        cb_model: cb.CatBoostClassifier | None = None
        xgb_model: xgb.XGBClassifier | None = None
        if ensemble:
            cb_train_started_at = time.perf_counter()
            cb_model = _build_catboost_classifier(catboost_params)
            if sample_weight is not None:
                cb_pool_fit = cb.Pool(x_fit, y_fit, weight=sample_weight)
                cb_pool_eval = cb.Pool(x_test, y_test)
                cb_model.fit(cb_pool_fit, eval_set=cb_pool_eval)
            else:
                cb_model.fit(x_fit, y_fit, eval_set=(x_test, y_test))
            cb_elapsed_sec = time.perf_counter() - cb_train_started_at
            train_elapsed_sec += cb_elapsed_sec
        if ensemble and ensemble_include_xgboost:
            xgb_train_started_at = time.perf_counter()
            xgb_model = _build_xgb_classifier(xgboost_params, random_state=random_state)
            xgb_fit_kw: dict[str, Any] = {"eval_set": [(x_test, y_test)], "verbose": False}
            if sample_weight is not None:
                xgb_model.fit(x_fit, y_fit, sample_weight=sample_weight, **xgb_fit_kw)
            else:
                xgb_model.fit(x_fit, y_fit, **xgb_fit_kw)
            train_elapsed_sec += time.perf_counter() - xgb_train_started_at

        logger.info(
            "Fold 学習完了",
            fold_id=fold_id,
            elapsed_sec=f"{train_elapsed_sec:.1f}",
            ensemble=ensemble,
            ensemble_include_xgboost=ensemble_include_xgboost,
        )

        if ensemble:
            w_lgb, w_cat, w_xgb = _ensemble_tree_weights(
                ensemble_lgbm_weight=ensemble_lgbm_weight,
                ensemble_catboost_share_of_secondary=ensemble_catboost_share_of_secondary,
                ensemble_include_xgboost=ensemble_include_xgboost,
            )
        else:
            w_lgb, w_cat, w_xgb = (1.0, 0.0, 0.0)

        stack_meta: LogisticRegression | None = None
        if ensemble_oof_stacking and ensemble and ensemble_mode == "blend" and cb_model is not None:
            sw_stack = np.asarray(sample_weight, dtype=np.float64) if sample_weight is not None else None
            stack_meta = _fit_ensemble_oof_stack_logistic(
                raw_fit_aligned=fit_raw_for_stack,
                fit_df=fit_df,
                all_feature_cols=all_feature_cols,
                target_col=target_col,
                lgbm_params=lgbm_params,
                catboost_params=catboost_params,
                xgboost_params=xgboost_params,
                ensemble_include_xgboost=ensemble_include_xgboost,
                sample_weight=sw_stack,
                random_state=random_state,
                inner_splits=ensemble_oof_stacking_inner_splits,
            )
            if stack_meta is None:
                logger.warning("OOF スタックメタを断念し固定重みブレンドを使用", fold_id=fold_id)
            else:
                coef_flat = np.asarray(stack_meta.coef_, dtype=np.float64).ravel()
                logger.info(
                    "OOF スタックメタ学習済み",
                    fold_id=fold_id,
                    meta_coef=[float(x) for x in coef_flat],
                    meta_intercept=float(stack_meta.intercept_[0]),
                )

        # 生予測
        lgbm_pred = model.predict_proba(x_test)[:, 1]
        cb_pred_arr: np.ndarray | None = None
        xgb_pred_arr: np.ndarray | None = None
        if ensemble and cb_model is not None:
            cb_pred_arr = cb_model.predict_proba(x_test)[:, 1]
            if ensemble_include_xgboost and xgb_model is not None:
                xgb_pred_arr = xgb_model.predict_proba(x_test)[:, 1]
            if ensemble_mode == "blend":
                if stack_meta is not None and cb_pred_arr is not None:
                    if ensemble_include_xgboost and xgb_pred_arr is not None:
                        x_stack_t = np.column_stack([lgbm_pred, cb_pred_arr, xgb_pred_arr])
                    else:
                        x_stack_t = np.column_stack([lgbm_pred, cb_pred_arr])
                    pred_model_raw = stack_meta.predict_proba(x_stack_t)[:, 1]
                elif w_xgb > 0.0 and xgb_pred_arr is not None:
                    pred_model_raw = w_lgb * lgbm_pred + w_cat * cb_pred_arr + w_xgb * xgb_pred_arr
                else:
                    pred_model_raw = w_lgb * lgbm_pred + w_cat * cb_pred_arr
            else:
                pred_model_raw = lgbm_pred
        else:
            pred_model_raw = lgbm_pred
        if use_ranking_aux and ranking_pred_arr is not None:
            pred_raw = (1.0 - ranking_aux_weight) * pred_model_raw + ranking_aux_weight * ranking_pred_arr
        else:
            pred_raw = pred_model_raw
        ll_raw = log_loss(y_test, pred_raw)

        # キャリブレーション(LightGBM ベース。blend 時はブレンド確率にキャリブレーション適用)
        cb_pred_calibrated: np.ndarray | None = None
        xgb_pred_calibrated: np.ndarray | None = None
        if do_calibrate and len(calib_df) > 0:
            lgbm_calib_pred = model.predict_proba(calib_df[all_feature_cols])[:, 1]
            if ensemble and cb_model is not None and ensemble_mode == "blend":
                cb_calib_pred = cb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                if stack_meta is not None:
                    if ensemble_include_xgboost and xgb_model is not None:
                        xgb_calib_pred = xgb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                        x_calib_stack = np.column_stack([lgbm_calib_pred, cb_calib_pred, xgb_calib_pred])
                    else:
                        x_calib_stack = np.column_stack([lgbm_calib_pred, cb_calib_pred])
                    calib_pred_model = stack_meta.predict_proba(x_calib_stack)[:, 1]
                elif w_xgb > 0.0 and xgb_model is not None:
                    xgb_calib_pred = xgb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                    calib_pred_model = w_lgb * lgbm_calib_pred + w_cat * cb_calib_pred + w_xgb * xgb_calib_pred
                else:
                    calib_pred_model = w_lgb * lgbm_calib_pred + w_cat * cb_calib_pred
            else:
                calib_pred_model = lgbm_calib_pred
            if use_ranking_aux and ranking_calib_arr is not None:
                calib_pred = (1.0 - ranking_aux_weight) * calib_pred_model + ranking_aux_weight * ranking_calib_arr
            else:
                calib_pred = calib_pred_model
            pred_calibrated = _apply_calibration(
                calibration_method,
                calib_pred,
                calib_df[target_col].values,
                pred_raw,
            )
            ll_cal = log_loss(y_test, pred_calibrated)

            if ensemble and cb_model is not None and ensemble_mode == "independent" and cb_pred_arr is not None:
                cb_calib_pred_ind = cb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                cb_pred_calibrated = _apply_calibration(
                    calibration_method,
                    cb_calib_pred_ind,
                    calib_df[target_col].values,
                    cb_pred_arr,
                )
            if (
                ensemble
                and ensemble_include_xgboost
                and xgb_model is not None
                and ensemble_mode == "independent"
                and xgb_pred_arr is not None
            ):
                xgb_calib_pred_ind = xgb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                xgb_pred_calibrated = _apply_calibration(
                    calibration_method,
                    xgb_calib_pred_ind,
                    calib_df[target_col].values,
                    xgb_pred_arr,
                )
        else:
            pred_calibrated = pred_raw
            ll_cal = ll_raw

        # 特徴量重要度
        importances = dict(zip(all_feature_cols, model.feature_importances_, strict=True))
        for feat, imp in importances.items():
            importance_accum[feat] += imp

        permutation_importances: dict[str, float] = {}
        shap_importances: dict[str, float] = {}
        if importance_audit_enabled:
            gain_sorted = sorted(importances.items(), key=lambda x: -x[1])
            top_n = max(1, min(importance_audit_top_n, len(gain_sorted)))
            audit_features = [name for name, _ in gain_sorted[:top_n]]
            permutation_importances = _compute_permutation_importance(
                model,
                x_test,
                y_test,
                baseline_logloss=ll_raw,
                feature_names=audit_features,
                n_repeats=permutation_n_repeats,
            )
            if isinstance(model, lgb.LGBMClassifier):
                shap_importances = _compute_shap_importance(
                    model,
                    x_test,
                    feature_names=audit_features,
                    sample_size=shap_sample_size,
                )
            else:
                logger.info(
                    "SHAP 監査は LightGBM のみ対応のためスキップ",
                    fold_id=fold_id,
                    model_type=type(model).__name__,
                )
                shap_importances = {}
            for feat, imp in permutation_importances.items():
                permutation_accum[feat] = permutation_accum.get(feat, 0.0) + float(imp)
            for feat, imp in shap_importances.items():
                shap_accum[feat] = shap_accum.get(feat, 0.0) + float(imp)

        # 予測結果を保存
        output_cols = [
            "race_id",
            "horse_number",
            "race_date",
            "odds",
            "popularity",
            "post_final_position",
            target_col,
            "win_payout",
            "place_payout",
        ]
        if "target_show" in test_df.columns and "target_show" not in output_cols:
            output_cols.append("target_show")
        pred_df = test_df[output_cols].copy()
        pred_df["pred_proba_raw"] = pred_raw
        pred_df["pred_proba"] = pred_calibrated
        if use_ranking_aux and ranking_pred_arr is not None:
            pred_df["pred_proba_model_raw"] = pred_model_raw
            pred_df["pred_proba_rank_aux"] = ranking_pred_arr
        if ensemble and ensemble_mode == "independent" and cb_pred_arr is not None:
            pred_df["pred_proba_cat"] = cb_pred_calibrated if cb_pred_calibrated is not None else cb_pred_arr
        if ensemble and ensemble_mode == "independent" and xgb_pred_arr is not None:
            pred_df["pred_proba_xgb"] = xgb_pred_calibrated if xgb_pred_calibrated is not None else xgb_pred_arr

        all_preds.append(pred_df)

        fr = FoldResult(
            fold_id=fold_id,
            train_start=str(train_dates[0]),
            train_end=str(train_dates[-1]),
            test_start=str(test_dates[0]),
            test_end=str(test_dates[-1]),
            n_train=len(fit_df),
            n_test=len(test_df),
            logloss=ll_raw,
            logloss_calibrated=ll_cal,
            feature_importances=importances,
            permutation_importances=permutation_importances,
            shap_importances=shap_importances,
        )
        fold_results.append(fr)

        last_lgbm_model = model
        last_te_maps, last_te_global_mean = extract_target_encoding_maps(te_train_for_artifacts, target_col)
        if do_calibrate and len(calib_df) > 0:
            lgbm_calib_for_save = model.predict_proba(calib_df[all_feature_cols])[:, 1]
            if ensemble and cb_model is not None and ensemble_mode == "blend":
                cb_calib_for_save = cb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                if stack_meta is not None:
                    if ensemble_include_xgboost and xgb_model is not None:
                        xgb_calib_for_save = xgb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                        x_s = np.column_stack([lgbm_calib_for_save, cb_calib_for_save, xgb_calib_for_save])
                    else:
                        x_s = np.column_stack([lgbm_calib_for_save, cb_calib_for_save])
                    calib_for_save = stack_meta.predict_proba(x_s)[:, 1]
                elif w_xgb > 0.0 and xgb_model is not None:
                    xgb_calib_for_save = xgb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
                    calib_for_save = (
                        w_lgb * lgbm_calib_for_save + w_cat * cb_calib_for_save + w_xgb * xgb_calib_for_save
                    )
                else:
                    calib_for_save = w_lgb * lgbm_calib_for_save + w_cat * cb_calib_for_save
            else:
                calib_for_save = lgbm_calib_for_save
            last_calibrator = _fit_calibrator(calibration_method, calib_for_save, calib_df[target_col].values)
        else:
            last_calibrator = None

        if ensemble and ensemble_mode == "blend" and cb_model is not None:
            last_cb_model = cb_model
            last_xgb_model = xgb_model
            if stack_meta is None:
                last_tree_ensemble_blend = TreeEnsembleBlendConfig(w_lgb=w_lgb, w_cat=w_cat, w_xgb=w_xgb)
            else:
                last_tree_ensemble_blend = None
        if not ensemble:
            last_cb_model = None
            last_xgb_model = None
            last_tree_ensemble_blend = None

        fold_elapsed_sec = time.perf_counter() - fold_started_at
        logger.info(
            "Fold 完了",
            fold_id=fold_id,
            fold_seq=fold_id + 1,
            fold_total=fold_total,
            progress_ratio=f"{(fold_id + 1) / fold_total:.1%}",
            train=f"{fr.train_start}~{fr.train_end}",
            test=f"{fr.test_start}~{fr.test_end}",
            n_train=fr.n_train,
            n_test=fr.n_test,
            logloss_raw=f"{ll_raw:.4f}",
            logloss_cal=f"{ll_cal:.4f}",
            elapsed_sec=f"{fold_elapsed_sec:.1f}",
        )

        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward の結果が空である"
        raise ValueError(msg)

    predictions = pd.concat(all_preds, ignore_index=True)
    mean_ll = float(np.mean([fr.logloss for fr in fold_results]))
    mean_ll_cal = float(np.mean([fr.logloss_calibrated for fr in fold_results]))

    n_folds = len(fold_results)
    avg_importance = {k: v / n_folds for k, v in importance_accum.items()}
    sorted_importance = dict(sorted(avg_importance.items(), key=lambda x: -x[1]))
    sorted_permutation_importance: dict[str, float] = {}
    sorted_shap_importance: dict[str, float] = {}
    if importance_audit_enabled and n_folds > 0:
        avg_perm = {k: v / n_folds for k, v in permutation_accum.items()}
        avg_shap = {k: v / n_folds for k, v in shap_accum.items()}
        sorted_permutation_importance = dict(sorted(avg_perm.items(), key=lambda x: -x[1]))
        sorted_shap_importance = dict(sorted(avg_shap.items(), key=lambda x: -x[1]))

    logger.info(
        "Walk-Forward 完了",
        n_folds=n_folds,
        mean_logloss_raw=f"{mean_ll:.4f}",
        mean_logloss_calibrated=f"{mean_ll_cal:.4f}",
        total_predictions=len(predictions),
    )

    artifacts: ModelArtifacts | None = None
    if last_lgbm_model is not None:
        if use_ranking_aux:
            if ensemble:
                logger.warning(
                    "ranking補助と CatBoost アンサンブル併用時は推論用アーティファクトを保存しない",
                    ranking_aux_mode=ranking_aux_mode,
                )
            elif last_ranker is not None:
                artifacts = ModelArtifacts(
                    lgbm_model=last_lgbm_model,
                    calibrator=last_calibrator,
                    calibration_method=calibration_method,
                    te_maps=last_te_maps,
                    te_global_mean=last_te_global_mean,
                    feature_columns=all_feature_cols,
                    ranking_ranker=last_ranker,
                    ranking_aux_weight=ranking_aux_weight,
                    ranking_aux_mode=ranking_aux_mode,
                )
                logger.info(
                    "ranking補助込みの推論用アーティファクトを構築",
                    ranking_aux_weight=ranking_aux_weight,
                    ranking_aux_mode=ranking_aux_mode,
                )
            else:
                logger.warning(
                    "ranking補助が有効だが最終 fold の ranker が未取得のため推論用アーティファクトを保存しない",
                    ranking_aux_mode=ranking_aux_mode,
                )
        else:
            artifacts = ModelArtifacts(
                lgbm_model=last_lgbm_model,
                calibrator=last_calibrator,
                calibration_method=calibration_method,
                te_maps=last_te_maps,
                te_global_mean=last_te_global_mean,
                feature_columns=all_feature_cols,
                catboost_model=last_cb_model,
                xgboost_model=last_xgb_model,
                tree_ensemble_blend=last_tree_ensemble_blend,
            )
            if last_tree_ensemble_blend is not None:
                logger.info(
                    "ツリーアンサンブル込みの推論用アーティファクトを構築",
                    w_lgb=last_tree_ensemble_blend.w_lgb,
                    w_cat=last_tree_ensemble_blend.w_cat,
                    w_xgb=last_tree_ensemble_blend.w_xgb,
                )

    return WalkForwardResult(
        predictions=predictions,
        fold_results=fold_results,
        mean_logloss=mean_ll,
        mean_logloss_calibrated=mean_ll_cal,
        feature_importances=sorted_importance,
        permutation_importances=sorted_permutation_importance,
        shap_importances=sorted_shap_importance,
        model_artifacts=artifacts,
    )


# ---------------------------------------------------------------------------
# Walk-Forward: LambdaRank
# ---------------------------------------------------------------------------


def run_walk_forward_ranking(
    df: pd.DataFrame,
    target_col: str = "target_win",
    fold_size_days: int = 5,
    *,
    random_state: int = _RANDOM_STATE,
) -> WalkForwardResult:
    """Walk-Forward 検証(LambdaRank 版)を実行する.

    race_id をグループとして、レース内の相対順位を学習する。
    出力スコアは確率ではないため、レース内での softmax 正規化を適用する。

    Args:
        df: build_features() で特徴量を生成済みの DataFrame。
        target_col: ターゲットカラム名。
        fold_size_days: テスト期間のレース日数。
        random_state: LightGBM の乱数シード(デフォルト 42)。

    Returns:
        WalkForwardResult(予測値・フォールド結果・特徴量重要度)。
    """
    static_cols = get_feature_columns(include_odds=False)
    te_cols = get_target_encoding_columns()
    available_static = [c for c in static_cols if c in df.columns]
    all_feature_cols = available_static + te_cols

    df = df.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)
    unique_dates = sorted(df["race_date"].unique())
    n_dates = len(unique_dates)

    logger.info(
        "Walk-Forward(Ranking) 開始",
        n_dates=n_dates,
        n_features=len(all_feature_cols),
        target=target_col,
        fold_size=fold_size_days,
    )

    all_preds: list[pd.DataFrame] = []
    fold_results: list[FoldResult] = []
    importance_accum: dict[str, float] = {c: 0.0 for c in all_feature_cols}

    fold_id = 0
    test_start_idx = MIN_TRAIN_DAYS

    while test_start_idx < n_dates:
        test_end_idx = min(test_start_idx + fold_size_days, n_dates)

        train_dates = unique_dates[:test_start_idx]
        test_dates = unique_dates[test_start_idx:test_end_idx]

        train_mask = df["race_date"].isin(train_dates)
        test_mask = df["race_date"].isin(test_dates)

        train_df = df[train_mask]
        test_df = df[test_mask]

        if len(train_df) < 100 or len(test_df) == 0:
            test_start_idx = test_end_idx
            continue

        # Target Encoding
        train_df = compute_target_encoding(train_df, train_df, target_col)
        test_df = compute_target_encoding(train_df, test_df, target_col)

        x_train = train_df[all_feature_cols]
        y_train = train_df[target_col]
        x_test = test_df[all_feature_cols]
        y_test = test_df[target_col]

        # グループサイズ = 各レースの出走頭数
        train_groups = train_df.groupby("race_id").size().values
        test_groups = test_df.groupby("race_id").size().values

        # LambdaRank 学習
        ranker = _build_lgbm_ranker(random_state=random_state)
        ranker.fit(
            x_train,
            y_train,
            group=train_groups,
            eval_set=[(x_test, y_test)],
            eval_group=[test_groups],
            callbacks=[lgb.log_evaluation(period=0)],
        )

        # ランキングスコア → レース内 softmax で疑似確率に変換
        raw_scores = ranker.predict(x_test)
        pred_proba = _softmax_by_race(test_df["race_id"].values, raw_scores)

        ll = log_loss(y_test, np.clip(pred_proba, 1e-7, 1 - 1e-7))

        # 特徴量重要度
        importances = dict(zip(all_feature_cols, ranker.feature_importances_, strict=True))
        for feat, imp in importances.items():
            importance_accum[feat] += imp

        pred_df = test_df[
            [
                "race_id",
                "horse_number",
                "race_date",
                "odds",
                "popularity",
                "post_final_position",
                target_col,
                "win_payout",
                "place_payout",
            ]
        ].copy()
        pred_df["pred_proba_raw"] = raw_scores
        pred_df["pred_proba"] = pred_proba

        all_preds.append(pred_df)

        fr = FoldResult(
            fold_id=fold_id,
            train_start=str(train_dates[0]),
            train_end=str(train_dates[-1]),
            test_start=str(test_dates[0]),
            test_end=str(test_dates[-1]),
            n_train=len(train_df),
            n_test=len(test_df),
            logloss=ll,
            logloss_calibrated=ll,
            feature_importances=importances,
        )
        fold_results.append(fr)

        logger.info(
            f"Fold(Rank) {fold_id}",
            train=f"{fr.train_start}~{fr.train_end}",
            test=f"{fr.test_start}~{fr.test_end}",
            n_train=fr.n_train,
            n_test=fr.n_test,
            logloss=f"{ll:.4f}",
        )

        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward(Ranking) の結果が空である"
        raise ValueError(msg)

    predictions = pd.concat(all_preds, ignore_index=True)
    mean_ll = float(np.mean([fr.logloss for fr in fold_results]))

    n_folds = len(fold_results)
    avg_importance = {k: v / n_folds for k, v in importance_accum.items()}
    sorted_importance = dict(sorted(avg_importance.items(), key=lambda x: -x[1]))

    logger.info(
        "Walk-Forward(Ranking) 完了",
        n_folds=n_folds,
        mean_logloss=f"{mean_ll:.4f}",
        total_predictions=len(predictions),
    )

    return WalkForwardResult(
        predictions=predictions,
        fold_results=fold_results,
        mean_logloss=mean_ll,
        mean_logloss_calibrated=mean_ll,
        feature_importances=sorted_importance,
    )


def _build_catboost_classifier(
    params: dict[str, int | float] | None = None,
) -> cb.CatBoostClassifier:
    """CatBoost 分類器を生成する.

    Args:
        params: ハイパーパラメータの上書き辞書。None の場合はデフォルト値を使用する。
    """
    defaults: dict[str, Any] = {
        "iterations": 500,
        "learning_rate": 0.05,
        "depth": 6,
        "l2_leaf_reg": 5.0,
        "eval_metric": "Logloss",
        "random_seed": 42,
        "verbose": 0,
        "early_stopping_rounds": 50,
    }
    if params:
        defaults.update(params)
    return cb.CatBoostClassifier(**defaults)


def run_walk_forward_ensemble(
    df: pd.DataFrame,
    target_col: str = "target_win",
    fold_size_days: int = 5,
    *,
    calibrate: bool = True,
    lgbm_weight: float = 0.5,
) -> WalkForwardResult:
    """LightGBM + CatBoost アンサンブルの Walk-Forward 検証.

    両モデルの予測確率を加重平均し、Isotonic Calibration で補正する。

    Args:
        df: build_features() で特徴量を生成済みの DataFrame。
        target_col: ターゲットカラム名。
        fold_size_days: テスト期間のレース日数。
        calibrate: Isotonic Regression で補正するか。
        lgbm_weight: LightGBM の重み(0-1)。CatBoost は 1 - lgbm_weight。

    Returns:
        WalkForwardResult。
    """
    static_cols = get_feature_columns(include_odds=False)
    te_cols = get_target_encoding_columns()
    available_static = [c for c in static_cols if c in df.columns]
    all_feature_cols = available_static + te_cols

    cb_weight = 1.0 - lgbm_weight

    df = df.sort_values("race_date").reset_index(drop=True)
    unique_dates = sorted(df["race_date"].unique())
    n_dates = len(unique_dates)

    logger.info(
        "Walk-Forward(Ensemble) 開始",
        n_dates=n_dates,
        n_features=len(all_feature_cols),
        target=target_col,
        lgbm_weight=lgbm_weight,
        calibrate=calibrate,
    )

    all_preds: list[pd.DataFrame] = []
    fold_results: list[FoldResult] = []
    importance_accum: dict[str, float] = {c: 0.0 for c in all_feature_cols}

    fold_id = 0
    test_start_idx = MIN_TRAIN_DAYS

    while test_start_idx < n_dates:
        test_end_idx = min(test_start_idx + fold_size_days, n_dates)
        train_dates = unique_dates[:test_start_idx]
        test_dates = unique_dates[test_start_idx:test_end_idx]

        train_mask = df["race_date"].isin(train_dates)
        test_mask = df["race_date"].isin(test_dates)

        full_train_df = df[train_mask]
        test_df = df[test_mask]

        if len(full_train_df) < 100 or len(test_df) == 0:
            test_start_idx = test_end_idx
            continue

        # Target Encoding: キャリブ分割時は TE 統計を fit 分のみに限定する。
        if calibrate:
            fit_raw, calib_raw = _split_train_calib(full_train_df)
            if len(fit_raw) >= 100:
                fit_df = compute_target_encoding(fit_raw, fit_raw, target_col)
                calib_df = compute_target_encoding(fit_raw, calib_raw, target_col)
                test_df = compute_target_encoding(fit_raw, test_df, target_col)
            else:
                full_train_df = compute_target_encoding(full_train_df, full_train_df, target_col)
                test_df = compute_target_encoding(full_train_df, test_df, target_col)
                fit_df, calib_df = _split_train_calib(full_train_df)
                if len(fit_df) < 100:
                    fit_df = full_train_df
                    calib_df = full_train_df
        else:
            fit_df = compute_target_encoding(full_train_df, full_train_df, target_col)
            test_df = compute_target_encoding(full_train_df, test_df, target_col)
            calib_df = pd.DataFrame()

        x_fit = fit_df[all_feature_cols]
        y_fit = fit_df[target_col]
        x_test = test_df[all_feature_cols]
        y_test = test_df[target_col]

        # --- LightGBM ---
        lgbm_model = _build_lgbm_classifier(random_state=_RANDOM_STATE)
        lgbm_model.fit(
            x_fit,
            y_fit,
            eval_set=[(x_test, y_test)],
            callbacks=[lgb.log_evaluation(period=0)],
        )
        lgbm_pred = lgbm_model.predict_proba(x_test)[:, 1]

        # --- CatBoost ---
        cb_model = _build_catboost_classifier()
        cb_model.fit(
            x_fit,
            y_fit,
            eval_set=(x_test, y_test),
        )
        cb_pred = cb_model.predict_proba(x_test)[:, 1]

        # --- アンサンブル(加重平均) ---
        pred_raw = lgbm_weight * lgbm_pred + cb_weight * cb_pred
        ll_raw = log_loss(y_test, pred_raw)

        # Isotonic Calibration
        if calibrate and len(calib_df) > 0:
            lgbm_calib = lgbm_model.predict_proba(calib_df[all_feature_cols])[:, 1]
            cb_calib = cb_model.predict_proba(calib_df[all_feature_cols])[:, 1]
            calib_raw = lgbm_weight * lgbm_calib + cb_weight * cb_calib
            iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")
            iso.fit(calib_raw, calib_df[target_col].values)
            pred_calibrated = iso.predict(pred_raw)
            ll_cal = log_loss(y_test, pred_calibrated)
        else:
            pred_calibrated = pred_raw
            ll_cal = ll_raw

        # 特徴量重要度(LightGBM のもの)
        importances = dict(zip(all_feature_cols, lgbm_model.feature_importances_, strict=True))
        for feat, imp in importances.items():
            importance_accum[feat] += imp

        pred_df = test_df[
            [
                "race_id",
                "horse_number",
                "race_date",
                "odds",
                "popularity",
                "post_final_position",
                target_col,
                "win_payout",
                "place_payout",
            ]
        ].copy()
        pred_df["pred_proba_raw"] = pred_raw
        pred_df["pred_proba"] = pred_calibrated
        all_preds.append(pred_df)

        fr = FoldResult(
            fold_id=fold_id,
            train_start=str(train_dates[0]),
            train_end=str(train_dates[-1]),
            test_start=str(test_dates[0]),
            test_end=str(test_dates[-1]),
            n_train=len(fit_df),
            n_test=len(test_df),
            logloss=ll_raw,
            logloss_calibrated=ll_cal,
        )
        fold_results.append(fr)

        logger.info(
            f"Fold(Ens) {fold_id}",
            train=f"{fr.train_start}~{fr.train_end}",
            test=f"{fr.test_start}~{fr.test_end}",
            n_train=fr.n_train,
            n_test=fr.n_test,
            logloss_raw=f"{ll_raw:.4f}",
            logloss_cal=f"{ll_cal:.4f}",
        )

        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward(Ensemble) の結果が空である"
        raise ValueError(msg)

    predictions = pd.concat(all_preds, ignore_index=True)
    mean_ll = float(np.mean([fr.logloss for fr in fold_results]))
    mean_ll_cal = float(np.mean([fr.logloss_calibrated for fr in fold_results]))

    n_folds = len(fold_results)
    avg_importance = {k: v / n_folds for k, v in importance_accum.items()}
    sorted_importance = dict(sorted(avg_importance.items(), key=lambda x: -x[1]))

    logger.info(
        "Walk-Forward(Ensemble) 完了",
        n_folds=n_folds,
        mean_logloss_raw=f"{mean_ll:.4f}",
        mean_logloss_calibrated=f"{mean_ll_cal:.4f}",
        total_predictions=len(predictions),
    )

    return WalkForwardResult(
        predictions=predictions,
        fold_results=fold_results,
        mean_logloss=mean_ll,
        mean_logloss_calibrated=mean_ll_cal,
        feature_importances=sorted_importance,
    )


def _softmax_by_race(race_ids: np.ndarray, scores: np.ndarray) -> np.ndarray:
    """レース単位で softmax を適用し、疑似確率に変換する."""
    result = np.zeros_like(scores, dtype=np.float64)
    unique_races = np.unique(race_ids)
    for rid in unique_races:
        mask = race_ids == rid
        s = scores[mask]
        # 数値安定化のため max を引く
        s_shifted = s - np.max(s)
        exp_s = np.exp(s_shifted)
        result[mask] = exp_s / np.sum(exp_s)
    return result


# ---------------------------------------------------------------------------
# キャリブレーション評価
# ---------------------------------------------------------------------------


def evaluate_calibration(
    predictions: pd.DataFrame,
    target_col: str = "target_win",
    n_bins: int = 10,
) -> pd.DataFrame:
    """キャリブレーション(予測確率 vs 実際の勝率)を評価する.

    Args:
        predictions: run_walk_forward() の predictions。
        target_col: ターゲットカラム名。
        n_bins: ビン数。

    Returns:
        キャリブレーションテーブル。
    """
    y_true = predictions[target_col].values
    y_pred = predictions["pred_proba"].values

    fraction_of_positives, mean_predicted = calibration_curve(
        y_true,
        y_pred,
        n_bins=n_bins,
        strategy="quantile",
    )

    rows = []
    for i in range(len(fraction_of_positives)):
        rows.append(
            {
                "bin": i + 1,
                "mean_pred": mean_predicted[i],
                "actual_rate": fraction_of_positives[i],
                "ratio": fraction_of_positives[i] / mean_predicted[i] if mean_predicted[i] > 0 else 0,
            }
        )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Optuna ハイパーパラメータチューニング
# ---------------------------------------------------------------------------


def run_optuna_tuning(
    df: pd.DataFrame,
    target_col: str = "target_win",
    fold_size_days: int = 5,
    n_trials: int = 50,
    *,
    tier2: bool = False,
    seed: int = 42,
) -> dict[str, object]:
    """Optuna でLightGBM ハイパーパラメータ + キャリブレーション手法を最適化する.

    目的関数は Walk-Forward の平均 LogLoss(calibrated)。
    ROI は不安定なため目的関数に使わず、事後評価する。
    キャリブレーション手法(isotonic / platt)も探索空間に含める。

    Args:
        df: build_features() で特徴量を生成済みの DataFrame。
        target_col: ターゲットカラム名。
        fold_size_days: テスト期間のレース日数。
        n_trials: Optuna の試行回数。
        tier2: Tier 2 特徴量を含めるか。
        seed: `TPESampler` 用の乱数シード。

    Returns:
        最適ハイパーパラメータの辞書(calibration_method キーを含む)。
    """
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial: optuna.Trial) -> float:
        calib_method = cast(
            CalibrationMethod,
            trial.suggest_categorical("calibration_method", ["isotonic", "platt"]),
        )

        params: dict[str, int | float] = {
            "num_leaves": trial.suggest_int("num_leaves", 15, 63),
            "max_depth": trial.suggest_int("max_depth", 4, 8),
            "min_child_samples": trial.suggest_int("min_child_samples", 30, 150),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.1, log=True),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.3, 1.0),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.01, 10.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.1, 50.0, log=True),
            "n_estimators": trial.suggest_int("n_estimators", 300, 800),
        }

        wf = run_walk_forward(
            df,
            target_col=target_col,
            fold_size_days=fold_size_days,
            calibration_method=calib_method,
            include_odds=False,
            tier2=tier2,
            lgbm_params=params,
        )

        logger.info(
            f"Trial {trial.number}",
            logloss_cal=f"{wf.mean_logloss_calibrated:.4f}",
            calibration=calib_method,
            num_leaves=params["num_leaves"],
            reg_alpha=f"{params['reg_alpha']:.3f}",
            reg_lambda=f"{params['reg_lambda']:.3f}",
        )

        return wf.mean_logloss_calibrated

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="minimize",
        study_name="lgbm_hp_calib_tuning",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=n_trials)

    logger.info(
        "Optuna 完了",
        best_logloss=f"{study.best_value:.4f}",
        best_params=study.best_params,
        n_trials=len(study.trials),
    )

    return study.best_params
