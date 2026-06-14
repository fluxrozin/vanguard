"""stage1_deploy_pg7_defensive_gate_recovery の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_deploy_pg7_defensive_gate_recovery import (
    compute_defensive_gate_recovery_score,
    defensive_identity_gate_trial_params,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetGatedMetrics,
)


def _defensive_metrics(roi: float, purchase_rate: float) -> PresetGatedMetrics:
    return PresetGatedMetrics(
        preset_key="defensive",
        slices={
            "overall": {"recovery_rate_pct": roi, "n_races": 100},
            "year_2025": {"recovery_rate_pct": roi},
            "year_2026_ytd": {"recovery_rate_pct": roi},
        },
        purchase_rate=purchase_rate,
        n_bets=100,
    )


def test_defensive_identity_gate_trial_params_only_defensive_keys() -> None:
    """identity params が defensive_* のみであること."""
    params = defensive_identity_gate_trial_params()
    assert all(key.startswith("defensive_") for key in params)
    assert params["defensive_apply_mode"] == "global"


def test_compute_defensive_gate_recovery_score_prefers_roi_and_g_corr() -> None:
    """ROI 100% 超 + G-CORR 充足でスコアが高いこと."""
    metrics = _defensive_metrics(105.0, 0.12)
    pairwise_ok = {
        "return_correlation": 0.02,
        "overlap_pct_of_defensive": 0.05,
    }
    score_ok, detail_ok = compute_defensive_gate_recovery_score(metrics, pairwise_ok)

    metrics_low = _defensive_metrics(84.0, 0.12)
    pairwise_bad = {
        "return_correlation": 0.5,
        "overlap_pct_of_defensive": 0.5,
    }
    score_bad, _ = compute_defensive_gate_recovery_score(metrics_low, pairwise_bad)

    assert score_ok > score_bad
    assert detail_ok["roi_target_met"] is True
    assert detail_ok["g_corr_met"] is True


def test_defensive_gate_reduces_rows_on_sample_frame() -> None:
    """守備ゲート適用で購入行が減ること."""
    from vanguard.analysis.stage1_deploy_pg7_defensive_gate_recovery import evaluate_defensive_gate_trial
    from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import PresetKey

    frame = pd.DataFrame(
        {
            "race_date": ["2025-08-01", "2025-08-02"],
            "race_id": ["r1", "r2"],
            "odds_band": ["〜3.0", "5.0〜10"],
            "bet_amount": [100, 100],
            "payout": [0, 200],
            "profit": [-100, 100],
            "is_hit": [0, 1],
        }
    )
    purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": frame,
        "focus": frame,
        "defensive": frame,
    }
    gate = PresetGateConfig(exclude_odds_under_3=True, apply_mode="global")
    metrics, _, _, detail = evaluate_defensive_gate_trial(purchased, gate, n_total_races=2)
    assert metrics.n_bets == 1
    assert detail["roi_pct"] is not None
