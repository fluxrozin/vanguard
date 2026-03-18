"""戦略 2 M-2/M-3: 早期オッズ基準のエッジ検証と特徴量抽出.

M-1 で判明した「最終オッズ基準では負のエッジ」を踏まえ、
発走 N 分前の情報のみでベット判断した場合の ROI を検証する。

核心的な問い:
  「発走 T 分前までのオッズ軌跡から、その後の下落(= 勝利シグナル)を
   予測し、T 分前のオッズ(= より高い配当)でベットできるか?」

post-a3a-strategy-review.md S6.4 M-2/M-3 に該当する。
"""

import datetime

import numpy as np
import pandas as pd
import structlog
from scipy import stats

from vanguard.db.connection import get_connection

logger = structlog.get_logger()


def load_odds_timeseries_with_final() -> pd.DataFrame:
    """odds_anomaly スナップショット + 確定オッズを一括ロードする."""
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
    logger.info("オッズ時系列ロード完了", rows=len(df), races=df["race_id"].nunique())
    return df


def load_race_outcomes() -> pd.DataFrame:
    """レース結果をロードする."""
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
    logger.info("レース結果ロード完了", rows=len(df))
    return df


def build_snapshot_features(
    ts_df: pd.DataFrame,
    cutoff_minutes: int,
) -> pd.DataFrame:
    """発走 cutoff_minutes 分前時点のスナップショット特徴量を構築する.

    各馬について、確定時刻の cutoff_minutes 分前までのデータのみを使い、
    その時点で計算可能な特徴量を生成する。

    Returns:
        race_id, horse_number, および各特徴量のカラムを持つ DataFrame.
    """
    available = ts_df[ts_df["minutes_to_final"] >= cutoff_minutes].copy()
    logger.info(
        f"cutoff={cutoff_minutes}分前",
        available_rows=len(available),
        horses=available.groupby(["race_id", "horse_number"]).ngroups,
    )

    features_list = []
    grouped = available.groupby(["race_id", "horse_number"])

    for (race_id, horse_num), group in grouped:
        if len(group) < 3:
            continue

        group = group.sort_values("minutes_to_final", ascending=False)
        odds_vals = group["odds_value"].values
        minutes = group["minutes_to_final"].values
        odds_final_val = float(group["odds_final"].iloc[0])

        current_odds = odds_vals[-1]
        first_odds = odds_vals[0]
        n_snaps = len(group)
        time_span = (minutes.max() - minutes.min()) / 60.0

        total_drift = (current_odds - first_odds) / first_odds if first_odds > 0 else 0
        velocity = total_drift / time_span if time_span > 0.01 else 0

        if len(odds_vals) >= 5:
            half = len(odds_vals) // 2
            first_half_drift = (odds_vals[half] - odds_vals[0]) / odds_vals[0] if odds_vals[0] > 0 else 0
            second_half_drift = (odds_vals[-1] - odds_vals[half]) / odds_vals[half] if odds_vals[half] > 0 else 0
            acceleration = second_half_drift - first_half_drift
        else:
            first_half_drift = 0.0
            second_half_drift = 0.0
            acceleration = 0.0

        odds_std = np.std(odds_vals)
        odds_cv = odds_std / np.mean(odds_vals) if np.mean(odds_vals) > 0 else 0

        future_change = (odds_final_val - current_odds) / current_odds if current_odds > 0 else 0

        features_list.append(
            {
                "race_id": race_id,
                "horse_number": horse_num,
                "current_odds": current_odds,
                "first_odds": first_odds,
                "odds_final": odds_final_val,
                "n_snapshots": n_snaps,
                "time_span_hours": time_span,
                "total_drift": total_drift,
                "drift_velocity": velocity,
                "first_half_drift": first_half_drift,
                "second_half_drift": second_half_drift,
                "acceleration": acceleration,
                "odds_cv": odds_cv,
                "future_change": future_change,
            }
        )

    return pd.DataFrame(features_list)


