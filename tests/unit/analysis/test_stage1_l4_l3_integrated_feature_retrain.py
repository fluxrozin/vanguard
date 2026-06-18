"""L4-L3-3 統合特徴再学習の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
import tomllib

from vanguard.analysis.stage1_l4_l3_integrated_feature_retrain import (
    DEFAULT_METRIC_COL,
    evaluate_h1_h5_adoptions,
    evaluate_h9_adoption,
    format_l4_l3_integrated_retrain_command,
    write_integrated_config_toml,
)


def _write_fold_summary(path: Path, mean_value: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({DEFAULT_METRIC_COL: [mean_value, mean_value]}).to_csv(path, index=False)


def test_evaluate_h1_h5_adoptions_picks_improvement(tmp_path: Path) -> None:
    """ablation が logloss 改善なら adopt すること."""
    baseline = tmp_path / "baseline.csv"
    _write_fold_summary(baseline, 0.220)
    runs = tmp_path / "runs"
    _write_fold_summary(runs / "H1" / "fold_summary_wf1.csv", 0.210)
    _write_fold_summary(runs / "H2" / "fold_summary_wf1.csv", 0.225)
    for hid in ("H3", "H4", "H5"):
        _write_fold_summary(runs / hid / "fold_summary_wf1.csv", 0.221)

    decisions = evaluate_h1_h5_adoptions(baseline_fold_summary=baseline, runs_dir=runs)
    by_id = {d.hypothesis_id: d for d in decisions}
    assert by_id["H1"].decision == "adopt_ablation"
    assert by_id["H2"].decision == "keep_baseline"


def test_evaluate_h9_adoption(tmp_path: Path) -> None:
    """H9 が改善なら adopt すること."""
    baseline = tmp_path / "baseline.csv"
    h9 = tmp_path / "h9.csv"
    _write_fold_summary(baseline, 0.220)
    _write_fold_summary(h9, 0.210)
    decision = evaluate_h9_adoption(baseline_fold_summary=baseline, h9_fold_summary=h9)
    assert decision.decision == "adopt_ablation"


def test_write_integrated_config_toml(tmp_path: Path) -> None:
    """採用仮説が TOML に反映されること."""
    baseline = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
    if not baseline.is_file():
        pytest.skip("ベースライン TOML が無い")

    from vanguard.analysis.stage1_l4_l3_integrated_feature_retrain import AblationAdoptionDecision

    h1_h5 = (
        AblationAdoptionDecision(
            hypothesis_id="H1",
            ablation_key="scalar_block_rest",
            title="t",
            decision="adopt_ablation",
            baseline_mean_logloss=0.22,
            ablation_mean_logloss=0.21,
            delta_logloss=-0.01,
            metric_col=DEFAULT_METRIC_COL,
            reason="test",
        ),
        AblationAdoptionDecision(
            hypothesis_id="H2",
            ablation_key="course_interaction",
            title="t",
            decision="keep_baseline",
            baseline_mean_logloss=0.22,
            ablation_mean_logloss=0.23,
            delta_logloss=0.01,
            metric_col=DEFAULT_METRIC_COL,
            reason="test",
        ),
        AblationAdoptionDecision(
            hypothesis_id="H3",
            ablation_key="category_aggregate",
            title="t",
            decision="keep_baseline",
            baseline_mean_logloss=0.22,
            ablation_mean_logloss=0.23,
            delta_logloss=0.01,
            metric_col=DEFAULT_METRIC_COL,
            reason="test",
        ),
        AblationAdoptionDecision(
            hypothesis_id="H4",
            ablation_key="structured_comment_column",
            title="t",
            decision="keep_baseline",
            baseline_mean_logloss=0.22,
            ablation_mean_logloss=0.23,
            delta_logloss=0.01,
            metric_col=DEFAULT_METRIC_COL,
            reason="test",
        ),
        AblationAdoptionDecision(
            hypothesis_id="H5",
            ablation_key="wf_prev_time_block",
            title="t",
            decision="keep_baseline",
            baseline_mean_logloss=0.22,
            ablation_mean_logloss=0.23,
            delta_logloss=0.01,
            metric_col=DEFAULT_METRIC_COL,
            reason="test",
        ),
    )
    h9 = AblationAdoptionDecision(
        hypothesis_id="H9",
        ablation_key="defensive_teacher_split",
        title="t",
        decision="adopt_ablation",
        baseline_mean_logloss=0.22,
        ablation_mean_logloss=0.21,
        delta_logloss=-0.01,
        metric_col=DEFAULT_METRIC_COL,
        reason="test",
    )
    out = tmp_path / "integrated.toml"
    write_integrated_config_toml(
        baseline_config=baseline,
        h1_h5_decisions=h1_h5,
        h9_decision=h9,
        output_path=out,
    )
    parsed = tomllib.loads(out.read_text(encoding="utf-8"))
    assert parsed["model"]["include_interval_days"] is False
    assert parsed["model"]["ranking_aux_mode"] == "blend"
    assert parsed["model"]["ranking_aux_target_col"] == "target_show"


def test_format_l4_l3_integrated_retrain_command() -> None:
    """統合再学習コマンドに task 名が含まれること."""
    assert "analysis:stage1-l4-l3-integrated-feature-retrain" in format_l4_l3_integrated_retrain_command()
