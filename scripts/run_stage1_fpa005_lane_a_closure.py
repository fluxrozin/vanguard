"""FPA005 レーン A（Pattern B Phase 2）完走判定を実行する."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_fpa005_lane_a_closure import export_lane_a_closure

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FPA005 レーン A 完走判定 · JSON 出力")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/stage1_fpa005_lane_a/stage1_fpa005_lane_a_closure.json"),
    )
    parser.add_argument(
        "--pg7-gate-recovery-json",
        type=Path,
        default=Path("artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_gate_recovery.json"),
    )
    parser.add_argument("--l4-hybrid-json", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    out = export_lane_a_closure(
        output_json=args.output_json,
        gate_recovery_json=args.pg7_gate_recovery_json,
        l4_hybrid_json=args.l4_hybrid_json,
    )
    print(f"wrote {out}")  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, KeyError) as exc:
        logger.error("レーン A 完走判定に失敗", error=str(exc))
        sys.exit(1)
