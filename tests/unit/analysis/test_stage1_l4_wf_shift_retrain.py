"""stage1_l4_wf_shift_retrain の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.model import MIN_TRAIN_DAYS
from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.stage1_deploy_retrain_cost_estimate import WF_FOLDS
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_TRAIN_CONFIG,
    FORBIDDEN_SINGLE_FOLD_SIZE_DAYS,
    PRODUCTION_FEATURE_COLUMN_TARGET,
    build_l4_wf_shift_paths,
    estimate_wf_outer_fold_count,
    evaluate_production_column_alignment,
    validate_l4_wf_train_config,
)


def test_build_l4_wf_shift_paths() -> None:
    paths = build_l4_wf_shift_paths(work_root=Path("artifacts/monitoring/stage1_l4_wf"))
    assert paths.retrained_models.name == "models"
    assert paths.manifest_json.name == "stage1_l4_wf_shift_wf1_manifest.json"
    assert paths.predictions_csv.name == "oof_predictions_wf1.csv"


def test_validate_l4_wf_train_config_passes_default_toml() -> None:
    cfg = load_config(DEFAULT_TRAIN_CONFIG)
    gate = validate_l4_wf_train_config(cfg)
    assert gate["pass"] is True
    assert gate["forbidden_single_fold"] is False
    assert gate["validation_includes_2025"] is True
    assert gate["fold_size_days"] == 21
    assert gate["include_expanded"] is True
    assert gate["production_column_alignment"]["pass"] is True


def test_validate_l4_wf_train_config_allows_ablation_without_production_alignment() -> None:
    """L4-L3 ablation では本番 70 列整合を必須にしないこと."""
    ablation_config = Path(
        "artifacts/monitoring/stage1_l4_l3_feature_ablation/configs/H2_course_interaction_ablation.toml"
    )
    if not ablation_config.is_file():
        pytest.skip("ablation TOML が無い")
    cfg = load_config(ablation_config)
    gate = validate_l4_wf_train_config(cfg, require_production_alignment=False)
    assert gate["pass"] is True
    assert gate["require_production_alignment"] is False
    assert "production_column_alignment" in gate


def test_validate_l4_wf_train_config_rejects_without_expanded() -> None:
    cfg = load_config(DEFAULT_TRAIN_CONFIG)
    model = cfg.model.model_copy(update={"include_expanded": False})
    cfg = cfg.model_copy(update={"model": model})
    with pytest.raises(ValueError, match="include_expanded=true"):
        validate_l4_wf_train_config(cfg)


def test_evaluate_production_column_alignment_matches_canonical(tmp_path: Path) -> None:
    canon = tmp_path / "models"
    canon.mkdir()
    cfg = load_config(DEFAULT_TRAIN_CONFIG)
    from vanguard.analysis.stage1_l4_wf_shift_retrain import (
        TARGET_ENCODING_COLUMNS,
        _expected_static_feature_columns,
    )

    cols = [*_expected_static_feature_columns(cfg), *TARGET_ENCODING_COLUMNS]
    (canon / "stage1_feature_columns.json").write_text(
        json.dumps(cols, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    gate = evaluate_production_column_alignment(cfg, canonical_models_dir=canon)
    assert gate["pass"] is True
    assert gate["canonical_n_columns"] == PRODUCTION_FEATURE_COLUMN_TARGET


def test_validate_l4_wf_train_config_rejects_single_fold() -> None:
    cfg = load_config(DEFAULT_TRAIN_CONFIG)
    period = cfg.period.model_copy(update={"fold_size_days": FORBIDDEN_SINGLE_FOLD_SIZE_DAYS})
    cfg = cfg.model_copy(update={"period": period})
    with pytest.raises(ValueError, match="単窓禁止"):
        validate_l4_wf_train_config(cfg)


def test_estimate_wf_outer_fold_count_near_target() -> None:
    # 2023-04〜2026-06 の race day 数は DB 依存 — 代表レンジで ~16 fold になること
    for n_dates in (300, 330, 360):
        n_folds = estimate_wf_outer_fold_count(n_unique_dates=n_dates, fold_size_days=21)
        assert n_folds >= 10
    assert estimate_wf_outer_fold_count(n_unique_dates=MIN_TRAIN_DAYS, fold_size_days=21) == 0
    # コスト見積の代表値 (n_dates≈330) で WF_FOLDS に近い
    representative = estimate_wf_outer_fold_count(n_unique_dates=330, fold_size_days=21)
    assert abs(representative - WF_FOLDS) <= 4
