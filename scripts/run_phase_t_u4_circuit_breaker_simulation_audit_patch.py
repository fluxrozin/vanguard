"""Phase T U4 サーキットブレーカー シミュレーション監査パッチ."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_audit_patch import (
    run_circuit_breaker_simulation_audit_patch,
)

logger = structlog.get_logger()


def main() -> None:
    artifact = run_circuit_breaker_simulation_audit_patch()
    checks = artifact.get("integrity_checks", {})
    logger.info(
        "phase_t_u4_circuit_breaker_simulation_audit_patch_script_done",
        status=artifact.get("status"),
        first_start=checks.get("first_episode_start_ticket_index") if isinstance(checks, dict) else None,
        activations=checks.get("activation_count") if isinstance(checks, dict) else None,
    )


if __name__ == "__main__":
    main()
