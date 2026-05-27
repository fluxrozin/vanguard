"""Pre-Off 特徴量と Decision 配線の単体テスト."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    ODDS_FLOW_SIGNED_COLUMN,
    decision_dataset_v0_2_pre_off_column_order,
)
from vanguard.analysis.decision_dataset import build_decision_dataset_from_predictions
from vanguard.analysis.decision_scorer import apply_pre_off_score_adjustment
from vanguard.analysis.pre_off_features import (
    compute_body_weight_today_z_array,
    compute_odds_flow_signed_array,
    compute_pre_off_columns_from_predictions,
    compute_pre_off_score_contributions,
    pre_off_contribution_scale,
)


def test_compute_odds_flow_signed_shortening_is_positive() -> None:
    """オッズ短縮 (pre > closing) で flow が正になること."""
    flow = compute_odds_flow_signed_array(
        closing_odds=np.array([4.0]),
        pre_race_odds=np.array([5.0]),
    )
    assert flow[0] == pytest.approx(math.log(5.0 / 4.0))


def test_compute_odds_flow_signed_invalid_is_nan() -> None:
    """無効オッズ行は NaN になること."""
    flow = compute_odds_flow_signed_array(
        closing_odds=np.array([0.0, 3.0]),
        pre_race_odds=np.array([3.0, float("nan")]),
    )
    assert np.isnan(flow[0])
    assert np.isnan(flow[1])


def test_compute_body_weight_today_z() -> None:
    """z-score が (today-mean)/std であること."""
    z = compute_body_weight_today_z_array(
        body_weight=np.array([490.0]),
        mean_3runs=np.array([480.0]),
        std_3runs=np.array([5.0]),
    )
    assert z[0] == pytest.approx(2.0)


def test_compute_pre_off_columns_from_predictions_with_db_odds() -> None:
    """db_pre_race_odds と odds から Pre-Off 列が算出されること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "pred_proba": [0.4],
            "odds": [3.0],
            "target_win": [0],
            "win_payout": [0],
            "db_pre_race_odds": [4.0],
            "body_weight_z_3runs": [0.5],
        }
    )
    cols = compute_pre_off_columns_from_predictions(pred)
    assert cols[ODDS_FLOW_SIGNED_COLUMN][0] == pytest.approx(math.log(4.0 / 3.0))
    assert cols[BODY_WEIGHT_TODAY_Z_COLUMN][0] == pytest.approx(0.5)


def test_build_decision_dataset_include_pre_off_extras() -> None:
    """include_pre_off_extras で v0.2+Pre-Off 列順になること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "pred_proba": [0.35, 0.15],
            "odds": [2.5, 8.0],
            "popularity": [1, 2],
            "target_win": [1, 0],
            "win_payout": [240, 0],
            "db_pre_race_odds": [3.0, 9.0],
        }
    )
    out = build_decision_dataset_from_predictions(pred, include_pre_off_extras=True)
    assert list(out.columns) == decision_dataset_v0_2_pre_off_column_order()
    assert ODDS_FLOW_SIGNED_COLUMN in out.columns
    assert BODY_WEIGHT_TODAY_Z_COLUMN in out.columns
    assert np.isfinite(out[ODDS_FLOW_SIGNED_COLUMN].iloc[0])


def test_single_source_pre_off_weaker_than_aligned() -> None:
    """単一ソース寄与が複数ソース一致時より弱いこと."""
    single = pre_off_contribution_scale(n_active_sources=1, signs_aligned=False)
    aligned = pre_off_contribution_scale(n_active_sources=2, signs_aligned=True)
    assert single < aligned


def test_compute_pre_off_score_contributions_single_source_scaled() -> None:
    """flow のみのとき寄与が単一ソーススケールになること."""
    only_flow = compute_pre_off_score_contributions(0.5, float("nan"))
    both_aligned = compute_pre_off_score_contributions(0.5, 2.5)
    assert abs(only_flow[ODDS_FLOW_SIGNED_COLUMN]) < abs(both_aligned.get(ODDS_FLOW_SIGNED_COLUMN, 0.0)) + abs(
        both_aligned.get(BODY_WEIGHT_TODAY_Z_COLUMN, 0.0)
    )


def test_apply_pre_off_score_adjustment_within_cap() -> None:
    """通常レンジでは cap 検証を通過すること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "pred_proba": [0.5],
            "odds": [4.0],
            "db_pre_race_odds": [4.2],
            "body_weight_z_3runs": [0.2],
        }
    )
    adjusted, _ = apply_pre_off_score_adjustment(np.array([0.5]), pred, apply_cap=True)
    assert 0.0 <= adjusted[0] <= 1.0


def test_apply_pre_off_score_adjustment_clips_score() -> None:
    """調整後スコアが 0-1 にクリップされること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "pred_proba": [0.5],
            "odds": [4.0],
            "db_pre_race_odds": [4.2],
            "body_weight_z_3runs": [0.2],
        }
    )
    adjusted, contrib = apply_pre_off_score_adjustment(np.array([0.95]), pred, apply_cap=False)
    assert 0.0 <= adjusted[0] <= 1.0
    assert "pre_off_delta" in contrib.columns
