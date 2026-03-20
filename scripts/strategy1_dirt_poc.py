"""戦略 1: ダート x 少頭数 PoC.

post-a3a-strategy-review.md S5 に基づき、以下の実験を実行する。
  - ベースライン: Phase A-3a の保存済み予測からダート x <=10 頭を再評価
  - 実験 A: ability_vs_market / horse_show_rate を除去した 33 特徴量モデル
  - 実験 C: 実験 A + pace_pressure 追加
  - 残差戦略: 各モデルの P(win) - implied_prob による残差ベットの評価
"""

import datetime
import sys
from pathlib import Path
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

OUTPUT_DIR = Path(__file__).parent / "output"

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

ODDS_REMOVED_FEATURES = [f for f in TIER0_FEATURES_35 if f not in ("ability_vs_market", "horse_show_rate")]

ODDS_REMOVED_PLUS_PACE = [*ODDS_REMOVED_FEATURES, "pace_pressure"]

METADATA_COLS = [
    "race_id",
    "horse_number",
    "race_date",
    "odds",
    "popularity",
    "post_final_position",
    "win_payout",
    "place_payout",
    "track_type",
    "track_condition_ord",
    "distance",
    "starter_count",
    "grade_cd",
]

DEFAULT_LGBM_PARAMS: dict[str, Any] = {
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


def prepare_data() -> pd.DataFrame:
    """バックテスト用 DataFrame を構築する."""
    logger.info("データロード開始")
    df = build_backtest_dataframe()
    df = build_features(df)

    if "prev_speed_figure" not in df.columns:
        df["prev_speed_figure"] = np.nan

    df["target_win"] = (df["post_final_position"] == 1).astype(int)
    df["race_date"] = pd.to_datetime(df["race_date"])

    logger.info("データ準備完了", rows=len(df), columns=len(df.columns))
    return df


def run_walk_forward(
    df: pd.DataFrame,
    feature_cols: list[str],
    config_name: str,
    lgbm_params: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """拡張ウィンドウ Walk-Forward を実行し予測 DataFrame を返す.

    学習は全データで行い、フィルタリングは評価時に行う。
    """
    te_cols = get_target_encoding_columns()
    available = [c for c in feature_cols if c in df.columns]
    all_cols = available + te_cols
    params = lgbm_params or DEFAULT_LGBM_PARAMS

    logger.info(
        f"Walk-Forward 開始: {config_name}",
        n_features=len(available),
        features_removed=[f for f in TIER0_FEATURES_35 if f not in available],
    )

    all_preds: list[pd.DataFrame] = []
    fold_logloss: list[float] = []
    fold_importances: list[dict[str, float]] = []

    for fold_id, (ts, te) in enumerate(QUARTERLY_FOLDS):
        test_start = pd.Timestamp(ts)
        test_end = pd.Timestamp(te)

        train_mask = (df["race_date"] >= TRAIN_START) & (df["race_date"] < test_start)
        test_mask = (df["race_date"] >= test_start) & (df["race_date"] <= test_end)

        train_df = df[train_mask].copy()
        test_df = df[test_mask].copy()

        if len(train_df) < 1000 or len(test_df) == 0:
            logger.warning(f"Fold {fold_id}: データ不足、スキップ")
            continue

        train_df = compute_target_encoding(train_df, train_df, "target_win")
        test_df = compute_target_encoding(train_df, test_df, "target_win")

        train_dates = sorted(train_df["race_date"].unique())
        n_calib = max(1, int(len(train_dates) * 0.2))
        calib_dates = set(train_dates[-n_calib:])
        fit_mask = ~train_df["race_date"].isin(calib_dates)

        fit_df = train_df[fit_mask]
        calib_df = train_df[train_df["race_date"].isin(calib_dates)]
        if len(fit_df) < 500:
            fit_df = train_df
            calib_df = train_df

        model = lgb.LGBMClassifier(**params)  # ty: ignore[possibly-missing-attribute]
        model.fit(
            fit_df[all_cols],
            fit_df["target_win"],
            eval_set=[(test_df[all_cols], test_df["target_win"])],
            callbacks=[lgb.log_evaluation(period=0)],
        )

        pred_raw = model.predict_proba(test_df[all_cols])[:, 1]

        calib_pred = model.predict_proba(calib_df[all_cols])[:, 1]
        iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")
        iso.fit(calib_pred, calib_df["target_win"].values)
        pred_cal = iso.predict(pred_raw)

        ll_cal = log_loss(test_df["target_win"], pred_cal)
        fold_logloss.append(ll_cal)
        fold_importances.append(dict(zip(all_cols, model.feature_importances_, strict=True)))

        keep = [c for c in METADATA_COLS if c in test_df.columns]
        pred_df = test_df[keep].copy()
        pred_df["pred_proba"] = pred_cal
        pred_df["target_win"] = test_df["target_win"].values
        all_preds.append(pred_df)

        logger.info(
            f"  Fold {fold_id}: {ts}~{te}",
            n_train=len(train_df),
            n_test=len(test_df),
            ll_cal=f"{ll_cal:.4f}",
        )

    if not all_preds:
        logger.error("全フォールドが空")
        sys.exit(1)

    predictions = pd.concat(all_preds, ignore_index=True)
    mean_ll = np.mean(fold_logloss)
    logger.info(
        f"Walk-Forward 完了: {config_name}",
        total=len(predictions),
        mean_logloss=f"{mean_ll:.4f}",
    )

    avg_imp: dict[str, float] = {}
    for imp_dict in fold_importances:
        for feat, val in imp_dict.items():
            avg_imp[feat] = avg_imp.get(feat, 0) + val
    n_folds = len(fold_importances)
    avg_imp = {k: v / n_folds for k, v in avg_imp.items()}

    sorted_imp = sorted(avg_imp.items(), key=lambda x: -x[1])[:10]
    imp_lines = [f"    {r:>2}. {f:<35} {v:>8.1f}" for r, (f, v) in enumerate(sorted_imp, 1)]
    logger.info("  特徴量重要度 TOP 10:\n" + "\n".join(imp_lines))

    return predictions


def filter_dirt_small_field(preds: pd.DataFrame, max_starters: int = 10) -> pd.DataFrame:
    """ダート x 少頭数にフィルタリングする."""
    mask = (preds["track_type"] == 1) & (preds["starter_count"] <= max_starters)
    return preds[mask].copy()


def evaluate_top_prob_strategy(
    preds: pd.DataFrame,
    label: str,
) -> dict:
    """レース内 TOP 確率戦略の ROI を算出する."""
    cfg = settings_analysis
    preds = preds.copy()

    preds["race_top_prob"] = preds.groupby("race_id")["pred_proba"].transform("max")
    preds["is_top"] = preds["pred_proba"] == preds["race_top_prob"]
    bet = preds[preds["is_top"]].copy()

    n_bets = len(bet)
    if n_bets == 0:
        logger.warning(f"{label}: ベット数 0")
        return {"label": label, "n_bets": 0}

    is_hit = bet["post_final_position"] == 1
    n_hits = int(is_hit.sum())
    hit_rate = n_hits / n_bets
    capped = bet["odds"].clip(upper=cfg.odds_cap)

    roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))
    roi_085 = float(np.sum(is_hit.values * capped.values * cfg.alpha_strict)) / n_bets

    p_val = float(stats.binomtest(n_hits, n_bets, 0.10, alternative="greater").pvalue)

    per_bet_pnl = pd.Series(
        np.where(is_hit.values, capped.values * cfg.alpha_strict - 1.0, -1.0) * cfg.base_bet_amount,
        index=bet.index,
    )
    daily_pnl = per_bet_pnl.groupby(pd.to_datetime(bet["race_date"])).sum()
    sharpe = float(daily_pnl.mean() / daily_pnl.std()) if len(daily_pnl) > 1 and daily_pnl.std() > 0 else 0.0

    cum_pnl = per_bet_pnl.cumsum()
    equity = cum_pnl + float(n_bets * cfg.base_bet_amount)
    peak = equity.cummax()
    max_dd = float(((peak - equity) / peak.clip(lower=1)).max())

    return {
        "label": label,
        "n_bets": n_bets,
        "n_hits": n_hits,
        "hit_rate": hit_rate,
        "ROI_raw": roi_raw,
        "ROI_085": roi_085,
        "p_value": p_val,
        "sharpe": sharpe,
        "max_dd": max_dd,
    }


