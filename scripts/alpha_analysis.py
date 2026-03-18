"""選択肢 2: alpha 実測分析.

mv_price_drift (54,149 件、13 ヶ月分) の発走前オッズと確定オッズの
乖離比率からゾーン別の alpha 分布を算出する。
"""

import numpy as np
import pandas as pd
import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()


def load_price_drift() -> pd.DataFrame:
    """mv_price_drift からオッズ乖離データをロードする."""
    sql = """
    SELECT
        race_id,
        horse_number,
        odds_t1, odds_t2, odds_t3, odds_t4, odds_t5, odds_t6,
        odds_final,
        pre_odds_zone
    FROM mv_price_drift
    WHERE odds_final > 0
    """
    with get_connection() as conn:
        df = pd.read_sql(sql, conn)
    logger.info("mv_price_drift ロード完了", rows=len(df))
    return df


def compute_alpha_columns(df: pd.DataFrame) -> pd.DataFrame:
    """各時点の alpha (= odds_final / odds_tN) を計算する."""
    time_points = {
        "t1": "最古",
        "t2": "発走240分前",
        "t3": "発走120分前",
        "t4": "発走90分前",
        "t5": "発走60分前",
        "t6": "発走30分前",
    }
    for t in time_points:
        col = f"odds_{t}"
        mask = df[col].notna() & (df[col] > 0)
        df[f"alpha_{t}"] = np.where(mask, df["odds_final"] / df[col], np.nan)
    return df


def analyze_overall(df: pd.DataFrame) -> None:
    """全体の alpha 分布を分析する."""
    logger.info("=" * 80)
    logger.info("alpha 実測分析: mv_price_drift (発走前オッズ vs 確定オッズ)")
    logger.info("=" * 80)

    n_races = df["race_id"].nunique()
    logger.info(f"データ概要: {len(df)} 件, {n_races} レース")

    for t, label in [
        ("t3", "発走120分前"),
        ("t4", "発走90分前"),
        ("t5", "発走60分前"),
        ("t6", "発走30分前"),
    ]:
        col = f"alpha_{t}"
        valid = df[col].dropna()
        if len(valid) == 0:
            continue
        logger.info(
            f"全体 alpha ({label} vs 確定)",
            n=len(valid),
            mean=f"{valid.mean():.4f}",
            median=f"{valid.median():.4f}",
            p10=f"{valid.quantile(0.10):.4f}",
            p25=f"{valid.quantile(0.25):.4f}",
            p75=f"{valid.quantile(0.75):.4f}",
            p90=f"{valid.quantile(0.90):.4f}",
        )


def analyze_by_zone(df: pd.DataFrame) -> pd.DataFrame:
    """ゾーン別の alpha 分布を分析する."""
    logger.info("-" * 80)
    logger.info("ゾーン別 alpha 分布 (t6: 発走30分前 vs 確定)")
    logger.info("-" * 80)

    results = []
    for zone in ["A", "B", "C"]:
        z = df[df["pre_odds_zone"] == zone]
        if len(z) == 0:
            continue

        alpha = z["alpha_t6"].dropna()
        if len(alpha) == 0:
            continue

        lo = {"A": "1-4.9", "B": "5-19.9", "C": "20+"}.get(zone, "")
        row = {
            "zone": f"{zone}({lo})",
            "n": len(alpha),
            "mean": alpha.mean(),
            "median": alpha.median(),
            "std": alpha.std(),
            "p10": alpha.quantile(0.10),
            "p25": alpha.quantile(0.25),
            "p75": alpha.quantile(0.75),
            "p90": alpha.quantile(0.90),
            "pct_above_1": (alpha > 1.0).mean(),
            "pct_below_085": (alpha < 0.85).mean(),
        }
        results.append(row)
        logger.info(
            f"Zone {zone}({lo})",
            n=row["n"],
            mean=f"{row['mean']:.4f}",
            median=f"{row['median']:.4f}",
            std=f"{row['std']:.4f}",
            p10_p90=f"{row['p10']:.4f}~{row['p90']:.4f}",
            above_1=f"{row['pct_above_1']:.1%}",
            below_085=f"{row['pct_below_085']:.1%}",
        )

    return pd.DataFrame(results)


