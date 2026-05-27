"""Decision Shadow スコアリング."""

from __future__ import annotations

import math
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
    ODDS_FLOW_SIGNED_COLUMN,
)
from vanguard.analysis.decision_scorer import (
    DECISION_RECOMMEND_COLUMN,
    DECISION_SCORE_COLUMN,
    _derive_decision_features,
    _infer_feature_set_from_model,
    compare_decisions,
    score_predictions,
    score_race_decision,
)
from vanguard.analysis.pre_off_features import compute_pre_off_score_contributions


def _make_predictions(n: int = 10) -> pd.DataFrame:
    """テスト用の predictions DataFrame."""
    rng = np.random.default_rng(42)
    return pd.DataFrame(
        {
            "race_id": [f"R{i // 3}" for i in range(n)],
            "horse_number": list(range(1, n + 1)),
            "pred_proba": rng.uniform(0.05, 0.6, size=n),
            "odds": rng.uniform(1.5, 50.0, size=n),
        }
    )


class TestDeriveDecisionFeatures:
    """派生特徴量の算出テスト."""

    def test_output_columns(self) -> None:
        """7 列の特徴量がすべて算出されること."""
        pred = _make_predictions()
        features = _derive_decision_features(pred)
        assert features.shape[0] == len(pred)
        assert "layer1_p_win" in features.columns
        assert "implied_prob_pre_race" in features.columns
        assert "confidence_gap" in features.columns
        assert "expected_value" in features.columns
        assert "n_runners" in features.columns

    def test_implied_prob_is_reciprocal_of_odds(self) -> None:
        """implied_prob_pre_race が 1/odds であること."""
        pred = pd.DataFrame({"race_id": ["R1"], "horse_number": [1], "pred_proba": [0.5], "odds": [4.0]})
        features = _derive_decision_features(pred)
        assert features.iloc[0]["implied_prob_pre_race"] == pytest.approx(0.25)

    def test_n_runners_counts_per_race(self) -> None:
        """n_runners がレース単位の出走頭数であること."""
        pred = pd.DataFrame(
            {
                "race_id": ["R1", "R1", "R1", "R2", "R2"],
                "horse_number": [1, 2, 3, 1, 2],
                "pred_proba": [0.3, 0.3, 0.3, 0.5, 0.5],
                "odds": [3.0, 5.0, 10.0, 2.0, 4.0],
            }
        )
        features = _derive_decision_features(pred)
        assert list(features["n_runners"]) == [3, 3, 3, 2, 2]

    def test_db_pre_race_drives_implied(self) -> None:
        """同梱 db がある行は implied が stage1 オッズではなく有効 pre に整合すること."""
        pred = pd.DataFrame(
            {
                "race_id": ["R1"],
                "horse_number": [1],
                "pred_proba": [0.5],
                "odds": [4.0],
                "db_pre_race_odds": [2.0],
                "db_minutes_before_snapshot": [20.0],
            }
        )
        features = _derive_decision_features(pred, feature_set="v0")
        assert features.iloc[0]["implied_prob_pre_race"] == pytest.approx(0.5)
        assert features.iloc[0]["odds_pre_race"] == pytest.approx(2.0)

    def test_v0_1_adds_log_ratio(self) -> None:
        pred = pd.DataFrame(
            {
                "race_id": ["R1", "R1"],
                "horse_number": [1, 2],
                "pred_proba": [0.4, 0.2],
                "odds": [2.0, 8.0],
                "db_pre_race_odds": [4.0, float("nan")],
            }
        )
        f0 = _derive_decision_features(pred, feature_set="v0_1")
        assert LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN in f0.columns
        assert f0[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN].iloc[0] == pytest.approx(math.log(0.5))
        assert f0[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN].iloc[1] == pytest.approx(0.0)


class TestScorePredictions:
    """score_predictions のテスト."""

    def test_adds_score_columns(self, tmp_path: Path) -> None:
        """decision_score と decision_recommend 列が追加されること."""
        from sklearn.linear_model import LogisticRegression

        pred = _make_predictions(20)
        features = _derive_decision_features(pred)
        y = (pred["pred_proba"] > 0.3).astype(int)
        clf = LogisticRegression(max_iter=200)
        clf.fit(features, y)

        model_path = tmp_path / "test_model.pkl"
        with model_path.open("wb") as f:
            pickle.dump(clf, f)

        scored = score_predictions(pred, model_path)
        assert DECISION_SCORE_COLUMN in scored.columns
        assert DECISION_RECOMMEND_COLUMN in scored.columns
        assert len(scored) == len(pred)
        assert scored[DECISION_SCORE_COLUMN].between(0.0, 1.0).all()

    def test_threshold_controls_recommend(self, tmp_path: Path) -> None:
        """閾値を変えると decision_recommend が変わること."""
        from sklearn.linear_model import LogisticRegression

        pred = _make_predictions(30)
        features = _derive_decision_features(pred)
        y = (pred["pred_proba"] > 0.3).astype(int)
        clf = LogisticRegression(max_iter=200)
        clf.fit(features, y)

        model_path = tmp_path / "model.pkl"
        with model_path.open("wb") as f:
            pickle.dump(clf, f)

        scored_low = score_predictions(pred, model_path, threshold=0.01)
        scored_high = score_predictions(pred, model_path, threshold=0.99)

        n_bet_low = (scored_low[DECISION_RECOMMEND_COLUMN] == "BET").sum()
        n_bet_high = (scored_high[DECISION_RECOMMEND_COLUMN] == "BET").sum()
        assert n_bet_low >= n_bet_high

    def test_infers_v0_1_eight_feature_model(self, tmp_path: Path) -> None:
        """8 学習列のモデルで v0.1 導出 → ``score_predictions`` が通る."""
        from sklearn.linear_model import LogisticRegression

        pred = _make_predictions(20)
        features = _derive_decision_features(pred, feature_set="v0_1")
        y = (pred["pred_proba"] > 0.3).astype(int)
        clf = LogisticRegression(max_iter=200)
        clf.fit(features, y)
        assert features.shape[1] == 8
        assert _infer_feature_set_from_model(clf) == "v0_1"
        model_path = tmp_path / "m8.pkl"
        with model_path.open("wb") as f:
            pickle.dump(clf, f)
        scored = score_predictions(pred, model_path)
        assert len(scored) == len(pred)
        assert (scored[DECISION_SCORE_COLUMN] >= 0.0).all() & (scored[DECISION_SCORE_COLUMN] <= 1.0).all()

    def test_infers_v0_2_fifteen_feature_model(self) -> None:
        """15 学習列の v0_2 モデルで ``score_predictions`` が通る."""
        pred_path = Path("artifacts/monitoring/mvp_weekly/2026w10_predictions_meta_week.csv")
        model_path = Path("artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/decision_lgbm_v0_2.pkl")
        if not pred_path.is_file() or not model_path.is_file():
            pytest.skip("v0_2 検証用 artifacts 未配置")
        pred = pd.read_csv(pred_path, nrows=120)
        with model_path.open("rb") as f:
            clf = pickle.load(f)
        assert _infer_feature_set_from_model(clf) == "v0_2"
        scored = score_predictions(pred, model_path, feature_set="v0_2")
        assert len(scored) == len(pred)
        assert (scored[DECISION_SCORE_COLUMN] >= 0.0).all() & (scored[DECISION_SCORE_COLUMN] <= 1.0).all()


