"""OTP 段階 4 (E): 軌道特徴プローブ — オフライン研究用 CLI.

``odds_win_history`` 時系列から τ 截止の軌道特徴を算出し、非 NaN 率をログする。
本番配線・Stage1 学習は行わない。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.odds_trajectory_features import (
    OTP_E_TRAJECTORY_FEATURE_COLUMNS,
    compute_race_odds_trajectory_frame,
    points_from_history_rows,
    summarize_trajectory_coverage,
)
from vanguard.repositories.race_repository import fetch_race_pre_race_win_odds_history_series

logger = structlog.get_logger()


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OTP-E 軌道特徴プローブ (研究用)")
    parser.add_argument("race_id", help="対象 race_id")
    parser.add_argument(
        "--tau-minutes",
        type=int,
        default=30,
        help="推論実行時点 τ (発走前分数。これより近い告知は除外)",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="特徴 DataFrame を JSON レコードで保存 (任意)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    race_id = str(args.race_id).strip()
    tau = max(0, int(args.tau_minutes))

    rows = fetch_race_pre_race_win_odds_history_series(race_id)
    if not rows:
        logger.warning("odds_win_history 時系列が空", race_id=race_id)
        return 1

    by_horse = points_from_history_rows(rows)
    frame = compute_race_odds_trajectory_frame(by_horse, tau_minutes=tau)
    coverage = summarize_trajectory_coverage(frame)

    logger.info(
        "OTP-E 軌道特徴プローブ完了",
        race_id=race_id,
        tau_minutes=tau,
        history_rows=len(rows),
        horses=len(by_horse),
        coverage=coverage,
    )
    for col in OTP_E_TRAJECTORY_FEATURE_COLUMNS:
        rate = coverage.get(col, 0.0)
        logger.info("特徴カバレッジ", column=col, finite_rate=round(rate, 4))

    if args.output_json is not None:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        records = frame.to_dict(orient="records")
        out_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("JSON 出力", path=str(out_path))

    return 0


if __name__ == "__main__":
    sys.exit(main())
