"""Phase T U4 中穴真プール分析やり直し."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_mid_range_pool_analysis_redo import run_pool_analysis_redo

logger = structlog.get_logger()


def main() -> None:
    artifact = run_pool_analysis_redo()
    logger.info(
        "phase_t_u4_mid_range_pool_analysis_redo_done",
        status=artifact.get("status"),
        recommendation=artifact.get("recommendation"),
    )


if __name__ == "__main__":
    main()
