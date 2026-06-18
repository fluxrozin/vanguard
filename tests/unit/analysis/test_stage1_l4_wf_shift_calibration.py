"""stage1_l4_wf_shift_calibration の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_l4_wf_shift_calibration import (
    build_l4_wf_shift_wf3_paths,
    load_l4_wf_rescore_frame,
    select_best_preset_calibration_scenario,
)


def test_load_l4_wf_rescore_frame(tmp_path: Path) -> None:
    csv_path = tmp_path / "rescore.csv"
    frame = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "race_date": ["2025-01-01"],
            DEPLOY_PROBA_COLUMN: [0.12],
            "target_win": [0],
            "odds": [5.0],
        }
    )
    frame.to_csv(csv_path, index=False)
    loaded = load_l4_wf_rescore_frame(csv_path)
    assert len(loaded) == 1
    assert DEPLOY_PROBA_COLUMN in loaded.columns


def test_load_l4_wf_rescore_frame_missing_column(tmp_path: Path) -> None:
    csv_path = tmp_path / "bad.csv"
    pd.DataFrame({"race_id": ["r1"]}).to_csv(csv_path, index=False)
    with pytest.raises(ValueError, match="必須列"):
        load_l4_wf_rescore_frame(csv_path)


def test_select_best_preset_calibration_scenario() -> None:
    scenarios = [
        {"window_key": "train_pre2026", "year_2025_ece_pt": 4.5},
        {"window_key": "train_2025_only", "year_2025_ece_pt": 3.1},
        {"window_key": "train_pre2025", "error": "fit 行数不足"},
    ]
    best = select_best_preset_calibration_scenario(scenarios)
    assert best is not None
    assert best["window_key"] == "train_2025_only"
    assert best["year_2025_ece_pt"] == 3.1


def test_build_l4_wf_shift_wf3_paths() -> None:
    paths = build_l4_wf_shift_wf3_paths(work_root=Path("artifacts/monitoring/stage1_l4_wf"))
    assert paths.calibrated_csv.name == "oof_deploy_calibrated_l4_wf.csv"
    assert paths.wf3_manifest_json.name == "stage1_l4_wf_shift_wf3_manifest.json"


def test_wf3_manifest_requires_wf2_gates(tmp_path: Path) -> None:
    from vanguard.analysis.stage1_l4_wf_shift_calibration import run_l4_wf_wf3_pipeline

    work_root = tmp_path / "lane"
    work_root.mkdir()
    wf2_manifest = work_root / "stage1_l4_wf_shift_wf2_manifest.json"
    wf2_manifest.write_text(
        json.dumps({"steps": {"gates": {"pass": False}}}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    rescore = work_root / "oof_deploy_rescore_l4_wf.csv"
    pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "race_date": ["2025-01-01"],
            DEPLOY_PROBA_COLUMN: [0.12],
            "target_win": [0],
            "odds": [5.0],
        }
    ).to_csv(rescore, index=False)
    paths = build_l4_wf_shift_wf3_paths(work_root=work_root)
    with pytest.raises(ValueError, match="L4-WF-2 ゲート未達"):
        run_l4_wf_wf3_pipeline(paths=paths)