class TestPreOffScoring:
    """Pre-Off 調整のテスト."""

    def test_single_source_weaker_than_dual_aligned(self) -> None:
        """odds_flow 単独の寄与が body_weight 一致時より弱いこと."""
        single = compute_pre_off_score_contributions(0.4, float("nan"))
        dual = compute_pre_off_score_contributions(0.4, 2.0)
        assert abs(single[ODDS_FLOW_SIGNED_COLUMN]) <= abs(dual[ODDS_FLOW_SIGNED_COLUMN]) + abs(
            dual[BODY_WEIGHT_TODAY_Z_COLUMN]
        )

    def test_score_predictions_apply_pre_off(self, tmp_path: Path) -> None:
        """apply_pre_off=True でスコア列が付与されること."""
        from sklearn.linear_model import LogisticRegression

        pred = _make_predictions(20)
        pred["db_pre_race_odds"] = pred["odds"] * 1.05
        features = _derive_decision_features(pred)
        y = (pred["pred_proba"] > 0.3).astype(int)
        clf = LogisticRegression(max_iter=200)
        clf.fit(features, y)
        model_path = tmp_path / "m.pkl"
        with model_path.open("wb") as f:
            pickle.dump(clf, f)
        base = score_predictions(pred, model_path)
        adjusted = score_predictions(pred, model_path, apply_pre_off=True)
        assert ODDS_FLOW_SIGNED_COLUMN not in adjusted.columns
        assert len(adjusted) == len(base)


class TestScoreRaceDecision:
    """score_race_decision のテスト."""

    def test_merges_max_score_per_race(self) -> None:
        """レースごとの最大スコアが race_decision に結合されること."""
        race_decision = pd.DataFrame(
            {"race_id": ["R1", "R2"], "decision": ["BET", "NO_BET"], "no_bet_reason": ["", "min_race_ev"]}
        )
        scored_pred = pd.DataFrame(
            {
                "race_id": ["R1", "R1", "R2", "R2"],
                "decision_score": [0.8, 0.3, 0.4, 0.2],
            }
        )
        result = score_race_decision(race_decision, scored_pred)
        assert "decision_score_max" in result.columns
        assert "decision_recommend_race" in result.columns
        assert result.loc[result["race_id"] == "R1", "decision_score_max"].iloc[0] == pytest.approx(0.8)
        assert result.loc[result["race_id"] == "R2", "decision_score_max"].iloc[0] == pytest.approx(0.4)

    def test_missing_race_id_returns_unchanged(self) -> None:
        """race_id 列がない場合に元の DataFrame をそのまま返すこと."""
        race_decision = pd.DataFrame({"decision": ["BET"]})
        scored_pred = pd.DataFrame({"decision_score": [0.9]})
        result = score_race_decision(race_decision, scored_pred)
        assert "decision_score_max" not in result.columns


class TestCompareDecisions:
    """compare_decisions のテスト."""

    def test_agreement_metrics(self) -> None:
        """一致率と 4 象限の件数が正しいこと."""
        df = pd.DataFrame(
            {
                "race_id": ["R1", "R2", "R3", "R4"],
                "decision": ["BET", "NO_BET", "BET", "NO_BET"],
                "decision_recommend_race": ["BET", "NO_BET", "NO_BET", "BET"],
            }
        )
        result = compare_decisions(df)
        assert result["status"] == "ok"
        assert result["n_races"] == 4
        assert result["agree_bet"] == 1
        assert result["agree_nobet"] == 1
        assert result["rule_bet_decision_nobet"] == 1
        assert result["rule_nobet_decision_bet"] == 1
        assert result["agreement_rate"] == pytest.approx(0.5)
        assert result["rule_bet_decision_nobet_race_ids"] == ["R3"]
        assert result["rule_nobet_decision_bet_race_ids"] == ["R4"]

    def test_missing_columns(self) -> None:
        """必要列がない場合に missing_columns ステータスを返すこと."""
        df = pd.DataFrame({"race_id": ["R1"]})
        result = compare_decisions(df)
        assert result["status"] == "missing_columns"
