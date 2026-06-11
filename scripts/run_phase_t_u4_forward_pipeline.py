"""Phase T U4 プリセットラインアップ ablation + 封印窓判定."""

from __future__ import annotations

import structlog

from vanguard.analysis.phase_t_u4_lane_closure import run_u4_lane_closure
from vanguard.analysis.phase_t_u4_preset_lineup_ablation import (
    run_preset_lineup_ablation,
    run_sealed_final_judgment,
)
from vanguard.analysis.phase_t_u4_standard_wide_exclude_ab import run_standard_wide_exclude_ab

logger = structlog.get_logger()


def main() -> None:
    wide = run_standard_wide_exclude_ab()
    adopted = bool(wide.get("status") == "adopted")
    ablation = run_preset_lineup_ablation(standard_wide_exclude_adopted=adopted)
    sealed = run_sealed_final_judgment(standard_wide_exclude_adopted=adopted)
    closure = run_u4_lane_closure()
    logger.info(
        "phase_t_u4_forward_pipeline_done",
        wide_status=wide.get("status"),
        ablation_status=ablation.get("status"),
        sealed_verdict=sealed.get("verdict"),
        closure_status=closure.get("status"),
    )


if __name__ == "__main__":
    main()