def evaluate_early_betting_edge(
    features_df: pd.DataFrame,
    outcomes_df: pd.DataFrame,
    cutoff_minutes: int,
) -> None:
    """早期ベットのエッジを検証する.

    「current_odds (T分前) でベットした場合の ROI」を、
    「final_odds でベットした場合の ROI」と比較する。
    """
    merged = features_df.merge(
        outcomes_df[["race_id", "horse_number", "post_final_position"]],
        on=["race_id", "horse_number"],
        how="inner",
    )
    merged["is_winner"] = merged["post_final_position"] == 1

    logger.info(f"\n{'=' * 90}")
    logger.info(f"M-2: 発走 {cutoff_minutes} 分前ベットのエッジ分析")
    logger.info(f"{'=' * 90}")
    logger.info(f"対象: {len(merged)} 件, レース: {merged['race_id'].nunique()}, 勝ち: {merged['is_winner'].sum()}")

    merged["implied_prob_early"] = 1.0 / merged["current_odds"].clip(lower=1.0)
    merged["implied_prob_final"] = 1.0 / merged["odds_final"].clip(lower=1.0)

    odds_zones = [
        ("ALL", 0.0, 9999.0),
        ("A(1-4.9)", 1.0, 5.0),
        ("B(5-19.9)", 5.0, 20.0),
        ("C(20+)", 20.0, 9999.0),
    ]

    logger.info("\n--- ゾーン別: T分前ベット vs 確定オッズベットの比較 ---")
    for zone_name, lo, hi in odds_zones:
        zone = merged[(merged["odds_final"] >= lo) & (merged["odds_final"] < hi)]
        if len(zone) < 50:
            continue

        n = len(zone)
        is_win = zone["is_winner"]
        n_wins = int(is_win.sum())
        win_rate = n_wins / n

        roi_final = float(np.sum(is_win.values * zone["odds_final"].clip(upper=50).values)) / n
        roi_early = float(np.sum(is_win.values * zone["current_odds"].clip(upper=50).values)) / n

        avg_alpha = float((zone["odds_final"] / zone["current_odds"].clip(lower=0.1)).median())

        logger.info(
            f"  {zone_name:<12} n={n:>6} wins={n_wins:>4} winR={win_rate:.1%} "
            f"ROI@final={roi_final:.1%} ROI@early={roi_early:.1%} "
            f"alpha(med)={avg_alpha:.3f} early_advantage={roi_early - roi_final:+.1%}"
        )

    logger.info("\n--- ドリフトシグナル x 早期ベットの ROI ---")
    for drift_col, label, thresholds in [
        ("total_drift", "全体ドリフト(T分前まで)", [-0.10, -0.20, -0.30, -0.50]),
        ("drift_velocity", "ドリフト速度", [-0.05, -0.10, -0.20]),
        ("acceleration", "加速度(後半-前半)", [-0.05, -0.10, -0.20]),
    ]:
        logger.info(f"\n  [{label}]")
        for th in thresholds:
            signal = merged[drift_col] < th
            sig_df = merged[signal]
            n_sig = len(sig_df)
            if n_sig < 20:
                continue

            n_wins = int(sig_df["is_winner"].sum())
            win_rate = n_wins / n_sig
            implied_early = sig_df["implied_prob_early"].mean()
            implied_final = sig_df["implied_prob_final"].mean()

            roi_early = float(np.sum(sig_df["is_winner"].values * sig_df["current_odds"].clip(upper=50).values)) / n_sig
            roi_final = float(np.sum(sig_df["is_winner"].values * sig_df["odds_final"].clip(upper=50).values)) / n_sig

            edge_vs_early = win_rate - implied_early
            edge_vs_final = win_rate - implied_final

            logger.info(
                f"    {drift_col}<{th:.0%}: n={n_sig:>5} wins={n_wins:>4} "
                f"winR={win_rate:.1%} "
                f"edge_vs_early={edge_vs_early:+.1%} edge_vs_final={edge_vs_final:+.1%} "
                f"ROI@early={roi_early:.1%} ROI@final={roi_final:.1%}"
            )


