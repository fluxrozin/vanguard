"""Phase L0.4 結論凍結ユニットテスト."""

from __future__ import annotations

from typing import cast

import pytest

from vanguard.analysis.t6_native_ev_shadow_run_stability_review import (
    PHASE_L_FROZEN_CONCLUSION,
    L03StabilityReviewArtifact,
    L04PhaseLConclusionArtifact,
    build_l04_phase_l_conclusion_artifact,
    render_l04_phase_l_conclusion_markdown,
)


def _minimal_l03_artifact() -> L03StabilityReviewArtifact:
    return L03StabilityReviewArtifact(
        l03_readiness={"ready_for_l04": True, "passed_count": 9, "total_checks": 9},
        l2_exacta_outlier_check={"top1_hit_profit_share": -0.065, "passed": True},
    )


def test_phase_l_frozen_conclusion_structure() -> None:
    assert PHASE_L_FROZEN_CONCLUSION["adoption"] == "not_approved"
    table = cast(list[object], PHASE_L_FROZEN_CONCLUSION["scenario_table"])
    primary = next(
        row for row in table if cast(dict[str, str], row).get("placement") == "本線"
    )
    assert cast(dict[str, str], primary).get("frozen_verdict") == "primary_shadow_run_candidate"


def test_build_l04_requires_l03_readiness() -> None:
    bad = L03StabilityReviewArtifact(
        l03_readiness={"ready_for_l04": False},
        l2_exacta_outlier_check={"passed": True},
    )
    with pytest.raises(ValueError, match="readiness"):
        build_l04_phase_l_conclusion_artifact(l03_artifact=bad)


def test_build_l04_from_minimal_l03() -> None:
    artifact = build_l04_phase_l_conclusion_artifact(l03_artifact=_minimal_l03_artifact())
    assert artifact.get("phase") == "L04_phase_l_conclusion_frozen"
    frozen = cast(dict[str, object], artifact.get("phase_l_frozen_conclusion"))
    assert frozen.get("adoption") == "not_approved"
    assert "exacta_top1_profit_share_note_ja" in frozen


def test_render_l04_markdown_includes_disclaimer_and_exacta_note() -> None:
    artifact: L04PhaseLConclusionArtifact = build_l04_phase_l_conclusion_artifact(
        l03_artifact=_minimal_l03_artifact()
    )
    md = render_l04_phase_l_conclusion_markdown(artifact)
    assert "not adoption" in md.lower() or "NOT adoption" in md
    assert "top1 exacta hit profit share" in md
