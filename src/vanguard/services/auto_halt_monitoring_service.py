"""auto-halt 監視スナップショットと手動解除記録."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from vanguard.analysis.auto_halt import (
    AutoHaltReleaseRecord,
    append_auto_halt_release_record,
    load_auto_halt_release_records,
    load_latest_auto_halt_precheck_audit,
)
from vanguard.config import settings_api
from vanguard.models.auto_halt_ops import (
    AutoHaltMonitoringSnapshot,
    AutoHaltReleaseRequest,
    AutoHaltReleaseResponse,
)

_MONITORING_DIR = Path("artifacts/monitoring/mvp_weekly")


def _release_log_path() -> Path:
    return settings_api.auto_halt_release_log_path


def get_auto_halt_monitoring_snapshot() -> AutoHaltMonitoringSnapshot:
    """最新 precheck と最新解除記録を返す."""
    precheck = load_latest_auto_halt_precheck_audit(monitoring_dir=_MONITORING_DIR)
    releases = load_auto_halt_release_records(log_path=_release_log_path(), limit=1)
    latest_release = None
    if releases:
        rec = releases[0]
        latest_release = AutoHaltReleaseResponse(
            released_at=rec.released_at,
            released_by=rec.released_by,
            triggered_names=list(rec.triggered_names),
            review_note=rec.review_note,
        )
    return AutoHaltMonitoringSnapshot(
        monitoring_only=True,
        latest_precheck=precheck,
        latest_release=latest_release,
    )


def record_auto_halt_release(
    *,
    request: AutoHaltReleaseRequest,
    released_by: str,
) -> AutoHaltReleaseResponse:
    """管理者による halt 解除記録を追記する (賭け停止の自動解除ではない)."""
    triggered = tuple(request.triggered_names)
    if not triggered:
        precheck = load_latest_auto_halt_precheck_audit(monitoring_dir=_MONITORING_DIR)
        raw_triggered = precheck.get("triggered") if precheck else None
        if isinstance(raw_triggered, list):
            triggered = tuple(str(x) for x in raw_triggered)
    record = AutoHaltReleaseRecord(
        released_at=datetime.now(tz=UTC).isoformat(),
        released_by=released_by,
        triggered_names=triggered,
        review_note=request.review_note.strip(),
    )
    append_auto_halt_release_record(record=record, log_path=_release_log_path())
    return AutoHaltReleaseResponse(
        released_at=record.released_at,
        released_by=record.released_by,
        triggered_names=list(record.triggered_names),
        review_note=record.review_note,
    )
