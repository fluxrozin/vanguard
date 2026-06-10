"""Phase T U4 標準失敗解剖 追加分解のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.phase_t_u4_standard_failure_followup import (
    build_focus_month_verdict,
    build_monthly_expected_vs_actual,
)


def test_monthly_expected_vs_actual_z_score_underperformance() -> None:
    tickets = pd.DataFrame(
        {
            "race_date": ["2025-10-05"] * 20,
            "predicted_probability": [0.2] * 20,
            "is_hit": [0] * 20,
        }
    )
    rows = build_monthly_expected_vs_actual(tickets)
    assert len(rows) == 1
    row = rows[0]
    assert abs(as_float(row["expected_hits"]) - 4.0) < 1e-9
    assert row["actual_hits"] == 0
    assert row["z_score"] is not None
    assert as_float(row["z_score"]) < -2.0
    assert row["calibration_alert"] is True


def test_focus_month_verdict_flags_strong_alert() -> None:
    monthly = [
        {
            "month": "2025-10",
            "is_focus_month": True,
            "calibration_alert": True,
            "calibration_alert_strong": True,
            "z_score": -3.5,
        }
    ]
    verdict = build_focus_month_verdict(monthly)
    assert verdict["calibration_alert_strong_months"] == ["2025-10"]
