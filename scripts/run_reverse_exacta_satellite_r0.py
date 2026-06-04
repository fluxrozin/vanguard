"""逆順馬単サテライト Phase R0 バックテスト実行."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.reverse_exacta_satellite_backtest import (
    DEFAULT_EVIDENCE_MD,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_TAU_REV,
    SATELLITE_STAKE_JPY,
    write_r0_backtest_outputs,
)
from vanguard.analysis.t6_native_ev_redesign import prepare_ev_redesign_pool


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="逆順馬単サテライト R0 BT (G1+G2 · 100 円固定)")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--evidence-path", type=Path, default=DEFAULT_EVIDENCE_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0, help="0=全レース")
    parser.add_argument("--tau-rev", type=float, default=DEFAULT_TAU_REV)
    parser.add_argument("--stake-jpy", type=int, default=SATELLITE_STAKE_JPY)
    parser.add_argument("--skip-evidence", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    command = (
        "uv run python scripts/run_reverse_exacta_satellite_r0.py "
        f"--output-dir {args.output_dir} "
        f"--max-races-per-window {args.max_races_per_window}"
    )
    pool = prepare_ev_redesign_pool()
    evidence_path = None if args.skip_evidence else args.evidence_path
    artifact, purchased = write_r0_backtest_outputs(
        pool=pool,
        output_dir=args.output_dir,
        max_races_per_window=int(args.max_races_per_window),
        tau_rev=float(args.tau_rev),
        stake_jpy=int(args.stake_jpy),
        command=command,
        evidence_path=evidence_path,
    )
    summary = artifact.get("summary", {})
    print(  # noqa: T201
        f"R0 complete: evaluated={summary.get('n_races_evaluated')} "
        f"purchased={summary.get('n_races_purchased')} "
        f"purchase_rate={summary.get('purchase_rate')} "
        f"ticket_roi={summary.get('ticket_roi')}"
    )
    print(f"artifacts: {args.output_dir}")  # noqa: T201
    if evidence_path is not None:
        print(f"evidence: {evidence_path}")  # noqa: T201
    if purchased.empty:
        print("warning: no purchased tickets")  # noqa: T201


if __name__ == "__main__":
    main()
