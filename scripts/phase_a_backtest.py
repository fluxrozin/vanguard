"""Phase A-3a: Tier 0 の 35 特徴量で 6 年データ Walk-Forward バックテスト.

feature-screening-plan.md §5.3 に基づく拡張ウィンドウ Walk-Forward を実行し、
P(win) / P(top3) の両モデルで年別・ゾーン別 ROI を算出する。

スクレイピング未完了のため:
  - prev_speed_nishida -> prev_speed_figure (JV-Data) で代替
  - discourse_eval_ord -> 除外
"""

import datetime
import sys
from dataclasses import dataclass, field
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from scipy import stats
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import log_loss

from vanguard.analysis.data_loader import build_backtest_dataframe
from vanguard.analysis.features import (
    build_features,
    compute_target_encoding,
    get_target_encoding_columns,
)
from vanguard.config import settings_analysis

logger = structlog.get_logger()

TIER0_FEATURES_35 = [
    "horse_win_rate",
    "horse_show_rate",
    "horse_total_starts",
    "horse_front_runner_prob",
    "horse_course_show_rate",
    "horse_course_starts",
    "horse_race_count",
    "jockey_career_win_rate",
    "jockey_career_starts",
    "jockey_year_win_rate",
    "jockey_year_starts",
    "jockey_course_win_rate",
    "jockey_course_starts",
    "trainer_career_win_rate",
    "trainer_career_starts",
    "prev_position",
    "prev_last_3f",
    "prev_speed_figure",
    "interval_days",
    "distance",
    "starter_count",
    "bracket_number",
    "horse_number",
    "impost_weight",
    "body_weight",
    "signed_weight_diff",
    "horse_age",
    "post_dm_rank",
    "track_type",
    "track_condition_ord",
    "sex_encoded",
    "jockey_course_edge",
    "ability_vs_market",
    "front_runner_short_straight",
]

QUARTERLY_FOLDS = [
    ("2024-01-01", "2024-03-31"),
    ("2024-04-01", "2024-06-30"),
    ("2024-07-01", "2024-09-30"),
    ("2024-10-01", "2024-12-31"),
    ("2025-01-01", "2025-03-31"),
    ("2025-04-01", "2025-06-30"),
    ("2025-07-01", "2025-09-30"),
    ("2025-10-01", "2025-12-31"),
    ("2026-01-01", "2026-02-28"),
]

TRAIN_START = pd.Timestamp("2020-01-01")


@dataclass
class FoldMetrics:
    """1 フォールドの評価指標."""

    fold_id: int
    test_start: str
    test_end: str
    n_train: int
    n_test: int
    logloss_raw: float
    logloss_cal: float
    importances: dict[str, float] = field(default_factory=dict)


def _build_lgbm(params: dict[str, Any] | None = None) -> lgb.LGBMClassifier:  # ty: ignore[possibly-missing-attribute]
    """デフォルトパラメータの LightGBM を生成する."""
    defaults: dict[str, Any] = {
        "objective": "binary",
        "metric": "binary_logloss",
        "verbosity": -1,
        "n_estimators": 500,
        "learning_rate": 0.05,
        "max_depth": 6,
        "num_leaves": 31,
        "min_child_samples": 50,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "reg_alpha": 0.1,
        "reg_lambda": 1.0,
        "random_state": 42,
        "n_jobs": -1,
    }
    if params:
        defaults.update(params)
    return lgb.LGBMClassifier(**defaults)  # ty: ignore[possibly-missing-attribute]


