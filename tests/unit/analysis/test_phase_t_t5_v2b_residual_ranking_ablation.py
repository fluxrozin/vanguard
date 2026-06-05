"""Phase T T5 v2b residual ranking ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    UNDERPRICED_R_THRESHOLD,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2b_residual_ranking_ablation import (
    DEFAULT_TOML,
    FIXED_POLICY_ID,
    evaluate_ablation_verdict,
    evaluate_v2b_ablation,
    run_v2b_preflight,
)
from vanguard.analysis.profitability_runner import load_config


def _synthetic_oof(*, n_races: int = 50, score_col: str = "pred_score") -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        for horse in range(1, 6):
            residual = 0.08 if horse == 1 else -0.02
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2023-08-01",
                    "odds": 2.0 + horse,
                    "popularity": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "post_final_position": horse,
                    "implied_prob_norm": 0.15,
                    "residual_win": residual,
                    "residual_top3": residual,
                    score_col: 1.0 if horse == 1 else 0.1,
                    "pred_proba": 0.4 if horse == 1 else 0.1,
                }
            )
    frame = attach_positive_residual_flag(pd.DataFrame(rows), threshold=UNDERPRICED_R_THRESHOLD)
    frame[TARGET_COL] = (frame["residual_win"] > UNDERPRICED_R_THRESHOLD).astype(int)
    return frame


def test_preflight_passes_for_default_toml() -> None:
    """既定 TOML で preflight が通ること."""
    cfg = load_config(DEFAULT_TOML)
    result = run_v2b_preflight(cfg=cfg)
    assert result["ok"] is True
    assert result["checks"]["fixed_policy_top2"] is True


def test_evaluate_v2b_ablation_returns_comparison() -> None:
    """ablation 評価で v2a baseline 比較が返ること."""
    baseline = {
        "precision": 0.10,
        "race_recall": 0.10,
        "lift_vs_base_rate": 1.0,
        "spearman_score_popularity": -0.5,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.0,
        "ece": 0.05,
    }
    result = evaluate_v2b_ablation(
        _synthetic_oof(n_races=60),
        v2a_baseline=cast(dict[str, object], baseline),
    )
    assert result["fixed_policy_id"] == FIXED_POLICY_ID
    assert "gates" in result
    assert as_float(as_dict(result["v2b_top2_policy"])["precision"]) > baseline["precision"]


def test_evaluate_ablation_verdict_promotes_v2b_when_beats() -> None:
    """v2b が勝ったとき promoted が v2b になること."""
    ablation = {
        "gates": {
            "v2b_pass": True,
            "v2b_beats_v2a": True,
        }
    }
    verdict = evaluate_ablation_verdict(cast(dict[str, object], ablation))
    assert verdict["verdict"] == "v2b_promoted"
    assert verdict["t6_b_eligible"] is False


def test_evaluate_ablation_verdict_retains_v2a_when_not_beats() -> None:
    """v2b が明確に勝てないとき v2a 維持となること."""
    ablation = {
        "gates": {
            "v2b_pass": False,
            "v2b_beats_v2a": False,
        }
    }
    verdict = evaluate_ablation_verdict(cast(dict[str, object], ablation))
    assert "v2a" in str(verdict["verdict"])
    assert verdict["promoted_candidate_id"] == "t5_ft_pure_core_positive_residual_v2a"
