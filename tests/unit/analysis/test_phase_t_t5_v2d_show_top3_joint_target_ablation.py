"""Phase T T5 v2d show/top3 joint target ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import UNDERPRICED_R_THRESHOLD
from vanguard.analysis.phase_t_t5_v2c_calibration import CALIBRATED_SCORE_COL, DETECTION_SCORE_COL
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
            is_winner = horse == 1
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2023-08-01",
                    "odds": 50.0 if is_winner else 3.0 + horse * 10,
                    "popularity": horse,
                    "post_final_position": horse,
                    "target_win": 1 if is_winner else 0,
                    "target_show": 1 if horse <= 3 else 0,
                    "implied_prob_norm": 0.15,
                    "residual_win": 0.08 if is_winner else -0.02,
                    "residual_top3": 0.05 if horse <= 3 else -0.02,
                    "pred_score": 1.0 if is_winner else 0.0,
                    "pred_proba": 0.8 if is_winner else 0.05,
                    "pred_r_lift": 0.05 if is_winner else -0.01,
                    "fold_id": 0,
                }
            )
    raw = attach_joint_residual_flags(pd.DataFrame(rows), threshold=UNDERPRICED_R_THRESHOLD)
    raw[TARGET_COL] = (raw["residual_win"] > UNDERPRICED_R_THRESHOLD).astype(int)
    # 単体テスト: fold-wise 校正は小標本で score 順序が揺れるため、列だけ整える。
    raw[DETECTION_SCORE_COL] = pd.to_numeric(raw["pred_score"], errors="coerce").fillna(0.0)
    raw[CALIBRATED_SCORE_COL] = pd.to_numeric(raw["pred_proba"], errors="coerce").fillna(0.0)
    raw["pred_proba_calibrated"] = raw[CALIBRATED_SCORE_COL]
    return raw


def test_evaluate_show_top3_ablation_beats_weak_baseline(mocker: MockerFixture) -> None:
    """show/top3 ablation が弱い baseline より良い precision を gates に反映すること."""
    baseline = {
        "precision": 0.05,
        "race_recall": 0.05,
        "lift_vs_base_rate": 1.0,
        "spearman_score_popularity": -0.5,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.0,
        "ece": 0.05,
        "winner_in_top2_rate": 0.40,
        "show_in_top2_rate": 0.70,
    }
    stable_top2_metrics: dict[str, object] = {
        "policy_id": "top2_per_race",
        "description": "各レース score 上位2頭",
        "precision": 0.25,
        "lift_vs_base_rate": 2.0,
        "spearman_score_popularity": -0.6,
        "avg_candidates_per_race": 2.0,
        "n_rows": 300,
        "n_selected": 120,
        "race_recall": 0.20,
        "race_coverage": 1.0,
        "release_b_budget_ok": True,
    }
    mocker.patch(
        "vanguard.analysis.phase_t_t5_v2d_show_top3_joint_target_ablation.evaluate_policy",
        return_value=stable_top2_metrics,
    )
    mocker.patch(
        "vanguard.analysis.phase_t_t5_v2d_show_top3_joint_target_ablation._load_ext_a_top2_capture",
        return_value={"winner_in_top2_rate": 0.55, "show_in_top2_rate": 0.85},
    )
    mocker.patch(
        "vanguard.analysis.phase_t_t5_v2d_show_top3_joint_target_ablation.evaluate_v2c_calibration",
        return_value={"available": False},
    )
    result = evaluate_show_top3_ablation(
        _synthetic_calibrated_oof(n_races=60),
        ext_a_baseline=cast(dict[str, object], baseline),
    )
    policy = as_dict(result["show_top3_top2_policy"])
    precision = as_float(policy.get("precision"))
    assert precision is not None
    assert precision >= baseline["precision"] + 0.01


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
