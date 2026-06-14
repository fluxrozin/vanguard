"""RealtimeMlDiagnostics の推論/チケット成否ヘルパー."""

from __future__ import annotations

from vanguard.models.prediction import (
    RealtimeMlDiagnostics,
    is_realtime_ml_inference_failure,
    is_realtime_ml_inference_success,
    is_realtime_ml_ticket_candidates_built,
    normalize_realtime_ml_diagnostics,
    realtime_ml_diagnostics_inference_ok,
)


def test_legacy_empty_ticket_treated_as_inference_success() -> None:
    diag = RealtimeMlDiagnostics(
        attempted=True,
        success=False,
        failure_code="empty_ticket_candidates",
        failure_message="legacy",
    )
    assert is_realtime_ml_inference_success(diag)
    assert not is_realtime_ml_ticket_candidates_built(diag)
    assert not is_realtime_ml_inference_failure(diag)


def test_inference_ok_with_tickets() -> None:
    diag = realtime_ml_diagnostics_inference_ok(ticket_candidates_built=True)
    assert is_realtime_ml_inference_success(diag)
    assert is_realtime_ml_ticket_candidates_built(diag)


def test_inference_ok_without_tickets() -> None:
    diag = realtime_ml_diagnostics_inference_ok(
        ticket_candidates_built=False,
        failure_code="empty_ticket_candidates",
    )
    assert is_realtime_ml_inference_success(diag)
    assert not is_realtime_ml_ticket_candidates_built(diag)


def test_legacy_success_only_normalizes_for_api() -> None:
    """202606140212 型: inference_success=false かつ success=true の矛盾を正規化する."""
    diag = RealtimeMlDiagnostics(
        attempted=True,
        inference_success=False,
        ticket_candidates_built=False,
        success=True,
        failure_code=None,
    )
    assert is_realtime_ml_inference_success(diag)
    assert is_realtime_ml_ticket_candidates_built(diag)
    assert not is_realtime_ml_inference_failure(diag)

    normalized = normalize_realtime_ml_diagnostics(diag)
    assert normalized.inference_success is True
    assert normalized.ticket_candidates_built is True
    assert normalized.success is True
