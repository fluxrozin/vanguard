"""Phase T U4 守備 (defensive) ゼロベース設計."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_defensive_zerobase_design import run_defensive_zerobase_design

logger = structlog.get_logger()


def main() -> None:
    artifact = run_defensive_zerobase_design()
    adoption = artifact.get("adoption", {})
    logger.info(
        "phase_t_u4_defensive_zerobase_design_script_done",
        status=artifact.get("status"),
        selected=adoption.get("selected_candidate_key") if isinstance(adoption, dict) else None,
    )


if __name__ == "__main__":
    main()