def evaluate_residual_strategy(
    preds: pd.DataFrame,
    label: str,
    thresholds: list[float] | None = None,
) -> list[dict]:
    """残差ベース戦略 (P(win) - implied_prob > 閾値) の ROI を算出する."""
    cfg = settings_analysis
    preds = preds.copy()
    preds["implied_prob"] = 1.0 / preds["odds"].clip(lower=1.0)
    preds["residual"] = preds["pred_proba"] - preds["implied_prob"]

    if thresholds is None:
        thresholds = [0.03, 0.05, 0.08, 0.10]

    results = []
    for threshold in thresholds:
        signal = preds["residual"] > threshold
        bet = preds[signal]
        n_bets = len(bet)
        if n_bets < 5:
            continue

        is_hit = bet["post_final_position"] == 1
        n_hits = int(is_hit.sum())
        capped = bet["odds"].clip(upper=cfg.odds_cap)
        roi_raw = float(bet["win_payout"].sum() / (n_bets * 100)) if n_bets > 0 else 0.0
        roi_085 = float(np.sum(is_hit.values * capped.values * cfg.alpha_strict)) / n_bets if n_bets > 0 else 0.0

        p_val = float(stats.binomtest(n_hits, n_bets, 0.10, alternative="greater").pvalue) if n_bets > 0 else 1.0

        results.append(
            {
                "label": f"{label} residual>{threshold:.0%}",
                "n_bets": n_bets,
                "n_hits": n_hits,
                "hit_rate": n_hits / n_bets if n_bets > 0 else 0.0,
                "ROI_raw": roi_raw,
                "ROI_085": roi_085,
                "p_value": p_val,
            }
        )

    return results


