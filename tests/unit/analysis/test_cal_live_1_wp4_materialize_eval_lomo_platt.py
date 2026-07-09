"""CAL-LIVE-1 WP-4 materialize の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from vanguard.analysis.cal_live_1_wp4_materialize_eval_lomo_platt import (
    fit_eval_lomo_platt_live_artifact,
    materialize_eval_lomo_platt_artifact,
)


def _sample_oof() -> pd.DataFrame:
    rng = np.random.default_rng(1)
    rows: list[dict[str, object]] = []
    for i in range(400):
        month = "2023-08" if i < 200 else "2024-08"
        rows.append(
            {
                "race_date": f"{month}-15",
                "pred_proba": float(rng.random()),
                "target_win": int(rng.random() > 0.9),
            }
        )
    for i in range(100):
        rows.append(
            {
                "race_date": f"2025-03-{15 + i % 10:02d}",
                "pred_proba": float(rng.random()),
                "target_win": int(rng.random() > 0.9),
            }
        )
    return pd.DataFrame(rows)


def test_fit_eval_lomo_platt_live_artifact_builds_month_models() -> None:
    """eval 窓行から月別 Platt モデルが構築されること."""
    payload = fit_eval_lomo_platt_live_artifact(_sample_oof())
    assert payload["layer_id"] == "eval_lomo_platt"
    assert payload["metadata"]["n_month_models"] >= 1
    assert isinstance(payload["month_calibrators"], dict)


def test_materialize_writes_joblib_and_json(tmp_path: Path) -> None:
    """materialize が joblib と監査 JSON を書き出すこと."""
    oof_path = tmp_path / "oof.csv"
    _sample_oof().to_csv(oof_path, index=False)
    output_path = tmp_path / "models" / "stage1_calibrator_eval_lomo_platt.joblib"
    json_path = tmp_path / "audit.json"

    summary = materialize_eval_lomo_platt_artifact(
        oof_path=oof_path,
        output_path=output_path,
        json_path=json_path,
    )

    assert output_path.is_file()
    assert json_path.is_file()
    audit = json.loads(json_path.read_text(encoding="utf-8"))
    assert audit["approach"] == summary["approach"]