def evaluate_top_drift_strategy(
    features_df: pd.DataFrame,
    outcomes_df: pd.DataFrame,
    cutoff_minutes: int,
) -> None:
    """レース内で最も大きく下落した馬にベットする戦略を評価する."""
    merged = features_df.merge(
        outcomes_df[["race_id", "horse_number", "post_final_position"]],
        on=["race_id", "horse_number"],
        how="inner",
    )
    merged["is_winner"] = merged["post_final_position"] == 1

    logger.info(f"\n{'=' * 90}")
    logger.info(f"M-3: レース内 TOP ドリフト戦略 (発走 {cutoff_minutes} 分前)")
    logger.info(f"{'=' * 90}")

    merged["race_min_drift"] = merged.groupby("race_id")["total_drift"].transform("min")
    merged["is_top_drifter"] = merged["total_drift"] == merged["race_min_drift"]

    bet = merged[merged["is_top_drifter"]].copy()
    n_bets = len(bet)
    n_wins = int(bet["is_winner"].sum())
    win_rate = n_wins / n_bets if n_bets > 0 else 0

    roi_early = (
        float(np.sum(bet["is_winner"].values * bet["current_odds"].clip(upper=50).values)) / n_bets if n_bets > 0 else 0
    )
    roi_final = (
        float(np.sum(bet["is_winner"].values * bet["odds_final"].clip(upper=50).values)) / n_bets if n_bets > 0 else 0
    )

    p_val = float(stats.binomtest(n_wins, n_bets, 0.10, alternative="greater").pvalue) if n_bets > 0 else 1.0

    logger.info(
        "TOP ドリフト (最大下落馬に単勝)",
        n_bets=n_bets,
        n_wins=n_wins,
        win_rate=f"{win_rate:.1%}",
        ROI_at_early=f"{roi_early:.1%}",
        ROI_at_final=f"{roi_final:.1%}",
        p_value=f"{p_val:.4f}",
        avg_early_odds=f"{bet['current_odds'].mean():.1f}",
        avg_final_odds=f"{bet['odds_final'].mean():.1f}",
    )

    for zone_name, lo, hi in [("A(1-4.9)", 1.0, 5.0), ("B(5-19.9)", 5.0, 20.0), ("C(20+)", 20.0, 9999.0)]:
        zone_bet = bet[(bet["odds_final"] >= lo) & (bet["odds_final"] < hi)]
        n_z = len(zone_bet)
        if n_z < 10:
            continue
        n_w = int(zone_bet["is_winner"].sum())
        wr = n_w / n_z
        roi_e = float(np.sum(zone_bet["is_winner"].values * zone_bet["current_odds"].clip(upper=50).values)) / n_z
        roi_f = float(np.sum(zone_bet["is_winner"].values * zone_bet["odds_final"].clip(upper=50).values)) / n_z
        logger.info(
            f"  {zone_name}: n={n_z:>4} wins={n_w:>3} winR={wr:.1%} ROI@early={roi_e:.1%} ROI@final={roi_f:.1%}"
        )

    merged["drift_rank"] = merged.groupby("race_id")["total_drift"].rank(method="first")

    logger.info("\n  ドリフト順位別の勝率:")
    for rank_val in range(1, 6):
        rank_df = merged[merged["drift_rank"] == rank_val]
        n = len(rank_df)
        if n < 10:
            continue
        w = int(rank_df["is_winner"].sum())
        wr = w / n if n > 0 else 0
        roi = (
            float(np.sum(rank_df["is_winner"].values * rank_df["current_odds"].clip(upper=50).values)) / n
            if n > 0
            else 0
        )
        logger.info(
            f"    Rank {rank_val} (最大下落={rank_val}位): n={n:>5} wins={w:>4} winR={wr:.1%} ROI@early={roi:.1%}"
        )


