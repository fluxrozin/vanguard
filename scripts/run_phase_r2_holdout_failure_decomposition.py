"""Phase R2 バッチ: 2026 Q1 holdout 失敗分解."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_r2_holdout_failure_decomposition import (
    DEFAULT_HOLDOUT_BT_JSON,
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_Q6_GATE_JSON,
    HOLDOUT_OOF_OUT,
    run_phase_r2_holdout_failure_decomposition,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase R2 2026 Q1 holdout 失敗分解")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--q6-gate-path", type=Path, default=DEFAULT_Q6_GATE_JSON)
    parser.add_argument("--holdout-bt-path", type=Path, default=DEFAULT_HOLDOUT_BT_JSON)
    parser.add_argument("--holdout-oof-path", type=Path, default=HOLDOUT_OOF_OUT)
    parser.add_argument(
        "--skip-ticket-refresh",
        action="store_true",
        help="購入券の再収集をスキップ (人気帯分解は空になる)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_r2_holdout_failure_decomposition(
        json_path=args.json_path,
        md_path=args.md_path,
        q6_gate_path=args.q6_gate_path,
        holdout_bt_path=args.holdout_bt_path,
        holdout_oof_path=args.holdout_oof_path,
        refresh_ticket_frames=not args.skip_ticket_refresh,
    )
    g_r2 = artifact.get("g_r2", {})
    logger.info(
        "phase_r2_script_complete",
        json_path=str(args.json_path),
        md_path=str(args.md_path),
        verdict=g_r2.get("verdict") if isinstance(g_r2, dict) else None,
    )


if __name__ == "__main__":
    main()
