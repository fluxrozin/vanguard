"""P3-4 Wave3 Layer1 ablation ユニットテスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.p3_4_wave3_layer1_ablation import (
    WAVE3_CANDIDATES,
    _verdict,
    build_wave3_inventory,
)


def test_build_wave3_inventory_writes_five_configs(tmp_path: Path) -> None:
    baseline = Path("configs/backtest/layer1_pure/exp_ai_pr01_baseline_20260619.toml")
    artifact = build_wave3_inventory(
        work_root=tmp_path,
        baseline_config=baseline,
        write_configs=True,
    )
    assert len(artifact["candidates"]) == 5
    for spec in WAVE3_CANDIDATES:
        config_path = tmp_path / "configs" / f"{spec.candidate_id.lower()}_{spec.label}.toml"
        assert config_path.is_file(), spec.candidate_id


def test_verdict_pass_and_fail() -> None:
    passed = _verdict(
        baseline_logloss=0.2300,
        candidate_logloss=0.2270,
        baseline_ndcg3=0.4370,
        candidate_ndcg3=0.4375,
    )
    assert passed["stage_a_verdict"] == "PASS"

    failed = _verdict(
        baseline_logloss=0.2300,
        candidate_logloss=0.2299,
        baseline_ndcg3=0.4370,
        candidate_ndcg3=0.4200,
    )
    assert failed["stage_a_verdict"] == "FAIL"