def evaluate_combination_signals(
    features_df: pd.DataFrame,
    outcomes_df: pd.DataFrame,
    cutoff_minutes: int,
) -> None:
    """複合シグナルの評価 (ドリフト x ゾーン x 頭数条件)."""
    merged = features_df.merge(
        outcomes_df[["race_id", "horse_number", "post_final_position"]],
        on=["race_id", "horse_number"],
        how="inner",
    )
    merged["is_winner"] = merged["post_final_position"] == 1

    logger.info(f"\n{'=' * 90}")
    logger.info(f"M-3: 複合シグナル分析 (発走 {cutoff_minutes} 分前)")
    logger.info(f"{'=' * 90}")

    merged["race_min_drift"] = merged.groupby("race_id")["total_drift"].transform("min")
    merged["is_top_drifter"] = merged["total_drift"] == merged["race_min_drift"]
    merged["drift_rank"] = merged.groupby("race_id")["total_drift"].rank(method="first")

    conditions = [
        ("TOP drift + B zone", merged["is_top_drifter"] & (merged["odds_final"] >= 5) & (merged["odds_final"] < 20)),
        ("TOP drift + A zone", merged["is_top_drifter"] & (merged["odds_final"] >= 1) & (merged["odds_final"] < 5)),
        (
            "Rank1-2 drift + B zone",
            (merged["drift_rank"] <= 2) & (merged["odds_final"] >= 5) & (merged["odds_final"] < 20),
        ),
        (
            "TOP drift + drift<-30%",
            merged["is_top_drifter"] & (merged["total_drift"] < -0.30),
        ),
        (
            "TOP drift + accel<-10%",
            merged["is_top_drifter"] & (merged["acceleration"] < -0.10),
        ),
        (
            "Drift<-30% + B zone",
            (merged["total_drift"] < -0.30) & (merged["odds_final"] >= 5) & (merged["odds_final"] < 20),
        ),
    ]

    for label, mask in conditions:
        sig = merged[mask]
        n = len(sig)
        if n < 10:
            logger.info(f"  {label}: n={n} (不足)")
            continue

        n_wins = int(sig["is_winner"].sum())
        wr = n_wins / n
        roi_e = float(np.sum(sig["is_winner"].values * sig["current_odds"].clip(upper=50).values)) / n
        roi_f = float(np.sum(sig["is_winner"].values * sig["odds_final"].clip(upper=50).values)) / n
        edge_e = wr - (1.0 / sig["current_odds"].clip(lower=1.0)).mean()

        p_val = float(stats.binomtest(n_wins, n, 0.10, alternative="greater").pvalue)

        logger.info(
            f"  {label:<30} n={n:>5} wins={n_wins:>3} winR={wr:.1%} "
            f"edge_vs_early={edge_e:+.1%} ROI@early={roi_e:.1%} "
            f"ROI@final={roi_f:.1%} p={p_val:.4f}"
        )


def main() -> None:
    """M-2/M-3 分析を実行する."""
    logger.info("戦略 2 M-2/M-3: 早期オッズ基準のエッジ検証 開始")
    start_time = datetime.datetime.now()

    ts_df = load_odds_timeseries_with_final()
    outcomes_df = load_race_outcomes()

    for cutoff in [60, 30]:
        features = build_snapshot_features(ts_df, cutoff)
        if len(features) == 0:
            logger.warning(f"cutoff={cutoff}分前: データ不足")
            continue

        evaluate_early_betting_edge(features, outcomes_df, cutoff)
        evaluate_top_drift_strategy(features, outcomes_df, cutoff)
        evaluate_combination_signals(features, outcomes_df, cutoff)

    elapsed = datetime.datetime.now() - start_time
    logger.info(f"\nM-2/M-3 完了: {elapsed}")


if __name__ == "__main__":
    main()