def prepare_data() -> pd.DataFrame:
    """バックテスト用 DataFrame を構築し、35 特徴量用に加工する."""
    logger.info("データロード開始")
    df = build_backtest_dataframe()
    df = build_features(df)

    # prev_speed_nishida → prev_speed_figure で代替
    if "prev_speed_figure" not in df.columns and "prev_speed_nishida" in df.columns:
        df["prev_speed_figure"] = df["prev_speed_nishida"]
    elif "prev_speed_figure" not in df.columns:
        # prev_speed_figure not available from data_loader
        df["prev_speed_figure"] = np.nan

    # ターゲット: P(top3)
    df["target_top3"] = (df["post_final_position"] <= 3).astype(int)
    df["target_top2"] = (df["post_final_position"] <= 2).astype(int)

    # race_date を Timestamp に統一
    df["race_date"] = pd.to_datetime(df["race_date"])

    logger.info("データ準備完了", rows=len(df), columns=len(df.columns))
    return df


def run_expanding_walk_forward(
    df: pd.DataFrame,
    feature_cols: list[str],
    target_col: str = "target_win",
    lgbm_params: dict | None = None,
) -> tuple[pd.DataFrame, list[FoldMetrics]]:
    """拡張ウィンドウ Walk-Forward を実行する.

    学習データは常に TRAIN_START から開始し、テスト期間を四半期ごとにスライドする。

    Returns:
        (予測結果 DataFrame, フォールド評価指標リスト)
    """
    te_cols = get_target_encoding_columns()
    available_features = [c for c in feature_cols if c in df.columns]
    all_cols = available_features + te_cols

    logger.info(
        "Walk-Forward 開始",
        target=target_col,
        n_features=len(available_features),
        n_te=len(te_cols),
        n_folds=len(QUARTERLY_FOLDS),
    )

    all_preds: list[pd.DataFrame] = []
    fold_metrics: list[FoldMetrics] = []

    for fold_id, (test_start_str, test_end_str) in enumerate(QUARTERLY_FOLDS):
        test_start = pd.Timestamp(test_start_str)
        test_end = pd.Timestamp(test_end_str)

        train_mask = (df["race_date"] >= TRAIN_START) & (df["race_date"] < test_start)
        test_mask = (df["race_date"] >= test_start) & (df["race_date"] <= test_end)

        train_df = df[train_mask].copy()
        test_df = df[test_mask].copy()

        if len(train_df) < 1000 or len(test_df) == 0:
            logger.warning(f"Fold {fold_id}: データ不足、スキップ", n_train=len(train_df), n_test=len(test_df))
            continue

        # Target Encoding (train only -> apply to test)
        train_df = compute_target_encoding(train_df, train_df, target_col)
        test_df = compute_target_encoding(train_df, test_df, target_col)

        # キャリブレーション用に学習の末尾 20% を分離
        train_dates = sorted(train_df["race_date"].unique())
        n_calib = max(1, int(len(train_dates) * 0.2))
        calib_dates = set(train_dates[-n_calib:])
        fit_mask = ~train_df["race_date"].isin(calib_dates)
        calib_mask = train_df["race_date"].isin(calib_dates)

        fit_df = train_df[fit_mask]
        calib_df = train_df[calib_mask]

        if len(fit_df) < 500:
            fit_df = train_df
            calib_df = train_df

        x_fit = fit_df[all_cols]
        y_fit = fit_df[target_col]
        x_test = test_df[all_cols]
        y_test = test_df[target_col]

        model = _build_lgbm(lgbm_params)
        model.fit(
            x_fit,
            y_fit,
            eval_set=[(x_test, y_test)],
            callbacks=[lgb.log_evaluation(period=0)],
        )

        pred_raw = model.predict_proba(x_test)[:, 1]
        ll_raw = log_loss(y_test, pred_raw)

        # Isotonic Calibration
        calib_pred = model.predict_proba(calib_df[all_cols])[:, 1]
        iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")
        iso.fit(calib_pred, calib_df[target_col].values)
        pred_cal = iso.predict(pred_raw)
        ll_cal = log_loss(y_test, pred_cal)

        importances = dict(zip(all_cols, model.feature_importances_, strict=True))

        pred_df = test_df[
            [
                "race_id",
                "horse_number",
                "race_date",
                "odds",
                "popularity",
                "post_final_position",
                "win_payout",
                "place_payout",
                target_col,
            ]
        ].copy()
        pred_df["pred_proba_raw"] = pred_raw
        pred_df["pred_proba"] = pred_cal

        all_preds.append(pred_df)

        fm = FoldMetrics(
            fold_id=fold_id,
            test_start=test_start_str,
            test_end=test_end_str,
            n_train=len(train_df),
            n_test=len(test_df),
            logloss_raw=ll_raw,
            logloss_cal=ll_cal,
            importances=importances,
        )
        fold_metrics.append(fm)

        logger.info(
            f"Fold {fold_id}: {test_start_str} ~ {test_end_str}",
            n_train=len(train_df),
            n_test=len(test_df),
            ll_raw=f"{ll_raw:.4f}",
            ll_cal=f"{ll_cal:.4f}",
        )

    if not all_preds:
        logger.error("全フォールドが空")
        sys.exit(1)

    predictions = pd.concat(all_preds, ignore_index=True)
    logger.info("Walk-Forward 完了", total_predictions=len(predictions), n_folds=len(fold_metrics))
    return predictions, fold_metrics


