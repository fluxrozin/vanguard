"""Phase T U3 残プリセット再設計起票バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_u3_remaining_preset_redesign_entry import (
    DEFAULT_JSON,
    DEFAULT_MD,
    U0_JSON,
    run_phase_t_u3_remaining_preset_redesign_entry,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U3 remaining preset redesign entry")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--u0-json", type=Path, default=U0_JSON)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u3_remaining_preset_redesign_entry(
        json_path=args.json_path,
        md_path=args.md_path,
        u0_json=args.u0_json,
    )
    logger.info(
        "phase_t_u3_remaining_preset_redesign_entry_script_complete",
        status=artifact.get("status"),
    )


if __name__ == "__main__":
    main()
