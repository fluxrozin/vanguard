"""Phase T T6-proxy: proxy holdout Q 資産再接続 BT."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t6_proxy_q_asset_reconnect import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t6_proxy_q_asset_reconnect,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T6-proxy holdout BT + T-G6-proxy")
    parser.add_argument(
        "--mode",
        choices=("design_only", "full"),
        default="full",
        help="design_only=T0 設計のみ · full=proxy BT + T-G6-proxy",
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-bt-if-exists", action="store_true")
    parser.add_argument("--skip-t0-write", action="store_true", help="T0-proxy evidence の再出力をスキップ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t6_proxy_q_asset_reconnect(
        run_mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        skip_bt_if_exists=args.skip_bt_if_exists,
        write_t0_design=not args.skip_t0_write,
    )
    pipeline = as_dict(as_dict(artifact.get("t_g6_proxy")).get("pipeline"))
    logger.info(
        "phase_t_t6_proxy_script_complete",
        mode=args.mode,
        bt_status=artifact.get("bt_status"),
        pipeline_verdict=pipeline.get("verdict"),
        proceed_proxy=artifact.get("proceed_proxy"),
    )


if __name__ == "__main__":
    main()
