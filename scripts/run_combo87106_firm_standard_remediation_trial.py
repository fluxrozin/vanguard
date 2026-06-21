"""COMBO firm_bounded ベース + 標準 remediation Shadow trial CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.combo87106_firm_standard_remediation import (
    DEFAULT_JSON,
    DEFAULT_MD,
    FirmStandardRemediationConfig,
    run_firm_standard_remediation_trial,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="COMBO firm_bounded + 標準 remediation Shadow trial")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-bt-rerun", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_firm_standard_remediation_trial(
        cfg=FirmStandardRemediationConfig(
            json_path=args.json_path,
            md_path=args.md_path,
            skip_bt_rerun=args.skip_bt_rerun,
        ),
    )
    logger.info(
        "firm_standard_remediation_script_complete",
        verdict=artifact.get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
