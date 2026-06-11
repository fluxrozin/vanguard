"""Phase T U4 monitor_only センサー・シャドウ行動検証の受け入れ再取得."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast
from unittest.mock import patch

from vanguard.analysis.object_coercion import as_int
from vanguard.services.circuit_breaker_runtime import (
    build_acceptance_self_check,
    build_hit_z_formula_audit,
    build_hit_z_runtime_sample,
    build_timeline_from_bets,
    is_c1_filter_action_verified,
    is_s2_filter_action_verified,
    load_standard_monitoring_bets,
    replay_monitor_only_state_machine,
    verify_c1_filter_action_synthetic,
    verify_s2_filter_action_synthetic,
)
from vanguard.services.circuit_breaker_state_service import get_breaker_state_response

ARTIFACT_JSON = Path("artifacts/monitoring/phase_t_u4_circuit_breaker_sensor_shadow_verification_20260611.json")
AUDIT_JSONL = Path("artifacts/monitoring/circuit_breaker_audit_after_sensor_shadow_verification_20260611.jsonl")
EMITTER_PATH = Path("var/monitoring/circuit_breaker_audit_emitter_sensor_shadow.json")


def _nested_object_dict(value: object) -> dict[str, object]:
    if isinstance(value, dict):
        return cast(dict[str, object], value)
    return {}


def main() -> None:
    """非ゼロ窓の debug_snapshot を再取得し JSON 正本を書く."""
    bets = load_standard_monitoring_bets()
    timeline = build_timeline_from_bets(bets)
    replay = replay_monitor_only_state_machine(timeline)
    ticket_index = as_int(timeline[-1].get("ticket_index")) or 0 if timeline else 0
    latest_metrics = timeline[-1] if timeline else {}

    hit_z_sample = build_hit_z_runtime_sample(
        ticket_index=ticket_index,
        metrics=latest_metrics,
        standard_bets=bets,
        cooldown_until=replay.cooldown_until,
    )
    formula_audit = build_hit_z_formula_audit()

    EMITTER_PATH.parent.mkdir(parents=True, exist_ok=True)
    EMITTER_PATH.write_text(
        json.dumps({"last_current_state": replay.current_state, "last_flapping_count": replay.flapping_count}),
        encoding="utf-8",
    )
    if AUDIT_JSONL.is_file():
        AUDIT_JSONL.unlink()

    with (
        patch("vanguard.services.circuit_breaker_state_service.EMITTER_STATE_PATH", EMITTER_PATH),
        patch("vanguard.services.circuit_breaker_state_service._audit_log_path", return_value=AUDIT_JSONL),
    ):
        response = get_breaker_state_response(write_audit=True, debug_snapshot=True)

    shadow_raw = response.shadow_comparison_summary.shadow_filter_diagnostics
    shadow_diag = shadow_raw.model_dump() if shadow_raw is not None else {}
    acceptance = build_acceptance_self_check(shadow_diag, hit_z_gauge=hit_z_sample)
    std_diag = _nested_object_dict(shadow_diag.get("standard"))
    s2_diag = _nested_object_dict(shadow_diag.get("def_s2_wide_exclude"))
    c1_diag = _nested_object_dict(shadow_diag.get("def_c1_half_budget"))

    s2_synthetic = verify_s2_filter_action_synthetic()
    c1_synthetic = verify_c1_filter_action_synthetic()
    acceptance_valid = bool(acceptance.get("acceptance_evidence_valid"))

    s2_match_reason: str | None = None
    if (
        std_diag.get("profit_jpy") == s2_diag.get("profit_jpy")
        and (as_int(s2_diag.get("n_tickets_before_filter")) or 0) > 0
        and s2_diag.get("filter_applied") is True
        and (as_int(s2_diag.get("excluded_by_ticket_type")) or 0) == 0
        and (as_int(s2_diag.get("excluded_by_ev_threshold")) or 0) == 0
        and s2_diag.get("n_tickets_after_filter") == s2_diag.get("n_tickets_before_filter")
    ):
        s2_match_reason = "legitimate_full_pass_no_exclusion_targets_in_window"

    artifact: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "experiment_id": "phase_t_u4_circuit_breaker_sensor_shadow_verification",
        "status": "operationally_accepted" if acceptance_valid else "operationally_accepted_with_sensor_backlog",
        "auto_switch_enabled": False,
        "effective_preset_auto_change": False,
        "hit_z_formula_audit": formula_audit,
        "hit_z_runtime_sample": hit_z_sample,
        "shadow_filter_action_verification": {
            "s2_synthetic_test_passed": s2_synthetic,
            "c1_synthetic_test_passed": c1_synthetic,
            "s2_filter_action_verified": is_s2_filter_action_verified(),
            "c1_filter_action_verified": is_c1_filter_action_verified(),
            "s2_copy_suspicion_closed": s2_synthetic and acceptance_valid,
            "c1_copy_suspicion_closed": c1_synthetic
            and c1_diag.get("stake_after_filter_jpy") != std_diag.get("stake_jpy"),
            "s2_match_reason": s2_match_reason,
        },
        "shadow_filter_diagnostics": shadow_diag,
        "ticket_type_diagnostics": {
            "n_by_ticket_type": std_diag.get("n_by_ticket_type"),
            "unknown_ticket_type_count": std_diag.get("unknown_ticket_type_count"),
            "missing_ticket_type_count": std_diag.get("missing_ticket_type_count"),
        },
        "acceptance_self_check": acceptance,
        "backlog_updates": {
            "predicted_probability_mapping": "mid_priority_non_hit_z_prerequisite",
            "focus_shadow_stream": "high_priority",
        },
        "audit_jsonl_path": str(AUDIT_JSONL),
        "rerun_command": "uv run task analysis:run-phase-t-u4-circuit-breaker-sensor-shadow-verification",
    }

    ARTIFACT_JSON.parent.mkdir(parents=True, exist_ok=True)
    ARTIFACT_JSON.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
