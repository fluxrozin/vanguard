#!/usr/bin/env python3
"""Phase T U — v2c OOF 上で標準 portfolio を再最適化する."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_u_production_promotion import (
    DEFAULT_REOPT_ROOT,
    U0_SPLIT_DATE,
    V2C_OOF_EVAL_2023_2024,
    V2C_OOF_EVAL_2024_2025,
    V2C_OOF_FULL,
    slice_u0_oof_for_reopt,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U production portfolio reopt (v2c OOF)")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_REOPT_ROOT)
    parser.add_argument("--trials", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument(
        "--window-mode",
        choices=("u0_split", "eval_windows"),
        default="u0_split",
        help="u0_split: full_202501_202602 を分割 · eval_windows: 既存 eval OOF 2 窓",
    )
    parser.add_argument("--split-date", default=U0_SPLIT_DATE)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    oof_dir = args.output_root / "oof_inputs"
    if args.window_mode == "u0_split":
        input_early, input_late = slice_u0_oof_for_reopt(
            full_oof=V2C_OOF_FULL,
            output_root=oof_dir,
            split_date=args.split_date,
        )
    else:
        input_early = V2C_OOF_EVAL_2023_2024
        input_late = V2C_OOF_EVAL_2024_2025
        for path in (input_early, input_late):
            if not path.is_file():
                msg = f"eval OOF missing: {path}"
                raise FileNotFoundError(msg)

    cmd = [
        sys.executable,
        "-m",
        "vanguard.analysis.portfolio_optimizer",
        "--input-2023",
        str(input_early),
        "--input-2024",
        str(input_late),
        "--output-root",
        str(args.output_root),
        "--trials",
        str(args.trials),
        "--seed",
        str(args.seed),
        "--jobs",
        str(args.jobs),
    ]
    logger.info("portfolio_reopt_start", cmd=cmd, window_mode=args.window_mode)
    subprocess.run(cmd, check=True)
    best = args.output_root / "best_portfolio_config.toml"
    summary = args.output_root / "adoption_gate_late_window_summary.json"
    logger.info(
        "portfolio_reopt_complete",
        best=str(best),
        exists=best.is_file(),
        adoption_gate_summary=str(summary),
        adoption_gate_summary_exists=summary.is_file(),
    )


if __name__ == "__main__":
    main()
