"""Phase T U4 守備ゼロベース設計 監査パッチ."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_defensive_audit_patch import run_defensive_audit_patch

logger = structlog.get_logger()


def main() -> None:
    artifact = run_defensive_audit_patch()
    adoption = artifact.get("adoption", {})
    logger.info(
        "phase_t_u4_defensive_audit_patch_script_done",
        status=artifact.get("status"),
        selected=adoption.get("selected_candidate_key") if isinstance(adoption, dict) else None,
    )


if __name__ == "__main__":
    main()
