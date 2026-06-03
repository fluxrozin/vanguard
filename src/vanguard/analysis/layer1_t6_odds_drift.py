"""Phase I4: t6 odds → settlement odds drift 補正分析."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, TypedDict

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, SETTLEMENT_ODDS_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band

APPROACH = "layer1_t6_odds_drift"
APPROACH_VERSION = "layer1_t6_odds_drift_v2"

POPULARITY_BANDS: tuple[tuple[str, int, int | None], ...] = (
    ("1", 1, 1),
    ("2-3", 2, 3),
    ("4-6", 4, 6),
    ("7-9", 7, 9),
    ("10+", 10, None),
)

DriftModelVersion = Literal["v1", "v2", "v3"]
MIN_BAND_ROWS = 50


class DriftHoldoutMetrics(TypedDict, total=False):
    available: bool
    n_rows: int
    log_mae: float
    log_median_ae: float
    r2: float | None
    median_ratio_error: float
    settle_correlation: float | None


@dataclass(frozen=True)
class LogOddsDriftModel:
    intercept: float
    slope: float

    def predict_log_settle(self, log_t6: np.ndarray) -> np.ndarray:
        return self.intercept + self.slope * log_t6

    def predict_odds(self, t6_odds: np.ndarray) -> np.ndarray:
        log_t6 = np.log(np.clip(t6_odds, 1.0, None))
        return np.exp(self.predict_log_settle(log_t6))


@dataclass(frozen=True)
class DriftModelBundle:
    version: DriftModelVersion
    global_model: LogOddsDriftModel
    by_odds_band: dict[str, LogOddsDriftModel]
    by_odds_popularity: dict[tuple[str, str], LogOddsDriftModel]


def _assign_popularity_band(popularity: float) -> str:
    if not np.isfinite(popularity) or popularity <= 0:
        return "不明"
    pop = int(popularity)
    for label, lo, hi in POPULARITY_BANDS:
        if hi is None and pop >= lo:
            return label
        if hi is not None and lo <= pop <= hi:
            return label
    return "10+"


def _prepare_odds_pair_df(df: pd.DataFrame) -> pd.DataFrame:
    t6 = pd.to_numeric(df[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    settle = pd.to_numeric(df[SETTLEMENT_ODDS_COLUMN], errors="coerce")
    valid = (t6 > 0) & (settle > 0)
    work = df.loc[valid].copy()
    work["log_t6"] = np.log(work[PRE_RACE_ODDS_T6_COLUMN].astype(float))
    work["log_settle"] = np.log(work[SETTLEMENT_ODDS_COLUMN].astype(float))
    work["odds_band"] = work[PRE_RACE_ODDS_T6_COLUMN].astype(float).map(_assign_odds_band)
    pop_col = "pre_race_popularity_t6" if "pre_race_popularity_t6" in work.columns else "popularity"
    if pop_col in work.columns:
        work["popularity_band"] = pd.to_numeric(work[pop_col], errors="coerce").map(_assign_popularity_band)
    else:
        work["popularity_band"] = "不明"
    return work


def _fit_log_regression(x: np.ndarray, y: np.ndarray) -> LogOddsDriftModel:
    model = LinearRegression()
    model.fit(x.reshape(-1, 1), y)
    return LogOddsDriftModel(intercept=float(model.intercept_), slope=float(model.coef_[0]))


def fit_log_odds_drift_regression(df: pd.DataFrame) -> dict[str, object]:
    """log(settlement_odds) ~ log(t6_odds) の全体回帰."""
    work = _prepare_odds_pair_df(df)
    if work.empty:
        return {"available": False, "reason": "empty"}
    x = work["log_t6"].to_numpy()
    y = work["log_settle"].to_numpy()
    fitted = _fit_log_regression(x, y)
    pred = fitted.predict_log_settle(x)
    resid = y - pred
    return {
        "available": True,
        "n_rows": len(work),
        "intercept": fitted.intercept,
        "slope": fitted.slope,
        "r2": float(1.0 - np.var(resid) / np.var(y)) if np.var(y) > 0 else None,
        "residual_std": float(np.std(resid)),
        "median_ratio": float(np.exp(np.median(y - x))),
        "expected_settlement_formula": "exp(intercept + slope * log(pre_race_odds_t6))",
    }


def fit_band_wise_drift_regression(df: pd.DataFrame) -> list[dict[str, object]]:
    """オッズ帯別 drift 回帰."""
    work = _prepare_odds_pair_df(df)
    rows: list[dict[str, object]] = []
    for band, grp in work.groupby("odds_band", observed=True):
        if len(grp) < MIN_BAND_ROWS:
            continue
        x = grp["log_t6"].to_numpy()
        y = grp["log_settle"].to_numpy()
        fitted = _fit_log_regression(x, y)
        rows.append(
            {
                "odds_band": str(band),
                "n_rows": len(grp),
                "intercept": fitted.intercept,
                "slope": fitted.slope,
                "median_ratio": float(np.exp(np.median(y - x))),
            }
        )
    return rows


def fit_drift_model_bundle(df: pd.DataFrame, *, version: DriftModelVersion) -> DriftModelBundle:
    """drift モデル v1/v2/v3 を fit する (in-sample; LOO は apply 側で窓分離)."""
    work = _prepare_odds_pair_df(df)
    if work.empty:
        msg = "drift fit 用データが空"
        raise ValueError(msg)
    global_model = _fit_log_regression(work["log_t6"].to_numpy(), work["log_settle"].to_numpy())
    by_odds_band: dict[str, LogOddsDriftModel] = {}
    by_odds_popularity: dict[tuple[str, str], LogOddsDriftModel] = {}

    if version in ("v2", "v3"):
        for band, grp in work.groupby("odds_band", observed=True):
            if len(grp) < MIN_BAND_ROWS:
                continue
            by_odds_band[str(band)] = _fit_log_regression(grp["log_t6"].to_numpy(), grp["log_settle"].to_numpy())

    if version == "v3":
        grouped = work.groupby(["odds_band", "popularity_band"], observed=True)
        for keys, grp in grouped:
            key_tuple = (str(keys[0]), str(keys[1])) if isinstance(keys, tuple) else (str(keys), "不明")
            odds_band, pop_band = key_tuple
            if len(grp) < MIN_BAND_ROWS:
                continue
            by_odds_popularity[(odds_band, pop_band)] = _fit_log_regression(
                grp["log_t6"].to_numpy(),
                grp["log_settle"].to_numpy(),
            )

    return DriftModelBundle(
        version=version,
        global_model=global_model,
        by_odds_band=by_odds_band,
        by_odds_popularity=by_odds_popularity,
    )


def _select_model_for_row(
    bundle: DriftModelBundle,
    *,
    odds_band: str,
    popularity_band: str,
) -> LogOddsDriftModel:
    if bundle.version == "v3":
        key = (odds_band, popularity_band)
        if key in bundle.by_odds_popularity:
            return bundle.by_odds_popularity[key]
    if bundle.version in ("v2", "v3") and odds_band in bundle.by_odds_band:
        return bundle.by_odds_band[odds_band]
    return bundle.global_model


def predict_expected_settlement_odds(df: pd.DataFrame, bundle: DriftModelBundle) -> pd.Series:
    """fit 済み drift モデルから expected_settlement_odds を推定する."""
    work = df.copy()
    t6 = pd.to_numeric(work[PRE_RACE_ODDS_T6_COLUMN], errors="coerce").clip(lower=1.0)
    odds_band = t6.map(_assign_odds_band)
    pop_col = "pre_race_popularity_t6" if "pre_race_popularity_t6" in work.columns else "popularity"
    if pop_col in work.columns:
        pop_band = pd.to_numeric(work[pop_col], errors="coerce").map(_assign_popularity_band)
    else:
        pop_band = pd.Series(["不明"] * len(work), index=work.index)

    out = np.full(len(work), np.nan, dtype=float)
    log_t6 = np.log(t6.to_numpy(dtype=float))
    for idx in range(len(work)):
        if not np.isfinite(log_t6[idx]):
            continue
        model = _select_model_for_row(
            bundle,
            odds_band=str(odds_band.iloc[idx]),
            popularity_band=str(pop_band.iloc[idx]),
        )
        out[idx] = float(np.exp(model.predict_log_settle(np.array([log_t6[idx]]))[0]))
    return pd.Series(out, index=work.index)


def estimate_expected_settlement_odds(
    df: pd.DataFrame,
    *,
    global_fit: dict[str, object],
) -> pd.Series:
    """I4 試作: 全体 log 回帰から expected_settlement_odds を推定する."""
    if not global_fit.get("available"):
        msg = "drift 回帰が未推定"
        raise ValueError(msg)
    t6 = pd.to_numeric(df[PRE_RACE_ODDS_T6_COLUMN], errors="coerce").clip(lower=1.0)
    intercept = as_float(global_fit.get("intercept"))
    slope = as_float(global_fit.get("slope"))
    return np.exp(intercept + slope * np.log(t6))


def evaluate_drift_holdout(
    target_df: pd.DataFrame,
    predicted_odds: pd.Series,
) -> DriftHoldoutMetrics:
    """holdout 窓での expected_settlement_odds 精度."""
    work = _prepare_odds_pair_df(target_df)
    if work.empty:
        return {"available": False}
    pred = pd.to_numeric(predicted_odds.reindex(work.index), errors="coerce")
    valid = pred > 0
    if not valid.any():
        return {"available": False}
    actual = work.loc[valid, "log_settle"].to_numpy()
    pred_log = np.log(pred.loc[valid].to_numpy(dtype=float))
    resid = actual - pred_log
    settle = work.loc[valid, SETTLEMENT_ODDS_COLUMN].astype(float).to_numpy()
    pred_vals = pred.loc[valid].to_numpy(dtype=float)
    corr = float(np.corrcoef(settle, pred_vals)[0, 1]) if len(settle) > 1 else None
    return {
        "available": True,
        "n_rows": int(valid.sum()),
        "log_mae": float(np.mean(np.abs(resid))),
        "log_median_ae": float(np.median(np.abs(resid))),
        "r2": float(1.0 - np.var(resid) / np.var(actual)) if np.var(actual) > 0 else None,
        "median_ratio_error": float(np.median(np.abs(np.exp(resid) - 1.0))),
        "settle_correlation": corr,
    }


def apply_loo_expected_settlement_odds(
    pool: pd.DataFrame,
    *,
    version: DriftModelVersion,
    eval_windows: tuple[str, ...],
    fit_pool_for_target: Callable[[pd.DataFrame, str], pd.DataFrame],
) -> tuple[pd.Series, dict[str, object]]:
    """leave-one-eval-window-out で expected_settlement_odds を推定する."""
    out = pd.Series(np.nan, index=pool.index, dtype=float)
    loo_results: dict[str, object] = {}
    fit_summaries: dict[str, object] = {}

    for target_window in eval_windows:
        target_mask = pool["window"] == target_window
        if not target_mask.any():
            continue
        fit_pool = fit_pool_for_target(pool, target_window)
        target_pool = pool.loc[target_mask]
        bundle = fit_drift_model_bundle(fit_pool, version=version)
        predicted = predict_expected_settlement_odds(target_pool, bundle)
        out.loc[target_mask] = predicted
        holdout = evaluate_drift_holdout(target_pool, predicted)
        loo_results[target_window] = holdout
        fit_summaries[target_window] = {
            "fit_window": [w for w in eval_windows if w != target_window],
            "global_intercept": bundle.global_model.intercept,
            "global_slope": bundle.global_model.slope,
            "n_odds_band_models": len(bundle.by_odds_band),
            "n_odds_popularity_models": len(bundle.by_odds_popularity),
        }

    return out, {
        "version": version,
        "protocol": "leave_one_eval_window_out",
        "holdout_by_window": loo_results,
        "fit_by_window": fit_summaries,
    }


def assess_drift_leak_risk(
    pool: pd.DataFrame,
    predicted_odds: pd.Series,
) -> dict[str, object]:
    """drift 補正のリークリスク指標 (的中/外れ・人気/穴・settlement 近似度)."""
    work = _prepare_odds_pair_df(pool)
    if work.empty:
        return {"available": False, "reason": "empty"}
    pred = pd.to_numeric(predicted_odds.reindex(work.index), errors="coerce")
    valid = pred > 0
    work = work.loc[valid].copy()
    pred = pred.loc[valid]
    work["predicted_settle"] = pred.astype(float)
    work["actual_settle"] = work[SETTLEMENT_ODDS_COLUMN].astype(float)
    work["pred_ratio"] = work["predicted_settle"] / work[PRE_RACE_ODDS_T6_COLUMN].astype(float)
    work["actual_ratio"] = work["actual_settle"] / work[PRE_RACE_ODDS_T6_COLUMN].astype(float)
    work["is_hit"] = pd.to_numeric(work.get("target_win", 0), errors="coerce").fillna(0).astype(int)

    hit = work[work["is_hit"] == 1]
    miss = work[work["is_hit"] == 0]
    fav = work[work["popularity_band"].isin(["1", "2-3"])]
    long = work[work["popularity_band"].isin(["7-9", "10+"])]

    settle_corr = float(work["predicted_settle"].corr(work["actual_settle"]))
    exact_match_rate = float(np.mean(np.isclose(work["predicted_settle"], work["actual_settle"], rtol=0, atol=1e-6)))

    def _ratio_block(frame: pd.DataFrame) -> dict[str, object]:
        if frame.empty:
            return {"available": False, "n_rows": 0}
        return {
            "available": True,
            "n_rows": len(frame),
            "mean_pred_ratio": float(frame["pred_ratio"].mean()),
            "mean_actual_ratio": float(frame["actual_ratio"].mean()),
            "median_pred_ratio": float(frame["pred_ratio"].median()),
            "median_actual_ratio": float(frame["actual_ratio"].median()),
        }

    flags: list[str] = []
    if settle_corr >= 0.98:
        flags.append("predicted_settle が actual_settle と高相関 (>=0.98) — 近似しすぎの疑い")
    if exact_match_rate >= 0.05:
        flags.append("predicted==actual の一致率が高い — settlement 直接利用の疑い")
    if not hit.empty and not miss.empty:
        hit_pred = float(hit["pred_ratio"].mean())
        miss_pred = float(miss["pred_ratio"].mean())
        if abs(hit_pred - miss_pred) > 0.15:
            flags.append("的中/外れで drift 予測比が大きく乖離 (>0.15)")

    return {
        "available": True,
        "settle_correlation": settle_corr,
        "exact_match_rate": exact_match_rate,
        "hit_vs_miss": {
            "hit": _ratio_block(hit),
            "miss": _ratio_block(miss),
            "pred_ratio_delta_hit_minus_miss": float(hit["pred_ratio"].mean() - miss["pred_ratio"].mean())
            if not hit.empty and not miss.empty
            else None,
        },
        "favorite_vs_longshot": {
            "favorite_1_3": _ratio_block(fav),
            "longshot_7_plus": _ratio_block(long),
        },
        "leak_risk_flags": flags,
        "leak_risk_level": "high" if flags else "low",
    }


def analyze_odds_drift(df: pd.DataFrame) -> dict[str, object]:
    """Phase I4 統合 drift 分析 (in-sample 参考)."""
    global_fit = fit_log_odds_drift_regression(df)
    band_fits = fit_band_wise_drift_regression(df)
    work = _prepare_odds_pair_df(df)
    pop_fits: list[dict[str, object]] = []
    if "popularity_band" in work.columns:
        for band, grp in work.groupby("popularity_band", observed=True):
            if len(grp) < MIN_BAND_ROWS:
                continue
            ratio = grp["log_settle"] - grp["log_t6"]
            pop_fits.append(
                {
                    "popularity_band": str(band),
                    "n_rows": len(grp),
                    "median_log_ratio": float(ratio.median()),
                    "median_ratio": float(np.exp(ratio.median())),
                }
            )
    return {
        "available": global_fit.get("available", False),
        "global_regression": global_fit,
        "by_odds_band": band_fits,
        "by_popularity_band": pop_fits,
        "note": "補正は EV 計算候補。Phase I では分析のみ (戦略側への即適用禁止)。",
    }
