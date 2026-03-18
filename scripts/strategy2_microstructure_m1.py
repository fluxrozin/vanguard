"""戦略 2 M-1: オッズ時系列の構築と探索的分析.

race_entries.odds_anomaly(snapshots) から馬別オッズ時系列を構築し、
変動パターンの基本統計とレース結果との関係を分析する。

post-a3a-strategy-review.md S6.4 M-1 に該当する。
"""

import datetime

import numpy as np
import pandas as pd
import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()


def load_odds_timeseries() -> pd.DataFrame:
    """odds_anomaly からオッズ時系列をロードする."""
    sql = """
    SELECT
        re.race_id,
        re.horse_number,
        (kv.value)::float AS odds_value,
        kv.key AS snapshot_key,
        COALESCE((re.odds_anomaly->'snapshot_minutes_before'->>kv.key)::float, 0.0) AS minutes_to_final,
        re.race_date,
        r.starter_count,
        r.track_cd,
        r.grade_cd,
        re.odds AS odds_final
    FROM race_entries re
    JOIN races r ON re.race_id = r.race_id
    CROSS JOIN LATERAL jsonb_each_text(re.odds_anomaly->'snapshots') AS kv(key, value)
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND re.odds > 0
      AND re.odds_anomaly IS NOT NULL
      AND re.odds_anomaly::text <> '{}'
      AND kv.value ~ '^[0-9]+(\\.[0-9]+)?$'
      AND (kv.value)::float > 0
    ORDER BY re.race_id, re.horse_number, minutes_to_final DESC
    """
    with get_connection() as conn:
        df = pd.read_sql(sql, conn)
    logger.info("オッズ時系列をロード", rows=len(df), races=df["race_id"].nunique())
    return df


def load_race_outcomes() -> pd.DataFrame:
    """レース結果をロードする (着順、実際の単勝オッズ)."""
    sql = """
    SELECT
        re.race_id,
        re.horse_number,
        re.post_final_position,
        re.odds AS final_odds_jv,
        re.popularity
    FROM race_entries re
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND re.odds > 0
    """
    with get_connection() as conn:
        df = pd.read_sql(sql, conn)
    logger.info("レース結果をロード", rows=len(df))
    return df


def compute_time_features(ts_df: pd.DataFrame) -> pd.DataFrame:
    """各馬の時系列からオッズ変動特徴量を計算する.

    各レース x 馬について以下を計算:
    - minutes_to_final: 確定時刻までの分数
    - odds_velocity: 移動平均的なオッズ変動速度
    - odds_range: オッズの最大値 - 最小値 / 中央値
    - late_drift: 最後の30分間のオッズ変動率
    - early_drift: 最初の記録から60分前までの変動率
    - n_snapshots: スナップショット数
    """
    merged = ts_df.copy()
    merged = merged[merged["minutes_to_final"] >= 0].copy()

    logger.info(
        "時系列と確定オッズを結合",
        rows=len(merged),
        races=merged["race_id"].nunique(),
    )

    features_list = []
    grouped = merged.groupby(["race_id", "horse_number"])

    for (race_id, horse_num), group in grouped:
        if len(group) < 3:
            continue

        group = group.sort_values("minutes_to_final", ascending=False)
        odds_vals = group["odds_value"].values
        minutes = group["minutes_to_final"].values
        odds_final_val = float(group["odds_final"].iloc[0])

        n_snaps = len(group)
        first_odds = odds_vals[0]
        last_odds = odds_vals[-1]
        odds_median = np.median(odds_vals)
        odds_range_norm = (odds_vals.max() - odds_vals.min()) / odds_median if odds_median > 0 else 0

        total_change = (last_odds - first_odds) / first_odds if first_odds > 0 else 0

        late_mask = minutes <= 30
        if late_mask.sum() >= 2:
            late_odds = odds_vals[late_mask]
            late_drift = (late_odds[-1] - late_odds[0]) / late_odds[0] if late_odds[0] > 0 else 0
        else:
            late_drift = 0.0

        early_mask = minutes > 60
        if early_mask.sum() >= 2:
            early_odds = odds_vals[early_mask]
            early_drift = (early_odds[-1] - early_odds[0]) / early_odds[0] if early_odds[0] > 0 else 0
        else:
            early_drift = 0.0

        mid_mask = (minutes > 30) & (minutes <= 120)
        if mid_mask.sum() >= 2:
            mid_odds = odds_vals[mid_mask]
            mid_drift = (mid_odds[-1] - mid_odds[0]) / mid_odds[0] if mid_odds[0] > 0 else 0
        else:
            mid_drift = 0.0

        if len(odds_vals) >= 3:
            diffs = np.diff(odds_vals)
            dt = np.diff(-minutes)
            valid_dt = np.abs(dt) > 0.1
            if valid_dt.sum() > 0:
                velocities = diffs[valid_dt] / dt[valid_dt]
                max_velocity = float(np.min(velocities))
                mean_velocity = float(np.mean(velocities))
            else:
                max_velocity = 0.0
                mean_velocity = 0.0
        else:
            max_velocity = 0.0
            mean_velocity = 0.0

        alpha = odds_final_val / first_odds if first_odds > 0 else 1.0
        time_span_hours = (minutes.max() - minutes.min()) / 60.0

        features_list.append(
            {
                "race_id": race_id,
                "horse_number": horse_num,
                "n_snapshots": n_snaps,
                "time_span_hours": time_span_hours,
                "first_odds": first_odds,
                "last_mid_odds": last_odds,
                "odds_final": odds_final_val,
                "odds_median": odds_median,
                "odds_range_norm": odds_range_norm,
                "total_change_pct": total_change,
                "early_drift_pct": early_drift,
                "mid_drift_pct": mid_drift,
                "late_drift_pct": late_drift,
                "max_velocity": max_velocity,
                "mean_velocity": mean_velocity,
                "alpha_from_first": alpha,
            }
        )

    features_df = pd.DataFrame(features_list)
    logger.info("時系列特徴量を計算", horses=len(features_df))
    return features_df


