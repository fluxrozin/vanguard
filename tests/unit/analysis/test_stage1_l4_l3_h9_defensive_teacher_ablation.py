"""L4-L3-2 H9 ablation の単体テスト."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from unittest.mock import patch

import pytest

from vanguard.analysis.stage1_l4_l3_h9_defensive_teacher_ablation import (
    DEFAULT_H9_CONFIG_NAME,
    build_h9_ablation_spec,
    format_l4_l3_h9_retrain_command,
    write_h9_ablation_config_toml,
)


def test_build_h9_ablation_spec_enables_show_teacher() -> None:
    """H9 で ranking_aux blend + target_show になること."""
    baseline = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
    if not baseline.is_file():
        pytest.skip("ベースライン TOML が無い")
    spec = build_h9_ablation_spec(baseline_config=baseline)
    assert spec.hypothesis_id == "H9"
    assert spec.ranking_aux_mode == "blend"
    assert spec.ranking_aux_target_col == "target_show"
    assert spec.baseline_ranking_aux_mode == "none"


def test_write_h9_ablation_config_toml(tmp_path: Path) -> None:
    """H9 TOML に ranking_aux 設定が入ること."""
    baseline = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
    if not baseline.is_file():
        pytest.skip("ベースライン TOML が無い")
    spec = build_h9_ablation_spec(baseline_config=baseline)
    out = tmp_path / DEFAULT_H9_CONFIG_NAME
    write_h9_ablation_config_toml(baseline_config=baseline, spec=spec, output_path=out)
    parsed = tomllib.loads(out.read_text(encoding="utf-8"))
    assert parsed["model"]["ranking_aux_mode"] == "blend"
    assert parsed["model"]["ranking_aux_target_col"] == "target_show"
    assert float(parsed["model"]["ranking_aux_weight"]) == pytest.approx(0.15)


def test_format_l4_l3_h9_retrain_command() -> None:
    """H9 再学習コマンドに task 名が含まれること."""
    assert "analysis:stage1-l4-l3-h9-defensive-teacher-ablation" in format_l4_l3_h9_retrain_command()


def test_run_l4_l3_h9_skips_when_completed(tmp_path: Path) -> None:
    """完了済み H9 をスキップできること."""
    from vanguard.analysis.stage1_l4_l3_feature_ablation import build_l4_l3_paths, run_l4_l3_feature_ablation_inventory

    wf_root = tmp_path / "l4_wf"
    wf_root.mkdir()
    (wf_root / "stage1_l4_wf_shift_wf5_manifest.json").write_text("{}", encoding="utf-8")
    baseline = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
    if not baseline.is_file():
        pytest.skip("ベースライン TOML が無い")

    work_root = tmp_path / "l4_l3"
    paths = build_l4_l3_paths(work_root=work_root, l4_wf_work_root=wf_root)
    run_l4_l3_feature_ablation_inventory(lane_paths=paths)
    h9_root = paths.runs_dir / "H9"
    h9_root.mkdir(parents=True)
    (h9_root / "stage1_l4_wf_shift_wf1_manifest.json").write_text(
        json.dumps({"steps": {"train": {"status": "completed"}}}),
        encoding="utf-8",
    )

    from vanguard.analysis.stage1_l4_l3_h9_defensive_teacher_ablation import run_l4_l3_h9_defensive_teacher_ablation

    with patch("vanguard.analysis.stage1_l4_l3_h9_defensive_teacher_ablation.run_l4_wf_wf1_pipeline") as mock_wf:
        artifact = run_l4_l3_h9_defensive_teacher_ablation(work_root=work_root, skip_train=True)
    assert artifact["status"] == "skipped_completed"
    mock_wf.assert_not_called()
