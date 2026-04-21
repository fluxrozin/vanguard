#!/usr/bin/env python3
"""P5-1 T6-1: 脚切り分け Run の predictions.csv 間で確率相関を計算する."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import structlog
from scipy import stats

logger = structlog.get_logger()


def main() -> None:
    root = Path("artifacts/backtest")
    runs = {
        "A0": root / "leg_isolation_a0_lgbm_only/20260419-013850/predictions.csv",
        "A1": root / "leg_isolation_a1_lgbm_cat/20260419-015146/predictions.csv",
        "A2": root / "leg_isolation_a2_lgbm_cat_xgb/20260419-022305/predictions.csv",
    }
    missing = [k for k, p in runs.items() if not p.is_file()]
    if missing:
        msg = f"predictions.csv が見つからない: {missing}"
        raise FileNotFoundError(msg)

    dfs = {k: pd.read_csv(v) for k, v in runs.items()}
    keys = ["race_id", "horse_number"]
    prob_cols = [*keys, "pred_proba", "pred_proba_raw"]
    base = dfs["A0"][prob_cols].copy()
    base = base.rename(columns={"pred_proba": "proba_A0", "pred_proba_raw": "raw_A0"})
    for label in ["A1", "A2"]:
        df_label = dfs[label][prob_cols].rename(
            columns={"pred_proba": f"proba_{label}", "pred_proba_raw": f"raw_{label}"}
        )
        base = base.merge(df_label, on=keys, how="inner")

    logger.info("merged_rows", n=len(base))
    pairs = [
        ("proba_A0", "proba_A1"),
        ("proba_A0", "proba_A2"),
        ("proba_A1", "proba_A2"),
        ("raw_A0", "raw_A1"),
        ("raw_A0", "raw_A2"),
        ("raw_A1", "raw_A2"),
    ]
    logger.info("Pearson correlations")
    for a, b in pairs:
        r = base[a].corr(base[b])
        logger.info("pearson_pair", col_a=a, col_b=b, r=float(r))

    logger.info("Spearman correlations (pred_proba)")
    for a, b in [("proba_A0", "proba_A1"), ("proba_A0", "proba_A2"), ("proba_A1", "proba_A2")]:
        rho, p_val = stats.spearmanr(base[a], base[b])
        logger.info(
            "spearman_pair",
            col_a=a,
            col_b=b,
            rho=float(rho),
            p_value=float(p_val),
        )


if __name__ == "__main__":
    main()
