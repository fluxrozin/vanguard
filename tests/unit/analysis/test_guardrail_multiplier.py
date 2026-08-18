"""guardrail_multiplier の単体テスト."""

from __future__ import annotations

from vanguard.analysis.guardrail_multiplier import (
    DEFAULT_SHRINK_MULTIPLIER,
    apply_combined_guardrail_multiplier,
    apply_runtime_bet_size_override,
    build_weekly_portfolio_health_audit_context,
    combine_guardrail_multipliers,
    resolve_guardrail_multiplier_from_auto_halt_status,
    resolve_guardrail_multiplier_from_operation_recommendation,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams


def test_operation_recommendation_shrink() -> None:
    mult = resolve_guardrail_multiplier_from_operation_recommendation(
        {"action": "shrink", "recommended_bet_size_scale": 0.5}
    )
    assert mult == 0.5


def test_operation_recommendation_stop() -> None:
    mult = resolve_guardrail_multiplier_from_operation_recommendation({"action": "stop"})
    assert mult == 0.0


def test_auto_halt_warn_shrink() -> None:
    mult = resolve_guardrail_multiplier_from_auto_halt_status(status="warn")
    assert mult == DEFAULT_SHRINK_MULTIPLIER


def test_combine_takes_minimum() -> None:
    assert combine_guardrail_multipliers(1.0, 0.5, 0.8) == 0.5


def test_apply_combined_sets_halt_on_zero() -> None:
    params = PortfolioParams()
    updated = apply_combined_guardrail_multiplier(
        params,
        operation_recommendation={"action": "stop"},
    )
    assert updated.guardrail_multiplier == 0.0
    assert updated.staking_mode == "halt"


def test_apply_runtime_bet_size_override_skips_weekly_signals() -> None:
    params = PortfolioParams()
    updated = apply_runtime_bet_size_override(params)
    assert updated.guardrail_multiplier == 1.0
    assert updated.staking_mode != "halt"


def test_apply_runtime_bet_size_override_applies_runtime_scale() -> None:
    params = PortfolioParams()
    updated = apply_runtime_bet_size_override(
        params,
        runtime_effective={"temporary_bet_size_scale": 0.5},
    )
    assert updated.guardrail_multiplier == 0.5


def test_apply_runtime_bet_size_override_ignores_weekly_stop() -> None:
    params = PortfolioParams()
    updated = apply_runtime_bet_size_override(
        params,
        runtime_effective={"temporary_bet_size_scale": 1.0},
    )
    assert updated.guardrail_multiplier == 1.0


def test_health_audit_ignores_prior_stop_latch() -> None:
    """前週 stop でも監査 params は乗数 1.0 のまま (自己ラッチ防止)."""
    params = PortfolioParams(staking_mode="fixed", guardrail_multiplier=1.0)
    audit_params, meta = build_weekly_portfolio_health_audit_context(
        params,
        operation_recommendation={"action": "stop", "recommended_bet_size_scale": 0.0},
        auto_halt_status="halt",
        runtime_effective={"temporary_bet_size_scale": 0.0},
    )
    assert audit_params is params
    assert audit_params.guardrail_multiplier == 1.0
    assert audit_params.staking_mode == "fixed"
    assert meta["health_audit_applies_weekly_guardrail"] is False
    assert meta["health_audit_guardrail_multiplier"] == 1.0
    assert meta["monitoring_would_apply_multiplier"] == 0.0
    assert meta["would_halt_if_applied_to_audit"] is True
    assert meta["latch_prevention"] is True
    assert meta["prior_operation_recommendation_action"] == "stop"


def test_health_audit_monitoring_records_shrink_would_apply() -> None:
    """shrink は監視 would-apply に残し、監査 params には載せない."""
    params = PortfolioParams()
    audit_params, meta = build_weekly_portfolio_health_audit_context(
        params,
        operation_recommendation={"action": "shrink", "recommended_bet_size_scale": 0.5},
        auto_halt_status="active",
    )
    assert audit_params.guardrail_multiplier == 1.0
    assert meta["monitoring_would_apply_multiplier"] == 0.5
    assert meta["would_halt_if_applied_to_audit"] is False
