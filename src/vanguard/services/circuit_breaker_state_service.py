"""サーキットブレーカー monitor_only API サービス."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import structlog

from vanguard.analysis.object_coercion import as_int
from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_engine import (
    build_daily_loss_jpy_scale_note,
    build_post_recovery_cooldown_spec,
)
from vanguard.config import settings_api
from vanguard.models.circuit_breaker_state import (
    BreakerAuditEventType,
    BreakerStatePayload,
    BreakerStateResponse,
    DailyLossScaleNote,
    ManualOverrideStatus,
    PostRecoveryCooldownSpec,
    RecoveryChecklistItem,
    RegisteredTriggerSpec,
    ShadowAccountingBasis,
    ShadowComparisonCandidate,
    ShadowComparisonSummary,
    ShadowFilterDiagnostics,
    ShadowResults,
    TriggerDistanceGauge,
)
from vanguard.services.circuit_breaker_runtime import (
    SEVERITY_MAP,
    STATE_LABELS_JA,
    RuntimeReplayResult,
    append_breaker_audit_log,
    build_reason_summary,
    build_recovery_checklist_status,
    build_recovery_condition_definitions,
    build_registered_trigger_specs,
    build_timeline_from_bets,
    build_trigger_distance_gauges,
    compute_config_hash,
    compute_shadow_comparison_summary,
    load_standard_monitoring_bets,
    new_audit_log_id,
    replay_monitor_only_state_machine,
    resolve_fallback_mode,
)

logger = structlog.get_logger()

MONITOR_ONLY_NOTE = (
    "monitor_only: effective_preset は自動変更しない。"
    "表示上の退避先は推奨候補であり、実運用プリセットは original_requested_preset を維持する。"
)

AUTO_SWITCH_CHANGE_POLICY = (
    "auto_switch_enabled の変更は PRO コンフィグの I5 preview→commit 系統に限定する。"
    "本 API および通常 UI 操作から true へ変更できない。"
)

EMITTER_STATE_PATH = Path("var/monitoring/circuit_breaker_audit_emitter_state.json")


@dataclass
class _EmitterPersistedState:
    last_current_state: str | None = None
    last_flapping_count: int = 0
    last_post_recovery_flapping_count: int = 0
    last_heartbeat_date: str | None = None
    last_ticket_index: int = 0


_FAIL_SAFE_EMITTER_STATE = _EmitterPersistedState(last_current_state="DEEP")


def _audit_log_path() -> Path:
    return settings_api.circuit_breaker_audit_log_path


def is_auto_switch_enabled() -> Literal[False]:
    """auto_switch は常に OFF (monitor_only フェーズ)."""
    return False


def _load_emitter_state() -> _EmitterPersistedState:
    if not EMITTER_STATE_PATH.is_file():
        return _EmitterPersistedState()
    try:
        raw = json.loads(EMITTER_STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.error(
            "circuit_breaker emitter 状態の読込に失敗したため fail-safe (DEEP) へ倒す",
            path=str(EMITTER_STATE_PATH),
            error=str(exc),
        )
        return _FAIL_SAFE_EMITTER_STATE
    return _EmitterPersistedState(
        last_current_state=raw.get("last_current_state"),
        last_flapping_count=int(raw.get("last_flapping_count") or 0),
        last_post_recovery_flapping_count=int(raw.get("last_post_recovery_flapping_count") or 0),
        last_heartbeat_date=raw.get("last_heartbeat_date"),
        last_ticket_index=int(raw.get("last_ticket_index") or 0),
    )


def _save_emitter_state(state: _EmitterPersistedState) -> None:
    EMITTER_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EMITTER_STATE_PATH.write_text(
        json.dumps(
            {
                "last_current_state": state.last_current_state,
                "last_flapping_count": state.last_flapping_count,
                "last_post_recovery_flapping_count": state.last_post_recovery_flapping_count,
                "last_heartbeat_date": state.last_heartbeat_date,
                "last_ticket_index": state.last_ticket_index,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def _build_threshold_models() -> dict[str, RegisteredTriggerSpec]:
    raw = build_registered_trigger_specs()
    return {k: RegisteredTriggerSpec.model_validate(v) for k, v in raw.items()}


def _map_recovery_items(rows: list[dict[str, object]]) -> list[RecoveryChecklistItem]:
    out: list[RecoveryChecklistItem] = []
    for row in rows:
        item = dict(row)
        item.setdefault("met", False)
        item.setdefault("eligible", False)
        item.setdefault("status", "not_met")
        item.setdefault("display_label", "未充足")
        item.setdefault("label", str(item.get("id", "")))
        out.append(RecoveryChecklistItem.model_validate(item))
    return out


def _optional_jpy(value: object) -> int | None:
    return value if isinstance(value, int) else None


def _map_shadow_summary(raw: dict[str, object]) -> ShadowComparisonSummary:
    raw_candidates = raw.get("candidates")
    candidates = [
        ShadowComparisonCandidate.model_validate(c)
        for c in (raw_candidates if isinstance(raw_candidates, list) else [])
    ]
    filter_diag_raw = raw.get("shadow_filter_diagnostics")
    accounting_raw = raw.get("shadow_accounting_basis")
    return ShadowComparisonSummary(
        actual_jpy=_optional_jpy(raw.get("actual_jpy")),
        standard_continue_jpy=_optional_jpy(raw.get("standard_continue_jpy")),
        delta_vs_standard_jpy=_optional_jpy(raw.get("delta_vs_standard_jpy")),
        s2_continue_jpy=_optional_jpy(raw.get("s2_continue_jpy")),
        c1_deep_jpy=_optional_jpy(raw.get("c1_deep_jpy")),
        focus_cap_jpy=_optional_jpy(raw.get("focus_cap_jpy")),
        candidates=candidates,
        shadow_filter_diagnostics=(
            ShadowFilterDiagnostics.model_validate(filter_diag_raw) if isinstance(filter_diag_raw, dict) else None
        ),
        shadow_accounting_basis=(
            ShadowAccountingBasis.model_validate(accounting_raw) if isinstance(accounting_raw, dict) else None
        ),
    )


def _derive_transition_reason(*, transition_from: str | None, transition_to: str) -> str:
    """状態遷移の監査理由コード."""
    if transition_from is None:
        return "emitter_state_reset_initial_state"
    if transition_from == "RECOVERY_PENDING" and transition_to == "DEEP":
        return "runtime_audit_patch_checklist_gate_fix"
    return f"state_transition_{transition_from.lower()}_to_{transition_to.lower()}"


def _write_audit_event(
    *,
    event_type: BreakerAuditEventType,
    response: BreakerStateResponse,
    replay: RuntimeReplayResult,
    audit_log_id: str,
    extra: dict[str, object] | None = None,
    omit_previous_state: bool = False,
) -> None:
    record: dict[str, object] = {
        "event_type": event_type,
        "audit_log_id": audit_log_id,
        "timestamp": datetime.now(tz=UTC).isoformat(),
        "current_state": response.breaker_state.current_state,
        "trigger_id": response.breaker_state.trigger_id,
        "trigger_values": response.breaker_state.trigger_values,
        "registered_threshold_version": response.registered_threshold_version,
        "config_hash": response.breaker_state.config_hash,
        "recommended_implementation_mode": "monitor_only",
        "auto_switch_enabled": False,
        "original_requested_preset": response.original_requested_preset,
        "effective_preset": response.effective_preset,
        "shadow_results": response.shadow_comparison_summary.model_dump(),
        "recovery_condition_status": [item.model_dump() for item in response.recovery_checklist],
        "post_recovery_cooldown": response.post_recovery_cooldown.model_dump(),
        "flapping_event": event_type == "flapping",
        "auto_switch_change_policy": AUTO_SWITCH_CHANGE_POLICY,
    }
    if not omit_previous_state:
        record["previous_state"] = response.breaker_state.previous_state
    if extra:
        record.update(extra)
    append_breaker_audit_log(record=record, log_path=_audit_log_path())


def emit_breaker_audit_events(
    *,
    response: BreakerStateResponse,
    replay: RuntimeReplayResult,
    ticket_index: int,
    debug_snapshot: bool = False,
    emitter_reset_initial: bool = False,
) -> None:
    """状態変化・フラッピング・日次 heartbeat のみ監査ログへ書く."""
    persisted = _load_emitter_state()
    current = response.breaker_state.current_state

    if emitter_reset_initial and persisted.last_current_state is None:
        transition_reason = _derive_transition_reason(transition_from=None, transition_to=current)
        _write_audit_event(
            event_type="transition",
            response=response,
            replay=replay,
            audit_log_id=new_audit_log_id(),
            extra={
                "transition_from": None,
                "transition_to": current,
                "transition_reason": transition_reason,
                "reason_summary": response.reason_summary,
                "previous_state": None,
                "current_state": current,
                "auto_switch_enabled": False,
                "effective_preset": response.effective_preset,
            },
        )
    elif persisted.last_current_state is not None and persisted.last_current_state != current:
        transition_from = persisted.last_current_state
        transition_to = current
        transition_reason = _derive_transition_reason(
            transition_from=transition_from,
            transition_to=transition_to,
        )
        _write_audit_event(
            event_type="transition",
            response=response,
            replay=replay,
            audit_log_id=new_audit_log_id(),
            extra={
                "transition_from": transition_from,
                "transition_to": transition_to,
                "transition_reason": transition_reason,
                "reason_summary": response.reason_summary,
                "previous_state": transition_from,
                "current_state": transition_to,
                "auto_switch_enabled": False,
                "effective_preset": response.effective_preset,
            },
        )

    if debug_snapshot:
        _write_audit_event(
            event_type="debug_snapshot",
            response=response,
            replay=replay,
            audit_log_id=new_audit_log_id(),
            omit_previous_state=True,
            extra={
                "last_emitted_state": current,
            },
        )

    if replay.flapping_count > persisted.last_flapping_count:
        _write_audit_event(
            event_type="flapping",
            response=response,
            replay=replay,
            audit_log_id=new_audit_log_id(),
            extra={
                "flapping_count": replay.flapping_count,
                "post_recovery_flapping_count": replay.post_recovery_flapping_count,
            },
        )

    persisted.last_current_state = current
    persisted.last_flapping_count = replay.flapping_count
    persisted.last_post_recovery_flapping_count = replay.post_recovery_flapping_count
    persisted.last_ticket_index = ticket_index
    _save_emitter_state(persisted)


def get_breaker_state_response(
    *,
    original_requested_preset: str | None = "standard",
    debug_snapshot: bool = False,
    write_audit: bool = True,
) -> BreakerStateResponse:
    """monitor_only breaker-state スナップショットを返す."""
    bets = load_standard_monitoring_bets()
    timeline = build_timeline_from_bets(bets)
    replay = replay_monitor_only_state_machine(timeline)

    ticket_index = (as_int(timeline[-1].get("ticket_index")) or 0) if timeline else 0
    latest_metrics = timeline[-1] if timeline else {}

    gauges_raw = (
        build_trigger_distance_gauges(
            ticket_index=ticket_index,
            metrics=latest_metrics,
            cooldown_until=replay.cooldown_until,
            standard_bets=bets,
        )
        if timeline
        else []
    )
    recovery_status_raw = build_recovery_checklist_status(
        metrics=latest_metrics,
        ticket_index=ticket_index,
        fallback_tickets=replay.fallback_tickets,
    )
    recovery_defs_raw = build_recovery_condition_definitions()

    shadow_raw = compute_shadow_comparison_summary(standard_bets=bets, replay=replay)
    shadow_summary = _map_shadow_summary(shadow_raw)
    daily_note_raw = build_daily_loss_jpy_scale_note()
    post_recovery = PostRecoveryCooldownSpec.model_validate(build_post_recovery_cooldown_spec())
    audit_log_id = new_audit_log_id()

    effective = original_requested_preset
    state = replay.current_state

    breaker_payload = BreakerStatePayload(
        current_state=state,
        previous_state=replay.previous_state,
        transition_reason=replay.transition_reason,
        trigger_id=replay.trigger_id,
        trigger_values=replay.trigger_values,
        thresholds=_build_threshold_models(),
        cause_type=replay.cause_type,
        selected_fallback=replay.selected_fallback,
        fallback_candidates=replay.fallback_candidates,
        original_requested_preset=original_requested_preset,
        effective_preset=effective,
        suppressed_presets=["standard", "focus"] if state in {"DEFENSIVE", "DEEP", "RECOVERY_PENDING"} else [],
        applied_caps={"per_race_max_jpy": 1500, "wide_excluded": True} if state != "NORMAL" else {},
        post_recovery_cooldown=post_recovery,
        recovery_conditions=_map_recovery_items(recovery_defs_raw),
        recovery_condition_status=_map_recovery_items(recovery_status_raw),
        manual_override=ManualOverrideStatus(active=False),
        manual_override_reason=None,
        shadow_results=ShadowResults(
            actual_jpy=shadow_summary.actual_jpy,
            standard_continue_jpy=shadow_summary.standard_continue_jpy,
            delta_vs_standard_jpy=shadow_summary.delta_vs_standard_jpy,
            s2_continue_jpy=shadow_summary.s2_continue_jpy,
            c1_deep_jpy=shadow_summary.c1_deep_jpy,
            focus_cap_jpy=shadow_summary.focus_cap_jpy,
        ),
        audit_log_id=audit_log_id,
        daily_loss_jpy_scale_note=DailyLossScaleNote.model_validate(daily_note_raw),
        config_hash=compute_config_hash(),
        flapping_count=replay.flapping_count,
        post_recovery_flapping_count=replay.post_recovery_flapping_count,
        monitor_only_note=MONITOR_ONLY_NOTE,
    )

    response = BreakerStateResponse(
        breaker_state=breaker_payload,
        state_label_ja=STATE_LABELS_JA[state],
        severity=SEVERITY_MAP[state],
        reason_summary=build_reason_summary(
            state=state,
            replay=replay,
            recovery_checklist=recovery_status_raw,
        ),
        trigger_distance_gauges=[TriggerDistanceGauge.model_validate(g) for g in gauges_raw],
        original_requested_preset=original_requested_preset,
        effective_preset=effective,
        fallback_mode=resolve_fallback_mode(state),
        recovery_checklist=_map_recovery_items(recovery_status_raw),
        shadow_comparison_summary=shadow_summary,
        manual_override_status=ManualOverrideStatus(active=False),
        post_recovery_cooldown=post_recovery,
    )

    if write_audit:
        try:
            emit_breaker_audit_events(
                response=response,
                replay=replay,
                ticket_index=ticket_index,
                debug_snapshot=debug_snapshot,
            )
        except OSError:
            logger.warning("circuit_breaker_audit_log_write_failed", exc_info=True)

    return response
