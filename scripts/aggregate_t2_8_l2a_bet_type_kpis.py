#!/usr/bin/env python3
"""T2-8: `portfolio_bets.csv` から L2a 券種 x 窓別 KPI 表 (p42 証跡 §5.1.2) を再現出力する.

集計式は`vanguard.analysis.t2_8_l2a_bet_kpi` 。

Examples:
    uv run python scripts/aggregate_t2_8_l2a_bet_type_kpis.py \\
      --portfolio-bets artifacts/portfolio_opt/.../portfolio_bets.csv
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.t2_8_l2a_bet_kpi import aggregate_bet_type_by_window_p42_s512

logger = structlog.get_logger()


def _format_markdown(agg: pd.DataFrame) -> str:
    lines: list[str] = [
        "| `bet_type` | `n` p44_e | `n` p44_l | `roi` e | `roi` l | `roi_slip3` e | `roi_slip3` l | 備考 |",
        "| ---------- | --------: | --------: | ------: | ------: | -----------: | -----------: | ---- |",
    ]
    for _, r in agg.iterrows():
        re_v = float(r["roi_p44_early"])
        rl_v = float(r["roi_p44_late"])
        re_s = "—" if math.isnan(re_v) else f"{re_v:.4f}"
        rl_s = "—" if math.isnan(rl_v) else f"{rl_v:.4f}"
        rse_v = float(r["roi_slippage_3pct_p44_early"])
        rsl_v = float(r["roi_slippage_3pct_p44_late"])
        rse_s = "—" if math.isnan(rse_v) else f"{rse_v:.4f}"
        rsl_s = "—" if math.isnan(rsl_v) else f"{rsl_v:.4f}"
        bt = str(r["bet_type"])
        lines.append(
            f"| `{bt}` | {r['n_p44_early']} | {r['n_p44_late']} | {re_s} | {rl_s} | {rse_s} | {rsl_s} | |",
        )
    return "\n".join(lines) + "\n"


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--portfolio-bets",
        type=Path,
        required=True,
        help="L2a `portfolio_bets.csv` のパス",
    )
    p.add_argument(
        "--format",
        choices=["md", "csv"],
        default="md",
        help="出力形式 (既定: md)",
    )
    p.add_argument(
        "--output",
        type=Path,
        default=None,
        help="未指定なら stdout",
    )
    return p.parse_args()


def main() -> int:
    args = _parse_args()
    path: Path = args.portfolio_bets
    if not path.is_file():
        logger.error("ファイルが存在しない", path=str(path))
        return 1
    df = pd.read_csv(path)
    agg = aggregate_bet_type_by_window_p42_s512(df)
    text = _format_markdown(agg) if args.format == "md" else agg.to_csv(index=False, lineterminator="\n")
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
        logger.info("書き出した", path=str(args.output))
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
