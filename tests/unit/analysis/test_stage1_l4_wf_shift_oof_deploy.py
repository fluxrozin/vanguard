"""stage1_l4_wf_shift_oof_deploy の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from vanguard.analysis.stage1_l4_wf_shift_oof_deploy import (
    PRODUCTION_FEATURE_COLUMN_TARGET,
    evaluate_l4_wf_oof_deploy_gates,
    evaluate_model_column_alignment_gate,
    validate_wf_oof_input,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import build_l4_wf_shift_paths


def _write_feature_columns(path: Path, columns: list[str]) -> None:
    path.write_text(json.dumps(columns, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_validate_wf_oof_input() -> None:
    frame = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "race_date": ["2025-01-01"],
            "pred_proba": [0.1],
        }
    )
    summary = validate_wf_oof_input(frame)
    assert summary["n_rows"] == 1
    assert summary["n_races"] == 1


def test_validate_wf_oof_input_missing_column() -> None:
    frame = pd.DataFrame({"race_id": ["r1"], "horse_number": [1]})
    with pytest.raises(ValueError, match="必須列"):
        validate_wf_oof_input(frame)


def test_evaluate_model_column_alignment_gate(tmp_path: Path) -> None:
    lane = tmp_path / "lane" / "models"
    canon = tmp_path / "canon" / "models"
    lane.mkdir(parents=True)
    canon.mkdir(parents=True)
    cols = [f"f{i}" for i in range(PRODUCTION_FEATURE_COLUMN_TARGET)]
    _write_feature_columns(lane / "stage1_feature_columns.json", cols)
    _write_feature_columns(canon / "stage1_feature_columns.json", cols)
    gate = evaluate_model_column_alignment_gate(lane_models_dir=lane, canonical_models_dir=canon)
    assert gate["pass"] is True
    assert gate["lane_n_columns"] == PRODUCTION_FEATURE_COLUMN_TARGET


def test_evaluate_model_column_alignment_gate_detects_gap(tmp_path: Path) -> None:
    lane = tmp_path / "lane" / "models"
    canon = tmp_path / "canon" / "models"
    lane.mkdir(parents=True)
    canon.mkdir(parents=True)
    lane_cols = [f"f{i}" for i in range(59)]
    canon_cols = lane_cols + [f"extra{i}" for i in range(11)]
    _write_feature_columns(lane / "stage1_feature_columns.json", lane_cols)
    _write_feature_columns(canon / "stage1_feature_columns.json", canon_cols)
    gate = evaluate_model_column_alignment_gate(lane_models_dir=lane, canonical_models_dir=canon)
    assert gate["pass"] is False
    assert len(gate["missing_in_lane"]) == 11


def test_build_l4_wf_shift_paths_wf2_fields() -> None:
    paths = build_l4_wf_shift_paths(work_root=Path("artifacts/monitoring/stage1_l4_wf"))
    assert paths.oof_deploy_rescore_csv.name == "oof_deploy_rescore_l4_wf.csv"
    assert paths.wf2_manifest_json.name == "stage1_l4_wf_shift_wf2_manifest.json"


def test_evaluate_l4_wf_oof_deploy_gates(tmp_path: Path) -> None:
    lane = tmp_path / "lane" / "models"
    canon = tmp_path / "canon" / "models"
    lane.mkdir(parents=True)
    canon.mkdir(parents=True)
    cols = [f"f{i}" for i in range(PRODUCTION_FEATURE_COLUMN_TARGET)]
    _write_feature_columns(lane / "stage1_feature_columns.json", cols)
    _write_feature_columns(canon / "stage1_feature_columns.json", cols)

    rows = []
    for day in pd.date_range("2025-01-01", periods=3, freq="7D"):
        for horse in range(1, 4):
            rows.append(
                {
                    "race_id": f"r{day.strftime('%Y%m%d')}",
                    "horse_number": horse,
                    "race_date": day.strftime("%Y-%m-%d"),
                    "pred_proba_deploy": 0.1,
                }
            )
    csv_path = tmp_path / "rescore.csv"
    pd.DataFrame(rows).to_csv(csv_path, index=False)

    gates = evaluate_l4_wf_oof_deploy_gates(
        rescore_csv=csv_path,
        lane_models_dir=lane,
        canonical_models_dir=canon,
        comparison_start="2025-01-01",
        comparison_end="2025-12-31",
        expected_races=10,
    )
    assert gates["column_alignment_gate"]["pass"] is True
    assert gates["rescore_gate"]["pass"] is False
