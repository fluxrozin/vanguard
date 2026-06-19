"""サーキットブレーカー monitor_only サービス・監査ログテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from vanguard.services import circuit_breaker_state_service as svc


@pytest.fixture
def isolated_emitter_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    state_path = tmp_path / "emitter_state.json"
    monkeypatch.setattr(svc, "EMITTER_STATE_PATH", state_path)
    return state_path


def test_normal_get_does_not_append_audit_log(
    mocker: MockerFixture,
    isolated_emitter_state: Path,
) -> None:
    """同一状態の通常 GET では監査ログを追記しない."""
    append = mocker.patch("vanguard.services.circuit_breaker_state_service.append_breaker_audit_log")
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )

    svc.get_breaker_state_response(write_audit=True)
    svc.get_breaker_state_response(write_audit=True)

    assert append.call_count == 0


def test_corrupt_emitter_state_fails_safe_to_deep(
    isolated_emitter_state: Path,
) -> None:
    """破損した emitter 状態 JSON は fail-safe で DEEP 側へ倒れること."""
    isolated_emitter_state.write_text("{not-json", encoding="utf-8")
    state = svc._load_emitter_state()
    assert state.last_current_state == "DEEP"


def test_auto_switch_remains_false(
    mocker: MockerFixture,
) -> None:
    """auto_switch_enabled は常に false である."""
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )
    response = svc.get_breaker_state_response(write_audit=False)
    assert response.breaker_state.auto_switch_enabled is False
    assert response.auto_switch_enabled is False


def test_debug_snapshot_writes_event(
    mocker: MockerFixture,
    isolated_emitter_state: Path,
) -> None:
    """debug_snapshot=true のときのみ debug_snapshot イベントを書く."""
    append = mocker.patch("vanguard.services.circuit_breaker_state_service.append_breaker_audit_log")
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )

    svc.get_breaker_state_response(write_audit=True, debug_snapshot=True)

    assert append.call_count == 1
    record = append.call_args.kwargs["record"]
    assert record["event_type"] == "debug_snapshot"


def test_debug_snapshot_does_not_use_ambiguous_previous_state(
    mocker: MockerFixture,
    isolated_emitter_state: Path,
) -> None:
    """debug_snapshot は previous_state を持たず last_emitted_state を使う."""
    append = mocker.patch("vanguard.services.circuit_breaker_state_service.append_breaker_audit_log")
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )

    svc.get_breaker_state_response(write_audit=True, debug_snapshot=True)

    record = append.call_args.kwargs["record"]
    assert "previous_state" not in record
    assert record.get("last_emitted_state") is not None


def test_transition_event_fields_consistent(
    mocker: MockerFixture,
    isolated_emitter_state: Path,
) -> None:
    """transition イベントのフィールドが整合する."""
    append = mocker.patch("vanguard.services.circuit_breaker_state_service.append_breaker_audit_log")
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )

    isolated_emitter_state.write_text(
        json.dumps({"last_current_state": "RECOVERY_PENDING", "last_flapping_count": 0}),
        encoding="utf-8",
    )

    from vanguard.services.circuit_breaker_runtime import RuntimeReplayResult

    response = svc.get_breaker_state_response(write_audit=False)
    replay = RuntimeReplayResult(
        current_state="DEEP",
        previous_state="DEFENSIVE",
        transition_reason="test",
        trigger_id=None,
        trigger_values={},
        cause_type=None,
        selected_fallback=None,
        fallback_candidates=[],
        flapping_count=0,
        post_recovery_flapping_count=0,
        fallback_tickets=30,
        recovery_pending_since=None,
    )
    response.breaker_state.current_state = "DEEP"
    svc.emit_breaker_audit_events(response=response, replay=replay, ticket_index=1)

    assert append.call_count == 1
    record = append.call_args.kwargs["record"]
    assert record["event_type"] == "transition"
    assert record["transition_from"] == "RECOVERY_PENDING"
    assert record["transition_to"] == "DEEP"
    assert record["previous_state"] == "RECOVERY_PENDING"
    assert record["current_state"] == "DEEP"
    assert record["transition_reason"] == "runtime_audit_patch_checklist_gate_fix"
    assert record["transition_reason"] is not None
    assert record["auto_switch_enabled"] is False


def test_emitter_reset_initial_state_transition_uses_null_from_state(
    mocker: MockerFixture,
    isolated_emitter_state: Path,
) -> None:
    """emitter reset 直後は transition_from=null で記録する."""
    append = mocker.patch("vanguard.services.circuit_breaker_state_service.append_breaker_audit_log")
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )

    from vanguard.services.circuit_breaker_runtime import RuntimeReplayResult

    response = svc.get_breaker_state_response(write_audit=False)
    response.breaker_state.current_state = "DEEP"
    replay = RuntimeReplayResult(
        current_state="DEEP",
        previous_state="NORMAL",
        transition_reason=None,
        trigger_id=None,
        trigger_values={},
        cause_type=None,
        selected_fallback=None,
        fallback_candidates=[],
        flapping_count=0,
        post_recovery_flapping_count=0,
        fallback_tickets=30,
        recovery_pending_since=None,
    )
    svc.emit_breaker_audit_events(
        response=response,
        replay=replay,
        ticket_index=1,
        emitter_reset_initial=True,
    )

    record = append.call_args.kwargs["record"]
    assert record["transition_from"] is None
    assert record["previous_state"] is None
    assert record["transition_to"] == "DEEP"
    assert record["transition_reason"] == "emitter_state_reset_initial_state"


def test_transition_emitted_before_debug_snapshot(
    mocker: MockerFixture,
    isolated_emitter_state: Path,
) -> None:
    """transition は debug_snapshot より先に emit する."""
    event_order: list[str] = []

    def _capture(*, record: dict[str, object], log_path: Path) -> None:
        event_order.append(str(record.get("event_type")))

    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.append_breaker_audit_log",
        side_effect=_capture,
    )
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )
    isolated_emitter_state.write_text(
        json.dumps({"last_current_state": "NORMAL", "last_flapping_count": 0}),
        encoding="utf-8",
    )

    response = svc.get_breaker_state_response(write_audit=False)
    response.breaker_state.current_state = "DEEP"
    from vanguard.services.circuit_breaker_runtime import RuntimeReplayResult

    replay = RuntimeReplayResult(
        current_state="DEEP",
        previous_state="NORMAL",
        transition_reason=None,
        trigger_id=None,
        trigger_values={},
        cause_type=None,
        selected_fallback=None,
        fallback_candidates=[],
        flapping_count=0,
        post_recovery_flapping_count=0,
        fallback_tickets=30,
        recovery_pending_since=None,
    )
    svc.emit_breaker_audit_events(
        response=response,
        replay=replay,
        ticket_index=1,
        debug_snapshot=True,
    )

    assert event_order == ["transition", "debug_snapshot"]


def test_shadow_comparison_has_candidates_or_reason(
    mocker: MockerFixture,
) -> None:
    """シャドウ比較は候補別に available / reason を返す."""
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=__import__("pandas").DataFrame(),
    )
    response = svc.get_breaker_state_response(write_audit=False)
    candidates = response.shadow_comparison_summary.candidates
    assert len(candidates) == 3
    for candidate in candidates:
        if candidate.policy_key in {"def_s2_wide_exclude", "def_c1_half_budget"}:
            assert candidate.available is False
            assert candidate.profit_jpy is None
    focus = next(c for c in candidates if c.policy_key == "focus_with_budget_cap")
    assert focus.available is False
    assert focus.reason is not None
    basis = response.shadow_comparison_summary.shadow_accounting_basis
    assert basis is not None
    assert basis.mode == "scaled_fractional"
    assert basis.is_production_stake_ledger_equivalent is False