def analyze_by_odds_range(df: pd.DataFrame) -> pd.DataFrame:
    """より細かいオッズ帯別の alpha 分布を分析する."""
    logger.info("-" * 80)
    logger.info("オッズ帯別 alpha 分布 (t6 基準)")
    logger.info("-" * 80)

    ranges = [
        ("1.0-1.9", 1.0, 2.0),
        ("2.0-2.9", 2.0, 3.0),
        ("3.0-4.9", 3.0, 5.0),
        ("5.0-9.9", 5.0, 10.0),
        ("10.0-19.9", 10.0, 20.0),
        ("20.0-49.9", 20.0, 50.0),
        ("50.0+", 50.0, 9999.0),
    ]

    results = []
    for label, lo, hi in ranges:
        mask = (df["odds_t6"] >= lo) & (df["odds_t6"] < hi)
        z = df[mask]
        alpha = z["alpha_t6"].dropna()
        if len(alpha) < 10:
            continue

        row = {
            "odds_range": label,
            "n": len(alpha),
            "mean_alpha": alpha.mean(),
            "median_alpha": alpha.median(),
            "std": alpha.std(),
            "p25": alpha.quantile(0.25),
            "p75": alpha.quantile(0.75),
        }
        results.append(row)

    result_df = pd.DataFrame(results)
    if len(result_df) > 0:
        logger.info("オッズ帯別 alpha\n" + result_df.to_string(index=False))
    return result_df


def analyze_time_dependency(df: pd.DataFrame) -> None:
    """投票タイミング別の alpha を分析する (いつ賭ければ alpha が最大か)."""
    logger.info("-" * 80)
    logger.info("投票タイミング別 alpha (B ゾーン)")
    logger.info("-" * 80)

    b_zone = df[df["pre_odds_zone"] == "B"]
    if len(b_zone) == 0:
        logger.warning("B ゾーンデータなし")
        return

    for t, label in [
        ("t3", "120分前"),
        ("t4", "90分前"),
        ("t5", "60分前"),
        ("t6", "30分前"),
    ]:
        col = f"alpha_{t}"
        valid = b_zone[col].dropna()
        if len(valid) == 0:
            continue
        logger.info(
            f"B ゾーン alpha ({label})",
            n=len(valid),
            mean=f"{valid.mean():.4f}",
            median=f"{valid.median():.4f}",
        )


def compute_roi_impact(df: pd.DataFrame) -> None:
    """実測 alpha を適用した場合の ROI への影響を試算する.

    Phase A-3a の ROI_raw に対し、実測 alpha を適用した場合の補正値を計算する。
    """
    logger.info("-" * 80)
    logger.info("ROI への影響試算")
    logger.info("-" * 80)

    phase_a3a_roi = {
        "単勝 ALL": 0.813,
        "単勝 A(1-4.9)": 0.810,
        "単勝 B(5-19.9)": 0.746,
        "複勝 ALL": 0.857,
        "複勝 B(5-19.9)": 0.801,
    }

    for _zone_key, alpha_zone in [("A", "A"), ("B", "B")]:
        z = df[df["pre_odds_zone"] == alpha_zone]
        alpha_t6 = z["alpha_t6"].dropna()
        if len(alpha_t6) == 0:
            continue
        median_alpha = float(alpha_t6.median())

        for strategy, roi_raw in phase_a3a_roi.items():
            if alpha_zone in strategy or "ALL" in strategy:
                roi_actual = roi_raw * median_alpha
                roi_085 = roi_raw * 0.85
                logger.info(
                    f"{strategy}",
                    roi_raw=f"{roi_raw:.1%}",
                    roi_at_alpha085=f"{roi_085:.1%}",
                    roi_at_actual_alpha=f"{roi_actual:.1%}",
                    actual_alpha=f"{median_alpha:.4f}",
                    diff_from_085=f"{(median_alpha - 0.85):+.4f}",
                )


def main() -> None:
    """alpha 実測分析を実行する."""
    df = load_price_drift()

    if len(df) == 0:
        logger.error("mv_price_drift にデータがない")
        return

    df = compute_alpha_columns(df)

    analyze_overall(df)
    zone_df = analyze_by_zone(df)
    analyze_by_odds_range(df)
    analyze_time_dependency(df)
    compute_roi_impact(df)

    logger.info("=" * 80)
    logger.info("alpha 実測分析完了")

    if len(zone_df) > 0:
        b_row = zone_df[zone_df["zone"].str.startswith("B")]
        if len(b_row) > 0:
            b_median = float(b_row.iloc[0]["median"])
            logger.info(
                "結論: B ゾーン alpha の実測中央値",
                value=f"{b_median:.4f}",
                vs_assumption="alpha=0.85 よりも良い" if b_median > 0.85 else "alpha=0.85 よりも悪い",
            )


if __name__ == "__main__":
    main()
