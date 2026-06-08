"""Phase T T5 v2a focal loss ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.phase_t_t5_v2a_focal_loss_ablation import (
    CANDIDATE_ID,
    DEFAULT_TOML,
    EXT_A_CANDIDATE_ID,
    FOCAL_GAMMA_DEFAULT,
    evaluate_focal_ablation,
    evaluate_focal_verdict,
    run_focal_preflight,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    UNDERPRICED_R_THRESHOLD,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import apply_foldwise_oof_calibration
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


def test_preflight_passes_for_focal_on_ext_a_toml() -> None:
    """EXT-A TOML で focal preflight が通ること."""
    cfg = load_config(DEFAULT_TOML)
    result = run_focal_preflight(cfg=cfg)
    assert result["ok"] is True
    assert result["checks"]["objective_focal"] is True
    assert result["checks"]["focal_gamma_2"] is True


def test_evaluate_focal_ablation_beats_weak_baseline() -> None:
    """focal が弱い baseline より良い指標を返すこと."""
    baseline = {
        "precision": 0.10,
        "race_recall": 0.10,
        "lift_vs_base_rate": 1.0,
        "spearman_score_popularity": -0.5,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.0,
        "ece": 0.05,
    }
    result = evaluate_focal_ablation(
        _synthetic_calibrated_oof(n_races=60),
        ext_a_baseline=cast(dict[str, object], baseline),
    )
    assert as_float(as_dict(result["focal_top2_policy"])["precision"]) > baseline["precision"]


def test_evaluate_focal_verdict_promotes_when_beats() -> None:
    """focal が勝ったとき promoted が focal になること."""
    ablation = {"gates": {"focal_pass": True, "focal_beats_ext_a": True}}
    verdict = evaluate_focal_verdict(cast(dict[str, object], ablation))
    assert verdict["verdict"] == "focal_promoted"
    assert verdict["promoted_candidate_id"] == CANDIDATE_ID


def test_evaluate_focal_verdict_retains_ext_a_when_weak() -> None:
    """focal が弱いとき EXT-A を維持すること."""
    ablation = {"gates": {"focal_pass": False, "focal_beats_ext_a": False}}
    verdict = evaluate_focal_verdict(cast(dict[str, object], ablation))
    assert verdict["verdict"] == "ext_a_retained_weak_focal"
    assert verdict["promoted_candidate_id"] == EXT_A_CANDIDATE_ID


def test_focal_gamma_default() -> None:
    """focal gamma 既定値が 2.0 であること."""
    assert FOCAL_GAMMA_DEFAULT == 2.0