def evaluate_zone_roi(
    preds: pd.DataFrame,
    target_col: str = "target_win",
    bet_type: str = "win",
) -> pd.DataFrame:
    """ゾーン別・年別 ROI を算出する."""
    cfg = settings_analysis
    results = []

    # odds でゾーン分類
    zones = [
        ("ALL", 0.0, 9999.0),
        ("A(1-4.9)", 1.0, 5.0),
        ("B(5-19.9)", 5.0, 20.0),
        ("C(20+)", 20.0, 9999.0),
    ]

    for zone_name, lo, hi in zones:
        zone = preds[(preds["odds"] >= lo) & (preds["odds"] < hi)].copy()
        if len(zone) == 0:
            continue

        # レース内 TOP 確率を取得
        zone["race_top_prob"] = zone.groupby("race_id")["pred_proba"].transform("max")
        zone["is_top"] = zone["pred_proba"] == zone["race_top_prob"]

        # signal: race-level top probability x zone
        signal = zone["is_top"]
        bet = zone[signal]
        n_bets = len(bet)

        if n_bets == 0:
            continue

        if bet_type == "win":
            is_hit = bet["post_final_position"] == 1
            capped = bet["odds"].clip(upper=cfg.odds_cap)
            roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))
            returned_085 = float(np.sum(is_hit.values * capped.values * cfg.alpha_strict))
            returned_090 = float(np.sum(is_hit.values * capped.values * cfg.alpha_standard))
        else:
            is_hit = bet["post_final_position"] <= 3
            roi_raw = float(bet["place_payout"].sum() / (n_bets * 100))
            capped = bet["odds"].clip(upper=cfg.odds_cap)
            odds_ratio = (capped.values / bet["odds"].values.clip(min=0.01)).astype(float)
            returned_085 = float(np.sum(bet["place_payout"].values * odds_ratio * cfg.alpha_strict) / 100)
            returned_090 = float(np.sum(bet["place_payout"].values * odds_ratio * cfg.alpha_standard) / 100)

        n_hits = int(is_hit.sum())
        roi_085 = returned_085 / n_bets if n_bets > 0 else 0
        roi_090 = returned_090 / n_bets if n_bets > 0 else 0

        # 年別 ROI
        bet_with_year = bet.copy()
        bet_with_year["year"] = pd.to_datetime(bet_with_year["race_date"]).dt.year
        yearly = {}
        for yr in sorted(bet_with_year["year"].unique()):
            yr_bet = bet_with_year[bet_with_year["year"] == yr]
            if bet_type == "win":
                yr_hits = yr_bet["post_final_position"] == 1
                yr_capped = yr_bet["odds"].clip(upper=cfg.odds_cap)
                yr_roi = float(np.sum(yr_hits.values * yr_capped.values * cfg.alpha_strict)) / len(yr_bet)
            else:
                yr_roi = float(yr_bet["place_payout"].sum() / (len(yr_bet) * 100))
            yearly[str(yr)] = f"{yr_roi:.1%}"

        # p-value
        base_prob = {"A(1-4.9)": 0.30, "B(5-19.9)": 0.10, "C(20+)": 0.03}.get(zone_name, 0.10)
        p_val = float(stats.binomtest(n_hits, n_bets, base_prob, alternative="greater").pvalue)

        # Sharpe
        per_bet_pnl = pd.Series(
            (is_hit.values * capped.values * cfg.alpha_strict - 1.0) * cfg.base_bet_amount
            if bet_type == "win"
            else (
                bet["place_payout"].values * odds_ratio * cfg.alpha_strict * cfg.base_bet_amount / 100
                - cfg.base_bet_amount
            ),
            index=bet.index,
        )
        daily_pnl = per_bet_pnl.groupby(pd.to_datetime(bet["race_date"])).sum()
        sharpe = float(daily_pnl.mean() / daily_pnl.std()) if len(daily_pnl) > 1 and daily_pnl.std() > 0 else 0.0

        # Max DD
        cum_pnl = per_bet_pnl.cumsum()
        equity = cum_pnl + float(n_bets * cfg.base_bet_amount)
        peak = equity.cummax()
        dd = ((peak - equity) / peak.clip(lower=1)).max()

        results.append(
            {
                "zone": zone_name,
                "bet_type": bet_type,
                "n_bets": n_bets,
                "n_hits": n_hits,
                "hit_rate": f"{n_hits / n_bets:.1%}",
                "ROI_raw": f"{roi_raw:.1%}",
                "ROI@0.85": f"{roi_085:.1%}",
                "ROI@0.90": f"{roi_090:.1%}",
                "p_value": f"{p_val:.4f}",
                "sharpe": f"{sharpe:.3f}",
                "max_dd": f"{dd:.1%}",
                **yearly,
            }
        )

    return pd.DataFrame(results)


