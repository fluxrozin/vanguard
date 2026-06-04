"""Phase Q6 G-Q6 判定の単体テスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.phase_q6_holdout_gate import evaluate_g_q6


def _holdout_artifact(*, roi: float) -> dict[str, object]:
    return {
        "longterm": {
            "presets": [
                {"key": "standard", "roi": roi},
                {"key": "conservative", "roi": roi},
            ]
        }
    }


def test_g_q6_pass_when_all_checks_ok() -> None:
    monthly = [
        {"preset_key": "standard", "month": "2026-01", "roi": 1.05, "roi_pct": 105.0},
        {"preset_key": "standard", "month": "2026-02", "roi": 0.95, "roi_pct": 95.0},
    ]
    capital = [{"key": "standard", "constrained": {"bankrupt": False}}]
    q5 = {"g_q6_precheck_no_bankruptcy": True}
    bias = {"deflated_sharpe_ratio": 0.8, "pbo_warning": False, "pbo_cscv": 0.2}
    result = evaluate_g_q6(
        holdout_artifact=_holdout_artifact(roi=1.02),
        monthly_roi=cast(list[dict[str, object]], monthly),
        holdout_capital=cast(list[dict[str, object]], capital),
        q5_summary=cast(dict[str, object], q5),
        selection_bias=cast(dict[str, object], bias),
    )
    assert result["verdict"] == "PASS"
    assert result["proceed"] is True


def test_g_q6_ng_when_roi_below_threshold() -> None:
    result = evaluate_g_q6(
        holdout_artifact=_holdout_artifact(roi=0.85),
        monthly_roi=[{"preset_key": "standard", "month": "2026-01", "roi": 0.85, "roi_pct": 85.0}],
        holdout_capital=[{"key": "standard", "constrained": {"bankrupt": False}}],
        q5_summary={"g_q6_precheck_no_bankruptcy": True},
        selection_bias={"deflated_sharpe_ratio": 0.9, "pbo_warning": False},
    )
    assert result["verdict"] == "NG"
    assert result["proceed"] is False


def test_g_q6_ng_when_q5_bankruptcy() -> None:
    result = evaluate_g_q6(
        holdout_artifact=_holdout_artifact(roi=1.10),
        monthly_roi=[{"preset_key": "standard", "month": "2026-01", "roi": 1.10, "roi_pct": 110.0}],
        holdout_capital=[{"key": "standard", "constrained": {"bankrupt": False}}],
        q5_summary={"g_q6_precheck_no_bankruptcy": False},
        selection_bias={"deflated_sharpe_ratio": 0.9, "pbo_warning": False},
    )
    assert result["verdict"] == "NG"
