"""Phase N1 funnel counterfactual ユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.layer1_t6_n1_funnel_counterfactual import (
    ANALYSIS_PHASE,
    INPUT_OOF,
    SOURCE_PHASE,
    N1FunnelCounterfactualArtifact,
    N1QuestionAnswer,
    build_n1_questions,
    load_d6_gate_reference,
    render_layer1_t6_n1_funnel_counterfactual_markdown,
    resolve_n1_verdict,
)


def test_metadata_constants() -> None:
    """Phase メタデータが I5/N1/frozen_i5 であること."""
    assert SOURCE_PHASE == "I5"
    assert ANALYSIS_PHASE == "N1"
    assert INPUT_OOF == "frozen_i5"


def test_load_d6_gate_reference_from_i5_json() -> None:
    """I5 JSON から D6 参照値が読めること."""
    ref = load_d6_gate_reference()
    assert ref["d6_roi_pct"] == 87.86026501462743
    assert ref["d6_gate_all_passed"] is False


def test_build_n1_questions_detects_inversion() -> None:
    """除外 ROI > 通過 ROI の段階で Q1/Q2 が true になること."""
    stage_rows: list[dict[str, object]] = [
        {
            "stage_name": "after_weak_ev_exclusion",
            "excluded_beats_passed": True,
            "excluded_roi_pct": 84.3,
            "passed_roi_pct": 72.3,
            "inversion_pt": 12.0,
        },
        {
            "stage_name": "after_gate",
            "excluded_beats_passed": True,
            "excluded_roi_pct": 74.0,
            "passed_roi_pct": 65.9,
            "inversion_pt": 8.1,
        },
    ]
    bet_type_rows: list[dict[str, object]] = [{"bet_type": "wide", "stake_share": 0.7, "roi_pct": 70.0}]
    selector: dict[str, object] = {
        "skipped_beats_bought": True,
        "skipped_roi_pct": 74.0,
        "bought_roi_pct": 68.7,
        "inversion_pt": 5.3,
    }
    questions = build_n1_questions(
        stage_rows=stage_rows,
        bet_type_rows=bet_type_rows,
        selector_inversion=selector,
        window_stage_rows=[],
    )
    assert questions[0]["question_id"] == "Q1"
    assert questions[0]["answer"] is True
    assert questions[1]["answer"] is True
    assert questions[2]["answer"] is False
    assert questions[3]["answer"] is True


def test_resolve_n1_verdict_inversion() -> None:
    """逆転検出時は funnel_inversion_detected であること."""
    stage_rows: list[dict[str, object]] = [{"stage_name": "after_gate", "excluded_beats_passed": True}]
    questions: list[N1QuestionAnswer] = [
        {"question_id": "Q2", "question": "", "answer": True, "evidence": ""},
    ]
    verdict = resolve_n1_verdict(stage_rows=stage_rows, questions=questions, window_stage_rows=[])
    assert verdict == "funnel_inversion_detected"


def test_render_markdown_diagnostic_only() -> None:
    """Markdown が diagnostic_only を明示すること."""
    artifact = {
        "generated_at": "2026-06-03T00:00:00+00:00",
        "source_phase": SOURCE_PHASE,
        "analysis_phase": ANALYSIS_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "n1_verdict": "funnel_inversion_detected",
        "diagnostic_only": True,
        "d6_gate_reference": {"d6_roi_pct": 87.9, "d6_window_min_roi_pct": 83.1, "d6_gate_all_passed": False},
        "stage_rows": [],
        "window_stage_rows": [],
        "bet_type_purchased": [],
        "purchase_rate": 0.12,
        "selector_inversion": {},
        "questions": [],
        "next_step": "N2",
        "prohibition": ["gate 閾値採用"],
    }
    md = render_layer1_t6_n1_funnel_counterfactual_markdown(cast(N1FunnelCounterfactualArtifact, artifact))
    assert "diagnostic_only" in md
    assert "No gate threshold adoption" in md
    assert "frozen I5 OOF" in md
