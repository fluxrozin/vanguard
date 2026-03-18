"""戦略 1: フォールド別安定性分析.

strategy1_dirt_poc.py で保存された予測をフォールド別に分解し、
ダート x <=10 頭のニッチにおける ROI の安定性を検証する。
"""

from pathlib import Path

import numpy as np
import pandas as pd
import structlog
from scipy import stats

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


def assign_fold(race_date: pd.Series) -> pd.Series:
    """race_date から Fold ID を付与する."""
    folds = pd.Series(index=race_date.index, dtype=int, data=-1)
    dt = pd.to_datetime(race_date)
    for fold_id, (start, end) in enumerate(QUARTERLY_FOLDS):
        mask = (dt >= start) & (dt <= end)
        folds[mask] = fold_id
    return folds


def analyze_folds(
    preds: pd.DataFrame,
    label: str,
) -> pd.DataFrame:
    """フォールド別の ROI を分析する."""
    cfg = settings_analysis
    preds = preds.copy()
    preds["race_date"] = pd.to_datetime(preds["race_date"])
    preds["fold_id"] = assign_fold(preds["race_date"])

    dirt_small = preds[(preds["track_type"] == 1) & (preds["starter_count"] <= 10)].copy()

    dirt_small["race_top_prob"] = dirt_small.groupby("race_id")["pred_proba"].transform("max")
    dirt_small["is_top"] = dirt_small["pred_proba"] == dirt_small["race_top_prob"]
    bet = dirt_small[dirt_small["is_top"]].copy()

    results = []
    for fold_id in sorted(bet["fold_id"].unique()):
        fold_bet = bet[bet["fold_id"] == fold_id]
        n_bets = len(fold_bet)
        if n_bets == 0:
            continue

        is_hit = fold_bet["post_final_position"] == 1
        n_hits = int(is_hit.sum())
        capped = fold_bet["odds"].clip(upper=cfg.odds_cap)
        roi_raw = float(fold_bet["win_payout"].sum() / (n_bets * 100))
        roi_085 = float(np.sum(is_hit.values * capped.values * cfg.alpha_strict)) / n_bets

        period = QUARTERLY_FOLDS[fold_id] if fold_id < len(QUARTERLY_FOLDS) else ("?", "?")

        results.append(
            {
                "fold": fold_id,
                "period": f"{period[0]}~{period[1]}",
                "n_bets": n_bets,
                "n_hits": n_hits,
                "hit_rate": n_hits / n_bets,
                "ROI_raw": roi_raw,
                "ROI_085": roi_085,
                "avg_odds": float(fold_bet["odds"].mean()),
            }
        )

    fold_df = pd.DataFrame(results)

    logger.info(f"\n{'=' * 90}")
    logger.info(f"フォールド別分析: {label}")
    logger.info(f"{'=' * 90}")

    for _, row in fold_df.iterrows():
        roi_ok = "o" if row["ROI_raw"] >= 0.90 else "x"
        logger.info(
            f"  [{roi_ok}] Fold {row['fold']}: {row['period']} | "
            f"n={row['n_bets']:>3} hits={row['n_hits']:>2} "
            f"hitR={row['hit_rate']:.1%} ROI_raw={row['ROI_raw']:.1%} "
            f"ROI@.85={row['ROI_085']:.1%} avgOdds={row['avg_odds']:.1f}"
        )

    n_over_90 = int((fold_df["ROI_raw"] >= 0.90).sum())
    n_folds = len(fold_df)
    total_n = int(fold_df["n_bets"].sum())
    total_hits = int(fold_df["n_hits"].sum())
    overall_roi = float(fold_df["n_bets"].values @ fold_df["ROI_raw"].values / total_n)

    logger.info(f"\n  合計: n={total_n}, hits={total_hits}, ROI_raw={overall_roi:.1%}")
    logger.info(f"  ROI>=90% のフォールド: {n_over_90}/{n_folds} (基準: 5/9)")
    logger.info(f"  ROI 中央値: {fold_df['ROI_raw'].median():.1%}, 標準偏差: {fold_df['ROI_raw'].std():.1%}")

    if n_folds >= 2:
        _, p_ttest = stats.ttest_1samp(fold_df["ROI_raw"].values, 1.0)
        logger.info(f"  ROI_raw > 100% の t 検定 p 値: {p_ttest:.4f}")

    return fold_df


def analyze_odds_distribution(
    preds: pd.DataFrame,
    label: str,
) -> None:
    """TOP 確率馬のオッズ分布を分析する."""
    preds = preds.copy()
    dirt_small = preds[(preds["track_type"] == 1) & (preds["starter_count"] <= 10)].copy()
    dirt_small["race_top_prob"] = dirt_small.groupby("race_id")["pred_proba"].transform("max")
    dirt_small["is_top"] = dirt_small["pred_proba"] == dirt_small["race_top_prob"]
    bet = dirt_small[dirt_small["is_top"]].copy()

    zones = [("A(1-4.9)", 1.0, 5.0), ("B(5-19.9)", 5.0, 20.0), ("C(20+)", 20.0, 9999.0)]
    logger.info(f"\n--- {label}: TOP 確率馬のオッズ帯分布 ---")
    for zone_name, lo, hi in zones:
        zone_bet = bet[(bet["odds"] >= lo) & (bet["odds"] < hi)]
        n = len(zone_bet)
        if n == 0:
            continue
        is_hit = zone_bet["post_final_position"] == 1
        n_hits = int(is_hit.sum())
        roi_raw = float(zone_bet["win_payout"].sum() / (n * 100))
        logger.info(
            f"  {zone_name}: n={n:>3} hits={n_hits:>2} hitR={n_hits / n:.1%} "
            f"ROI_raw={roi_raw:.1%} avgOdds={zone_bet['odds'].mean():.1f}"
        )


def main() -> None:
    """フォールド別分析を実行する."""
    logger.info("戦略 1: フォールド別安定性分析 開始")

    configs = [
        ("ベースライン (35特徴量)", "predictions_win.csv"),
        ("実験A: オッズ除去 (33特徴量)", "strategy1_preds_expA.csv"),
        ("実験C: オッズ除去+pace (34特徴量)", "strategy1_preds_expC.csv"),
    ]

    for label, filename in configs:
        csv_path = OUTPUT_DIR / filename
        if not csv_path.exists():
            logger.warning(f"ファイルなし: {csv_path}")
            continue

        preds = pd.read_csv(csv_path)
        analyze_folds(preds, label)
        analyze_odds_distribution(preds, label)


if __name__ == "__main__":
    main()