def analyze_basic_stats(features_df: pd.DataFrame) -> None:
    """時系列データの基本統計を出力する."""
    logger.info("\n" + "=" * 90)
    logger.info("M-1: オッズ時系列 基本統計")
    logger.info("=" * 90)

    logger.info(
        "データ概要",
        total_entries=len(features_df),
        races=features_df["race_id"].nunique(),
    )

    logger.info(
        "スナップショット数",
        mean=f"{features_df['n_snapshots'].mean():.1f}",
        median=f"{features_df['n_snapshots'].median():.0f}",
        p10=f"{features_df['n_snapshots'].quantile(0.10):.0f}",
        p90=f"{features_df['n_snapshots'].quantile(0.90):.0f}",
    )

    logger.info(
        "時間スパン(時間)",
        mean=f"{features_df['time_span_hours'].mean():.1f}h",
        median=f"{features_df['time_span_hours'].median():.1f}h",
    )

    logger.info(
        "オッズ変動幅(正規化)",
        mean=f"{features_df['odds_range_norm'].mean():.3f}",
        median=f"{features_df['odds_range_norm'].median():.3f}",
        p90=f"{features_df['odds_range_norm'].quantile(0.90):.3f}",
    )


def analyze_drift_vs_outcome(features_df: pd.DataFrame, outcomes_df: pd.DataFrame) -> None:
    """オッズ変動パターンとレース結果の関係を分析する."""
    logger.info("\n" + "=" * 90)
    logger.info("M-1: オッズ変動パターン vs レース結果")
    logger.info("=" * 90)

    merged = features_df.merge(
        outcomes_df[["race_id", "horse_number", "post_final_position", "final_odds_jv", "popularity"]],
        on=["race_id", "horse_number"],
        how="inner",
    )
    merged["is_winner"] = merged["post_final_position"] == 1
    merged["is_top3"] = merged["post_final_position"] <= 3
    merged["implied_prob"] = 1.0 / merged["odds_final"].clip(lower=1.0)

    logger.info(f"結合後: {len(merged)} 件, 勝ち馬: {merged['is_winner'].sum()} 件")

    odds_zones = [
        ("A(1-4.9)", 1.0, 5.0),
        ("B(5-19.9)", 5.0, 20.0),
        ("C(20+)", 20.0, 9999.0),
    ]

    for zone_name, lo, hi in odds_zones:
        zone = merged[(merged["odds_final"] >= lo) & (merged["odds_final"] < hi)].copy()
        if len(zone) < 100:
            continue

        winners = zone[zone["is_winner"]]
        losers = zone[~zone["is_winner"]]

        logger.info(f"\n--- {zone_name} (n={len(zone)}, winners={len(winners)}) ---")

        for drift_col, label in [
            ("total_change_pct", "全体変動率"),
            ("early_drift_pct", "早期(60分前以前)変動率"),
            ("mid_drift_pct", "中期(30-120分前)変動率"),
            ("late_drift_pct", "後期(30分以内)変動率"),
            ("max_velocity", "最大下落速度"),
            ("odds_range_norm", "変動幅(正規化)"),
        ]:
            w_val = winners[drift_col].median()
            l_val = losers[drift_col].median()
            diff = w_val - l_val
            logger.info(f"  {label:<25} W中央値={w_val:>8.4f}  L中央値={l_val:>8.4f}  差={diff:>8.4f}")


