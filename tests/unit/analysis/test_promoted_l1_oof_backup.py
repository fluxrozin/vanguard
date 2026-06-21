"""promoted L1 OOF バックアップの単体テスト."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from vanguard.analysis.promoted_l1_oof_backup import (
    PromotedL1OofBackupConfig,
    backup_promoted_l1_oof,
)


def _write_oof(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            "race_id": ["r1", "r1"],
            "horse_number": [1, 2],
            "race_date": ["2024-01-01", "2024-01-01"],
            "calibrated_score": [0.6, 0.2],
        }
    ).to_csv(path, index=False)


def test_backup_promoted_l1_oof_copies_sources(tmp_path: Path, monkeypatch) -> None:
    """t5 / t6 両方の OOF が manifest 付きでコピーされること."""
    t5_root = tmp_path / "t5"
    t6_root = tmp_path / "t6"
    _write_oof(t5_root / "oof_predictions_2023_2024.csv")
    _write_oof(t6_root / "oof_predictions_2024_2025.csv")

    import vanguard.analysis.promoted_l1_oof_backup as backup_mod

    monkeypatch.setitem(backup_mod.PROMOTED_L1_SOURCE_ROOTS, "t5_calibrated", t5_root)
    monkeypatch.setitem(backup_mod.PROMOTED_L1_SOURCE_ROOTS, "t6_materialized", t6_root)

    artifact = backup_promoted_l1_oof(
        cfg=PromotedL1OofBackupConfig(
            backup_root=tmp_path / "backups",
            reason="unit_test",
            backup_id="test_backup",
        )
    )

    assert len(artifact["files"]) == 2
    manifest = tmp_path / "backups" / "test_backup" / "manifest.json"
    assert manifest.is_file()
    assert artifact["files"][0]["row_count"] == 2
