from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import pytest


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        msg = f"failed to load module: {path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_build_report_flags_streak_and_bad_action() -> None:
    module = _load_module(
        "check_weekly_operation_status_for_test_bad",
        Path("scripts/check_weekly_operation_status.py"),
    )
    config = module.CheckConfig(
        min_bets_ratio=0.5,
        max_no_bet_rate_increase=0.10,
        max_cf_drift_rate=0.12,
        allowed_cf_drift_statuses=("ok", "warn"),
        max_psi=0.20,
        max_ece=0.08,
        max_brier_increase=0.03,
        lookback_weeks=4,
        allowed_actions=("continue", "shrink"),
    )
    target = {
        "week_label": "2026w12",
        "operation_recommendation": {"action": "stop", "reason": "rollback_guardrail_streak"},
        "rollback_reason": "rollback_guardrail_streak",
        "guardrail_reasons": "daily_stop_consecutive_losses",
        "n_bets": 10,
        "no_bet_rate": 0.40,
        "cf_drift_rate": 0.20,
        "cf_drift_status": "stop",
    }
    prev = [
        {"week_label": "2026w08", "n_bets": 40, "no_bet_rate": 0.05},
        {"week_label": "2026w09", "n_bets": 42, "no_bet_rate": 0.06},
        {"week_label": "2026w10", "n_bets": 38, "no_bet_rate": 0.07},
        {"week_label": "2026w11", "n_bets": 44, "no_bet_rate": 0.06},
    ]
    report = module._build_report(target=target, previous_entries=prev, config=config)

    assert report["overall_ok"] is False
    checks = {str(x["check"]): bool(x["ok"]) for x in report["findings"]}
    assert checks["recommended_action_allowed"] is False
    assert checks["cf_drift_rate_not_exceeded"] is False
    assert checks["cf_drift_status_allowed"] is False
    assert checks["rollback_not_streak"] is False
    assert checks["n_bets_not_too_low"] is False
    assert checks["no_bet_rate_not_worsened"] is False


def test_build_report_passes_on_shrink_warn_with_stable_metrics() -> None:
    module = _load_module(
        "check_weekly_operation_status_for_test_ok",
        Path("scripts/check_weekly_operation_status.py"),
    )
    config = module.CheckConfig(
        min_bets_ratio=0.5,
        max_no_bet_rate_increase=0.10,
        max_cf_drift_rate=0.12,
        allowed_cf_drift_statuses=("ok", "warn"),
        max_psi=0.20,
        max_ece=0.08,
        max_brier_increase=0.03,
        lookback_weeks=4,
        allowed_actions=("continue", "shrink"),
    )
    target = {
        "week_label": "2026w13",
        "operation_recommendation": {"action": "shrink", "reason": "rollback_roi_streak_warn"},
        "rollback_reason": "rollback_roi_streak_warn",
        "guardrail_reasons": "daily_stop_consecutive_losses",
        "n_bets": 32,
        "no_bet_rate": 0.08,
        "cf_drift_rate": 0.05,
        "cf_drift_status": "warn",
    }
    prev = [
        {"week_label": "2026w09", "n_bets": 40, "no_bet_rate": 0.06},
        {"week_label": "2026w10", "n_bets": 36, "no_bet_rate": 0.07},
        {"week_label": "2026w11", "n_bets": 34, "no_bet_rate": 0.07},
        {"week_label": "2026w12", "n_bets": 35, "no_bet_rate": 0.09},
    ]
    report = module._build_report(target=target, previous_entries=prev, config=config)

    assert report["overall_ok"] is True
    checks = {str(x["check"]): bool(x["ok"]) for x in report["findings"]}
    assert checks["recommended_action_allowed"] is True
    assert checks["cf_drift_rate_not_exceeded"] is True
    assert checks["cf_drift_status_allowed"] is True
    assert checks["rollback_not_streak"] is True
    assert checks["n_bets_not_too_low"] is True
    assert checks["no_bet_rate_not_worsened"] is True


def test_json_safe_sanitize_replaces_nan() -> None:
    module = _load_module(
        "check_weekly_operation_status_for_test_sanitize",
        Path("scripts/check_weekly_operation_status.py"),
    )
    out = module._json_safe_sanitize({"x": float("nan"), "y": [1.0, math.inf]})
    assert out == {"x": None, "y": [1.0, None]}


def test_parse_args_no_fail_on_check(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _load_module(
        "check_weekly_operation_status_for_test_parse",
        Path("scripts/check_weekly_operation_status.py"),
    )
    monkeypatch.setattr(sys, "argv", ["check_weekly_operation_status.py", "--no-fail-on-check"])
    args = module._parse_args()
    assert args.no_fail_on_check is True


def test_build_report_flags_drift_monitoring_degradation() -> None:
    module = _load_module(
        "check_weekly_operation_status_for_test_drift_monitoring",
        Path("scripts/check_weekly_operation_status.py"),
    )
    config = module.CheckConfig(
        min_bets_ratio=0.5,
        max_no_bet_rate_increase=0.10,
        max_cf_drift_rate=0.12,
        allowed_cf_drift_statuses=("ok", "warn"),
        max_psi=0.20,
        max_ece=0.08,
        max_brier_increase=0.03,
        lookback_weeks=4,
        allowed_actions=("continue", "shrink"),
    )
    target = {
        "week_label": "2026w13",
        "operation_recommendation": {"action": "continue", "reason": "cf_drift_status_ok"},
        "rollback_reason": "rollback_status_ok",
        "guardrail_reasons": "",
        "n_bets": 30,
        "no_bet_rate": 0.05,
        "cf_drift_rate": 0.05,
        "cf_drift_status": "ok",
        "drift_monitoring": {"psi": 0.25, "ece": 0.09, "brier_score": 0.20},
    }
    prev = [
        {"week_label": "2026w09", "n_bets": 35, "no_bet_rate": 0.06, "drift_monitoring": {"brier_score": 0.14}},
        {"week_label": "2026w10", "n_bets": 34, "no_bet_rate": 0.06, "drift_monitoring": {"brier_score": 0.15}},
        {"week_label": "2026w11", "n_bets": 36, "no_bet_rate": 0.05, "drift_monitoring": {"brier_score": 0.15}},
        {"week_label": "2026w12", "n_bets": 33, "no_bet_rate": 0.06, "drift_monitoring": {"brier_score": 0.16}},
    ]
    report = module._build_report(target=target, previous_entries=prev, config=config)
    assert report["overall_ok"] is False
    checks = {str(x["check"]): bool(x["ok"]) for x in report["findings"]}
    assert checks["drift_psi_not_exceeded"] is False
    assert checks["drift_ece_not_exceeded"] is False
    assert checks["drift_brier_not_worsened"] is False
