"""Post-O2 Gate 判定のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.tactic_preset_v3_post_o2_gate import evaluate_gate_o2_post_o2


def test_evaluate_gate_o2_conditional_go() -> None:
    """Post-O2 §6.1 >=4/6 · H1 · AC で条件付き GO 候補."""
    verdict, _, criteria = evaluate_gate_o2_post_o2(
        section_61_o2_pass_count=2,
        section_61_post_o2_pass_count=5,
        section_61_total=6,
        h1_pass=True,
        ac_all_pass=True,
        gamble_parity_pass=False,
    )
    assert verdict == "gate_o2_conditional_go_monitoring"
    assert all(c["passed"] for c in criteria if c["id"] in {"G1", "G3-post-o2", "G4"})


def test_evaluate_gate_o2_go_candidate() -> None:
    """6/6 Post-O2 で go_candidate."""
    verdict, _, _ = evaluate_gate_o2_post_o2(
        section_61_o2_pass_count=2,
        section_61_post_o2_pass_count=6,
        section_61_total=6,
        h1_pass=True,
        ac_all_pass=True,
        gamble_parity_pass=False,
    )
    assert verdict == "gate_o2_go_candidate"


def test_evaluate_gate_o2_no_go() -> None:
    """H1 失敗で NO_GO."""
    verdict, _, _ = evaluate_gate_o2_post_o2(
        section_61_o2_pass_count=2,
        section_61_post_o2_pass_count=5,
        section_61_total=6,
        h1_pass=False,
        ac_all_pass=True,
        gamble_parity_pass=False,
    )
    assert verdict == "gate_o2_no_go_monitoring"
