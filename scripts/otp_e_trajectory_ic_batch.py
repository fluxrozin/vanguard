"""OTP-E Sprint 2: w19-w21 予測 x 軌道特徴の Spearman IC バッチ."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import structlog

from vanguard.analysis.odds_trajectory_eval import (
    DEFAULT_W19_W21_PREDICTIONS,
    OAKS_SAMPLE_RACE_ID,
    run_trajectory_ic_batch,
)

logger = structlog.get_logger()


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OTP-E w19-w21 軌道特徴 IC バッチ")
    parser.add_argument(
        "--sample-race-id",
        default=OAKS_SAMPLE_RACE_ID,
        help=f"詳細出力するサンプル race_id (既定: {OAKS_SAMPLE_RACE_ID})",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json"),
    )
    parser.add_argument(
        "--holdout-csv",
        type=Path,
        default=Path("artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv"),
    )
    parser.add_argument(
        "--default-tau",
        type=int,
        default=30,
        help="applied_minutes_before 欠損時の τ フォールバック",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        result = run_trajectory_ic_batch(
            week_paths=DEFAULT_W19_W21_PREDICTIONS,
            sample_race_id=str(args.sample_race_id).strip(),
            default_tau=max(0, int(args.default_tau)),
            holdout_csv=Path(args.holdout_csv),
            output_json=Path(args.output_json),
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        logger.error("OTP-E IC バッチ失敗", error=str(exc))
        return 1

    sample = result.payload.get("sample_race")
    if sample is not None:
        logger.info("サンプルレース要約", **sample)
    return 0


if __name__ == "__main__":
    sys.exit(main())
