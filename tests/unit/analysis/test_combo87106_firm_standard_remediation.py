"""COMBO firm_bounded + 標準 remediation trial の単体テスト."""

from __future__ import annotations

from vanguard.analysis.combo87106_firm_standard_remediation import (
    APPROACH,
    _preset_metrics_from_bt,
)


def test_preset_metrics_from_bt_missing_preset() -> None:
    """preset が無い artifact では n_bets=0 を返すこと."""
    from pathlib import Path

    path = Path("artifacts/monitoring/p1_unreflected_impl_closure_runs/baseline_pro_quint_bt.json")
    if not path.is_file():
        return
    metrics = _preset_metrics_from_bt(path, "nonexistent_preset")
    assert metrics["n_bets"] == 0


def test_approach_constant() -> None:
    """approach 定数が設定されていること."""
    assert APPROACH == "combo87106_firm_standard_remediation_trial"
