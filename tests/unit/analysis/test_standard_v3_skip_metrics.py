"""Phase Q Q1: 見送り指標 (skip_metrics) の分離テスト."""

from __future__ import annotations

import pandas as pd
from dirty_equals import IsPartialDict

from vanguard.analysis.guide_backtest_metrics import summarize_skip_reason_roi
from vanguard.analysis.object_coercion import as_dict, as_float, as_int
from vanguard.analysis.standard_v3_audit_collect import (
    SKIP_PURCHASE_STATUS_BELOW_EV,
    SKIP_PURCHASE_STATUS_EXECUTABLE,
    filter_skipped_below_ev,
    filter_skipped_executable_not_selected,
)
from vanguard.analysis.standard_v3_backtest_review import _skip_metrics


def _sample_skipped_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "skip_reason": ["期待値不足", "期待値不足", "選抜未採用", "選抜未採用"],
            "purchase_status": [
                SKIP_PURCHASE_STATUS_BELOW_EV,
                SKIP_PURCHASE_STATUS_BELOW_EV,
                SKIP_PURCHASE_STATUS_EXECUTABLE,
                SKIP_PURCHASE_STATUS_EXECUTABLE,
            ],
            "bet_amount": [100, 200, 300, 400],
            "payout": [0, 150, 0, 800],
            "profit": [-100, -50, -300, 400],
            "is_hit": [0, 1, 0, 1],
        }
    )


def test_filter_skipped_splits_below_ev_and_executable() -> None:
    """below_ev と executable_not_selected が purchase_status で分離できること."""
    df = _sample_skipped_df()
    below = filter_skipped_below_ev(df)
    executable = filter_skipped_executable_not_selected(df)
    assert len(below) == 2
    assert len(executable) == 2
    assert set(below["purchase_status"]) == {SKIP_PURCHASE_STATUS_BELOW_EV}
    assert set(executable["purchase_status"]) == {SKIP_PURCHASE_STATUS_EXECUTABLE}


def test_skip_metrics_s04_uses_executable_not_selected_only() -> None:
    """S04 仮想回収が混在 skipped 全体ではなく executable_not_selected のみであること."""
    skipped = _sample_skipped_df()
    audit_counters = {
        "n_below_ev_threshold": 2,
        "n_executable_skipped": 2,
        "n_executable_not_selected": 2,
        "n_skipped_bets_total": 4,
    }
    block = _skip_metrics(
        n_bet_races=1,
        oof_race_count=2,
        skipped_df=skipped,
        audit_counters=audit_counters,
    )
    virt_exec = as_dict(block["virtual_skipped_executable"])
    assert as_int(virt_exec.get("n_bets")) == 2
    assert as_int(virt_exec.get("total_bet")) == 700
    assert as_int(virt_exec.get("total_return")) == 800
    assert as_float(virt_exec.get("recovery_rate_pct")) == 800 / 700 * 100.0

    virt_below = as_dict(block["virtual_skipped_below_ev"])
    assert as_int(virt_below.get("n_bets")) == 2
    assert as_int(virt_below.get("total_bet")) == 300
    assert as_float(virt_below.get("recovery_rate_pct")) == 150 / 300 * 100.0

    assert block == IsPartialDict(
        {
            "n_below_ev_threshold": 2,
            "n_executable_not_selected": 2,
            "n_executable_skipped_bets": 2,
            "n_skipped_bets_total": 4,
            "virtual_recovery_rate_pct": as_float(virt_exec.get("recovery_rate_pct")),
        }
    )


def test_skip_metrics_matches_by_skip_reason_executable_row() -> None:
    """S04 headline が S08 の選抜未採用行と一致すること."""
    skipped = _sample_skipped_df()
    block = _skip_metrics(
        n_bet_races=0,
        oof_race_count=1,
        skipped_df=skipped,
        audit_counters={"n_below_ev_threshold": 2, "n_executable_skipped": 2},
    )
    reasons = {str(r["skip_reason"]): as_dict(r) for r in summarize_skip_reason_roi(skipped)}
    virt_exec = as_dict(block["virtual_skipped_executable"])
    selected = as_dict(reasons["選抜未採用"])
    assert as_float(virt_exec.get("recovery_rate_pct")) == as_float(selected.get("recovery_rate_pct"))
    assert as_int(virt_exec.get("n_bets")) == as_int(selected.get("n_bets"))
