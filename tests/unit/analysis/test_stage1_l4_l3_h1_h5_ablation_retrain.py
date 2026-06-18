"""L4-L3-1 H1–H5 ablation 再学習の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from vanguard.analysis.stage1_l4_l3_feature_ablation import build_l4_l3_paths
from vanguard.analysis.stage1_l4_l3_h1_h5_ablation_retrain import (
    _hypothesis_completed,
    format_l4_l3_h1_h5_batch_retrain_command,
    format_l4_l3_hypothesis_retrain_command,
    run_l4_l3_h1_h5_ablation_batch,
)


def test_format_l4_l3_h1_h5_batch_retrain_command() -> None:
    """一括再学習コマンドに task 名が含まれること."""
    cmd = format_l4_l3_h1_h5_batch_retrain_command()
    assert "analysis:stage1-l4-l3-h1-h5-ablation-retrain" in cmd


def test_format_l4_l3_hypothesis_retrain_command() -> None:
    """単一仮説コマンドに --hypothesis が含まれること."""
    cmd = format_l4_l3_hypothesis_retrain_command(hypothesis_id="H2")
    assert "--hypothesis H2" in cmd


def test_hypothesis_completed_detects_manifest(tmp_path: Path) -> None:
    """WF1 manifest 完了を検出できること."""
    run_root = tmp_path / "H1"
    run_root.mkdir()
    manifest = {"steps": {"train": {"status": "completed"}}}
    (run_root / "stage1_l4_wf_shift_wf1_manifest.json").write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )
    assert _hypothesis_completed(run_root) is True


def test_run_l4_l3_h1_h5_ablation_batch_skips_completed(tmp_path: Path) -> None:
    """完了済み仮説をスキップすること."""
    wf_root = tmp_path / "l4_wf"
    wf_root.mkdir()
    (wf_root / "stage1_l4_wf_shift_wf5_manifest.json").write_text("{}", encoding="utf-8")

    baseline = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
    if not baseline.is_file():
        pytest.skip("ベースライン TOML が無い")

    work_root = tmp_path / "l4_l3"
    from vanguard.analysis.stage1_l4_l3_feature_ablation import run_l4_l3_feature_ablation_inventory

    paths = build_l4_l3_paths(work_root=work_root, l4_wf_work_root=wf_root)
    run_l4_l3_feature_ablation_inventory(lane_paths=paths)

    h1_root = paths.runs_dir / "H1"
    h1_root.mkdir(parents=True)
    (h1_root / "stage1_l4_wf_shift_wf1_manifest.json").write_text(
        json.dumps({"steps": {"train": {"status": "completed"}}}),
        encoding="utf-8",
    )

    with patch(
        "vanguard.analysis.stage1_l4_l3_h1_h5_ablation_retrain.run_l4_l3_hypothesis_ablation_retrain"
    ) as mock_retrain:
        artifact = run_l4_l3_h1_h5_ablation_batch(
            work_root=work_root,
            hypothesis_ids=("H1", "H2"),
            skip_completed=True,
        )
    assert artifact["results"][0]["status"] == "skipped_completed"
    mock_retrain.assert_called_once()
    assert mock_retrain.call_args.kwargs["hypothesis_id"] == "H2"
