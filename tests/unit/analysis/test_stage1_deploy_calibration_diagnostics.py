"""stage1_deploy_calibration_diagnostics の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration import DEPLOY_CALIBRATED_COLUMN, apply_foldwise_deploy_calibration
from vanguard.analysis.stage1_deploy_calibration_diagnostics import (
    evaluate_ev_odds_band_bias,
    evaluate_period_calibration_drift,
    evaluate_recalibration_scenarios,
)


def _sample_frame(*, n_per_day: int = 30) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for day, date in enumerate(["2025-03-15", "2025-09-15", "2026-03-15"]):
        for i in range(n_per_day):
            target = 1 if i == 0 else 0
            raw = 0.6 if target else 0.08 + 0.01 * (i % 10)
            rows.append(
                {
                    "race_id": f"2025{day:02d}010101",
                    "horse_number": i + 1,
                    "race_date": date,
                    "fold_id": day,
                    DEPLOY_PROBA_COLUMN: raw,
                    "target_win": target,
                    "odds": 5.0 + i,
                    "win_payout": 500 if target else 0,
                }
            )
    return pd.DataFrame(rows)


class TestPeriodCalibrationDrift:
    """期間別ドリフト評価."""

    def test_returns_slices(self) -> None:
        """期間スライスが返ること."""
        frame = apply_foldwise_deploy_calibration(_sample_frame(n_per_day=80), method="platt")
        result = evaluate_period_calibration_drift(frame)
        assert len(result["slices"]) == 3
        assert "drift_summary" in result


class TestEvOddsBandBias:
    """EV/オッズ帯バイアス."""

    def test_ev_band_table(self) -> None:
        """EV 帯テーブルが生成されること."""
        frame = apply_foldwise_deploy_calibration(_sample_frame(n_per_day=80), method="platt")
        result = evaluate_ev_odds_band_bias(frame, score_col=DEPLOY_CALIBRATED_COLUMN)
        assert result["slices"]
        first = result["slices"][0]
        assert first["ev_bands"]
        assert first["odds_bands"]


class TestRecalibrationScenarios:
    """再学習窓カウンターファクト."""

    def test_scenario_evaluation(self) -> None:
        """シナリオ評価が baseline を含むこと."""
        frame = _sample_frame(n_per_day=120)
        result = evaluate_recalibration_scenarios(frame, method="platt")
        keys = [s["key"] for s in result["scenarios"]]
        assert "baseline_foldwise_v2" in keys
        assert result.get("best_ece_scenario_year_2025") is not None
