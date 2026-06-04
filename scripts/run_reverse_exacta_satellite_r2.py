"""逆順馬単サテライト Phase R2 バックテスト実行."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.reverse_exacta_satellite_backtest import (
    DEFAULT_R2_EVIDENCE_MD,
    DEFAULT_R2_OUTPUT_DIR,
    DEFAULT_TAU_REV,
    SATELLITE_STAKE_JPY,
    write_r2_backtest_outputs,
)
from vanguard.analysis.t6_native_ev_redesign import prepare_ev_redesign_pool


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="逆順馬単サテライト R2 BT (preset overlay · 100 円固定)")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_R2_OUTPUT_DIR)
    parser.add_argument("--evidence-path", type=Path, default=DEFAULT_R2_EVIDENCE_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0, help="0=全レース")
    parser.add_argument("--tau-rev", type=float, default=DEFAULT_TAU_REV)
    parser.add_argument("--stake-jpy", type=int, default=SATELLITE_STAKE_JPY)
    parser.add_argument("--skip-evidence", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    command = (
        "uv run python scripts/run_reverse_exacta_satellite_r2.py "
        f"--output-dir {args.output_dir} "
        f"--max-races-per-window {args.max_races_per_window}"
    )
    pool = prepare_ev_redesign_pool()
    evidence_path = None if args.skip_evidence else args.evidence_path
    artifact, purchased, _main = write_r2_backtest_outputs(
        pool=pool,
        output_dir=args.output_dir,
        max_races_per_window=int(args.max_races_per_window),
        tau_rev=float(args.tau_rev),
        stake_jpy=int(args.stake_jpy),
        command=command,
        evidence_path=evidence_path,
    )
    overlay = artifact.get("preset_overlay", [])
    print(  # noqa: T201
        f"R2 complete: presets={len(overlay) if isinstance(overlay, list) else 0} satellite_purchased={len(purchased)}"
    )
    if isinstance(overlay, list):
        for row in overlay:
            if isinstance(row, dict):
                print(  # noqa: T201
                    f"  {row.get('preset')}: main_roi={row.get('main_roi')} "
                    f"satellite_roi={row.get('satellite_roi')} "
                    f"overlay_roi={row.get('overlay_roi')} "
                    f"delta_race_mean={row.get('delta_race_mean_profit')}"
                )
    print(f"artifacts: {args.output_dir}")  # noqa: T201
    if evidence_path is not None:
        print(f"evidence: {evidence_path}")  # noqa: T201


if __name__ == "__main__":
    main()
