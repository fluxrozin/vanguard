"""Phase T Release B live micro manual purchase ops evidence."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.phase_t_release_b_live_micro_ops import run_phase_t_release_b_live_micro_ops

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T Release B live micro ops")
    parser.add_argument("--mode", choices=["drill", "review", "full"], default="full")
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--md-path", type=Path, default=None)
    parser.add_argument("--log-path", type=Path, default=None)
    parser.add_argument("--state-path", type=Path, default=None)
    parser.add_argument("--activation-path", type=Path, default=None)
    parser.add_argument("--archive-existing", action="store_true")
    parser.add_argument(
        "--race-date",
        type=str,
        default=None,
        help="review 監査対象の開催日 (YYYY-MM-DD). 省略時は最新の手動購入日を推定",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_release_b_live_micro_ops(
        mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        log_path=args.log_path,
        state_path=args.state_path,
        activation_path=args.activation_path,
        archive_existing=args.archive_existing,
        race_date=args.race_date,
    )
    verdict = cast(dict[str, object], artifact.get("ops_verdict", {}))
    logger.info(
        "phase_t_release_b_live_micro_ops_script_complete",
        mode=args.mode,
        ops_readiness=verdict.get("live_micro_ops_readiness"),
        manual_ops=verdict.get("release_b_manual_purchase_ops"),
    )


if __name__ == "__main__":
    main()
