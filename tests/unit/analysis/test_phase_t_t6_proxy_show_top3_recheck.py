"""Phase T T6-proxy show/top3 再確認の単体テスト."""

from __future__ import annotations

from typing import cast

from tests.unit.analysis.phase_t_artifact_support import skip_unless_preflight_ok

from vanguard.analysis.phase_t_t6_proxy_show_top3_recheck import (
    EXT_A_CANDIDATE_ID,
    SHOW_TOP3_CANDIDATE_ID,
    _build_baseline_comparison,
    _derive_recheck_verdict,
    run_show_top3_proxy_preflight,
)


def test_preflight_ok_when_artifacts_exist() -> None:
    """必要 artifact が揃っていれば preflight が通ること."""
    result = run_show_top3_proxy_preflight()
    skip_unless_preflight_ok(result)
    assert result["ok"] is True


def test_baseline_comparison_delta() -> None:
    """月別 ROI delta が計算できること."""
    show_art: dict[str, object] = {"longterm": {"presets": [{"key": "standard", "roi": 0.6}]}}
    ext_art: dict[str, object] = {"longterm": {"presets": [{"key": "standard", "roi": 0.874}]}}
    show_monthly: list[dict[str, object]] = [
        {"preset_key": "standard", "month": "2024-03", "roi_pct": 120.0, "roi": 1.2},
        {"preset_key": "standard", "month": "2024-04", "roi_pct": 0.0, "roi": 0.0},
    ]
    ext_monthly: list[dict[str, object]] = [
        {"preset_key": "standard", "month": "2024-03", "roi_pct": 127.0, "roi": 1.27},
        {"preset_key": "standard", "month": "2024-04", "roi_pct": 0.0, "roi": 0.0},
    ]
    cmp = _build_baseline_comparison(
        show_top3_artifact=show_art,
        show_top3_monthly=show_monthly,
        ext_a_artifact=ext_art,
        ext_a_monthly=ext_monthly,
    )
    assert cmp["candidate_id"] == SHOW_TOP3_CANDIDATE_ID
    assert cmp["baseline_candidate_id"] == EXT_A_CANDIDATE_ID
    deltas = cast(list[object], cmp["monthly_standard_delta"])
    assert len(deltas) == 2


def test_recheck_verdict_improved_when_delta_positive() -> None:
    """pipeline OK かつ ROI 改善なら recheck verdict が improved になること."""
    comparison: dict[str, object] = {"standard_combined_roi_pct": {"delta_pp": 5.0}}
    verdict = _derive_recheck_verdict(
        comparison=comparison,
        pipeline_proceed=True,
        adoption_verdict="NG",
    )
    assert verdict == "show_top3_proxy_improved_vs_ext_a"
