"""P1 研究・記録クローズの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.phase_p1_research_record_closure import (
    EXPECTED_P1_BT_STATUS,
    EXPECTED_P1_VARIANTS,
    _verify_p1_bt,
    evaluate_p1_closure,
)


def test_evaluate_p1_closure_pass_when_no_violations_june_pending() -> None:
    """violations なし · 6月 OOF pending で data_wait verdict になること."""
    verdict, proceed, notes, next_actions = evaluate_p1_closure(
        violations=[],
        r5_status={"june_oof_pending": True, "can_run_final": False},
    )
    assert verdict == "p1_research_record_lane_complete_data_wait"
    assert proceed is True
    assert notes
    assert any("run-phase-r5" in a for a in next_actions)


def test_evaluate_p1_closure_pass_when_june_arrived() -> None:
    """6月 OOF 到着済なら complete verdict になること."""
    verdict, proceed, _, _ = evaluate_p1_closure(
        violations=[],
        r5_status={"june_oof_pending": False, "can_run_final": True},
    )
    assert verdict == "p1_research_record_lane_complete"
    assert proceed is True


def test_evaluate_p1_closure_blocked_on_violations() -> None:
    """violations があると blocked になること."""
    verdict, proceed, _, _ = evaluate_p1_closure(violations=["x"], r5_status={})
    assert verdict == "p1_closure_blocked"
    assert proceed is False


def test_expected_p1_variants_documented() -> None:
    """AUD-6〜10 が定義されていること."""
    assert len(EXPECTED_P1_VARIANTS) == 5
    assert EXPECTED_P1_BT_STATUS == "COMPLETE"


def test_verify_p1_bt_with_fixture(tmp_path: Path, monkeypatch) -> None:
    """合成 P1 BT JSON で verify が violations なしになること."""
    from vanguard.analysis import phase_p1_research_record_closure as mod

    bt_path = tmp_path / "p1_bt.json"
    variants = [{"aud_id": aud, "verdict": "BT_COMPLETE"} for aud in EXPECTED_P1_VARIANTS]
    bt_path.write_text(
        json.dumps({"bt_status": EXPECTED_P1_BT_STATUS, "variants": variants, "baseline": {}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(mod, "P1_BT_JSON", bt_path)
    violations, summary = _verify_p1_bt()
    assert violations == []
    assert summary.get("complete_count") == 5
