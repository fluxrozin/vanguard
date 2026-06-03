"""Phase G t6-native 採用ゲートのユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.t6_native_evaluation import (
    build_t6_native_d6_gate_artifact,
    evaluate_d6_gates_g1_short,
)


def _unified_doc(*, roi: float = 1.05, purchase_rate: float = 0.08) -> dict[str, object]:
    return {
        "presets": [
            {
                "key": "v31_d6",
                "roi": roi,
                "purchase_rate": purchase_rate,
                "max_drawdown": -0.12,
            },
            {
                "key": "candidate_standard_v3",
                "max_drawdown": -0.15,
            },
        ],
        "by_window": {
            "eval_2025H2": [{"key": "v31_d6", "roi": 1.02}],
            "eval_2026H1": [{"key": "v31_d6", "roi": 1.08}],
        },
    }


def test_evaluate_d6_gates_g1_short_pass() -> None:
    gates = evaluate_d6_gates_g1_short(_unified_doc(), compliance_passed=True)
    by_metric = {row["metric"]: row for row in gates}
    assert by_metric["compliance_passed"]["passed"] is True
    assert by_metric["D6 ROI (%)"]["passed"] is True
    assert by_metric["D6 購入率 (%)"]["passed"] is True
    assert by_metric["D6 窓別 ROI"]["passed"] is True


def test_evaluate_d6_gates_g1_short_fail_roi() -> None:
    gates = evaluate_d6_gates_g1_short(_unified_doc(roi=0.95), compliance_passed=True)
    roi_gate = next(row for row in gates if row["metric"] == "D6 ROI (%)")
    assert roi_gate["passed"] is False


def test_build_gate_artifact_writes_json(tmp_path: Path) -> None:
    unified = tmp_path / "unified.json"
    compliance = tmp_path / "compliance.json"
    out = tmp_path / "gate.json"
    unified.write_text(json.dumps(_unified_doc()), encoding="utf-8")
    compliance.write_text(json.dumps({"compliance_passed": True}), encoding="utf-8")

    artifact = build_t6_native_d6_gate_artifact(
        unified_path=unified,
        compliance_path=compliance,
        output_path=out,
    )
    assert artifact["all_passed"] is True
    assert "G2-full" in artifact["verdict"]
    assert out.is_file()
