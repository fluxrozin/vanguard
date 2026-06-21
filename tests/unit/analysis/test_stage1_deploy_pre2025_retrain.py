"""stage1_deploy_pre2025_retrain の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.stage1_deploy_pre2025_retrain import (
    backup_canonical_stage1_models,
    build_pre2025_retrain_paths,
    copy_stage1_models,
    find_latest_run_dir,
    promote_canonical_stage1_models,
    restore_canonical_stage1_models,
)


def test_build_pre2025_retrain_paths() -> None:
    paths = build_pre2025_retrain_paths(work_root=Path("artifacts/monitoring/stage1_deploy_pre2025_retrain"))
    assert paths.retrained_models.name == "models"
    assert paths.manifest_json.name == "stage1_deploy_pre2025_retrain_manifest.json"


def test_backup_and_restore_stage1_models(tmp_path: Path) -> None:
    canonical = tmp_path / "models"
    backup = tmp_path / "backup"
    canonical.mkdir()
    (canonical / "stage1_model.joblib").write_bytes(b"x")
    (canonical / "meta_model.joblib").write_bytes(b"y")

    backed = backup_canonical_stage1_models(canonical_dir=canonical, backup_dir=backup)
    assert backed == ["stage1_model.joblib"]

    (canonical / "stage1_model.joblib").write_bytes(b"z")
    restored = restore_canonical_stage1_models(backup_dir=backup, canonical_dir=canonical)
    assert restored == ["stage1_model.joblib"]
    assert (canonical / "stage1_model.joblib").read_bytes() == b"x"


def test_copy_stage1_models(tmp_path: Path) -> None:
    source = tmp_path / "run" / "models"
    target = tmp_path / "lane" / "models"
    source.mkdir(parents=True)
    (source / "stage1_model.joblib").write_bytes(b"a")
    (source / "stage1_feature_columns.json").write_text("[]", encoding="utf-8")
    copied = copy_stage1_models(source_dir=source, target_dir=target)
    assert "stage1_model.joblib" in copied
    assert (target / "stage1_model.joblib").is_file()


def test_promote_canonical_stage1_models(tmp_path: Path) -> None:
    source = tmp_path / "run" / "models"
    canonical = tmp_path / "canonical"
    source.mkdir(parents=True)
    canonical.mkdir()
    (source / "stage1_model.joblib").write_bytes(b"promoted")
    (canonical / "stage1_model.joblib").write_bytes(b"old")

    copied = promote_canonical_stage1_models(source_dir=source, canonical_dir=canonical)
    assert copied == ["stage1_model.joblib"]
    assert (canonical / "stage1_model.joblib").read_bytes() == b"promoted"


def test_find_latest_run_dir(tmp_path: Path) -> None:
    root = tmp_path / "runs"
    old = root / "20260101-000000"
    new = root / "20260102-000000"
    old.mkdir(parents=True)
    new.mkdir(parents=True)
    assert find_latest_run_dir(root) == new
