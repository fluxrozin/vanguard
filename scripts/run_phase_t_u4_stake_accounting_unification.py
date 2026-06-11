"""Phase T U4 ステーク会計統一."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_stake_accounting_unification import run_stake_accounting_unification

logger = structlog.get_logger()


def main() -> None:
    artifact = run_stake_accounting_unification()
    logger.info("phase_t_u4_stake_accounting_unification_script_done", status=artifact.get("status"))


if __name__ == "__main__":
    main()
