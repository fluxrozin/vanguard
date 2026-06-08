"""Phase T T6: 正式 Q 資産再接続 BT (Release C · T-G6)."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t6_q_asset_reconnect import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t6_q_asset_reconnect,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T6 Q 資産再接続 BT")
    parser.add_argument(
        "--mode",
        choices=("preflight", "eval_reference", "full"),
        default="full",
        help="preflight=チェックのみ · eval_reference=eval BT · full=eval+holdout+T-G6",
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-bt-if-exists", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t6_q_asset_reconnect(
        run_mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        skip_bt_if_exists=args.skip_bt_if_exists,
    )
    t_g6 = as_dict(artifact.get("t_g6"))
    logger.info(
        "phase_t_t6_script_complete",
        mode=args.mode,
        bt_status=artifact.get("bt_status"),
        t_g6_verdict=t_g6.get("verdict"),
        proceed=artifact.get("proceed"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
