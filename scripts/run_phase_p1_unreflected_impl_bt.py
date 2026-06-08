"""P1 AUD-6〜10: 未反映実装 eval BT."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_p1_unreflected_impl_bt import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_p1_unreflected_impl_bt,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P1 AUD-6〜10 未反映実装 eval BT")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-baseline-if-exists", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_p1_unreflected_impl_bt(
        json_path=args.json_path,
        md_path=args.md_path,
        skip_baseline_if_exists=args.skip_baseline_if_exists,
    )
    completed = sum(1 for row in artifact.get("variants") or [] if as_dict(row).get("verdict") == "BT_COMPLETE")
    logger.info(
        "phase_p1_script_complete",
        bt_status=artifact.get("bt_status"),
        variants_complete=completed,
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