def print_comparison(results: list[dict], residual_results: list[dict]) -> None:
    """実験結果の比較表を出力する."""
    logger.info("\n" + "=" * 100)
    logger.info("戦略 1: ダート x 少頭数 PoC -- 実験結果比較")
    logger.info("=" * 100)

    logger.info("\n--- TOP 確率戦略 (レース内最高 P(win) の馬に単勝) ---")
    header = (
        f"{'Config':<40} {'n':>5} {'Hits':>5} {'HitR':>6} "
        f"{'ROI_raw':>8} {'ROI@.85':>8} {'p-val':>8} {'Sharpe':>7} {'MaxDD':>6}"
    )
    logger.info(header)
    logger.info("-" * len(header))

    for r in results:
        if r["n_bets"] == 0:
            continue
        logger.info(
            f"{r['label']:<40} {r['n_bets']:>5} {r['n_hits']:>5} "
            f"{r['hit_rate']:>5.1%} {r['ROI_raw']:>7.1%} {r['ROI_085']:>7.1%} "
            f"{r['p_value']:>8.4f} {r['sharpe']:>7.3f} {r['max_dd']:>5.1%}"
        )

    if residual_results:
        logger.info("\n--- 残差ベース戦略 (P(win) - implied_prob > 閾値) ---")
        header2 = f"{'Config':<50} {'n':>5} {'Hits':>5} {'HitR':>6} {'ROI_raw':>8} {'ROI@.85':>8} {'p-val':>8}"
        logger.info(header2)
        logger.info("-" * len(header2))
        for r in residual_results:
            logger.info(
                f"{r['label']:<50} {r['n_bets']:>5} {r['n_hits']:>5} "
                f"{r['hit_rate']:>5.1%} {r['ROI_raw']:>7.1%} {r['ROI_085']:>7.1%} "
                f"{r['p_value']:>8.4f}"
            )

    logger.info("\n--- 成功基準 (post-a3a-strategy-review §5.3) ---")
    logger.info("  ROI_raw > 103%, Walk-Forward 安定性 5/9 フォールド ROI>90%, Sharpe > -0.1")

    best_top = max(results, key=lambda x: x.get("ROI_raw", 0))
    if best_top.get("ROI_raw", 0) > 1.03:
        logger.info(f"\n  *** 成功基準到達: {best_top['label']} (ROI_raw={best_top['ROI_raw']:.1%}) ***")
    else:
        gap = 1.03 - best_top.get("ROI_raw", 0)
        logger.info(f"\n  最良: {best_top['label']} (ROI_raw={best_top.get('ROI_raw', 0):.1%}), 目標まで {gap:.1%}")


