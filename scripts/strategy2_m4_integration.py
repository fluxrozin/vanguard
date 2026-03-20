"""戦略 2 M-4: Walk-Forward 統合テスト.

戦略 1 (オッズ除去モデル) と戦略 2 (マイクロストラクチャー) を統合し、
以下のアプローチを検証する。

1. オッズ除去モデルの予測 + 早期オッズでの ROI 評価
2. オッズ除去モデル + ドリフト特徴量の Walk-Forward
3. 早期ベット x A/B ゾーン限定戦略

制約: マイクロストラクチャーデータは 2025-01 以降のみ (Fold 4-8)。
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
from vanguard.db.connection import get_connection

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


def load_microstructure_features() -> pd.DataFrame:
    """M-1 で生成した時系列特徴量をロードする."""
    csv_path = OUTPUT_DIR / "microstructure_features_m1.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        df["race_id"] = df["race_id"].astype(str)
        df["horse_number"] = df["horse_number"].astype(int)
        logger.info("M-1 特徴量をロード", rows=len(df))
        return df
    logger.warning("M-1 特徴量ファイルなし。再計算は strategy2_microstructure_m1.py を先に実行すること")
    return pd.DataFrame()


def load_early_odds(cutoff_minutes: int = 60) -> pd.DataFrame:
    """指定時点前のオッズスナップショットをロードする.

    現在は odds_anomaly.snapshots を正本とし、利用可能な中で最も遅い時点を採用する。
    """
    sql = """
    WITH snapshots AS (
        SELECT
            re.race_id,
            re.horse_number,
            (kv.value)::float AS early_odds,
            COALESCE((re.odds_anomaly->'snapshot_minutes_before'->>kv.key)::float, 0.0) AS minutes_to_final
        FROM race_entries re
        CROSS JOIN LATERAL jsonb_each_text(re.odds_anomaly->'snapshots') AS kv(key, value)
        WHERE re.data_division = '7'
          AND re.is_cancelled = false
          AND re.exception_cd = '0'
          AND re.odds_anomaly IS NOT NULL
          AND re.odds_anomaly::text <> '{}'
          AND kv.value ~ '^[0-9]+(\\.[0-9]+)?$'
          AND (kv.value)::float > 0
    ),
    filtered AS (
        SELECT
            race_id,
            horse_number,
            early_odds,
            minutes_to_final,
            ROW_NUMBER() OVER (
                PARTITION BY race_id, horse_number
                ORDER BY minutes_to_final ASC
            ) AS rn
        FROM snapshots
        WHERE minutes_to_final >= %s
    )
    SELECT race_id, horse_number, early_odds, minutes_to_final
    FROM filtered
    WHERE rn = 1
    """
    with get_connection() as conn:
        df = pd.read_sql(sql, conn, params=(cutoff_minutes,))
    logger.info(f"早期オッズ ({cutoff_minutes}分前) をロード", rows=len(df))
    return df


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


def run_walk_forward_with_early_eval(
    df: pd.DataFrame,
    feature_cols: list[str],
    early_odds_df: pd.DataFrame,
    config_name: str,
) -> pd.DataFrame:
    """Walk-Forward を実行し、早期オッズでの ROI も評価する."""
    te_cols = get_target_encoding_columns()
    available = [c for c in feature_cols if c in df.columns]
    all_cols = available + te_cols

    logger.info(f"Walk-Forward 開始: {config_name}", n_features=len(available))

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

    predictions = predictions.merge(
        early_odds_df[["race_id", "horse_number", "early_odds"]],
        on=["race_id", "horse_number"],
        how="left",
    )

    logger.info(
        f"Walk-Forward 完了: {config_name}",
        total=len(predictions),
        has_early_odds=int(predictions["early_odds"].notna().sum()),
    )
    return predictions


def evaluate_strategies(preds: pd.DataFrame, config_name: str) -> list[dict]:
    """複数の戦略を評価する."""
    cfg = settings_analysis
    results = []

    preds = preds.copy()
    preds["race_top_prob"] = preds.groupby("race_id")["pred_proba"].transform("max")
    preds["is_top"] = preds["pred_proba"] == preds["race_top_prob"]

    has_early = preds["early_odds"].notna()

    strategies = [
        ("TOP確率 + 最終オッズ", preds["is_top"], "odds", None),
        ("TOP確率 + 早期オッズ", preds["is_top"] & has_early, "early_odds", None),
        ("TOP確率 + A zone + 最終", preds["is_top"] & (preds["odds"] >= 1) & (preds["odds"] < 5), "odds", None),
        (
            "TOP確率 + A zone + 早期",
            preds["is_top"] & has_early & (preds["odds"] >= 1) & (preds["odds"] < 5),
            "early_odds",
            None,
        ),
        ("TOP確率 + B zone + 最終", preds["is_top"] & (preds["odds"] >= 5) & (preds["odds"] < 20), "odds", None),
        (
            "TOP確率 + B zone + 早期",
            preds["is_top"] & has_early & (preds["odds"] >= 5) & (preds["odds"] < 20),
            "early_odds",
            None,
        ),
        (
            "TOP確率 + ダート x <=10 + 最終",
            preds["is_top"] & (preds["track_type"] == 1) & (preds["starter_count"] <= 10),
            "odds",
            None,
        ),
        (
            "TOP確率 + ダート x <=10 + 早期",
            preds["is_top"] & has_early & (preds["track_type"] == 1) & (preds["starter_count"] <= 10),
            "early_odds",
            None,
        ),
    ]

    for label, mask, odds_col, _extra in strategies:
        bet = preds[mask].copy()
        n_bets = len(bet)
        if n_bets < 5:
            continue

        is_hit = bet["post_final_position"] == 1
        n_hits = int(is_hit.sum())

        if odds_col == "early_odds":
            bet_odds = bet["early_odds"].clip(upper=cfg.odds_cap)
        else:
            bet_odds = bet["odds"].clip(upper=cfg.odds_cap)

        roi = float(np.sum(is_hit.values * bet_odds.values)) / n_bets
        roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))
        hit_rate = n_hits / n_bets

        p_val = float(stats.binomtest(n_hits, n_bets, 0.10, alternative="greater").pvalue) if n_bets >= 10 else 1.0

        per_bet_pnl = pd.Series(
            np.where(is_hit.values, bet_odds.values - 1.0, -1.0) * cfg.base_bet_amount,
            index=bet.index,
        )
        daily = per_bet_pnl.groupby(pd.to_datetime(bet["race_date"])).sum()
        sharpe = float(daily.mean() / daily.std()) if len(daily) > 1 and daily.std() > 0 else 0.0

        results.append(
            {
                "config": config_name,
                "strategy": label,
                "n_bets": n_bets,
                "n_hits": n_hits,
                "hit_rate": hit_rate,
                "ROI": roi,
                "ROI_raw": roi_raw,
                "p_value": p_val,
                "sharpe": sharpe,
                "avg_bet_odds": float(bet_odds.mean()),
            }
        )

    return results


def print_results(all_results: list[dict]) -> None:
    """全結果を出力する."""
    logger.info("\n" + "=" * 110)
    logger.info("M-4: Walk-Forward 統合テスト結果")
    logger.info("=" * 110)

    df = pd.DataFrame(all_results)
    for config_name in df["config"].unique():
        cfg_df = df[df["config"] == config_name]
        logger.info(f"\n--- {config_name} ---")
        header = f"{'Strategy':<40} {'n':>5} {'Hits':>5} {'HitR':>6} {'ROI':>7} {'ROI_raw':>8} {'p':>7} {'Sh':>6}"
        logger.info(header)

        for _, row in cfg_df.iterrows():
            logger.info(
                f"{row['strategy']:<40} {row['n_bets']:>5} {row['n_hits']:>5} "
                f"{row['hit_rate']:>5.1%} {row['ROI']:>6.1%} {row['ROI_raw']:>7.1%} "
                f"{row['p_value']:>7.4f} {row['sharpe']:>6.3f}"
            )

    best = max(all_results, key=lambda x: x["ROI"])
    logger.info(f"\n最良戦略: {best['config']} / {best['strategy']}")
    logger.info(f"  ROI={best['ROI']:.1%}, n={best['n_bets']}, p={best['p_value']:.4f}")

    if best["ROI"] > 1.0:
        logger.info("  *** ROI > 100% 達成 ***")
    else:
        logger.info(f"  目標まで {1.0 - best['ROI']:.1%}")


def main() -> None:
    """M-4 統合テストを実行する."""
    logger.info("戦略 2 M-4: Walk-Forward 統合テスト 開始")
    start_time = datetime.datetime.now()

    df = prepare_data()
    early_odds_60 = load_early_odds(cutoff_minutes=60)

    all_results: list[dict] = []

    preds = run_walk_forward_with_early_eval(
        df,
        ODDS_REMOVED_FEATURES,
        early_odds_60,
        "オッズ除去モデル (33特徴量)",
    )
    all_results.extend(evaluate_strategies(preds, "オッズ除去モデル (33特徴量)"))

    micro_df = load_microstructure_features()
    if len(micro_df) > 0:
        rename_map = {
            "total_change_pct": "micro_total_drift",
            "mid_drift_pct": "micro_mid_drift",
            "late_drift_pct": "micro_late_drift",
            "odds_range_norm": "micro_range_norm",
        }
        micro_cols = [c for c in rename_map if c in micro_df.columns]
        if micro_cols:
            micro_subset = micro_df[["race_id", "horse_number", *micro_cols]].copy()
            micro_subset = micro_subset.rename(columns=rename_map)

            df_with_micro = df.merge(micro_subset, on=["race_id", "horse_number"], how="left")
            micro_feature_names = [rename_map[c] for c in micro_cols]
            augmented_features = [*ODDS_REMOVED_FEATURES, *micro_feature_names]

            preds_micro = run_walk_forward_with_early_eval(
                df_with_micro,
                augmented_features,
                early_odds_60,
                "オッズ除去 + ドリフト特徴量",
            )
            all_results.extend(evaluate_strategies(preds_micro, "オッズ除去 + ドリフト特徴量"))

    print_results(all_results)

    elapsed = datetime.datetime.now() - start_time
    logger.info(f"\nM-4 完了: {elapsed}")


if __name__ == "__main__":
    main()
