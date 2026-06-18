"""L4-L3 特徴量 ablation の単体テスト."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from vanguard.analysis.stage1_l4_l3_feature_ablation import (
    H1_H5_IDS,
    apply_ablation_overrides,
    build_h1_h5_ablation_specs,
    build_l4_l3_paths,
    format_l4_l3_h1_h5_retrain_command,
    format_l4_l3_inventory_command,
    run_l4_l3_feature_ablation_inventory,
)


def test_build_h1_h5_ablation_specs_count() -> None:
    """H1–H5 が 5 件揃うこと."""
    specs = build_h1_h5_ablation_specs()
    assert len(specs) == 5
    assert tuple(s.hypothesis_id for s in specs) == H1_H5_IDS


def test_apply_ablation_overrides_disables_flags() -> None:
    """ablation で対象フラグが false になること."""
    specs = build_h1_h5_ablation_specs()
    h1 = specs[0]
    base = {
        "run": {"include_rest_pattern": True, "name": "baseline"},
        "model": {"include_interval_days": True},
    }
    patched = apply_ablation_overrides(base, h1)
    assert patched["run"]["include_rest_pattern"] is False
    assert patched["model"]["include_interval_days"] is False
    assert patched["run"]["name"] == "baseline"


def test_format_l4_l3_inventory_command() -> None:
    """inventory 再現コマンドに task 名が含まれること."""
    cmd = format_l4_l3_inventory_command()
    assert "analysis:stage1-l4-l3-feature-ablation-inventory" in cmd


def test_format_l4_l3_h1_h5_retrain_command() -> None:
    """WF 再学習コマンドに task と hypothesis が含まれること."""
    cmd = format_l4_l3_h1_h5_retrain_command(hypothesis_id="H1")
    assert "analysis:stage1-l4-l3-h1-h5-ablation-retrain" in cmd
    assert "--hypothesis H1" in cmd


def test_build_l4_l3_paths() -> None:
    """L4-L3 パスが work_root 配下に揃うこと."""
    paths = build_l4_l3_paths(work_root=Path("artifacts/monitoring/stage1_l4_l3_feature_ablation"))
    assert paths.inventory_manifest.name == "stage1_l4_l3_feature_ablation_inventory.json"
    assert paths.configs_dir.name == "configs"


def test_run_l4_l3_feature_ablation_inventory(tmp_path: Path) -> None:
    """inventory が manifest と ablation TOML を書くこと."""
    wf_root = tmp_path / "l4_wf"
    wf_root.mkdir()
    (wf_root / "stage1_l4_wf_shift_wf5_manifest.json").write_text("{}", encoding="utf-8")

    baseline = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
    if not baseline.is_file():
        pytest.skip("ベースライン TOML が無い")

    work_root = tmp_path / "l4_l3"
    paths = build_l4_l3_paths(work_root=work_root, baseline_config=baseline, l4_wf_work_root=wf_root)
    artifact = run_l4_l3_feature_ablation_inventory(lane_paths=paths)
    assert len(artifact["ablations"]) == 5
    assert paths.inventory_manifest.is_file()
    h1_toml = paths.configs_dir / "H1_scalar_block_rest_ablation.toml"
    assert h1_toml.is_file()
    parsed = tomllib.loads(h1_toml.read_text(encoding="utf-8"))
    assert parsed["run"]["include_rest_pattern"] is False
    manifest = json.loads(paths.inventory_manifest.read_text(encoding="utf-8"))
    assert manifest["work_package_id"] == "L4-L3-1"
