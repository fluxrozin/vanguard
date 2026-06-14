#!/usr/bin/env python3
"""PG-6 shadow pilot remediation / manifest export."""

from __future__ import annotations

import json
import sys

import structlog

from vanguard.analysis.stage1_deploy_shadow_pilot_export import run_shadow_pilot_export

logger = structlog.get_logger()


def main() -> None:
    artifact = run_shadow_pilot_export()
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, TypeError) as exc:
        logger.error("shadow_pilot_export_failed", error=str(exc))
        sys.exit(1)
