"""Phase T T5 モデル指標ゲートの単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_dual_metric import (
    DEFAULT_TOML,
    attach_residual_labels,
    evaluate_candidate_oof,
    evaluate_t_x1,
    run_t5_preflight,
)
from vanguard.analysis.profitability_runner import load_config


@pytest.fixture(autouse=True)
def _mock_race_wise_auc_metrics(mocker: MockerFixture) -> None:
    """ローカル OOF 正本読み込みを避け、単体テストを軽量化する."""
    mocker.patch(
        "vanguard.analysis.phase_t_t5_dual_metric.compute_race_wise_auc_metrics",
        return_value={"available": False},
    )


def _synthetic_oof(*, n_races: int = 40) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        for horse in range(1, 6):
            odds = 2.0 + horse
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2023-08-01",
                    "odds": odds,
                    "popularity": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "post_final_position": horse,
                    "win_payout": 300.0 if horse == 1 else 0.0,
                    "place_payout": 100.0,
                    "pred_r_hat": 0.05 * (6 - horse),
                    "pred_proba": 0.2 + 0.05 * (6 - horse),
                }
            )
    return attach_residual_labels(pd.DataFrame(rows))


def test_attach_residual_labels_adds_norm_and_residual() -> None:
    """implied 正規化と residual 列が付与されること."""
    frame = _synthetic_oof(n_races=2)
    assert "implied_prob_norm" in frame.columns
    assert "residual_win" in frame.columns
    assert frame.groupby("race_id")["implied_prob_norm"].transform("sum").iloc[0] == pytest.approx(1.0, rel=1e-3)


def test_preflight_passes_for_default_toml() -> None:
    """既定 TOML で layer1_pure preflight が通ること."""
    cfg = load_config(DEFAULT_TOML)
    result = run_t5_preflight(cfg=cfg)
    assert result["ok"] is True
    assert result["n_feature_columns"] > 0


def test_evaluate_candidate_oof_returns_m_and_p_rules() -> None:
    """合成 OOF で M/P ルール評価ブロックが返ること."""
    oof = _synthetic_oof()
    result = evaluate_candidate_oof(oof, c8_paths=None)
    combined = as_dict(result["combined_eval"])
    assert "m_rules" in combined
    assert "p_rules" in combined


def test_evaluate_t_x1_ng_when_m_fails() -> None:
    """M 未達時は T-X1 NG となること."""
    eval_block = {
        "combined_eval": {
            "m_rules": {"all_pass": False},
            "p_rules": {"all_pass": True},
            "structural_band_advantage": True,
        }
    }
    verdict = evaluate_t_x1(eval_block=cast(dict[str, object], eval_block), leakage_ok=True)
    assert verdict["verdict"] == "NG"
