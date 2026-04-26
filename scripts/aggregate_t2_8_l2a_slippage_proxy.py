#!/usr/bin/env python3
"""T2-8: `portfolio_bets.csv` から券種 x 窓別のスリッページ**代理** (加重 `odds_adj/odds_raw`) を出す.

厳密な券別 `roi_slippage_3pct` は `aggregate_t2_8_l2a_bet_type_kpis.py` と
`profit_slip_3pct` 列付き `portfolio_bets` で出す。本スクリプトは**代理**のみである。
`vanguard.analysis.t2_8_l2a_bet_kpi.aggregate_slippage_proxy_by_window_p42_s512` 。

Examples:
    uv run python scripts/aggregate_t2_8_l2a_slippage_proxy.py \\
      --portfolio-bets artifacts/portfolio_opt/.../portfolio_bets.csv
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.t2_8_l2a_bet_kpi import aggregate_slippage_proxy_by_window_p42_s512

logger = structlog.get_logger()


def _format_markdown(agg: pd.DataFrame) -> str:
    lines: list[str] = [
        "| `bet_type` | `n` p44_e | `n` p44_l | `wm(adj/raw)` e | `wm(adj/raw)` l | 備考 |",
        "| ---------- | --------: | --------: | --------------: | --------------: | ---- |",
    ]
    for _, r in agg.iterrows():

        def _fmt(v: object) -> str:
            if isinstance(v, float) and math.isnan(v):
                return "—"
            if isinstance(v, (int, float)):
                return f"{float(v):.6f}"
            return str(v)

        bt = str(r["bet_type"])
        lines.append(
            f"| `{bt}` | {r['n_p44_early']} | {r['n_p44_late']} | "
            f"{_fmt(r['wm_adj_div_raw_p44_early'])} | {_fmt(r['wm_adj_div_raw_p44_late'])} | |",
        )
    return "\n".join(lines) + "\n"


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--portfolio-bets", type=Path, required=True)
    p.add_argument(
        "--format",
        choices=["md", "csv"],
        default="md",
    )
    p.add_argument("--output", type=Path, default=None)
    return p.parse_args()


def main() -> int:
    args = _parse_args()
    path = args.portfolio_bets
    if not path.is_file():
        logger.error("ファイルが存在しない", path=str(path))
        return 1
    df = pd.read_csv(path)
    agg = aggregate_slippage_proxy_by_window_p42_s512(df)
    text = _format_markdown(agg) if args.format == "md" else agg.to_csv(index=False, lineterminator="\n")
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
        logger.info("書き出した", path=str(args.output))
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
