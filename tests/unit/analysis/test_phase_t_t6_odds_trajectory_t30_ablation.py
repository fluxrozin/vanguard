"""Phase T T6 T-30 オッズ軌道 ablation の単体テスト."""

from __future__ import annotations

from vanguard.analysis.odds_trajectory_features import (
    ODDS_SNAPSHOT_AVAILABLE_FROM,
    compute_horse_odds_trajectory_t2_t6_features,
    count_snapshot_eval_races,
    snapshot_available_eval_mask,
    t30_layer1_contract_summary,
)
from vanguard.analysis.phase_t_t6_odds_trajectory_features_t30_ablation import (
    evaluate_trajectory_ablation,
    evaluate_trajectory_verdict,
)


def test_compute_horse_odds_trajectory_t2_t6_features() -> None:
    """t5→t6 のオッズ低下で down step と delta が正符号になること."""
    snapshots = {"t2": 10.0, "t3": 9.5, "t4": 9.0, "t5": 8.0, "t6": 7.0}
    ranks = {"t2": 5, "t3": 4, "t4": 3, "t5": 2, "t6": 1}
    row = compute_horse_odds_trajectory_t2_t6_features(snapshots, horse_number=3, ranks=ranks)
    assert row["missing_snapshot_count_t2_t6"] == 0.0
    assert row["log_odds_delta_t5_t6"] < 0.0
    assert row["rank_delta_t5_t6"] == -1.0
    assert row["implied_prob_delta_t5_t6"] > 0.0
    assert row["num_odds_down_steps_t2_t6"] == 4.0
    assert row["num_odds_up_steps_t2_t6"] == 0.0


def test_t30_contract_summary_keys() -> None:
    summary = t30_layer1_contract_summary()
    assert summary["prediction_cutoff"] == "t6"
    assert summary["odds_snapshot_available_from"] == ODDS_SNAPSHOT_AVAILABLE_FROM
    allowed_keys = summary["allowed_snapshot_keys"]
    assert isinstance(allowed_keys, list)
    assert "t2" in allowed_keys
    assert "t1" in str(summary["excluded"])


def test_snapshot_eval_mask_only_2025_window() -> None:
    import pandas as pd

    frame = pd.DataFrame(
        {
            "race_date": ["2024-12-31", "2025-01-01", "2026-02-15", "2026-03-01"],
            "race_id": ["a", "b", "c", "d"],
        }
    )
    mask = snapshot_available_eval_mask(frame)
    assert mask.tolist() == [False, True, True, False]
    assert count_snapshot_eval_races(frame) == 2


def test_evaluate_trajectory_verdict_promoted_on_ideal() -> None:
    ablation = evaluate_trajectory_ablation(
        baseline_metrics={
            "calibrated_metrics": {"ece": 0.02, "brier": 0.06, "logloss": 0.25, "delta_auc_vs_implied_norm": 0.01},
            "top2_policy": {"spearman_score_popularity": -0.5},
        },
        trajectory_metrics={
            "calibrated_metrics": {"ece": 0.015, "brier": 0.055, "logloss": 0.24, "delta_auc_vs_implied_norm": 0.02},
            "top2_policy": {"spearman_score_popularity": -0.4},
        },
        baseline_bt={"standard_roi": 1.1, "conservative_roi": 1.0},
        trajectory_bt={"standard_roi": 1.15, "conservative_roi": 1.05},
        preflight_ok=True,
    )
    verdict = evaluate_trajectory_verdict(ablation)
    assert verdict["verdict"] == "trajectory_promoted"
    assert verdict["ideal_pass"] is True


def test_evaluate_trajectory_verdict_fail_on_conservative() -> None:
    ablation = evaluate_trajectory_ablation(
        baseline_metrics={
            "calibrated_metrics": {"ece": 0.014, "brier": 0.058, "logloss": 0.24, "delta_auc_vs_implied_norm": 0.01},
            "top2_policy": {"spearman_score_popularity": -0.5},
        },
        trajectory_metrics={
            "calibrated_metrics": {"ece": 0.014, "brier": 0.058, "logloss": 0.24, "delta_auc_vs_implied_norm": 0.01},
            "top2_policy": {"spearman_score_popularity": -0.5},
        },
        baseline_bt={"standard_roi": 1.2, "conservative_roi": 1.03},
        trajectory_bt={"standard_roi": 1.3, "conservative_roi": 0.98},
        preflight_ok=True,
    )
    verdict = evaluate_trajectory_verdict(ablation)
    assert verdict["verdict"] == "v2c_baseline_retained_trajectory_fail"
    assert verdict["minimum_pass"] is False
