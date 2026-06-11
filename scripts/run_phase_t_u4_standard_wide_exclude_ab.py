"""Phase T U4 標準ワイド除外 AB."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_standard_wide_exclude_ab import run_standard_wide_exclude_ab

logger = structlog.get_logger()


def main() -> None:
    artifact = run_standard_wide_exclude_ab()
    logger.info("phase_t_u4_standard_wide_exclude_ab_script_done", status=artifact.get("status"))


if __name__ == "__main__":
    main()
