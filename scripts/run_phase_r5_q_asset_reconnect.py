"""Phase R5 バッチ: Q 資産再接続 BT (c8_baseline 温存 · R5-precheck)."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_r5_q_asset_reconnect import (
    DEFAULT_JSON,
    DEFAULT_MD,
    R5RunMode,
    run_phase_r5_q_asset_reconnect,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase R5 Q 資産再接続 BT")
    parser.add_argument("--run-mode", choices=("precheck", "final"), default="precheck")
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--md-path", type=Path, default=None)
    parser.add_argument("--skip-bt-if-exists", action="store_true")
    parser.add_argument(
        "--allow-june-pending",
        action="store_true",
        help="R5-final の 6 月 OOF 未到着ガードを無効化 (通常は使用しない)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    run_mode = cast_run_mode(args.run_mode)
    json_path = args.json_path or DEFAULT_JSON
    md_path = args.md_path or DEFAULT_MD
    artifact = run_phase_r5_q_asset_reconnect(
        run_mode=run_mode,
        json_path=json_path,
        md_path=md_path,
        skip_bt_if_exists=args.skip_bt_if_exists,
        allow_june_pending=args.allow_june_pending,
    )
    g_r5 = as_dict(artifact.get("g_r5"))
    logger.info(
        "phase_r5_script_complete",
        run_mode=run_mode,
        json_path=str(json_path),
        md_path=str(md_path),
        verdict=g_r5.get("verdict"),
        proceed_provisional=g_r5.get("proceed_provisional"),
    )


def cast_run_mode(value: str) -> R5RunMode:
    if value == "final":
        return "final"
    return "precheck"


if __name__ == "__main__":
    main()