def evaluate_residual_strategies(
    preds: pd.DataFrame,
    target_col: str = "target_win",
) -> pd.DataFrame:
    """残差ベース戦略 (P(win) > implied_prob の閾値別) の ROI を算出する."""
    cfg = settings_analysis
    preds = preds.copy()
    preds["implied_prob"] = 1.0 / preds["odds"].clip(lower=1.0)
    preds["residual"] = preds["pred_proba"] - preds["implied_prob"]

    results = []
    for threshold_pct in [5, 8, 10, 15]:
        threshold = threshold_pct / 100.0
        for zone_name, lo, hi in [("ALL", 0, 9999), ("B(5-19.9)", 5, 20)]:
            zone = preds[(preds["odds"] >= lo) & (preds["odds"] < hi)]
            signal = zone["residual"] > threshold
            bet = zone[signal]
            n_bets = len(bet)
            if n_bets == 0:
                continue

            is_hit = bet["post_final_position"] == 1
            capped = bet["odds"].clip(upper=cfg.odds_cap)
            roi_085 = float(np.sum(is_hit.values * capped.values * cfg.alpha_strict)) / n_bets
            roi_090 = float(np.sum(is_hit.values * capped.values * cfg.alpha_standard)) / n_bets
            p_val = float(stats.binomtest(int(is_hit.sum()), n_bets, 0.10, alternative="greater").pvalue)

            results.append(
                {
                    "strategy": f"residual>{threshold_pct}%",
                    "zone": zone_name,
                    "n_bets": n_bets,
                    "n_hits": int(is_hit.sum()),
                    "hit_rate": f"{is_hit.mean():.1%}",
                    "ROI@0.85": f"{roi_085:.1%}",
                    "ROI@0.90": f"{roi_090:.1%}",
                    "p_value": f"{p_val:.4f}",
                }
            )

    return pd.DataFrame(results)


