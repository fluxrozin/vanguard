"""Phase T U4 サーキットブレーカー設計."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_circuit_breaker_design import run_circuit_breaker_design

logger = structlog.get_logger()


def main() -> None:
    artifact = run_circuit_breaker_design()
    recommended = artifact.get("recommended_policy", {})
    logger.info(
        "phase_t_u4_circuit_breaker_design_script_done",
        recommended=recommended.get("policy_key") if isinstance(recommended, dict) else None,
        episodes=len(artifact.get("trigger_episodes") or []),
    )


if __name__ == "__main__":
    main()