def analyze_smart_money_signals(features_df: pd.DataFrame, outcomes_df: pd.DataFrame) -> None:
    """スマートマネーの候補シグナルを探索する."""
    logger.info("\n" + "=" * 90)
    logger.info("M-1: スマートマネー候補シグナルの探索")
    logger.info("=" * 90)

    merged = features_df.merge(
        outcomes_df[["race_id", "horse_number", "post_final_position", "final_odds_jv"]],
        on=["race_id", "horse_number"],
        how="inner",
    )
    merged["is_winner"] = merged["post_final_position"] == 1
    merged["implied_prob"] = 1.0 / merged["odds_final"].clip(lower=1.0)

    logger.info("\n--- 仮説 1: 中期に大きく下落する馬は勝率が高い ---")
    for threshold in [-0.10, -0.15, -0.20, -0.30]:
        signal = merged["mid_drift_pct"] < threshold
        sig_total = signal.sum()
        if sig_total < 20:
            continue
        sig_wins = merged.loc[signal, "is_winner"].sum()
        sig_win_rate = sig_wins / sig_total
        expected_win_rate = merged.loc[signal, "implied_prob"].mean()
        edge = sig_win_rate - expected_win_rate

        avg_odds = merged.loc[signal, "odds_final"].mean()
        roi_est = sig_win_rate * avg_odds

        logger.info(
            f"  mid_drift < {threshold:.0%}: n={sig_total:>5} wins={sig_wins:>4} "
            f"winR={sig_win_rate:.1%} expected={expected_win_rate:.1%} "
            f"edge={edge:+.1%} avgOdds={avg_odds:.1f} ROI_est={roi_est:.1%}"
        )

    logger.info("\n--- 仮説 2: 後期に急落する馬は勝率が高い ---")
    for threshold in [-0.05, -0.10, -0.15, -0.20]:
        signal = merged["late_drift_pct"] < threshold
        sig_total = signal.sum()
        if sig_total < 20:
            continue
        sig_wins = merged.loc[signal, "is_winner"].sum()
        sig_win_rate = sig_wins / sig_total
        expected_win_rate = merged.loc[signal, "implied_prob"].mean()
        edge = sig_win_rate - expected_win_rate

        avg_odds = merged.loc[signal, "odds_final"].mean()
        roi_est = sig_win_rate * avg_odds

        logger.info(
            f"  late_drift < {threshold:.0%}: n={sig_total:>5} wins={sig_wins:>4} "
            f"winR={sig_win_rate:.1%} expected={expected_win_rate:.1%} "
            f"edge={edge:+.1%} avgOdds={avg_odds:.1f} ROI_est={roi_est:.1%}"
        )

    logger.info("\n--- 仮説 3: 早期に下落 + 後期に安定 (early smart money) ---")
    for early_th in [-0.10, -0.20]:
        for late_th_lo, late_th_hi in [(-0.05, 0.05), (-0.03, 0.03)]:
            signal = (merged["early_drift_pct"] < early_th) & (merged["late_drift_pct"].between(late_th_lo, late_th_hi))
            sig_total = signal.sum()
            if sig_total < 20:
                continue
            sig_wins = merged.loc[signal, "is_winner"].sum()
            sig_win_rate = sig_wins / sig_total
            expected_win_rate = merged.loc[signal, "implied_prob"].mean()
            edge = sig_win_rate - expected_win_rate

            avg_odds = merged.loc[signal, "odds_final"].mean()
            roi_est = sig_win_rate * avg_odds

            logger.info(
                f"  early<{early_th:.0%} & late in [{late_th_lo:.0%},{late_th_hi:.0%}]: "
                f"n={sig_total:>5} wins={sig_wins:>4} "
                f"winR={sig_win_rate:.1%} expected={expected_win_rate:.1%} "
                f"edge={edge:+.1%} avgOdds={avg_odds:.1f} ROI_est={roi_est:.1%}"
            )

    logger.info("\n--- 仮説 4: 変動幅が大きい馬 (高ボラティリティ) ---")
    for threshold in [0.3, 0.5, 0.7, 1.0]:
        signal = merged["odds_range_norm"] > threshold
        sig_total = signal.sum()
        if sig_total < 20:
            continue
        sig_wins = merged.loc[signal, "is_winner"].sum()
        sig_win_rate = sig_wins / sig_total
        expected_win_rate = merged.loc[signal, "implied_prob"].mean()
        edge = sig_win_rate - expected_win_rate

        avg_odds = merged.loc[signal, "odds_final"].mean()
        roi_est = sig_win_rate * avg_odds

        logger.info(
            f"  range_norm > {threshold:.1f}: n={sig_total:>5} wins={sig_wins:>4} "
            f"winR={sig_win_rate:.1%} expected={expected_win_rate:.1%} "
            f"edge={edge:+.1%} avgOdds={avg_odds:.1f} ROI_est={roi_est:.1%}"
        )


