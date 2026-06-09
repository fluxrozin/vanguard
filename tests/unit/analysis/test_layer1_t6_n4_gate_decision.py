"""Phase N4 gate decision ユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.layer1_t6_n4_gate_decision import (
    ANALYSIS_PHASE,
    INPUT_OOF,
    SOURCE_PHASE,
    N4GateDecisionArtifact,
    build_judgment_table,
    render_layer1_t6_n4_gate_decision_markdown,
    resolve_n4_decision,
)


def _minimal_i5() -> dict[str, object]:
    return {
        "unified_json": "artifacts/monitoring/standard_v3_unified_quad_t6_native_i5_20260603.json",
        "compliance_json": "artifacts/monitoring/phase_i5_t6_native_compliance_20260603.json",
        "gate": {"all_passed": False, "gates": []},
    }


def _minimal_n2() -> dict[str, object]:
    return {
        "n2_verdict": "overlay_insufficient_for_d6_gate",
        "scenarios": {
            "N2_D6_i5_L2_overlay": {"ticket_roi": 0.678},
            "N2_D6_i5_P1_wide_top3_overlay": {"ticket_roi": 0.699},
        },
    }


def _minimal_n3() -> dict[str, object]:
    return {
        "n3_verdict": "win_focus_signal_found_but_gate_unmet",
        "d6_gate_reference": {
            "d6_roi_pct": 87.9,
            "d6_window_min_roi_pct": 83.1,
            "d6_gate_all_passed": False,
        },
        "scenarios": {
            "N3_i5_current_4preset": {"portfolio": {"portfolio_roi_pct": 80.9}},
            "N3_i5_win_focus_sensitivity": {
                "ticket_roi_pct": 100.3,
                "window_min_roi_pct": 89.7,
                "purchase_rate_race": 0.295,
                "gate_proxy": {"proxy_all_passed": False},
            },
            "N3_i5_win_plus_wide_sensitivity": {
                "ticket_roi_pct": 90.2,
                "window_min_roi_pct": 78.2,
                "gate_proxy_all_passed": False,
            },
            "N3_i5_no_l2_overlay": {"l2_skipped_roi_pct": 99.5},
        },
    }


def test_metadata_constants() -> None:
    assert SOURCE_PHASE == "I5"
    assert ANALYSIS_PHASE == "N4"
    assert INPUT_OOF == "frozen_i5"


def test_build_judgment_table_required_rows() -> None:
    table = build_judgment_table(i5_doc=_minimal_i5(), n2_doc=_minimal_n2(), n3_doc=_minimal_n3())
    targets = {row["target"] for row in table}
    assert "I5 current D6" in targets
    assert "N3 win_focus" in targets
    assert "E5 reopen" in targets
    win_row = next(r for r in table if r["target"] == "N3 win_focus")
    assert win_row["status"] == "sensitivity_only"
    assert next(r for r in table if r["target"] == "E5 reopen")["status"] == "not_approved"


def test_resolve_n4_decision_failed() -> None:
    n4, e5, adoption, production, _, lines = resolve_n4_decision(
        i5_gate_recheck={"n4_recheck_all_passed": False},
        n3_doc=_minimal_n3(),
    )
    assert n4 == "d6_gate_recheck_failed"
    assert e5 == "not_approved"
    assert adoption == "not_approved"
    assert production == "not_approved"
    assert any("d6_gate_recheck_failed" in line for line in lines)


def test_resolve_n4_decision_pass_path() -> None:
    n4, e5, _, _, _, _ = resolve_n4_decision(
        i5_gate_recheck={"n4_recheck_all_passed": True},
        n3_doc={"n3_verdict": "strategy_counterfactual_pass_candidate_found"},
    )
    assert n4 == "d6_gate_recheck_passed"
    assert e5 == "approved"


def test_render_markdown_closure() -> None:
    artifact = {
        "generated_at": "2026-06-03T00:00:00+00:00",
        "source_phase": SOURCE_PHASE,
        "analysis_phase": ANALYSIS_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "n4_verdict": "d6_gate_recheck_failed",
        "e5_reopen": "not_approved",
        "adoption": "not_approved",
        "production_activation": "not_approved",
        "phase_n_closure": "phase_n_closed_ng",
        "diagnostic_only": True,
        "phase_n_summary": {"N4": "d6_gate_recheck_failed", "closure": "phase_n_closed_ng"},
        "i5_d6_gate_recheck": {"gates_n4_recheck": []},
        "judgment_table": [{"target": "E5 reopen", "status": "not_approved", "detail": "test"}],
        "n2_fixed_conclusion": {"summary": "L2/P1 rejected"},
        "conclusion_lines": ["E5 reopening is not approved."],
        "verdict_rationale": "test",
        "next_lanes": ["P0"],
        "prohibition": ["本番 TOML 変更"],
    }
    md = render_layer1_t6_n4_gate_decision_markdown(cast(N4GateDecisionArtifact, artifact))
    assert "d6_gate_recheck_failed" in md
    assert "not_approved" in md
