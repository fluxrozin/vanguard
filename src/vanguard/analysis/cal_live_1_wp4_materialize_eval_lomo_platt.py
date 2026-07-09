"""CAL-LIVE-1 WP-4: eval_lomo_platt live 成果物の materialize."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog
from sklearn.linear_model import LogisticRegression

from vanguard.analysis.phase_t_t5_v2c_calibration import _fit_platt
from vanguard.analysis.phase_t_t5_v2d_calibration_drift_guard_ablation import _eval_mask

logger = structlog.get_logger()

APPROACH = "cal_live_1_wp4_materialize_eval_lomo_platt"
DEFAULT_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c"
    "/oof_predictions_full.csv"
)
DEFAULT_OUTPUT = Path("artifacts/models/stage1_calibrator_eval_lomo_platt.joblib")
DEFAULT_JSON = Path("artifacts/monitoring/cal_live_1_wp4_eval_lomo_platt_materialize_20260709.json")

MIN_TRAIN_ROWS = 100
MIN_DEFAULT_ROWS = 50


def fit_eval_lomo_platt_live_artifact(
    oof: pd.DataFrame,
    *,
    input_col: str = "pred_proba",
    target_col: str = "target_win",
    source_oof: str | None = None,
) -> dict[str, Any]:
    """OOF から eval LOMO Platt の live 用 joblib ペイロードを構築する."""
    work = oof.copy()
    eval_m = _eval_mask(work)
    month_calibrators: dict[str, LogisticRegression] = {}

    eval_work = work.loc[eval_m].copy()
    eval_work["month"] = pd.to_datetime(eval_work["race_date"], errors="coerce").dt.strftime("%Y-%m")
    months = sorted(eval_work["month"].dropna().unique())

    for month in months:
        month_mask = eval_m & (pd.to_datetime(work["race_date"], errors="coerce").dt.strftime("%Y-%m") == month)
        train_mask = eval_m & ~month_mask
        x_train = pd.to_numeric(work.loc[train_mask, input_col], errors="coerce").fillna(0.0).to_numpy()
        y_train = pd.to_numeric(work.loc[train_mask, target_col], errors="coerce").fillna(0).astype(int).to_numpy()
        if len(x_train) < MIN_TRAIN_ROWS:
            continue
        month_calibrators[str(month)] = _fit_platt(x_train, y_train)

    default_calibrator: LogisticRegression | None = None
    non_eval = work.loc[~eval_m]
    if not non_eval.empty:
        x_default = pd.to_numeric(non_eval[input_col], errors="coerce").fillna(0.0).to_numpy()
        y_default = pd.to_numeric(non_eval[target_col], errors="coerce").fillna(0).astype(int).to_numpy()
        if len(x_default) >= MIN_DEFAULT_ROWS:
            default_calibrator = _fit_platt(x_default, y_default)

    if default_calibrator is None and month_calibrators:
        pooled_x = pd.to_numeric(eval_work[input_col], errors="coerce").fillna(0.0).to_numpy()
        pooled_y = pd.to_numeric(eval_work[target_col], errors="coerce").fillna(0).astype(int).to_numpy()
        if len(pooled_x) >= MIN_DEFAULT_ROWS:
            default_calibrator = _fit_platt(pooled_x, pooled_y)

    return {
        "schema_version": 1,
        "layer_id": "eval_lomo_platt",
        "method": "platt_by_month",
        "calibrator": default_calibrator,
        "default_calibrator": default_calibrator,
        "month_calibrators": month_calibrators,
        "metadata": {
            "approach": APPROACH,
            "source_oof": source_oof,
            "n_rows": len(work),
            "n_eval_rows": int(eval_m.sum()),
            "n_month_models": len(month_calibrators),
            "months": sorted(month_calibrators.keys()),
            "generated_at": datetime.now(UTC).isoformat(),
        },
    }


def materialize_eval_lomo_platt_artifact(
    *,
    oof_path: Path = DEFAULT_OOF,
    output_path: Path = DEFAULT_OUTPUT,
    json_path: Path = DEFAULT_JSON,
) -> dict[str, object]:
    """eval_lomo_platt 成果物を書き出し、監査 JSON を返す."""
    import joblib

    if not oof_path.is_file():
        msg = f"OOF が見つからない: {oof_path}"
        raise FileNotFoundError(msg)

    oof = pd.read_csv(oof_path)
    payload = fit_eval_lomo_platt_live_artifact(oof, source_oof=str(oof_path))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(payload, output_path)

    summary = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "oof_path": str(oof_path),
        "output_path": str(output_path),
        "json_path": str(json_path),
        "metadata": payload["metadata"],
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "eval_lomo_platt live 成果物を書き出した",
        output_path=str(output_path),
        n_month_models=payload["metadata"]["n_month_models"],
    )
    return summary
