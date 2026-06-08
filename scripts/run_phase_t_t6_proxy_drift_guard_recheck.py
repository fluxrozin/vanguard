"""Phase T T6-proxy drift guard 再確認 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t6_proxy_drift_guard_recheck import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t6_proxy_drift_guard_recheck,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T6-proxy drift guard doctrine BT recheck")
    parser.add_argument("--mode", choices=("design_only", "full"), default="full")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-bt-if-exists", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t6_proxy_drift_guard_recheck(
        run_mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        skip_bt_if_exists=args.skip_bt_if_exists,
    )
    pipeline = as_dict(as_dict(artifact.get("t_g6_proxy")).get("pipeline"))
    logger.info(
        "phase_t_t6_proxy_drift_guard_script_complete",
        mode=args.mode,
        recheck_verdict=artifact.get("recheck_verdict"),
        proceed_proxy=artifact.get("proceed_proxy"),
        pipeline_verdict=pipeline.get("verdict"),
    )


if __name__ == "__main__":
    main()
