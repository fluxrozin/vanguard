"""Phase T P0 研究 L1 候補クローズの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.phase_t_p0_research_l1_candidate_closure import (
    EXPECTED_PROXY_RECHECK,
    EXPECTED_V2D_VERDICTS,
    evaluate_p0_closure,
    verify_p0_prerequisites,
)


def test_evaluate_p0_closure_pass_when_no_violations() -> None:
    """violations なしで P0 能動レーン完走 verdict になること."""
    verdict, status, proceed, notes, next_actions = evaluate_p0_closure(
        violations=[],
        refs={"release_c_probe": {"db_ready": False, "proceed_to_seal": False}},
    )
    assert verdict == "p0_active_lane_complete_data_wait"
    assert status == "conditional_active"
    assert proceed is True
    assert notes
    assert next_actions


def test_evaluate_p0_closure_blocked_on_violations() -> None:
    """violations があると blocked になること."""
    verdict, _, proceed, _, _ = evaluate_p0_closure(violations=["x"], refs={})
    assert verdict == "p0_closure_blocked"
    assert proceed is False


@pytest.mark.parametrize(
    ("key", "expected"),
    list(EXPECTED_V2D_VERDICTS.items()),
)
def test_expected_v2d_verdicts_documented(key: str, expected: str) -> None:
    """v2d 期待 verdict が定義されていること."""
    assert key
    assert expected


def test_verify_p0_prerequisites_with_fixtures(tmp_path: Path, monkeypatch) -> None:
    """合成 JSON で verify が violations なしになること."""
    from vanguard.analysis import phase_t_p0_research_l1_candidate_closure as mod

    def _write(path: Path, payload: dict[str, object]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")

    show_ab = tmp_path / "show.json"
    band_ab = tmp_path / "band.json"
    drift_ab = tmp_path / "drift_ab.json"
    show_re = tmp_path / "show_re.json"
    drift_re = tmp_path / "drift_re.json"
    ng_diag = tmp_path / "ng.json"
    release_c = tmp_path / "release_c.json"

    _write(show_ab, {"ablation_verdict": {"verdict": "show_top3_promoted"}})
    _write(band_ab, {"ablation_verdict": {"verdict": "ext_a_retained_v2d_fail"}})
    _write(drift_ab, {"ablation_verdict": {"verdict": "drift_guard_promoted"}})
    _write(
        show_re,
        {
            "recheck_verdict": EXPECTED_PROXY_RECHECK["show_top3"],
            "candidate_id": mod.RESEARCH_L1_CANDIDATE_ID,
            "t_g6_proxy": {"pipeline": {"proceed": True}, "adoption_reference": {"verdict": "NG"}},
        },
    )
    _write(drift_re, {"recheck_verdict": EXPECTED_PROXY_RECHECK["drift_guard"]})
    _write(ng_diag, {"ng_vs_pass_summary": {"ng_months": ["2024-05"]}})
    _write(
        release_c,
        {"verdict": "holdout_design_ok_db_pending", "proceed_to_seal": False, "db_probe": {"db_ready": False}},
    )

    monkeypatch.setattr(mod, "SHOW_TOP3_ABLATION_JSON", show_ab)
    monkeypatch.setattr(mod, "BAND_ABLATION_JSON", band_ab)
    monkeypatch.setattr(mod, "DRIFT_GUARD_ABLATION_JSON", drift_ab)
    monkeypatch.setattr(mod, "SHOW_TOP3_PROXY_RECHECK_JSON", show_re)
    monkeypatch.setattr(mod, "DRIFT_GUARD_PROXY_RECHECK_JSON", drift_re)
    monkeypatch.setattr(mod, "SHOW_TOP3_NG_DIAG_JSON", ng_diag)
    monkeypatch.setattr(mod, "RELEASE_C_PROBE_JSON", release_c)

    violations, refs = verify_p0_prerequisites()
    assert violations == []
    assert refs["show_top3_ng_months"] == ["2024-05"]