def main() -> None:
    """戦略 1 の全実験を実行する."""
    logger.info("戦略 1: ダート x 少頭数 PoC 開始")
    start_time = datetime.datetime.now()

    # === ベースライン: 保存済み予測からダート x <=10 を再評価 ===
    baseline_csv = OUTPUT_DIR / "predictions_win.csv"
    top_results: list[dict] = []
    residual_results: list[dict] = []

    if baseline_csv.exists():
        logger.info("ベースライン: Phase A-3a 保存済み予測を使用")
        preds_baseline = pd.read_csv(baseline_csv)
        preds_baseline["race_date"] = pd.to_datetime(preds_baseline["race_date"])

        dirt_small = filter_dirt_small_field(preds_baseline, max_starters=10)
        logger.info(f"ダート x <=10: {len(dirt_small)} 件 / {dirt_small['race_id'].nunique()} レース")

        r_baseline = evaluate_top_prob_strategy(dirt_small, "ベースライン (35特徴量)")
        top_results.append(r_baseline)
        residual_results.extend(evaluate_residual_strategy(dirt_small, "ベースライン"))

        dirt_mid = filter_dirt_small_field(preds_baseline, max_starters=14)
        dirt_mid = dirt_mid[dirt_mid["starter_count"] > 10]
        r_mid = evaluate_top_prob_strategy(dirt_mid, "参考: ダート 11-14頭")
        top_results.append(r_mid)
    else:
        logger.warning("保存済み予測なし。ベースラインをスキップ")

    # === データ準備 (実験 A, C 用) ===
    logger.info("実験用データの準備開始...")
    df = prepare_data()

    # === 実験 A: オッズ由来特徴量の除去 (33特徴量) ===
    logger.info("\n実験 A: ability_vs_market / horse_show_rate を除去")
    preds_a = run_walk_forward(df, ODDS_REMOVED_FEATURES, "実験A (33特徴量, オッズ除去)")

    dirt_a = filter_dirt_small_field(preds_a, max_starters=10)
    r_a = evaluate_top_prob_strategy(dirt_a, "実験A: オッズ除去 (33特徴量)")
    top_results.append(r_a)
    residual_results.extend(evaluate_residual_strategy(dirt_a, "実験A"))

    # === 実験 C: 実験 A + pace_pressure 追加 ===
    logger.info("\n実験 C: オッズ除去 + pace_pressure 追加")
    preds_c = run_walk_forward(df, ODDS_REMOVED_PLUS_PACE, "実験C (33特徴量 + pace_pressure)")

    dirt_c = filter_dirt_small_field(preds_c, max_starters=10)
    r_c = evaluate_top_prob_strategy(dirt_c, "実験C: オッズ除去+pace (34特徴量)")
    top_results.append(r_c)
    residual_results.extend(evaluate_residual_strategy(dirt_c, "実験C"))

    # === 全体評価も出力 (ダート x <=10 以外の影響確認) ===
    for label_name, preds_data in [("実験A", preds_a), ("実験C", preds_c)]:
        dirt_all = preds_data[preds_data["track_type"] == 1].copy()
        r_dirt_all = evaluate_top_prob_strategy(dirt_all, f"参考: {label_name} ダート全体")
        top_results.append(r_dirt_all)

    # === 結果比較 ===
    print_comparison(top_results, residual_results)

    # === CSV 保存 ===
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    preds_a.to_csv(OUTPUT_DIR / "strategy1_preds_expA.csv", index=False)
    preds_c.to_csv(OUTPUT_DIR / "strategy1_preds_expC.csv", index=False)

    elapsed = datetime.datetime.now() - start_time
    logger.info(f"\n戦略 1 PoC 完了: {elapsed}")


if __name__ == "__main__":
    main()
