"""v2e 最良候補 (popularity_band) の pro_quint BT 単体実行."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.phase_t_t5_v2e_low_prob_calibration_ablation import (
    SHOW_TOP3_RAW_OOF,
    _run_eval_pro_quint_bt,
    apply_low_prob_local_correction,
)

logger = structlog.get_logger()

OUTPUT = Path("artifacts/monitoring/phase_t_t5_v2e_pro_quint_bt_low_prob_popularity_band_scale_20260609.json")


def main() -> None:
    raw = pd.read_csv(SHOW_TOP3_RAW_OOF)
    cal = apply_low_prob_local_correction(raw, "low_prob_popularity_band_scale")
    result = _run_eval_pro_quint_bt(cal, label="low_prob_popularity_band_scale", output_path=OUTPUT)
    logger.info("v2e_popularity_band_bt_complete", result=result)


if __name__ == "__main__":
    main()
