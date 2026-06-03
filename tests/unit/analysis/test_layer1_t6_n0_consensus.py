"""Phase N0 合議 artifact ユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.layer1_t6_n0_consensus import (
    build_n0_consensus_artifact,
    build_phase_i_closure,
    build_remaining_gaps,
    build_strategy_factors,
    render_layer1_t6_n0_consensus_markdown,
)


def _minimal_i5_doc(*, gate_passed: bool = False) -> dict[str, object]:
    d6_roi = 100.0 if gate_passed else 87.9
    return {
        "judgment": {
            "d6_roi_i5_pct": d6_roi,
            "d6_roi_g2_pct": 68.7,
            "d6_delta_pt": d6_roi - 68.7,
            "d6_gate_all_passed": gate_passed,
            "proceed_e5_if_gate_pass": gate_passed,
        },
        "gate": {
            "all_passed": gate_passed,
            "verdict": "test verdict",
            "gates": [
                {"metric": "D6 ROI (%)", "value": d6_roi, "passed": gate_passed},
                {"metric": "D6 窓別 ROI", "value": 83.1, "passed": gate_passed},
            ],
        },
    }


def test_build_phase_i_closure_gate_ng() -> None:
    """D6 ゲート NG 時に layer1_only_insufficient が true であること."""
    closure = build_phase_i_closure(_minimal_i5_doc(gate_passed=False))
    assert closure["status"] == "closed_d6_gate_ng"
    assert closure["layer1_only_insufficient"] is True
    assert closure["proceed_e5"] is False
    assert closure["d6_delta_pt"] == pytest.approx(19.2)


def test_build_remaining_gaps() -> None:
    """100% ゲートまでの不足 pt が計算されること."""
    gaps = build_remaining_gaps(_minimal_i5_doc(gate_passed=False))
    assert gaps["d6_roi_gap_to_gate_pt"] == pytest.approx(12.1)
    assert gaps["window_gate_failed"] is True


def test_build_strategy_factors_orders_by_score() -> None:
    """要因がスコア降順で並ぶこと."""
    failure_doc: dict[str, object] = {
        "classification": {
            "scores": {"model": 2.5, "gate": 1.5, "bet_type": 2.0},
        }
    }
    rows = build_strategy_factors(failure_doc)
    assert rows[0]["factor"] == "model"
    assert rows[0]["phase_i_addressed"] is True
    assert rows[-1]["factor"] == "gate"
    assert rows[-1]["phase_n_scope"] == "N1 funnel counterfactual"


def test_build_n0_consensus_artifact_writes_json(tmp_path: Path) -> None:
    """N0 artifact が JSON に書き出されること."""
    i5_path = tmp_path / "i5.json"
    failure_path = tmp_path / "failure.json"
    j35_path = tmp_path / "j35.json"
    out_path = tmp_path / "n0.json"

    i5_path.write_text(json.dumps(_minimal_i5_doc()), encoding="utf-8")
    failure_path.write_text(
        json.dumps({"classification": {"scores": {"model": 2.5, "bet_type": 2.0}}}),
        encoding="utf-8",
    )
    j35_path.write_text(
        json.dumps({"shadow_diagnostic_candidates": ["P1_wide_core_topk:top3"]}),
        encoding="utf-8",
    )

    artifact = build_n0_consensus_artifact(
        i5_path=i5_path,
        failure_path=failure_path,
        j35_path=j35_path,
        l_path=tmp_path / "missing.json",
        json_path=out_path,
    )
    assert out_path.is_file()
    assert artifact["proceed_phase_n"] is True
    assert artifact["phase_n_steps"][0]["status"] == "done"
    assert artifact["phase_n_steps"][1]["status"] == "pending"


def test_render_markdown_contains_verdict() -> None:
    """Markdown に合議判定が含まれること."""
    artifact = build_n0_consensus_artifact(
        i5_path=Path("artifacts/monitoring/layer1_t6_i5_preset_backtest_20260603.json"),
        failure_path=Path("artifacts/monitoring/standard_v31_t6_native_failure_analysis_20260603.json"),
        j35_path=Path("artifacts/monitoring/t6_native_ev_prototype_basket_diagnostic_20260603.json"),
        json_path=Path("artifacts/monitoring/layer1_t6_n0_consensus_test.json"),
    )
    md = render_layer1_t6_n0_consensus_markdown(artifact)
    assert "Phase N0" in md
    assert "N1" in md
    assert "Phase N 解禁" in md
