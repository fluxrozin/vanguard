"""Phase T T5 v2d band conditional residual ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    UNDERPRICED_R_THRESHOLD,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import apply_foldwise_oof_calibration
from vanguard.analysis.phase_t_t5_v2d_band_conditional_residual_ablation import (
    CANDIDATE_ID,
    DEFAULT_TOML,
    EXT_A_CANDIDATE_ID,
    V2D_BAND_HEADS,
    compute_target_band_sign_hit,
    evaluate_v2d_ablation,
    evaluate_v2d_verdict,
    run_v2d_preflight,
)
from vanguard.analysis.profitability_runner import load_config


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
                    "implied_prob_norm": 0.15,
                    "residual_win": 0.08 if horse == 1 else -0.02,
                    "pred_score": 0.9 if horse == 1 else 0.1,
                    "pred_proba": 0.5 if horse == 1 else 0.1,
                    "pred_r_lift": 0.05 if horse == 1 else -0.01,
                    "fold_id": r % 3,
                }
            )
    raw = attach_positive_residual_flag(pd.DataFrame(rows), threshold=UNDERPRICED_R_THRESHOLD)
    raw[TARGET_COL] = (raw["residual_win"] > UNDERPRICED_R_THRESHOLD).astype(int)
    return apply_foldwise_oof_calibration(raw)


def test_preflight_passes_for_v2d_on_ext_a_toml() -> None:
    """EXT-A TOML で v2d preflight が通ること."""
    cfg = load_config(DEFAULT_TOML)
    result = run_v2d_preflight(cfg=cfg)
    assert result["ok"] is True
    assert result["checks"]["band_heads_4_6_7_9_10_plus"] is True
    assert result["checks"]["holdout_adaptation_forbidden"] is True


def test_compute_target_band_sign_hit_returns_bands() -> None:
    """target band sign_hit 集計が返ること."""
    frame = _synthetic_calibrated_oof(n_races=20)
    metrics = compute_target_band_sign_hit(frame, score_col="pred_score")
    bands = as_list(metrics.get("bands"))
    assert len(bands) >= 1
    assert metrics.get("target_bands") == sorted(V2D_BAND_HEADS)


def test_evaluate_v2d_ablation_beats_weak_baseline() -> None:
    """v2d が弱い baseline より良い指標を返すこと."""
    baseline = {
        "precision": 0.10,
        "race_recall": 0.10,
        "lift_vs_base_rate": 1.0,
        "spearman_score_popularity": -0.5,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.0,
        "ece": 0.05,
        "target_band_avg_sign_hit": 0.5,
    }
    result = evaluate_v2d_ablation(
        _synthetic_calibrated_oof(n_races=60),
        ext_a_baseline=cast(dict[str, object], baseline),
    )
    assert as_float(as_dict(result["v2d_top2_policy"])["precision"]) > baseline["precision"]


def test_evaluate_v2d_verdict_retains_ext_a_when_no_beat() -> None:
    """v2d が EXT-A を上回らない場合 promoted は EXT-A のままであること."""
    ablation: dict[str, object] = {
        "gates": {
            "v2d_beats_ext_a": False,
            "v2d_pass": True,
            "v2d_hypothesis_supported": False,
        }
    }
    verdict = evaluate_v2d_verdict(ablation)
    assert verdict["promoted_candidate_id"] == EXT_A_CANDIDATE_ID
    assert verdict["verdict"] == "ext_a_retained_weak_v2d"


def test_evaluate_v2d_verdict_promotes_on_beat() -> None:
    """v2d が EXT-A を上回る場合 promoted が v2d になること."""
    ablation: dict[str, object] = {
        "gates": {
            "v2d_beats_ext_a": True,
            "v2d_pass": True,
            "v2d_hypothesis_supported": True,
        }
    }
    verdict = evaluate_v2d_verdict(ablation)
    assert verdict["promoted_candidate_id"] == CANDIDATE_ID
    assert verdict["verdict"] == "v2d_promoted"
