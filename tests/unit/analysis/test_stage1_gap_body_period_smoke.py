"""stage1_gap_body_period_smoke のユニットテスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.stage1_gap_body_period_smoke import assemble_period_shadow_models


def test_assemble_without_ranker(tmp_path: Path) -> None:
    run = tmp_path / "run_models"
    run.mkdir()
    for name in (
        "stage1_model.joblib",
        "stage1_calibrator.joblib",
        "stage1_te_maps.joblib",
        "stage1_feature_columns.json",
    ):
        (run / name).write_text("[]" if name.endswith(".json") else "x", encoding="utf-8")
    (run / "stage1_feature_columns.json").write_text('["a","b"]\n', encoding="utf-8")
    shadow = tmp_path / "shadow"
    info = assemble_period_shadow_models(run_models_dir=run, shadow_models_dir=shadow)
    assert info["n_features"] == 2
    assert info["ranker_present"] is False
    assert (shadow / "stage1_model.joblib").exists()
