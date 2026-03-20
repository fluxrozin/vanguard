"""Value 分析: オッズ除去モデルの Fair Probability と市場オッズの乖離を検証する.

レビュアー提案に基づき、以下の仮説を検証する:
- Fair Probability = pred_proba (オッズ除去モデル)
- Fair Odds = 1 / pred_proba
- Value = Actual_Odds / Fair_Odds = Actual_Odds * pred_proba
- Value > 1.0 は「能力の割にオッズが割安」を意味する

検証項目:
1. Value 閾値別 ROI (全体、ゾーン別、ニッチ別)
2. Value のキャリブレーション (Value が実際の期待値と相関するか)
3. Value + マイクロストラクチャー (ドリフト) の組み合わせ

M-4 の Walk-Forward を再利用し、予測を CSV に保存した上で分析を行う。
"""

import datetime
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

ODDS_REMOVED_FEATURES = [
    "horse_win_rate",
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
    "front_runner_short_straight",
]

LGBM_PARAMS: dict[str, Any] = {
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


def run_walk_forward(df: pd.DataFrame) -> pd.DataFrame:
    """Walk-Forward を実行し予測を返す."""
    te_cols = get_target_encoding_columns()
    available = [c for c in ODDS_REMOVED_FEATURES if c in df.columns]
    all_cols = available + te_cols

    logger.info("Walk-Forward 開始", n_features=len(available))

    all_preds: list[pd.DataFrame] = []

    for fold_id, (ts, te) in enumerate(QUARTERLY_FOLDS):
        test_start = pd.Timestamp(ts)
        test_end = pd.Timestamp(te)

        train_mask = (df["race_date"] >= TRAIN_START) & (df["race_date"] < test_start)
        test_mask = (df["race_date"] >= test_start) & (df["race_date"] <= test_end)

        train_df = df[train_mask].copy()
        test_df = df[test_mask].copy()

        if len(train_df) < 1000 or len(test_df) == 0:
            continue

        train_df = compute_target_encoding(train_df, train_df, "target_win")
        test_df = compute_target_encoding(train_df, test_df, "target_win")

        train_dates = sorted(train_df["race_date"].unique())
        n_calib = max(1, int(len(train_dates) * 0.2))
        calib_dates = set(train_dates[-n_calib:])

        fit_df = train_df[~train_df["race_date"].isin(calib_dates)]
        calib_df = train_df[train_df["race_date"].isin(calib_dates)]
        if len(fit_df) < 500:
            fit_df = train_df
            calib_df = train_df

        model = lgb.LGBMClassifier(**LGBM_PARAMS)  # ty: ignore[possibly-missing-attribute]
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

        keep = [
            "race_id",
            "horse_number",
            "race_date",
            "odds",
            "popularity",
            "post_final_position",
            "win_payout",
            "place_payout",
            "track_type",
            "starter_count",
        ]
        keep = [c for c in keep if c in test_df.columns]

        pred_df = test_df[keep].copy()
        pred_df["pred_proba"] = pred_cal
        pred_df["target_win"] = test_df["target_win"].values
        pred_df["fold_id"] = fold_id
        all_preds.append(pred_df)

        logger.info(f"  Fold {fold_id}: {ts}~{te}", n_test=len(test_df), ll=f"{ll_cal:.4f}")

    predictions = pd.concat(all_preds, ignore_index=True)
    logger.info("Walk-Forward 完了", total=len(predictions))
    return predictions


def compute_value(preds: pd.DataFrame) -> pd.DataFrame:
    """Value = Actual_Odds * pred_proba を算出する."""
    preds = preds.copy()
    preds["fair_odds"] = 1.0 / preds["pred_proba"].clip(lower=0.001)
    preds["value"] = preds["odds"] * preds["pred_proba"]
    preds["implied_prob"] = 1.0 / preds["odds"].clip(lower=1.0)

    preds["odds_zone"] = pd.cut(
        preds["odds"],
        bins=[0, 5, 20, 999],
        labels=["A(1-4.9)", "B(5-19.9)", "C(20+)"],
    )

    preds["is_dirt_small"] = (preds["track_type"] == 1) & (preds["starter_count"] <= 10)

    logger.info(
        "Value 計算完了",
        mean_value=f"{preds['value'].mean():.3f}",
        median_value=f"{preds['value'].median():.3f}",
        pct_over_1=f"{(preds['value'] > 1.0).mean():.1%}",
    )
    return preds


def evaluate_value_thresholds(preds: pd.DataFrame) -> list[dict]:
    """Value 閾値別 ROI を評価する."""
    cfg = settings_analysis
    results = []
    thresholds = [0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5, 2.0]

    for threshold in thresholds:
        mask = preds["value"] >= threshold
        bet = preds[mask]
        n_bets = len(bet)
        if n_bets < 10:
            continue

        is_hit = bet["post_final_position"] == 1
        n_hits = int(is_hit.sum())
        hit_rate = n_hits / n_bets

        bet_odds = bet["odds"].clip(upper=cfg.odds_cap)
        roi = float(np.sum(is_hit.values * bet_odds.values)) / n_bets
        roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))

        avg_odds = float(bet_odds.mean())
        avg_value = float(bet["value"].mean())

        p_val = (
            float(stats.binomtest(n_hits, n_bets, 1.0 / avg_odds, alternative="greater").pvalue)
            if n_bets >= 10 and avg_odds > 1.0
            else 1.0
        )

        per_bet_pnl = pd.Series(
            np.where(is_hit.values, bet_odds.values - 1.0, -1.0) * cfg.base_bet_amount,
            index=bet.index,
        )
        daily = per_bet_pnl.groupby(pd.to_datetime(bet["race_date"])).sum()
        sharpe = float(daily.mean() / daily.std()) if len(daily) > 1 and daily.std() > 0 else 0.0

        results.append(
            {
                "filter": f"Value >= {threshold}",
                "n": n_bets,
                "hits": n_hits,
                "hit_rate": hit_rate,
                "roi": roi,
                "roi_raw": roi_raw,
                "avg_odds": avg_odds,
                "avg_value": avg_value,
                "p_value": p_val,
                "sharpe": sharpe,
            }
        )

    return results


