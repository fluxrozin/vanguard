#!/usr/bin/env python3
"""L4 FPA015 Tier B 本番 remediation / manifest export."""

from __future__ import annotations

import json
import sys

import structlog

from vanguard.analysis.stage1_l4_production_export import run_l4_production_export

logger = structlog.get_logger()


def main() -> None:
    artifact = run_l4_production_export()
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, TypeError) as exc:
        logger.error("l4_production_export_failed", error=str(exc))
        sys.exit(1)
