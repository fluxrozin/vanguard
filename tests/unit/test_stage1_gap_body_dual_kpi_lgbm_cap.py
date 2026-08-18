"""二重 KPI ROI 判定の単体テスト."""

from __future__ import annotations

from vanguard.analysis.stage1_gap_body_dual_kpi_lgbm_cap import _roi_dual_verdict


def test_roi_dual_verdict_strict_pass() -> None:
    weeks = {
        "2026w30": {"primary": {"roi": 0.9}, "shadow": {"roi": 0.95}},
        "2026w31": {"primary": {"roi": 1.0}, "shadow": {"roi": 1.0}},
        "2026w32": {"primary": {"roi": 0.8}, "shadow": {"roi": 0.81}},
    }
    aggregate = {
        "primary": {"roi": 0.9},
        "shadow": {"roi": 0.92},
    }
    out = _roi_dual_verdict(weeks=weeks, aggregate=aggregate)
    assert out["strict_all_weeks_non_inferior"] is True
    assert out["roi_pass"] is True


def test_roi_dual_verdict_relaxed_pass() -> None:
    weeks = {
        "2026w30": {"primary": {"roi": 1.0}, "shadow": {"roi": 0.9}},
        "2026w31": {"primary": {"roi": 0.5}, "shadow": {"roi": 0.8}},
        "2026w32": {"primary": {"roi": 0.5}, "shadow": {"roi": 0.8}},
    }
    aggregate = {
        "primary": {"roi": 0.7},
        "shadow": {"roi": 0.75},
    }
    out = _roi_dual_verdict(weeks=weeks, aggregate=aggregate)
    assert out["strict_all_weeks_non_inferior"] is False
    assert out["relaxed_aggregate_and_le1_week_worse"] is True
    assert out["roi_pass"] is True


def test_roi_dual_verdict_fail_when_two_weeks_worse() -> None:
    weeks = {
        "2026w30": {"primary": {"roi": 1.0}, "shadow": {"roi": 0.9}},
        "2026w31": {"primary": {"roi": 1.0}, "shadow": {"roi": 0.9}},
        "2026w32": {"primary": {"roi": 0.5}, "shadow": {"roi": 0.8}},
    }
    aggregate = {
        "primary": {"roi": 0.7},
        "shadow": {"roi": 0.8},
    }
    out = _roi_dual_verdict(weeks=weeks, aggregate=aggregate)
    assert out["roi_pass"] is False
