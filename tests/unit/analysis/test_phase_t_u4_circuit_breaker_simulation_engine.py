"""Phase T U4 サーキットブレーカー シミュレーションエンジン v2 のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_engine import (
    REGISTERED_TRIGGERS_V2,
    all_triggers_below_fire_threshold,
    build_metric_definitions,
    build_post_recovery_cooldown_spec,
    build_recovery_conditions_with_measured_on,
    evaluate_trigger_eligibility,
    evaluate_triggers_at_ticket,
)


def test_minimum_observation_blocks_early_fire() -> None:
    """50点未満では rolling_50_hit_z は eligible=false である."""
    trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "rolling_50_hit_z")
    metrics = {
        "hit_z_50": -2.5,
        "rolling_roi_50": 0.5,
        "rolling_dd_100": -0.09,
        "daily_loss_jpy": 0.0,
        "consecutive_loss_races": 0,
        "hit_z_drift_proxy": 0.3,
    }
    elig = evaluate_trigger_eligibility(trig, ticket_index=10, metrics=metrics)
    assert elig["eligible"] is False
    assert elig["reason"] == "minimum_observation_count_not_met"
    fired, _watch, _elig, _sup = evaluate_triggers_at_ticket(
        ticket_index=10,
        metrics=metrics,
        cooldown_until={},
    )
    assert "rolling_50_hit_z" not in fired


def test_cooldown_suppresses_refire() -> None:
    """cooldown 中は同一トリガーが再発火しない."""
    metrics = {
        "hit_z_50": -2.5,
        "rolling_roi_50": 0.5,
        "rolling_dd_100": -0.09,
        "daily_loss_jpy": 0.0,
        "consecutive_loss_races": 0,
        "hit_z_drift_proxy": 0.3,
    }
    fired1, _, _, _ = evaluate_triggers_at_ticket(ticket_index=60, metrics=metrics, cooldown_until={})
    assert "rolling_50_hit_z" in fired1
    fired2, _, _, suppressed = evaluate_triggers_at_ticket(
        ticket_index=65,
        metrics=metrics,
        cooldown_until={"rolling_50_hit_z": 70},
    )
    assert "rolling_50_hit_z" not in fired2
    assert suppressed >= 1


def test_recovery_conditions_have_measured_on() -> None:
    """復帰条件に measured_on が付与されている."""
    rows = build_recovery_conditions_with_measured_on()
    assert rows
    for row in rows:
        assert row.get("measured_on") is not None


def test_metric_definitions_sign_convention() -> None:
    """派生指標定義に符号規約が含まれる."""
    defs = build_metric_definitions()
    assert "avoided_loss_vs_standard_jpy" in defs
    assert "sign_convention" in defs


def test_all_triggers_below_fire_threshold_blocks_when_firing() -> None:
    """fire 閾値超過トリガーがあると復帰承認不可である."""
    metrics = {
        "hit_z_50": -2.5,
        "rolling_roi_50": 0.5,
        "rolling_dd_100": -0.09,
        "daily_loss_jpy": 0.0,
        "consecutive_loss_races": 0,
        "hit_z_drift_proxy": 0.3,
    }
    assert all_triggers_below_fire_threshold(ticket_index=60, metrics=metrics) is False
    metrics_clear = {
        "hit_z_50": -1.2,
        "rolling_roi_50": 0.9,
        "rolling_dd_100": -0.03,
        "daily_loss_jpy": 0.0,
        "consecutive_loss_races": 0,
        "hit_z_drift_proxy": 0.05,
    }
    assert all_triggers_below_fire_threshold(ticket_index=60, metrics=metrics_clear) is True


def test_recovery_conditions_include_all_triggers_gate() -> None:
    """復帰条件に all_triggers_below_fire_threshold が含まれる."""
    rows = build_recovery_conditions_with_measured_on()
    ids = [r.get("id") for r in rows]
    assert "all_triggers_below_fire_threshold" in ids


def test_post_recovery_cooldown_spec() -> None:
    """post_recovery_cooldown 仕様が定義されている."""
    spec = build_post_recovery_cooldown_spec()
    assert spec.get("enabled") is True
    assert spec.get("blocks_same_ticket_refire") is True


def test_consecutive_losses_eligible_after_18_races() -> None:
    """連敗18レース以上で consecutive_losses は eligible になる."""
    trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "consecutive_losses")
    metrics = {
        "hit_z_50": None,
        "rolling_roi_50": None,
        "rolling_dd_100": None,
        "daily_loss_jpy": 0.0,
        "consecutive_loss_races": 18,
        "hit_z_drift_proxy": None,
    }
    elig = evaluate_trigger_eligibility(trig, ticket_index=29, metrics=metrics)
    assert elig["eligible"] is True
    metrics["consecutive_loss_races"] = 10
    elig_early = evaluate_trigger_eligibility(trig, ticket_index=29, metrics=metrics)
    assert elig_early["eligible"] is False