def analyze_cross_horse_dynamics(ts_df: pd.DataFrame, outcomes_df: pd.DataFrame) -> None:
    """レース内の馬間オッズ相関を分析する."""
    logger.info("\n" + "=" * 90)
    logger.info("M-1: レース内馬間オッズ変動の相関分析")
    logger.info("=" * 90)

    ts_df = ts_df.copy()

    outcomes = outcomes_df[["race_id", "horse_number", "post_final_position"]].copy()

    sample_races = ts_df.groupby("race_id").agg(
        n_horses=("horse_number", "nunique"),
        n_snaps=("odds_value", "count"),
    )
    good_races = sample_races[(sample_races["n_horses"] >= 6) & (sample_races["n_snaps"] >= 100)]
    sample_race_ids = good_races.index[:500].tolist()

    logger.info(f"相関分析対象: {len(sample_race_ids)} レース (十分なデータのあるレース)")

    concentration_results = []

    for race_id in sample_race_ids:
        race_ts = ts_df[ts_df["race_id"] == race_id].copy()
        race_outcomes = outcomes[outcomes["race_id"] == race_id]

        if len(race_outcomes) == 0:
            continue

        winner_nums = race_outcomes[race_outcomes["post_final_position"] == 1]["horse_number"].tolist()
        if not winner_nums:
            continue

        ts_pivot = race_ts.pivot_table(
            values="odds_value",
            index="minutes_to_final",
            columns="horse_number",
            aggfunc="first",
        )

        if ts_pivot.shape[0] < 5 or ts_pivot.shape[1] < 3:
            continue

        ts_pivot = ts_pivot.ffill()
        implied_probs = 1.0 / ts_pivot.clip(lower=1.0)
        prob_sum = implied_probs.sum(axis=1)

        for wn in winner_nums:
            if wn not in implied_probs.columns:
                continue
            winner_share = implied_probs[wn] / prob_sum
            first_share = float(winner_share.iloc[0])
            last_share = float(winner_share.iloc[-1])
            share_change = last_share - first_share

            concentration_results.append(
                {
                    "race_id": race_id,
                    "horse_number": wn,
                    "first_share": first_share,
                    "last_share": last_share,
                    "share_change": share_change,
                }
            )

    if concentration_results:
        conc_df = pd.DataFrame(concentration_results)
        logger.info(
            "勝ち馬のシェア推移(implied_prob / sum)",
            n=len(conc_df),
            mean_first=f"{conc_df['first_share'].mean():.3f}",
            mean_last=f"{conc_df['last_share'].mean():.3f}",
            mean_change=f"{conc_df['share_change'].mean():.4f}",
        )

        share_up = conc_df[conc_df["share_change"] > 0.01]
        share_down = conc_df[conc_df["share_change"] < -0.01]
        share_flat = conc_df[conc_df["share_change"].abs() <= 0.01]

        logger.info(
            "勝ち馬のシェア変動分布",
            share_up=f"{len(share_up)} ({len(share_up) / len(conc_df):.1%})",
            share_flat=f"{len(share_flat)} ({len(share_flat) / len(conc_df):.1%})",
            share_down=f"{len(share_down)} ({len(share_down) / len(conc_df):.1%})",
        )


def main() -> None:
    """M-1 分析を実行する."""
    logger.info("戦略 2 M-1: オッズ時系列構築と探索的分析 開始")
    start_time = datetime.datetime.now()

    ts_df = load_odds_timeseries()
    outcomes_df = load_race_outcomes()

    features_df = compute_time_features(ts_df)

    analyze_basic_stats(features_df)
    analyze_drift_vs_outcome(features_df, outcomes_df)
    analyze_smart_money_signals(features_df, outcomes_df)
    analyze_cross_horse_dynamics(ts_df, outcomes_df)

    features_df.to_csv("scripts/output/microstructure_features_m1.csv", index=False)
    logger.info("特徴量を保存: scripts/output/microstructure_features_m1.csv")

    elapsed = datetime.datetime.now() - start_time
    logger.info(f"\nM-1 完了: {elapsed}")


if __name__ == "__main__":
    main()
