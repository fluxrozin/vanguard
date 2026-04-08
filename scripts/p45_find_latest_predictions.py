#!/usr/bin/env python3
"""artifacts/backtest/<run.name>/<timestamp>/predictions.csv の最新パスを CSV に出力する (P4-5 Step 3 前処理)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import structlog

logger = structlog.get_logger()


def _latest_predictions(backtest_root: Path, run_name: str) -> tuple[str, str] | None:
    base = backtest_root / run_name
    if not base.is_dir():
        return None
    candidates = sorted(
        (p for p in base.iterdir() if p.is_dir() and (p / "predictions.csv").is_file()),
        key=lambda p: p.name,
        reverse=True,
    )
    if not candidates:
        return None
    latest = candidates[0]
    return (latest.name, str((latest / "predictions.csv").resolve()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--backtest-root",
        type=Path,
        default=Path("artifacts/backtest"),
        help="profitability_runner の --output-root に相当するパス",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("artifacts/p45_runs/latest_predictions_manifest.csv"),
        help="出力 manifest CSV",
    )
    args = parser.parse_args()

    run_names = sorted({p.name for p in args.backtest_root.iterdir() if p.is_dir()})
    rows: list[dict[str, str]] = []
    for name in run_names:
        got = _latest_predictions(args.backtest_root, name)
        if got is None:
            continue
        stamp, pred_path = got
        rows.append(
            {
                "run_name": name,
                "latest_timestamp_dir": stamp,
                "predictions_csv": pred_path,
            }
        )

    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["run_name", "latest_timestamp_dir", "predictions_csv"])
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["run_name"]))

    logger.info("p45 manifest を出力", n_rows=len(rows), path=str(args.output_csv))


if __name__ == "__main__":
    main()
