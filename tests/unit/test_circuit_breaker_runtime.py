"""サーキットブレーカー monitor_only ランタイム再生テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest

from vanguard.analysis.object_coercion import as_int
from vanguard.analysis.phase_t_u4_circuit_breaker_design import BASELINE_HIT_RATE_V2, rolling_hit_z
from vanguard.models.circuit_breaker_state import ShadowFilterDiagnostics
from vanguard.services.circuit_breaker_runtime import (
    RuntimeReplayResult,
    _compute_c1_filter_diagnostic,
    _compute_s2_filter_diagnostic,
    _filter_pass_rate,
    _prepare_ticket_timeline,
    all_recovery_conditions_met,
    build_acceptance_self_check,
    build_hit_z_formula_audit,
    build_hit_z_runtime_sample,
    build_recovery_checklist_status,
    build_shadow_accounting_basis,
    build_timeline_from_bets,
    build_trigger_distance_gauges,
    compute_shadow_comparison_summary,
    is_c1_filter_action_verified,
    is_s2_filter_action_verified,
    optional_metric_float,
    replay_monitor_only_state_machine,
    round_jpy,
    verify_c1_filter_action_synthetic,
    verify_s2_filter_action_synthetic,
)

_FIRE_METRICS: dict[str, object] = {
    "hit_z_50": -2.5,
    "rolling_roi_50": 0.5,
    "rolling_dd_100": -0.09,
    "daily_loss_jpy": 0.0,
    "consecutive_loss_races": 0,
    "hit_z_drift_proxy": 0.3,
}

_CLEAR_METRICS: dict[str, object] = {
    "hit_z_50": -0.6,
    "rolling_roi_50": 0.9,
    "rolling_dd_100": -0.03,
    "daily_loss_jpy": 0.0,
    "consecutive_loss_races": 0,
    "hit_z_drift_proxy": 0.05,
}


def _ticket(
    ticket_index: int,
    *,
    race_key: str | None = None,
    extra: dict[str, object] | None = None,
) -> dict[str, object]:
    row: dict[str, object] = {
        "ticket_index": ticket_index,
        "race_key": race_key or f"race-{ticket_index}",
        **_CLEAR_METRICS,
    }
    if extra:
        row.update(extra)
    return row


def _sample_bets_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "ticket_index": 1,
                "race_id": "r1",
                "bet_type": "wide",
                "odds": 3.5,
                "ev_adj": 1.30,
                "bet_amount": 1000,
                "profit": -1000,
                "race_date": "2026-01-01",
                "is_hit": 0,
            },
            {
                "ticket_index": 2,
                "race_id": "r2",
                "bet_type": "win",
                "odds": 5.0,
                "ev_adj": 1.20,
                "bet_amount": 1000,
                "profit": 500,
                "race_date": "2026-01-01",
                "is_hit": 1,
            },
        ]
    )


def _empty_replay() -> RuntimeReplayResult:
    return RuntimeReplayResult(
        current_state="NORMAL",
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


def test_empty_timeline_replay_fails_safe_to_defensive() -> None:
    """タイムライン空のとき defensive 表示側へ倒れること."""
    result = replay_monitor_only_state_machine([])
    assert result.current_state == "DEFENSIVE"
    assert result.transition_reason is not None
    assert "データ不足" in result.transition_reason
    assert "defensive" in result.transition_reason.lower()


def test_replay_post_recovery_cooldown_records_flapping() -> None:
    """復帰直後クールダウン中の再発火試行は flapping として記録される."""
    timeline: list[dict[str, object]] = [_ticket(i) for i in range(1, 110)]
    timeline.append(_ticket(110, extra=_FIRE_METRICS))
    for i in range(111, 151):
        timeline.append(_ticket(i))
    timeline.append(_ticket(151, extra={"daily_loss_jpy": -60_000.0}))

    result = replay_monitor_only_state_machine(timeline)
    assert result.post_recovery_flapping_count == 1
    assert result.flapping_count == 1


def test_trigger_gauges_mark_ineligible_before_minimum_observation() -> None:
    """観測数不足のトリガーは eligible=false で距離を返さない."""
    metrics: dict[str, object] = {**_FIRE_METRICS}
    gauges = build_trigger_distance_gauges(
        ticket_index=10,
        metrics=metrics,
        cooldown_until={},
    )
    hit_z = next(g for g in gauges if g["trigger_id"] == "rolling_50_hit_z")
    assert hit_z["eligible"] is False
    assert hit_z["reason_if_ineligible"] == "insufficient_observation"
    assert hit_z["distance_pct"] is None
    assert hit_z["status"] == "insufficient_observation"


def test_null_drift_recovery_is_not_met() -> None:
    """欠測の hit_z_drift_recovery は met=true にならない."""
    items = build_recovery_checklist_status(
        metrics={
            "hit_z_50": -0.6,
            "rolling_roi_50": 0.9,
            "rolling_dd_100": -0.03,
            "hit_z_drift_proxy": None,
            "daily_loss_jpy": 0.0,
            "consecutive_loss_races": 0,
        },
        ticket_index=60,
        fallback_tickets=30,
    )
    drift = next(item for item in items if item["id"] == "hit_z_drift_recovery")
    assert drift["current"] is None
    assert drift["eligible"] is False
    assert drift["met"] is False
    assert drift["status"] == "insufficient_observation"


def test_partial_recovery_does_not_enter_recovery_pending() -> None:
    """復帰条件の一部のみ充足では RECOVERY_PENDING にならない."""
    timeline: list[dict[str, object]] = [_ticket(i) for i in range(1, 60)]
    timeline.append(_ticket(60, extra=_FIRE_METRICS))
    timeline.append(_ticket(61))

    result = replay_monitor_only_state_machine(timeline)
    assert result.current_state == "DEFENSIVE"
    assert result.recovery_pending_since is None


def test_all_triggers_gate_blocks_recovery_pending() -> None:
    """all_triggers_below_fire_threshold=false では RECOVERY_PENDING にならない."""
    timeline: list[dict[str, object]] = [_ticket(i) for i in range(1, 60)]
    timeline.append(_ticket(60, extra=_FIRE_METRICS))
    for i in range(61, 91):
        timeline.append(_ticket(i, extra=_FIRE_METRICS))

    result = replay_monitor_only_state_machine(timeline)
    assert result.current_state in {"DEFENSIVE", "DEEP"}
    assert result.recovery_pending_since is None


def test_trigger_values_preserve_null_not_zero() -> None:
    """欠測値が 0.0 に変換されない."""
    timeline: list[dict[str, object]] = [
        {
            "ticket_index": 60,
            "race_key": "race-60",
            "hit_z_50": None,
            "rolling_roi_50": 0.62,
            "rolling_dd_100": -0.05,
            "daily_loss_jpy": -37704.761404856385,
            "consecutive_loss_races": 0,
            "hit_z_drift_proxy": None,
        }
    ]
    result = replay_monitor_only_state_machine(timeline)
    assert result.trigger_values["hit_z_50"] is None
    assert result.trigger_values["hit_z_drift_proxy"] is None
    assert result.trigger_values["daily_loss_jpy"] == -37705


def test_round_jpy_uses_integer() -> None:
    """金額は整数円に丸める."""
    assert round_jpy(-37704.761404856385) == -37705
    assert optional_metric_float(None) is None


def test_all_recovery_conditions_met_requires_every_item() -> None:
    """全復帰条件が met かつ eligible でのみ True."""
    partial: list[dict[str, object]] = [
        {"eligible": True, "met": True},
        {"eligible": False, "met": False},
    ]
    assert all_recovery_conditions_met(partial) is False


def test_filter_pass_rate_null_when_zero_denominator() -> None:
    """分母 0 の filter_pass_rate は null である."""
    assert _filter_pass_rate(before=0, after=0) is None
    summary = compute_shadow_comparison_summary(standard_bets=pd.DataFrame(), replay=_empty_replay())
    diag = ShadowFilterDiagnostics.model_validate(summary.get("shadow_filter_diagnostics"))
    assert diag.def_s2_wide_exclude.filter_pass_rate is None


def test_empty_window_returns_unavailable_null_profit() -> None:
    """空窓は available=false と profit_jpy=null を返す."""
    summary = compute_shadow_comparison_summary(standard_bets=pd.DataFrame(), replay=_empty_replay())
    assert summary.get("actual_jpy") is None
    assert summary.get("standard_continue_jpy") is None
    diag = ShadowFilterDiagnostics.model_validate(summary.get("shadow_filter_diagnostics"))
    assert diag.standard.available is False
    assert diag.standard.profit_jpy is None
    assert diag.standard.unavailable_reason == "no_tickets_in_window"
    check_raw = summary.get("acceptance_self_check")
    assert isinstance(check_raw, dict)
    check = cast(dict[str, object], check_raw)
    assert check.get("acceptance_evidence_valid") is False


def test_non_empty_shadow_filter_diagnostics_has_before_after_counts() -> None:
    """非ゼロ窓では before/after 件数を返す."""
    replay = RuntimeReplayResult(
        current_state="DEEP",
        previous_state="DEFENSIVE",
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
        episode_start_ticket=1,
    )
    summary = compute_shadow_comparison_summary(standard_bets=_sample_bets_df(), replay=replay)
    diag = ShadowFilterDiagnostics.model_validate(summary.get("shadow_filter_diagnostics"))
    assert diag.standard.n_tickets == 2
    assert diag.def_s2_wide_exclude.n_tickets_before_filter == 2
    assert diag.def_s2_wide_exclude.n_tickets_after_filter == 1


def test_s2_filter_applied_flag_true_on_non_empty_window() -> None:
    """非ゼロ窓では s2 フィルタ適用フラグが true である."""
    replay = RuntimeReplayResult(
        current_state="DEEP",
        previous_state="DEFENSIVE",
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
        episode_start_ticket=1,
    )
    summary = compute_shadow_comparison_summary(standard_bets=_sample_bets_df(), replay=replay)
    diag = ShadowFilterDiagnostics.model_validate(summary.get("shadow_filter_diagnostics"))
    assert diag.def_s2_wide_exclude.filter_applied is True
    diag = ShadowFilterDiagnostics.model_validate(summary.get("shadow_filter_diagnostics"))
    check = build_acceptance_self_check(
        diag.model_dump(),
        hit_z_gauge={"eligible": True, "reason_if_ineligible": None},
    )
    assert check.get("ticket_type_diagnostics_present") is True


def test_gauge_missing_required_inputs_when_actual_hit_absent() -> None:
    """actual_hit 欠損時は missing_required_inputs である. predicted_probability は不要."""
    bets = pd.DataFrame(
        [
            {
                "race_id": f"r{i}",
                "bet_type": "win",
                "odds": 5.0,
                "bet_amount": 1000,
                "profit": -100,
                "race_date": "2026-01-01",
            }
            for i in range(60)
        ]
    )
    metrics: dict[str, object] = {**_CLEAR_METRICS, "hit_z_50": None, "hit_z_drift_proxy": None}
    gauges = build_trigger_distance_gauges(
        ticket_index=60,
        metrics=metrics,
        cooldown_until={},
        standard_bets=bets,
    )
    hit_z = next(g for g in gauges if g["trigger_id"] == "rolling_50_hit_z")
    assert hit_z["reason_if_ineligible"] == "missing_required_inputs"
    assert hit_z["missing_input_fields"] == ["actual_hit"]
    hit_z_required = hit_z.get("required_input_fields")
    assert isinstance(hit_z_required, list)
    assert "predicted_probability" not in hit_z_required


def test_gauge_value_and_distance_null_when_metric_missing() -> None:
    """メトリクス欠測時は value と distance_pct が null である."""
    bets = pd.DataFrame(
        [
            {
                "race_id": f"r{i}",
                "bet_type": "win",
                "odds": 5.0,
                "bet_amount": 1000,
                "profit": -100,
                "race_date": "2026-01-01",
                "is_hit": 0,
            }
            for i in range(60)
        ]
    )
    metrics: dict[str, object] = {**_CLEAR_METRICS, "hit_z_50": None}
    gauges = build_trigger_distance_gauges(
        ticket_index=60,
        metrics=metrics,
        cooldown_until={},
        standard_bets=bets,
    )
    hit_z = next(g for g in gauges if g["trigger_id"] == "rolling_50_hit_z")
    assert hit_z["value"] is None
    assert hit_z["distance_pct"] is None
    assert hit_z["value"] != 0.0


def test_hit_z_uses_fixed_baseline_rate_not_predicted_probability() -> None:
    """hit-z は固定基準率と actual_hit のみで算出する."""
    hits = [1.0] * 50
    z = rolling_hit_z(hits, end_exclusive=50, window=50, baseline_hit_rate=BASELINE_HIT_RATE_V2)
    assert z is not None
    observed = 1.0
    expected = BASELINE_HIT_RATE_V2
    variance = expected * (1.0 - expected) / 50
    import math

    manual = (observed - expected) / math.sqrt(variance)
    assert z == pytest.approx(manual)


def test_hit_z_required_fields_exclude_predicted_probability() -> None:
    """hit-z 必須入力に predicted_probability は含まれない."""
    audit = build_hit_z_formula_audit()
    assert audit["uses_predicted_probability"] is False
    assert audit["formula_matches_registered_spec"] is True
    required_fields = audit["required_input_fields"]
    assert isinstance(required_fields, list)
    assert "predicted_probability" not in required_fields
    assert isinstance(required_fields, list)
    assert required_fields == ["actual_hit"]


def test_hit_z_drift_proxy_depends_on_hit_z_not_predicted_probability() -> None:
    """drift proxy の必須入力は hit-z と整合する."""
    bets = pd.DataFrame(
        [
            {
                "race_id": f"r{i}",
                "bet_type": "win",
                "odds": 5.0,
                "bet_amount": 1000,
                "profit": -100,
                "race_date": "2026-01-01",
                "is_hit": 0,
            }
            for i in range(60)
        ]
    )
    timeline = build_timeline_from_bets(bets)
    metrics = timeline[-1]
    gauges = build_trigger_distance_gauges(
        ticket_index=60,
        metrics=metrics,
        cooldown_until={},
        standard_bets=bets,
    )
    drift = next(g for g in gauges if g["trigger_id"] == "hit_z_drift_proxy")
    assert drift["uses_predicted_probability"] is False
    drift_required = drift["required_input_fields"]
    assert isinstance(drift_required, list)
    assert drift_required == ["actual_hit"]
    assert "predicted_probability" not in drift_required


def test_hit_z_runtime_eligible_with_actual_hit_and_baseline_rate() -> None:
    """actual_hit と基準率があれば hit-z は eligible になる."""
    bets = pd.DataFrame(
        [
            {
                "race_id": f"r{i}",
                "bet_type": "win",
                "odds": 5.0,
                "bet_amount": 1000,
                "profit": -100,
                "race_date": "2026-01-01",
                "is_hit": 1 if i % 10 == 0 else 0,
            }
            for i in range(60)
        ]
    )
    timeline = build_timeline_from_bets(bets)
    metrics = timeline[-1]
    sample = build_hit_z_runtime_sample(
        ticket_index=60,
        metrics=metrics,
        standard_bets=bets,
        cooldown_until={},
    )
    assert sample["eligible"] is True
    assert sample["reason_if_ineligible"] is None
    assert sample["value"] is not None
    assert sample["distance_pct"] is not None
    assert sample["uses_predicted_probability"] is False
    assert sample["baseline_hit_rate"] == BASELINE_HIT_RATE_V2


def _s2_synthetic_bets() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "race_id": "r1",
                "bet_type": "wide",
                "odds": 3.5,
                "ev_adj": 1.30,
                "bet_amount": 100,
                "profit": 0,
                "race_date": "2026-01-01",
                "is_hit": 0,
            },
            {
                "race_id": "r2",
                "bet_type": "umaren",
                "odds": 5.0,
                "ev_adj": 1.05,
                "bet_amount": 100,
                "profit": 0,
                "race_date": "2026-01-01",
                "is_hit": 0,
            },
            {
                "race_id": "r3",
                "bet_type": "umaren",
                "odds": 6.0,
                "ev_adj": 1.40,
                "bet_amount": 100,
                "profit": 500,
                "race_date": "2026-01-01",
                "is_hit": 1,
            },
        ]
    )


def test_s2_filter_excludes_wide_tickets() -> None:
    """s2 はワイド低オッズ券を除外する."""
    work = _prepare_ticket_timeline(_s2_synthetic_bets())
    diag = _compute_s2_filter_diagnostic(work)
    assert diag["excluded_by_ticket_type"] == 1


def test_s2_filter_excludes_low_ev_tickets() -> None:
    """s2 は低 EV 券を除外する."""
    work = _prepare_ticket_timeline(_s2_synthetic_bets())
    diag = _compute_s2_filter_diagnostic(work)
    assert diag["excluded_by_ev_threshold"] == 1


def test_s2_filter_reports_ticket_type_diagnostics() -> None:
    """標準窓に券種構成診断が含まれる."""
    replay = RuntimeReplayResult(
        current_state="DEEP",
        previous_state="DEFENSIVE",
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
        episode_start_ticket=1,
    )
    summary = compute_shadow_comparison_summary(standard_bets=_sample_bets_df(), replay=replay)
    diag = ShadowFilterDiagnostics.model_validate(summary.get("shadow_filter_diagnostics"))
    assert isinstance(diag.standard.n_by_ticket_type, dict)
    assert diag.standard.missing_ticket_type_count == 0


def test_s2_filter_pass_rate_non_null_when_denominator_positive() -> None:
    """分母が正のとき filter_pass_rate は非 null."""
    work = _prepare_ticket_timeline(_s2_synthetic_bets())
    diag = _compute_s2_filter_diagnostic(work)
    assert diag["filter_pass_rate"] == pytest.approx(1 / 3)


def test_s2_filter_pass_rate_null_when_denominator_zero() -> None:
    """空窓の s2 filter_pass_rate は null."""
    diag = _compute_s2_filter_diagnostic(pd.DataFrame())
    assert diag["filter_pass_rate"] is None


def test_s2_synthetic_verification_passes() -> None:
    """合成検証で s2 の除外行動が固定される."""
    assert verify_s2_filter_action_synthetic() is True
    assert is_s2_filter_action_verified() is True


def _c1_synthetic_bets() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "race_id": f"r{i}",
                "bet_type": "win",
                "odds": 5.0,
                "ev_adj": 1.20,
                "bet_amount": 4000,
                "profit": -4000 if i % 2 else 2000,
                "race_date": "2026-01-01",
                "is_hit": 0 if i % 2 else 1,
            }
            for i in range(1, 5)
        ]
    )


def test_c1_half_budget_reduces_total_stake() -> None:
    """c1 は stake を削減する."""
    work = _prepare_ticket_timeline(_c1_synthetic_bets())
    diag = _compute_c1_filter_diagnostic(work)
    assert (as_int(diag.get("stake_after_filter_jpy")) or 0) < (as_int(diag.get("stake_before_filter_jpy")) or 0)


def test_c1_half_budget_reports_budget_cap_applied() -> None:
    """c1 診断に budget_cap_applied が出る."""
    work = _prepare_ticket_timeline(_c1_synthetic_bets())
    diag = _compute_c1_filter_diagnostic(work)
    assert diag["budget_cap_applied"] is True


def test_c1_half_budget_reports_race_and_ticket_counts() -> None:
    """c1 診断にレース数とチケット数が出る."""
    work = _prepare_ticket_timeline(_c1_synthetic_bets())
    diag = _compute_c1_filter_diagnostic(work)
    assert diag["n_races_before"] == 4
    assert diag["n_races_after"] == 4
    assert diag["n_tickets_before_filter"] == 4


def test_c1_half_budget_does_not_silently_copy_standard() -> None:
    """c1 は標準 stake をそのままコピーしない."""
    replay = RuntimeReplayResult(
        current_state="DEEP",
        previous_state="DEFENSIVE",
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
        episode_start_ticket=1,
    )
    bets = _c1_synthetic_bets()
    summary = compute_shadow_comparison_summary(standard_bets=bets, replay=replay)
    diag = ShadowFilterDiagnostics.model_validate(summary.get("shadow_filter_diagnostics"))
    assert diag.def_c1_half_budget.stake_after_filter_jpy < diag.standard.stake_jpy


def test_c1_synthetic_verification_passes() -> None:
    """合成検証で c1 の stake 削減が固定される."""
    assert verify_c1_filter_action_synthetic() is True
    assert is_c1_filter_action_verified() is True


def test_shadow_accounting_basis_present() -> None:
    """シャドウ比較に会計基盤メタデータが含まれる."""
    basis = build_shadow_accounting_basis()
    assert basis.get("mode") == "scaled_fractional"
    assert basis.get("is_production_stake_ledger_equivalent") is False
    assert basis.get("jra_ticket_unit_compliant") is False
    summary = compute_shadow_comparison_summary(standard_bets=pd.DataFrame(), replay=_empty_replay())
    assert summary.get("shadow_accounting_basis") is not None