def evaluate_value_by_zone(preds: pd.DataFrame) -> list[dict]:
    """ゾーン別 Value 閾値 ROI を評価する."""
    cfg = settings_analysis
    results = []

    zones = [("A(1-4.9)", "A"), ("B(5-19.9)", "B"), ("C(20+)", "C")]
    thresholds = [1.0, 1.2, 1.5]

    for zone_label, zone_short in zones:
        zone_mask = preds["odds_zone"] == zone_label
        for threshold in thresholds:
            mask = zone_mask & (preds["value"] >= threshold)
            bet = preds[mask]
            n_bets = len(bet)
            if n_bets < 10:
                continue

            is_hit = bet["post_final_position"] == 1
            n_hits = int(is_hit.sum())
            hit_rate = n_hits / n_bets

            bet_odds = bet["odds"].clip(upper=cfg.odds_cap)
            roi = float(np.sum(is_hit.values * bet_odds.values)) / n_bets
            roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))
            avg_value = float(bet["value"].mean())

            results.append(
                {
                    "filter": f"{zone_short} zone + Value >= {threshold}",
                    "n": n_bets,
                    "hits": n_hits,
                    "hit_rate": hit_rate,
                    "roi": roi,
                    "roi_raw": roi_raw,
                    "avg_odds": float(bet_odds.mean()),
                    "avg_value": avg_value,
                    "p_value": 0.0,
                    "sharpe": 0.0,
                }
            )

    return results


