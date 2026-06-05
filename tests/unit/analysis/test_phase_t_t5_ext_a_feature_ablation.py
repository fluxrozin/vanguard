"""Phase T T5 EXT-A feature ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.phase_t_t5_ext_a_feature_ablation import (
    CANDIDATE_ID,
    CORE_CANDIDATE_ID,
    DEFAULT_TOML,
    FEATURE_SET_EXT_A,
    FIXED_POLICY_ID,
    evaluate_ext_a_ablation,
    evaluate_ext_a_verdict,
    run_ext_a_preflight,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    UNDERPRICED_R_THRESHOLD,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    CALIBRATED_SCORE_COL,
    DETECTION_SCORE_COL,
    apply_foldwise_oof_calibration,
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
                    "odds": 2.0 + horse,
                    "popularity": horse,
                    "post_final_position": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "implied_prob_norm": 0.15,
                    "residual_win": 0.08 if horse == 1 else -0.02,
                    "pred_score": 0.9 if horse == 1 else 0.1,
                    "pred_proba": 0.5 if horse == 1 else 0.1,
                    "fold_id": r % 3,
                }
            )
    raw = attach_positive_residual_flag(pd.DataFrame(rows), threshold=UNDERPRICED_R_THRESHOLD)
    raw[TARGET_COL] = (raw["residual_win"] > UNDERPRICED_R_THRESHOLD).astype(int)
    return apply_foldwise_oof_calibration(raw)


def test_preflight_passes_for_ext_a_toml() -> None:
    """EXT-A TOML で preflight が通ること."""
    cfg = load_config(DEFAULT_TOML)
    result = run_ext_a_preflight(cfg=cfg)
    assert result["ok"] is True
    assert result["checks"]["feature_set_ft_t_pure_ext_a"] is True
    assert result["checks"]["include_expanded_true"] is True
    assert result["n_feature_columns"] == 70


def test_apply_calibration_preserves_detection_score() -> None:
    """校正後も detection_score_raw が pred_score と一致すること."""
    cal = _synthetic_calibrated_oof()
    assert DETECTION_SCORE_COL in cal.columns
    assert CALIBRATED_SCORE_COL in cal.columns
    assert cal[DETECTION_SCORE_COL].equals(pd.to_numeric(cal["pred_score"], errors="coerce").fillna(0.0))


def test_evaluate_ext_a_ablation_returns_comparison() -> None:
    """ablation 評価で CORE baseline 比較が返ること."""
    baseline = {
        "candidate_id": CORE_CANDIDATE_ID,
        "precision": 0.10,
        "race_recall": 0.10,
        "lift_vs_base_rate": 1.0,
        "spearman_score_popularity": -0.5,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.0,
        "ece": 0.05,
    }
    result = evaluate_ext_a_ablation(
        _synthetic_calibrated_oof(n_races=60),
        core_baseline=cast(dict[str, object], baseline),
    )
    assert result["fixed_policy_id"] == FIXED_POLICY_ID
    assert "gates" in result
    assert as_float(as_dict(result["ext_a_top2_policy"])["precision"]) > baseline["precision"]


def test_evaluate_ext_a_verdict_promotes_ext_a_when_beats() -> None:
    """EXT-A が勝ったとき promoted が EXT-A になること."""
    ablation = {
        "gates": {
            "ext_a_pass": True,
            "ext_a_beats_core": True,
        }
    }
    verdict = evaluate_ext_a_verdict(cast(dict[str, object], ablation))
    assert verdict["verdict"] == "ext_a_promoted"
    assert verdict["promoted_candidate_id"] == CANDIDATE_ID
    assert verdict["promoted_policy_id"] == FIXED_POLICY_ID


def test_evaluate_ext_a_verdict_retains_core_when_weak() -> None:
    """EXT-A が弱いとき CORE v2c を維持すること."""
    ablation = {
        "gates": {
            "ext_a_pass": False,
            "ext_a_beats_core": False,
        }
    }
    verdict = evaluate_ext_a_verdict(cast(dict[str, object], ablation))
    assert verdict["verdict"] == "core_v2c_retained_weak_ext_a"
    assert verdict["promoted_candidate_id"] == CORE_CANDIDATE_ID


def test_feature_set_constant() -> None:
    """EXT-A feature set ID が FT-T-PURE-EXT-A であること."""
    assert FEATURE_SET_EXT_A == "FT-T-PURE-EXT-A"
