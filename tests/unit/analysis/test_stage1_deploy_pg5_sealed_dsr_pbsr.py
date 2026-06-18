"""stage1_deploy_pg5_sealed_dsr_pbsr の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_deploy_pg5_sealed_dsr_pbsr import (
    assess_pg5_verdict,
    evaluate_sealed_window_row,
    format_pg5_command,
)


def _sample_purchased() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_date": ["2026-05-10", "2026-05-11", "2026-05-12"],
            "race_id": ["202605100101", "202605110101", "202605120101"],
            "bet_amount": [1000, 1000, 1000],
            "payout": [2000, 2000, 2000],
            "profit": [1000, 1000, 1000],
            "is_hit": [1, 0, 1],
        }
    )


def test_format_pg5_command_includes_task() -> None:
    """再現コマンドに task 名が含まれること."""
    cmd = format_pg5_command()
    assert "analysis:stage1-deploy-pg5-sealed-dsr-pbsr" in cmd


def test_format_pg5_hybrid_command() -> None:
    """ハイブリッド再現コマンドが正本 task を指すこと."""
    cmd = format_pg5_command(bundle_id="focus69_gate7d21_hybrid")
    assert cmd == "uv run task analysis:stage1-l4-pg5-hybrid-sealed-dsr-pbsr"


def test_evaluate_sealed_window_row_passes_on_profit() -> None:
    """ROI · 利益 · 購入数が閾値を満たせば PASS になること."""
    rows = []
    for day in range(10, 20):
        rows.append(
            {
                "race_date": f"2026-05-{day:02d}",
                "race_id": f"202605{day:02d}0101",
                "bet_amount": 1000,
                "payout": 2000,
                "profit": 1000,
                "is_hit": 1,
            }
        )
    frame = pd.DataFrame(rows)
    row = evaluate_sealed_window_row(
        frame,
        preset_key="standard",
        window_id="u4_sealed_test",
        start="2026-05-01",
        end="2026-06-07",
    )
    assert row["passes_sealed_gate"] is True
    assert row["n_bets"] == 10


def test_assess_pg5_verdict_fail_when_sealed_and_bias_fail() -> None:
    """封印窓 · DSR/PBSR が両方 FAIL なら verdict=FAIL になること."""
    sealed_rows = [
        {
            "window_id": "u4_sealed_test",
            "passes_sealed_gate": False,
        }
    ]
    bias_rows = [
        {
            "passes_dsr": False,
            "passes_pbo": False,
            "pbo_warning": True,
        }
    ]
    result = assess_pg5_verdict(sealed_rows, bias_rows)
    assert result["verdict"] == "FAIL"
    assert result["tier_upgrade_eligible"] is False
