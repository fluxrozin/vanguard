"""§G-4 / B-2: adoption_gate 境界値固定 (06 EV · 09 §G)."""

from __future__ import annotations

from vanguard.analysis.doctrine_gate1_forward import adoption_gate_pass
from vanguard.analysis.doctrine_layer_a_config import (
    ADOPTION_GATE_MAX_DRAWDOWN_COMPOSITE_MIN,
    ADOPTION_GATE_MAX_DRAWDOWN_MIN,
    ADOPTION_GATE_N_BETS_MIN,
    ADOPTION_GATE_P20_WEEKLY_BETS_MIN,
    ADOPTION_GATE_ROI_MIN,
)


def test_adoption_gate_passes_at_roi_exactly_one() -> None:
    summary = {"roi_proxy_corrected": ADOPTION_GATE_ROI_MIN, "max_drawdown": 0.0, "n_bets": 200}
    assert adoption_gate_pass(summary, composite_portfolio=False)


def test_adoption_gate_fails_when_roi_below_one() -> None:
    summary = {"roi_proxy_corrected": ADOPTION_GATE_ROI_MIN - 0.001, "max_drawdown": 0.0, "n_bets": 200}
    assert not adoption_gate_pass(summary, composite_portfolio=False)


def test_adoption_gate_passes_at_drawdown_exactly_minus_020_single() -> None:
    summary = {
        "roi_proxy_corrected": 1.05,
        "max_drawdown": ADOPTION_GATE_MAX_DRAWDOWN_MIN,
        "n_bets": 200,
    }
    assert adoption_gate_pass(summary, composite_portfolio=False)


def test_adoption_gate_passes_at_drawdown_exactly_minus_030_composite() -> None:
    summary = {
        "roi_proxy_corrected": 1.05,
        "max_drawdown": ADOPTION_GATE_MAX_DRAWDOWN_COMPOSITE_MIN,
        "n_bets": 200,
    }
    assert adoption_gate_pass(summary, composite_portfolio=True)


def test_adoption_gate_passes_at_n_bets_exactly_150() -> None:
    summary = {
        "roi_proxy_corrected": 1.05,
        "max_drawdown": -0.01,
        "n_bets": ADOPTION_GATE_N_BETS_MIN,
    }
    assert adoption_gate_pass(summary, composite_portfolio=False)


def test_adoption_gate_fails_when_n_bets_below_150() -> None:
    summary = {
        "roi_proxy_corrected": 1.05,
        "max_drawdown": -0.01,
        "n_bets": ADOPTION_GATE_N_BETS_MIN - 1,
    }
    assert not adoption_gate_pass(summary, composite_portfolio=False)


def test_adoption_gate_passes_when_p20_missing_fail_open() -> None:
    summary = {"roi_proxy_corrected": 1.05, "max_drawdown": -0.01, "n_bets": 200}
    assert adoption_gate_pass(summary, composite_portfolio=False, p20_weekly_bets=None)


def test_adoption_gate_passes_at_p20_exactly_2() -> None:
    summary = {"roi_proxy_corrected": 1.05, "max_drawdown": -0.01, "n_bets": 200}
    assert adoption_gate_pass(
        summary,
        composite_portfolio=False,
        p20_weekly_bets=ADOPTION_GATE_P20_WEEKLY_BETS_MIN,
    )


def test_adoption_gate_fails_when_p20_below_2() -> None:
    summary = {"roi_proxy_corrected": 1.05, "max_drawdown": -0.01, "n_bets": 200}
    assert not adoption_gate_pass(
        summary,
        composite_portfolio=False,
        p20_weekly_bets=ADOPTION_GATE_P20_WEEKLY_BETS_MIN - 0.1,
    )
