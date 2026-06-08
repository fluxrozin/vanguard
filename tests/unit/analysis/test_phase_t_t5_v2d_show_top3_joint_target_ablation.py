"""Phase T T5 v2d show/top3 joint target ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import UNDERPRICED_R_THRESHOLD
from vanguard.analysis.phase_t_t5_v2c_calibration import apply_foldwise_oof_calibration
from vanguard.analysis.phase_t_t5_v2d_show_top3_joint_target_ablation import (
    CANDIDATE_ID,
    DEFAULT_TOML,
    EXT_A_CANDIDATE_ID,
    TARGET_COL,
    TARGET_SHOW_COL,
    TARGET_TOP3_COL,
    _top2_capture_metrics,
    attach_joint_residual_flags,
    evaluate_show_top3_ablation,
    evaluate_show_top3_verdict,
    run_show_top3_preflight,
)
from vanguard.analysis.profitability_runner import load_config


def test_attach_joint_residual_flags_adds_targets() -> None:
    """win/show/top3 フラグが付与されること."""
    frame = pd.DataFrame(
        {
            "race_id": ["r1", "r1"],
            "horse_number": [1, 2],
            "post_final_position": [1, 5],
            "target_win": [1, 0],
            "target_show": [1, 0],
            "implied_prob_norm": [0.2, 0.1],
            "odds": [3.0, 10.0],
            "popularity": [1, 5],
        }
    )
    frame["residual_win"] = frame["target_win"] - frame["implied_prob_norm"]
    frame["residual_top3"] = frame["target_show"] - frame["implied_prob_norm"]
    out = attach_joint_residual_flags(frame, threshold=UNDERPRICED_R_THRESHOLD)
    assert TARGET_COL in out.columns
    assert TARGET_SHOW_COL in out.columns
    assert TARGET_TOP3_COL in out.columns


def test_preflight_passes_for_show_top3_on_ext_a_toml() -> None:
    """EXT-A TOML で show/top3 preflight が通ること."""
    cfg = load_config(DEFAULT_TOML)
    result = run_show_top3_preflight(cfg=cfg)
    assert result["ok"] is True
    assert result["checks"]["joint_targets_win_show_top3"] is True


def test_top2_capture_metrics_on_synthetic() -> None:
    """top2 捕捉率が計算できること."""
    frame = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2", "r2"],
            "target_win": [1, 0, 0, 1],
            "target_show": [1, 0, 1, 1],
            "pred_score": [0.9, 0.1, 0.2, 0.95],
        }
    )
    metrics = _top2_capture_metrics(frame, score_col="pred_score")
    assert metrics["n_races_top2_evaluated"] == 2
    assert cast(float, metrics["winner_in_top2_rate"]) == 1.0


def _synthetic_calibrated_oof(*, n_races: int = 50) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        for horse in range(1, 6):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2023-08-01",
                    "odds": 2.0 + horse * 3,
                    "popularity": horse,
                    "post_final_position": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "target_show": 1 if horse <= 3 else 0,
                    "implied_prob_norm": 0.15,
                    "residual_win": 0.08 if horse == 1 else -0.02,
                    "residual_top3": 0.05 if horse <= 3 else -0.02,
                    "pred_score": 0.9 if horse == 1 else 0.1,
                    "pred_proba": 0.5 if horse == 1 else 0.1,
                    "pred_r_lift": 0.05 if horse == 1 else -0.01,
                    "fold_id": r % 3,
                }
            )
    raw = attach_joint_residual_flags(pd.DataFrame(rows), threshold=UNDERPRICED_R_THRESHOLD)
    raw[TARGET_COL] = (raw["residual_win"] > UNDERPRICED_R_THRESHOLD).astype(int)
    return apply_foldwise_oof_calibration(raw)


def test_evaluate_show_top3_ablation_beats_weak_baseline() -> None:
    """show/top3 が弱い baseline より良い指標を返すこと."""
    baseline = {
        "precision": 0.10,
        "race_recall": 0.10,
        "lift_vs_base_rate": 1.0,
        "spearman_score_popularity": -0.5,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.0,
        "ece": 0.05,
        "winner_in_top2_rate": 0.40,
        "show_in_top2_rate": 0.70,
    }
    result = evaluate_show_top3_ablation(
        _synthetic_calibrated_oof(n_races=60),
        ext_a_baseline=cast(dict[str, object], baseline),
    )
    assert as_float(as_dict(result["show_top3_top2_policy"])["precision"]) > baseline["precision"]


def test_evaluate_show_top3_verdict_retains_ext_a_when_no_beat() -> None:
    """EXT-A を上回らない場合 promoted は EXT-A のままであること."""
    ablation: dict[str, object] = {
        "gates": {
            "show_top3_beats_ext_a": False,
            "show_top3_pass": True,
            "show_top3_hypothesis_supported": False,
        }
    }
    verdict = evaluate_show_top3_verdict(ablation)
    assert verdict["promoted_candidate_id"] == EXT_A_CANDIDATE_ID
    assert verdict["verdict"] == "ext_a_retained_weak_show_top3"


def test_evaluate_show_top3_verdict_promotes_on_beat() -> None:
    """show/top3 が EXT-A を上回る場合 promoted が v2d になること."""
    ablation: dict[str, object] = {
        "gates": {
            "show_top3_beats_ext_a": True,
            "show_top3_pass": True,
            "show_top3_hypothesis_supported": True,
        }
    }
    verdict = evaluate_show_top3_verdict(ablation)
    assert verdict["promoted_candidate_id"] == CANDIDATE_ID
    assert verdict["verdict"] == "show_top3_promoted"