def evaluate_value_niche(preds: pd.DataFrame) -> list[dict]:
    """ダート x 少頭数ニッチで Value 閾値 ROI を評価する."""
    cfg = settings_analysis
    results = []
    niche_mask = preds["is_dirt_small"]
    thresholds = [0.8, 1.0, 1.2, 1.5]

    for threshold in thresholds:
        mask = niche_mask & (preds["value"] >= threshold)
        bet = preds[mask]
        n_bets = len(bet)
        if n_bets < 5:
            continue

        is_hit = bet["post_final_position"] == 1
        n_hits = int(is_hit.sum())
        hit_rate = n_hits / n_bets

        bet_odds = bet["odds"].clip(upper=cfg.odds_cap)
        roi = float(np.sum(is_hit.values * bet_odds.values)) / n_bets
        roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))

        results.append(
            {
                "filter": f"Dirt x <=10 + Value >= {threshold}",
                "n": n_bets,
                "hits": n_hits,
                "hit_rate": hit_rate,
                "roi": roi,
                "roi_raw": roi_raw,
                "avg_odds": float(bet_odds.mean()),
                "avg_value": float(bet["value"].mean()),
                "p_value": 0.0,
                "sharpe": 0.0,
            }
        )

    return results


def calibration_analysis(preds: pd.DataFrame) -> None:
    """Value のキャリブレーション分析.

    Value の分位(decile)ごとに実際の的中率とROIを計算し、
    Value が期待値の信頼できる指標かどうかを検証する。
    """
    preds = preds.copy()
    preds["value_decile"] = pd.qcut(preds["value"], q=10, labels=False, duplicates="drop")

    logger.info("\n--- Value キャリブレーション (十分位分析) ---")
    header = f"{'Decile':>7} {'ValueRange':>20} {'n':>7} {'HitR':>7} {'AvgOdds':>8} {'ROI_raw':>8} {'AvgValue':>9}"
    logger.info(header)
    logger.info("-" * len(header))

    for decile in sorted(preds["value_decile"].unique()):
        d = preds[preds["value_decile"] == decile]
        n = len(d)
        hit_rate = float(d["target_win"].mean())
        avg_odds = float(d["odds"].mean())
        roi_raw = float(d["win_payout"].sum() / (n * 100))
        avg_value = float(d["value"].mean())
        v_min = float(d["value"].min())
        v_max = float(d["value"].max())

        logger.info(
            f"{decile:>7} {v_min:>8.3f}-{v_max:<8.3f} {n:>7} {hit_rate:>6.1%} "
            f"{avg_odds:>8.1f} {roi_raw:>7.1%} {avg_value:>9.3f}"
        )


def value_distribution_analysis(preds: pd.DataFrame) -> None:
    """Value の分布とゾーン別統計を出力する."""
    logger.info("\n--- Value 分布統計 ---")
    stats_overall = preds["value"].describe(percentiles=[0.1, 0.25, 0.5, 0.75, 0.9])
    for stat_name, stat_val in stats_overall.items():
        logger.info(f"  {stat_name}: {stat_val:.4f}")

    logger.info("\n--- ゾーン別 Value 分布 ---")
    for zone in ["A(1-4.9)", "B(5-19.9)", "C(20+)"]:
        z = preds[preds["odds_zone"] == zone]
        if len(z) == 0:
            continue
        logger.info(
            f"  {zone}: n={len(z)}, mean={z['value'].mean():.3f}, "
            f"median={z['value'].median():.3f}, "
            f"pct>1.0={z['value'].gt(1.0).mean():.1%}, "
            f"pct>1.2={z['value'].gt(1.2).mean():.1%}"
        )


