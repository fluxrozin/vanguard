"""Phase T U4 サーキットブレーカー 実装前仕様パッチ."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_circuit_breaker_pre_implementation_spec_patch import (
    run_circuit_breaker_pre_implementation_spec_patch,
)

logger = structlog.get_logger()


def main() -> None:
    artifact = run_circuit_breaker_pre_implementation_spec_patch()
    quality = artifact.get("quality_checks", {})
    logger.info(
        "phase_t_u4_circuit_breaker_pre_implementation_spec_patch_script_done",
        status=artifact.get("status"),
        flapping=artifact.get("flapping_count"),
        same_ticket_refire=quality.get("same_ticket_recovery_refire_unexplained")
        if isinstance(quality, dict)
        else None,
    )


if __name__ == "__main__":
    main()
