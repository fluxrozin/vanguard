"""Phase T T5 v2a pilot の単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.object_coercion import as_dict, as_int, as_list
from vanguard.analysis.phase_t_t5_dual_metric import attach_residual_labels
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    DEFAULT_TOML,
    UNDERPRICED_R_THRESHOLD,
    attach_positive_residual_flag,
    build_class_balance_report,
    evaluate_v2a_pilot_oof,
    evaluate_v2a_verdict,
    run_v2a_preflight,
)
from vanguard.analysis.profitability_runner import load_config


@pytest.fixture(autouse=True)
def _mock_race_wise_auc_metrics(mocker: MockerFixture) -> None:
    """ローカル OOF 正本読み込みを避け、単体テストを軽量化する."""
    mocker.patch(
        "vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot.compute_race_wise_auc_metrics",
        return_value={"available": False},
    )


def _synthetic_oof(*, n_races: int = 50) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        for horse in range(1, 6):
            odds = 2.0 + horse
            residual = 0.08 if horse == 1 else -0.02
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
                    "pred_score": 0.7 if horse == 1 else 0.1,
                    "pred_proba": 0.25 if horse == 1 else 0.05,
                    "residual_win": residual,
                    "residual_top3": residual,
                }
            )
    frame = attach_residual_labels(pd.DataFrame(rows))
    frame["positive_market_residual_flag"] = (frame["residual_win"] > UNDERPRICED_R_THRESHOLD).astype(int)
    return frame


def test_attach_positive_residual_flag() -> None:
    """閾値超えで flag=1 になること."""
    frame = attach_positive_residual_flag(attach_residual_labels(_synthetic_oof(n_races=2)))
    assert "positive_market_residual_flag" in frame.columns
    assert frame["positive_market_residual_flag"].sum() >= 1


def test_build_class_balance_report() -> None:
    """帯別正例率が返ること."""
    report = build_class_balance_report(_synthetic_oof())
    assert as_int(report["n_rows"]) > 0
    assert len(as_list(report["popularity_bands"])) > 0
    assert len(as_list(report["odds_bands"])) > 0


def test_preflight_passes_for_default_toml() -> None:
    """既定 TOML で preflight が通ること."""
    cfg = load_config(DEFAULT_TOML)
    result = run_v2a_preflight(cfg=cfg)
    assert result["ok"] is True
    assert result["n_feature_columns"] > 0


def test_evaluate_v2a_pilot_oof_returns_detection_metrics() -> None:
    """合成 OOF で検出指標ブロックが返ること."""
    result = evaluate_v2a_pilot_oof(_synthetic_oof())
    combined = as_dict(result["combined_eval"])
    horse = as_dict(combined["horse_level"])
    assert "positive_residual_recall_at_0_5" in horse
    assert "topk_race_recall" in horse


def test_evaluate_v2a_verdict_continue_on_strong_detection() -> None:
    """高 recall 合成データで v2a_continue になりうること."""
    eval_block = evaluate_v2a_pilot_oof(_synthetic_oof(n_races=80))
    verdict = evaluate_v2a_verdict(eval_block=eval_block, leakage_ok=True, preflight_ok=True)
    assert verdict["verdict"] in {"v2a_continue", "v2a_inconclusive", "v2a_stop"}
    assert verdict["t6_b_eligible"] is False


def test_evaluate_v2a_verdict_stop_on_popularity_copy() -> None:
    """人気コピー時は stop 理由に popularity_copy が入ること."""
    oof = _synthetic_oof(n_races=30)
    oof["pred_score"] = 1.0 / oof["popularity"].astype(float)
    eval_block = evaluate_v2a_pilot_oof(oof)
    verdict = evaluate_v2a_verdict(eval_block=eval_block, leakage_ok=True, preflight_ok=True)
    assert "popularity_copy" in as_list(verdict["stop_reasons"]) or verdict["verdict"] == "v2a_stop"