def evaluate_value_with_drift(preds: pd.DataFrame) -> list[dict]:
    """Value + マイクロストラクチャーの組み合わせ戦略を評価する.

    「割安 (Value > 1.2) で、直前にオッズが下がっていない (見過ごされている)」馬を検出する。
    """
    micro_csv = OUTPUT_DIR / "microstructure_features_m1.csv"
    if not micro_csv.exists():
        logger.warning("M-1 特徴量なし。drift 組み合わせ分析をスキップ")
        return []

    micro_df = pd.read_csv(micro_csv)
    micro_df["race_id"] = micro_df["race_id"].astype(str)
    micro_df["horse_number"] = micro_df["horse_number"].astype(int)

    drift_cols = ["total_change_pct", "late_drift_pct"]
    available_drift = [c for c in drift_cols if c in micro_df.columns]
    if not available_drift:
        return []

    merged = preds.merge(
        micro_df[["race_id", "horse_number", *available_drift]],
        on=["race_id", "horse_number"],
        how="inner",
    )
    logger.info(f"Value + Drift 結合: {len(merged)} 件 (micro データあり)")

    cfg = settings_analysis
    results = []

    patterns = [
        ("Value>=1.2 & drift>=0 (見過ごし)", (merged["value"] >= 1.2) & (merged["total_change_pct"] >= 0)),
        ("Value>=1.2 & drift>=-10% (穏やか)", (merged["value"] >= 1.2) & (merged["total_change_pct"] >= -10)),
        ("Value>=1.2 & late_drift>=0", (merged["value"] >= 1.2) & (merged["late_drift_pct"] >= 0)),
        ("Value>=1.5 & drift>=0", (merged["value"] >= 1.5) & (merged["total_change_pct"] >= 0)),
        ("Value>=1.0 & drift<-20% (逆: 人気集中)", (merged["value"] >= 1.0) & (merged["total_change_pct"] < -20)),
    ]

    for label, mask in patterns:
        bet = merged[mask]
        n_bets = len(bet)
        if n_bets < 10:
            continue

        is_hit = bet["post_final_position"] == 1
        n_hits = int(is_hit.sum())
        hit_rate = n_hits / n_bets

        bet_odds = bet["odds"].clip(upper=cfg.odds_cap)
        roi = float(np.sum(is_hit.values * bet_odds.values)) / n_bets
        roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))

        results.append(
            {
                "filter": label,
                "n": n_bets,
                "hits": n_hits,
                "hit_rate": hit_rate,
                "roi": roi,
                "roi_raw": roi_raw,
                "avg_odds": float(bet_odds.mean()),
                "avg_value": float(bet["value"].mean()),
                "p_value": 0.0,
                "sharpe": 0.0,
            }
        )

    return results


def print_results(title: str, results: list[dict]) -> None:
    """結果テーブルを出力する."""
    if not results:
        return

    logger.info(f"\n--- {title} ---")
    header = f"{'Filter':<45} {'n':>6} {'Hits':>5} {'HitR':>6} {'ROI':>7} {'ROI_raw':>8} {'AvgOdds':>8} {'AvgVal':>7}"
    logger.info(header)
    logger.info("-" * len(header))

    for r in results:
        logger.info(
            f"{r['filter']:<45} {r['n']:>6} {r['hits']:>5} "
            f"{r['hit_rate']:>5.1%} {r['roi']:>6.1%} {r['roi_raw']:>7.1%} "
            f"{r['avg_odds']:>8.1f} {r['avg_value']:>7.3f}"
        )

    best = max(results, key=lambda x: x["roi"])
    logger.info(f"\n  最良: {best['filter']} (ROI={best['roi']:.1%}, n={best['n']})")
    if best["roi"] > 1.0:
        logger.info("  *** ROI > 100% ***")


def main() -> None:
    """Value 分析を実行する."""
    logger.info("Value 分析 開始")
    start_time = datetime.datetime.now()

    csv_path = OUTPUT_DIR / "predictions_odds_removed.csv"

    if csv_path.exists():
        logger.info("保存済みオッズ除去モデル予測をロード")
        preds = pd.read_csv(csv_path)
        preds["race_id"] = preds["race_id"].astype(str)
        preds["race_date"] = pd.to_datetime(preds["race_date"])
    else:
        df = prepare_data()
        preds = run_walk_forward(df)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        preds.to_csv(csv_path, index=False)
        logger.info(f"予測を保存: {csv_path}")

    preds = compute_value(preds)

    value_distribution_analysis(preds)
    calibration_analysis(preds)

    results_threshold = evaluate_value_thresholds(preds)
    print_results("Value 閾値別 ROI (全体)", results_threshold)

    results_zone = evaluate_value_by_zone(preds)
    print_results("ゾーン x Value 閾値 ROI", results_zone)

    results_niche = evaluate_value_niche(preds)
    print_results("ダート x <=10 x Value 閾値 ROI", results_niche)

    results_drift = evaluate_value_with_drift(preds)
    print_results("Value + Drift 組み合わせ", results_drift)

    elapsed = datetime.datetime.now() - start_time
    logger.info(f"\nValue 分析 完了: {elapsed}")


if __name__ == "__main__":
    main()
