#!/usr/bin/env python3
"""T2-8 L2a: `portfolio_bets.csv` に対し p42 初版ゲート (母数・ROI・厳密 slip・安定) を判定する.

`--enforce-bet-types` に列挙した券種のいずれかが未達のとき終了コード 1 とする (既定: exacta,show,trio)。

Examples:
    uv run python scripts/check_t2_8_l2a_revenue_gates.py \\
      --portfolio-bets \\
      artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426_budget5k/portfolio_out/portfolio_bets.csv

    CI 用凍結入力 (`.csv.gz` は pandas が透過的に展開する):
    uv run task t2-8-l2a-gate-check-ci
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.t2_8_l2a_gate_check import (
    DEFAULT_ENFORCE_BET_TYPES,
    enforced_types_fail,
    evaluate_bet_type_gates,
)

logger = structlog.get_logger()


def _fmt(x: float) -> str:
    if isinstance(x, float) and math.isnan(x):
        return "—"
    return f"{x:.4f}"


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--portfolio-bets", type=Path, required=True, help="L2a portfolio_bets.csv")
    p.add_argument("--min-n", type=int, default=400, help="窓別最低約定行数 (既定 400)")
    p.add_argument(
        "--enforce-bet-types",
        type=str,
        default=",".join(DEFAULT_ENFORCE_BET_TYPES),
        help="カンマ区切り。空にすると終了コードは常に 0 (報告のみ)",
    )
    p.add_argument("--skip-slip", action="store_true", help="厳密 slip ゲートを見ない")
    p.add_argument("--skip-stability", action="store_true", help="安定ゲート (ROI-1 同号) を見ない")
    return p.parse_args()


def main() -> int:
    args = _parse_args()
    path = args.portfolio_bets
    if not path.is_file():
        logger.error("ファイルが無い", path=str(path))
        return 2
    df = pd.read_csv(path)
    rows = evaluate_bet_type_gates(df, min_n=args.min_n)
    enforce = tuple(x.strip() for x in str(args.enforce_bet_types).split(",") if x.strip())
    fail, reasons = enforced_types_fail(
        rows,
        enforce,
        min_n=args.min_n,
        require_slip=not args.skip_slip,
        check_stability=not args.skip_stability,
    )
    lines: list[str] = [
        "| bet_type | n_e | n_l | roi_e | roi_l | slip_e | slip_l | min_n | roi>=1 | slip>=1 | stab |",
        "| -------- | --: | --: | ----: | ----: | -----: | -----: | ----- | ------- | --------- | ---- |",
    ]
    for r in rows:
        lines.append(
            f"| `{r.bet_type}` | {r.n_early} | {r.n_late} | {_fmt(r.roi_early)} | {_fmt(r.roi_late)} | "
            f"{_fmt(r.slip_early)} | {_fmt(r.slip_late)} | "
            f"{'Y' if r.min_n_ok_early and r.min_n_ok_late else 'N'} | "
            f"{'Y' if r.roi_both_ge_1 else 'N'} | "
            f"{'Y' if (not r.slip_defined or r.slip_both_ge_1) else 'N'} | "
            f"{'Y' if r.stability_same_sign else 'N'} |",
        )
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    if enforce and fail:
        for line in reasons:
            logger.error("ゲート未達", detail=line)
        return 1
    if enforce:
        logger.info("enforce 対象はすべてゲート通過", types=list(enforce))
    else:
        logger.info("enforce 無し (報告のみ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
