"""Phase T T5 v2a threshold/top-k policy の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.object_coercion import as_list
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    UNDERPRICED_R_THRESHOLD,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import (
    POLICY_SPECS,
    PolicySpec,
    _apply_policy_selection,
    evaluate_policy,
    evaluate_policy_design_verdict,
    evaluate_policy_sweep,
)


def _synthetic_oof(*, n_races: int = 40) -> pd.DataFrame:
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
                    "pred_score": 0.8 if horse == 1 else 0.2,
                    "pred_proba": 0.25 if horse == 1 else 0.05,
                }
            )
    frame = attach_positive_residual_flag(pd.DataFrame(rows), threshold=UNDERPRICED_R_THRESHOLD)
    frame[TARGET_COL] = (frame["residual_win"] > UNDERPRICED_R_THRESHOLD).astype(int)
    return frame


def test_apply_policy_top1_selects_one_per_race() -> None:
    """top1 policy は各レース1頭のみ選択すること."""
    work = _synthetic_oof(n_races=5)
    spec = PolicySpec("top1", "top1", top_k=1)
    selected = _apply_policy_selection(work, spec)
    per_race = work.groupby("race_id").apply(lambda g: int(selected.loc[g.index].sum()))
    assert (per_race == 1).all()


def test_evaluate_policy_returns_precision_recall() -> None:
    """policy 評価で precision / recall が返ること."""
    work = _synthetic_oof()
    spec = next(s for s in POLICY_SPECS if s.policy_id == "top1_per_race")
    metrics = evaluate_policy(work, spec)
    assert metrics["precision"] > 0.5
    assert metrics["race_coverage"] == 1.0


def test_evaluate_policy_sweep_runs_all_policies() -> None:
    """sweep が全 policy を評価すること."""
    sweep = evaluate_policy_sweep(_synthetic_oof(n_races=60))
    assert len(as_list(sweep["policies"])) == len(POLICY_SPECS)
    assert sweep.get("recommended_policy_id")


def test_evaluate_policy_design_verdict_returns_next_actions() -> None:
    """設計 verdict に next_actions が含まれること."""
    sweep = evaluate_policy_sweep(_synthetic_oof(n_races=60))
    verdict = evaluate_policy_design_verdict(sweep)
    assert verdict["verdict"] in {"policy_design_pass", "policy_design_partial", "policy_design_revisit"}
    assert verdict["t6_b_eligible"] is False
