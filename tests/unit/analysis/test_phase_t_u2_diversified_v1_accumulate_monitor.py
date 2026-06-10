"""Phase T U2 分散 v1 accumulate 監視の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.phase_t_u2_diversified_v1_accumulate_monitor import (
    build_accumulate_monitor_artifact,
    render_accumulate_monitor_markdown,
)


def test_build_accumulate_monitor_from_unseal() -> None:
    """unseal 正本から accumulate baseline が構築できること."""
    unseal = Path("artifacts/monitoring/phase_t_u2_diversified_preset_unseal_review_20260610.json")
    if not unseal.is_file():
        pytest.skip("unseal review artifact not found")
    artifact = build_accumulate_monitor_artifact(unseal_json=unseal)
    assert artifact.get("status") == "monitoring_registered_pending_live_data"
    bt = artifact.get("bt_baseline")
    assert isinstance(bt, dict)
    assert bt.get("roi_pct") is not None
    checkpoints = artifact.get("checkpoints")
    assert isinstance(checkpoints, list)
    assert len(checkpoints) >= 4


def test_render_accumulate_monitor_markdown() -> None:
    """Markdown に checkpoint と baseline が含まれること."""
    unseal = Path("artifacts/monitoring/phase_t_u2_diversified_preset_unseal_review_20260610.json")
    if not unseal.is_file():
        pytest.skip("unseal review artifact not found")
    md = render_accumulate_monitor_markdown(build_accumulate_monitor_artifact(unseal_json=unseal))
    assert "accumulate 監視" in md
    assert "BT baseline" in md
    assert "100" in md
