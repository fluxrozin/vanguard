"""Phase T U2 分散プリセット Q4 封印解除レビューの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

from vanguard.analysis.phase_t_u2_diversified_preset_unseal_review import (
    _resolve_unseal_decision,
    build_unseal_review_artifact,
    render_unseal_review_markdown,
)
from vanguard.services.tactic_profile import is_tactic_sealed_for_q4


@pytest.fixture
def adoption_fixture() -> dict[str, object]:
    path = Path("artifacts/monitoring/phase_t_u2_diversified_preset_adoption_review_20260610.json")
    if not path.is_file():
        pytest.skip("adoption review artifact not found")
    return json.loads(path.read_text(encoding="utf-8"))


def test_diversify_is_unsealed_in_code() -> None:
    """分散プリセットが Q4 封印リストから外れていること."""
    assert is_tactic_sealed_for_q4("diversify") is False


def test_resolve_unseal_decision_with_adoption_fixture(adoption_fixture: dict[str, object]) -> None:
    """採用レビュー正本から unseal_with_monitoring が導出されること."""
    decision, remove, reasons, _warnings = _resolve_unseal_decision(adoption_fixture)
    assert decision == "unseal_with_monitoring"
    assert remove is True
    assert len(reasons) >= 2


def test_build_artifact_from_evidence() -> None:
    """evidence から artifact が生成できること."""
    adoption_path = Path("artifacts/monitoring/phase_t_u2_diversified_preset_adoption_review_20260610.json")
    ablation_path = Path("artifacts/monitoring/phase_t_u2_diversified_preset_ablation_20260610.json")
    if not adoption_path.is_file() or not ablation_path.is_file():
        pytest.skip("evidence artifacts not found")
    artifact = build_unseal_review_artifact(adoption_path=adoption_path, ablation_path=ablation_path)
    assert artifact.get("status") == "COMPLETE"
    decision = cast("dict[str, object]", artifact.get("decision"))
    q4 = cast("dict[str, object]", decision.get("q4_seal"))
    assert q4.get("code_change_in_this_task") is False


def test_render_markdown_contains_sections() -> None:
    """Markdown に必須セクションが含まれること."""
    ablation_path = Path("artifacts/monitoring/phase_t_u2_diversified_preset_ablation_20260610.json")
    if not ablation_path.is_file():
        pytest.skip("ablation artifact not found")
    artifact = build_unseal_review_artifact()
    md = render_unseal_review_markdown(artifact)
    assert "Q4 封印解除レビュー" in md
    assert "Doctrine" in md
    assert "監視計画" in md
    assert "unseal_with_monitoring" in md
