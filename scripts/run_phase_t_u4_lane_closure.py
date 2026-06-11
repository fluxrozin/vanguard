"""Phase T U4 総合クローズ記録."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_lane_closure import run_u4_lane_closure

logger = structlog.get_logger()


def main() -> None:
    artifact = run_u4_lane_closure()
    logger.info("phase_t_u4_lane_closure_script_done", status=artifact.get("status"))


if __name__ == "__main__":
    main()
