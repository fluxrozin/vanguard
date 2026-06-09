"""Phase Q4 G-Q4 構造ゲート判定の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_q4_preset_selector import evaluate_g_q4


def _minimal_bt_artifact(
    *,
    std_dd: float = -1.0,
    con_dd: float = -0.9,
    con_purchase: float = 0.35,
    div_roi: float = 0.85,
    div_skip_rec: float = 80.0,
    overlap: float = 0.40,
) -> dict[str, object]:
    return {
        "longterm": {
            "presets": [
                {"key": "standard", "max_drawdown": std_dd, "roi": 0.95},
                {"key": "conservative", "max_drawdown": con_dd, "purchase_rate": con_purchase, "roi": 0.88},
                {"key": "diversified", "roi": div_roi},
                {"key": "aggressive", "roi": 0.86},
            ],
        },
        "skip_metrics": {
            "diversified": {
                "virtual_skipped_executable": {"recovery_rate_pct": div_skip_rec},
            },
        },
        "guide_comparison_stats": {
            "pairwise": [
                {
                    "a": "conservative",
                    "b": "aggressive",
                    "bet_overlap": {"overlap_pct_of_a": overlap},
                },
            ],
        },
    }


def test_evaluate_g_q4_pass() -> None:
    result = evaluate_g_q4(bt_artifact=_minimal_bt_artifact())
    assert result["verdict"] == "PASS"
    checks = as_dict(result.get("checks"))
    assert checks.get("conservative_max_dd_lte_standard") is True
    assert checks.get("diversify_skip_recovery_lt_purchase") is True
    assert checks.get("aggressive_vs_conservative_overlap_lt_50pct") is True


def test_evaluate_g_q4_diversify_sealed_waiver(monkeypatch: pytest.MonkeyPatch) -> None:
    """分散封印時は見送り逆転でも diversify チェック PASS."""
    monkeypatch.setattr(
        "vanguard.analysis.phase_q4_preset_selector.is_tactic_sealed_for_q4",
        lambda _: True,
    )
    result = evaluate_g_q4(
        bt_artifact=_minimal_bt_artifact(div_skip_rec=95.0, div_roi=0.80),
    )
    sub = as_dict(result.get("sub_verdicts"))
    checks = as_dict(result.get("checks"))
    assert sub.get("diversify") == "SEALED_WAIVER"
    assert checks.get("diversify_skip_recovery_lt_purchase") is True


def test_evaluate_g_q4_diversify_unsealed_skip_inversion_ng() -> None:
    """封印解除後は見送り逆転で NG_SKIP_INVERSION."""
    result = evaluate_g_q4(
        bt_artifact=_minimal_bt_artifact(div_skip_rec=95.0, div_roi=0.80),
    )
    sub = as_dict(result.get("sub_verdicts"))
    checks = as_dict(result.get("checks"))
    assert sub.get("diversify") == "NG_SKIP_INVERSION"
    assert checks.get("diversify_skip_recovery_lt_purchase") is False
    assert result["verdict"] == "NG"


def test_evaluate_g_q4_conservative_dd_ng() -> None:
    result = evaluate_g_q4(bt_artifact=_minimal_bt_artifact(con_dd=-2.5))
    checks = as_dict(result.get("checks"))
    assert result["verdict"] == "NG"
    assert checks.get("conservative_max_dd_lte_standard") is False


def test_evaluate_g_q4_overlap_ng() -> None:
    result = evaluate_g_q4(bt_artifact=_minimal_bt_artifact(overlap=0.75))
    checks = as_dict(result.get("checks"))
    assert result["verdict"] == "NG"
    assert checks.get("aggressive_vs_conservative_overlap_lt_50pct") is False
