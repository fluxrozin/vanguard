"""auto-halt 監視・手動解除記録 (m-S3)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.config import settings_api
from vanguard.models.auto_halt_ops import AutoHaltReleaseRequest
from vanguard.services.auto_halt_monitoring_service import (
    get_auto_halt_monitoring_snapshot,
    record_auto_halt_release,
)


@pytest.fixture
def auto_halt_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """週次監視ディレクトリと解除 JSONL を tmp に向ける."""
    monitoring = tmp_path / "mvp_weekly"
    monitoring.mkdir()
    (monitoring / "2026w12_auto_halt_precheck.json").write_text(
        json.dumps(
            {
                "monitoring_only": True,
                "status": "halt",
                "triggered": ["rolling_50_roi_below_0_85"],
                "should_halt": True,
            }
        ),
        encoding="utf-8",
    )
    release_log = tmp_path / "releases.jsonl"
    monkeypatch.setattr(
        "vanguard.services.auto_halt_monitoring_service._MONITORING_DIR",
        monitoring,
    )
    monkeypatch.setattr(settings_api, "auto_halt_release_log_path", release_log)
    return monitoring, release_log


def test_record_auto_halt_release_appends_jsonl(auto_halt_paths: tuple[Path, Path]) -> None:
    """管理者記録が JSONL に追記されること."""
    _monitoring, release_log = auto_halt_paths
    response = record_auto_halt_release(
        request=AutoHaltReleaseRequest(
            review_note="四半期合議で解除承認",
            triggered_names=[],
        ),
        released_by="admin@example.com",
    )
    assert response.released_by == "admin@example.com"
    assert "rolling_50_roi_below_0_85" in response.triggered_names
    assert release_log.is_file()


def test_monitoring_snapshot_includes_precheck_and_release(
    auto_halt_paths: tuple[Path, Path],
) -> None:
    """スナップショットが precheck と最新解除を返すこと."""
    record_auto_halt_release(
        request=AutoHaltReleaseRequest(review_note="記録テスト"),
        released_by="admin@example.com",
    )
    snapshot = get_auto_halt_monitoring_snapshot()
    assert snapshot.monitoring_only is True
    assert snapshot.latest_precheck is not None
    assert snapshot.latest_precheck.get("should_halt") is True
    assert snapshot.latest_release is not None
    assert snapshot.latest_release.review_note == "記録テスト"
