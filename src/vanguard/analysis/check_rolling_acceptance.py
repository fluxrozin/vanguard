"""profitability TOML + predictions.csv に対しローリング採用ゲートを検査する CLI.

既存の ``profitability_runner`` 出力を再学習せずに検証する。統合最適化の ``--rolling-gate-weeks`` と同じ判定である。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import cast

import pandas as pd
import structlog

from vanguard.analysis.profitability_runner import (
    BetType,
    compute_rolling_acceptance_penalty,
    find_best_selection_scenario,
    load_config,
)

logger = structlog.get_logger()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="predictions.csv に対するローリング採用ゲート検査")
    parser.add_argument(
        "--config",
        type=Path,
        required=True,
        help="profitability TOML (strategy / staking / acceptance)",
    )
    parser.add_argument("--predictions", type=Path, required=True, help="predictions.csv パス")
    parser.add_argument("--window-weeks", type=int, default=8, help="連続週数 (既定 8)")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="違反窓が 1 件でもある場合に終了コード 1 とする",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    df = pd.read_csv(args.predictions)
    if "race_date" not in df.columns:
        logger.error("race_date 列がない", path=str(args.predictions))
        sys.exit(2)
    df = df.copy()
    df["race_date"] = pd.to_datetime(df["race_date"], utc=False).dt.normalize()

    pick = find_best_selection_scenario(
        df,
        strategy=cfg.strategy,
        staking=cfg.staking,
        acceptance=cfg.acceptance,
    )
    if pick is None:
        logger.error("グリッド上でシナリオを評価できなかった")
        sys.exit(2)

    penalty, report = compute_rolling_acceptance_penalty(
        df,
        bet_type=cast(BetType, pick.bet_type),
        ev_threshold=pick.ev_threshold,
        primary_slippage=pick.slippage_rate,
        strategy=cfg.strategy,
        staking=cfg.staking,
        acceptance=cfg.acceptance,
        window_weeks=int(args.window_weeks),
    )

    logger.info(
        "ローリング採用ゲート結果",
        best_bet_type=pick.bet_type,
        best_ev_threshold=pick.ev_threshold,
        best_slippage=pick.slippage_rate,
        selection_score=pick.selection_score,
        full_window_roi=pick.result.roi,
        full_window_n_bets=pick.result.n_bets,
        rolling_min_bets_per_window=report.min_bets_per_window,
        rolling_n_windows=report.n_windows,
        rolling_n_pass=report.n_pass,
        rolling_n_fail=report.n_fail,
        rolling_penalty=penalty,
        first_failure_reasons=report.first_failure_reasons,
    )

    if args.strict and report.n_fail > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
