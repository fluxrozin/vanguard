"""Phase T U4 集中 (focus) 設計 v3.1."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_focus_design_v31 import run_focus_design_v31

logger = structlog.get_logger()


def main() -> None:
    artifact = run_focus_design_v31()
    logger.info("phase_t_u4_focus_design_v31_done", recommendation=artifact.get("recommendation"))


if __name__ == "__main__":
    main()
