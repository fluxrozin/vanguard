#!/usr/bin/env python3
"""CAL-LIVE-1 WP-4: eval_lomo_platt live 成果物 materialize ランナー."""

from __future__ import annotations

import structlog

from vanguard.analysis.cal_live_1_wp4_materialize_eval_lomo_platt import materialize_eval_lomo_platt_artifact

logger = structlog.get_logger()


def main() -> None:
    summary = materialize_eval_lomo_platt_artifact()
    logger.info("WP-4 materialize 完了", **{k: summary[k] for k in ("output_path", "json_path")})


if __name__ == "__main__":
    main()