def print_report(
    preds_win: pd.DataFrame,
    preds_top3: pd.DataFrame,
    fold_metrics_win: list[FoldMetrics],
    fold_metrics_top3: list[FoldMetrics],
    feature_importances: dict[str, float],
) -> None:
    """分析レポートを出力する."""
    logger.info("=" * 90)
    logger.info("Phase A-3a: 6 年データ Walk-Forward バックテスト結果")
    logger.info("=" * 90)

    logger.info("P(win) モデル: フォールド別 LogLoss")
    for fm in fold_metrics_win:
        logger.info(
            f"Fold {fm.fold_id}",
            period=f"{fm.test_start}~{fm.test_end}",
            n_train=fm.n_train,
            n_test=fm.n_test,
            ll_raw=f"{fm.logloss_raw:.4f}",
            ll_cal=f"{fm.logloss_cal:.4f}",
        )
    mean_ll = np.mean([f.logloss_cal for f in fold_metrics_win])
    logger.info("P(win) 平均 LogLoss(calibrated)", value=f"{mean_ll:.4f}")

    logger.info("P(top3) モデル: フォールド別 LogLoss")
    for fm in fold_metrics_top3:
        logger.info(
            f"Fold {fm.fold_id}",
            period=f"{fm.test_start}~{fm.test_end}",
            n_train=fm.n_train,
            n_test=fm.n_test,
            ll_raw=f"{fm.logloss_raw:.4f}",
            ll_cal=f"{fm.logloss_cal:.4f}",
        )
    mean_ll_top3 = np.mean([f.logloss_cal for f in fold_metrics_top3])
    logger.info("P(top3) 平均 LogLoss(calibrated)", value=f"{mean_ll_top3:.4f}")

    # ゾーン別 ROI
    roi_win = evaluate_zone_roi(preds_win, "target_win", "win")
    logger.info("単勝 ROI (レース内 TOP 確率戦略)\n" + roi_win.to_string(index=False))

    roi_place = evaluate_zone_roi(preds_top3, "target_top3", "place")
    logger.info("複勝 ROI (レース内 TOP P(top3) 戦略)\n" + roi_place.to_string(index=False))

    residual = evaluate_residual_strategies(preds_win, "target_win")
    if len(residual) > 0:
        logger.info("残差ベース戦略 (P(win) - implied_prob > threshold)\n" + residual.to_string(index=False))
    else:
        logger.info("残差ベース戦略: データなし")

    sorted_imp = sorted(feature_importances.items(), key=lambda x: -x[1])[:15]
    imp_lines = [f"  {r:>3}. {f:<35} {v:>8.1f}" for r, (f, v) in enumerate(sorted_imp, 1)]
    logger.info("特徴量重要度 TOP 15 (P(win) モデル平均)\n" + "\n".join(imp_lines))

    logger.info("Phase A-3a 完了")


def main() -> None:
    """Phase A-3a を実行する."""
    logger.info("Phase A-3a 開始: 6 年データ Tier 0 (35 特徴量) Walk-Forward")
    start_time = datetime.datetime.now()

    df = prepare_data()

    # P(win) Walk-Forward
    logger.info("P(win) モデルの Walk-Forward 実行中...")
    preds_win, folds_win = run_expanding_walk_forward(df, TIER0_FEATURES_35, target_col="target_win")

    # P(top3) Walk-Forward
    logger.info("P(top3) モデルの Walk-Forward 実行中...")
    preds_top3, folds_top3 = run_expanding_walk_forward(df, TIER0_FEATURES_35, target_col="target_top3")

    # 特徴量重要度の集計
    n_folds = len(folds_win)
    imp_accum: dict[str, float] = {}
    for fm in folds_win:
        for feat, imp in fm.importances.items():
            imp_accum[feat] = imp_accum.get(feat, 0) + imp
    avg_imp = {k: v / n_folds for k, v in imp_accum.items()}

    # レポート出力
    print_report(preds_win, preds_top3, folds_win, folds_top3, avg_imp)

    elapsed = datetime.datetime.now() - start_time
    logger.info(f"Phase A-3a 完了: {elapsed}")


if __name__ == "__main__":
    main()
