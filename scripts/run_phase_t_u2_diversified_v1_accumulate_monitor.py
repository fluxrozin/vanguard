"""Phase T U2 分散 v1 accumulate 監視 baseline バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_u2_diversified_v1_accumulate_monitor import (
    DEFAULT_JSON,
    DEFAULT_MD,
    UNSEAL_JSON,
    run_phase_t_u2_diversified_v1_accumulate_monitor,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U2 diversified v1 accumulate monitor")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--unseal-json", type=Path, default=UNSEAL_JSON)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u2_diversified_v1_accumulate_monitor(
        json_path=args.json_path,
        md_path=args.md_path,
        unseal_json=args.unseal_json,
    )
    logger.info(
        "phase_t_u2_diversified_v1_accumulate_monitor_script_complete",
        status=artifact.get("status"),
    )


if __name__ == "__main__":
    main()
