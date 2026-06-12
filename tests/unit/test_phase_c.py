"""Phase C (校正モデル・MILP ソルバ・ロバスト最適化) のユニットテスト."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from vanguard.analysis.bet_type_calibrator import (
    BetTypeCalibrators,
    build_m3_calibration_dataset,
    get_wide_cooccurrence,
    load_calibrators,
    predict_exacta_odds,
    predict_exacta_probability,
    predict_quinella_odds,
    predict_quinella_probability,
    predict_show_odds,
    predict_show_probability,
    save_calibrators,
    train_all,
    train_show_odds_calibrator,
    train_show_prob_calibrator,
    train_wide_cooccurrence,
)
from vanguard.analysis.milp_selector import select_tickets_milp, select_tickets_milp_api
from vanguard.analysis.portfolio_simulator import PortfolioParams


class TestTrainShowProbCalibrator:
    """複勝確率校正モデル学習のテスト."""

    def test_basic_training(self) -> None:
        rng = np.random.default_rng(42)
        pred_proba = rng.random(200)
        target_show = (pred_proba > 0.3).astype(float)
        calibrator = train_show_prob_calibrator(pred_proba, target_show)
        result = calibrator.predict(np.array([0.1, 0.5, 0.9]))
        assert len(result) == 3
        assert result[0] < result[2]


class TestTrainShowOddsCalibrator:
    """複勝オッズ校正モデル学習のテスト."""

    def test_basic_training(self) -> None:
        rng = np.random.default_rng(42)
        n = 500
        win_odds = rng.uniform(1.5, 50.0, n)
        is_show_hit = (rng.random(n) > 0.5).astype(float)
        place_payout = np.where(is_show_hit, rng.uniform(100, 500, n), 0)
        bins, medians, q20, q80 = train_show_odds_calibrator(win_odds, place_payout, is_show_hit)
        assert len(bins) > 0
        assert len(bins) == len(medians) == len(q20) == len(q80)

    def test_insufficient_hits(self) -> None:
        win_odds = np.array([5.0, 10.0])
        place_payout = np.array([0, 0])
        is_show_hit = np.array([0, 0])
        bins, _medians, _q20, _q80 = train_show_odds_calibrator(win_odds, place_payout, is_show_hit)
        assert len(bins) == 0


class TestTrainWideCooccurrence:
    """ワイド共起係数校正のテスト."""

    def test_empty_data_returns_defaults(self) -> None:
        from sklearn.isotonic import IsotonicRegression

        iso = IsotonicRegression(y_min=0.01, y_max=0.99, out_of_bounds="clip")
        iso.fit(np.array([0.1, 0.5, 0.9]), np.array([0.3, 0.6, 0.8]))
        result = train_wide_cooccurrence(pd.DataFrame(), pd.DataFrame(), iso)
        assert result == {"top3": 1.10, "mid": 0.95, "low": 0.80}


class TestTrainAll:
    """一括学習のテスト."""

    def test_basic_train_all(self) -> None:
        rng = np.random.default_rng(42)
        n = 300
        df = pd.DataFrame(
            {
                "pred_proba": rng.random(n),
                "post_final_position": rng.integers(1, 18, n),
                "odds": rng.uniform(1.5, 30.0, n),
                "place_payout": rng.choice([0, 150, 200, 300], n),
                "popularity": rng.integers(1, 18, n),
            }
        )
        calibrators = train_all(df)
        assert calibrators.show_prob is not None
        assert isinstance(calibrators.wide_cooccurrence, dict)


class TestPredictShowProbability:
    """校正済み複勝確率推論のテスト."""

    def test_with_calibrators(self) -> None:
        from sklearn.isotonic import IsotonicRegression

        iso = IsotonicRegression(y_min=0.01, y_max=0.99, out_of_bounds="clip")
        iso.fit(np.array([0.1, 0.3, 0.5, 0.7, 0.9]), np.array([0.2, 0.5, 0.6, 0.7, 0.85]))
        calibrators = BetTypeCalibrators(show_prob=iso)
        result = predict_show_probability(calibrators, np.array([0.2, 0.6]))
        assert len(result) == 2
        assert all(0 < x < 1 for x in result)

    def test_fallback_without_calibrators(self) -> None:
        result = predict_show_probability(None, 0.3, fallback_multiplier=2.0, fallback_cap=0.9)
        assert abs(result[0] - 0.6) < 1e-6


class TestPredictShowOdds:
    """校正済み複勝オッズ推論のテスト."""

    def test_with_calibrators(self) -> None:
        bins = np.array([2.0, 5.0, 10.0, 20.0])
        medians = np.array([1.5, 2.5, 4.0, 8.0])
        q20 = np.array([1.2, 2.0, 3.0, 6.0])
        q80 = np.array([1.8, 3.0, 5.0, 10.0])
        calibrators = BetTypeCalibrators(
            show_odds_bins=bins, show_odds_medians=medians, show_odds_q20=q20, show_odds_q80=q80
        )
        result = predict_show_odds(calibrators, np.array([3.0, 15.0]))
        assert len(result) == 2
        assert all(x >= 1.1 for x in result)

    def test_q20_quantile(self) -> None:
        bins = np.array([2.0, 10.0])
        medians = np.array([2.0, 5.0])
        q20 = np.array([1.5, 3.5])
        q80 = np.array([2.5, 6.5])
        calibrators = BetTypeCalibrators(
            show_odds_bins=bins, show_odds_medians=medians, show_odds_q20=q20, show_odds_q80=q80
        )
        result_med = predict_show_odds(calibrators, 5.0, quantile="median")
        result_q20 = predict_show_odds(calibrators, 5.0, quantile="q20")
        assert result_q20[0] <= result_med[0]

    def test_fallback_without_calibrators(self) -> None:
        result = predict_show_odds(None, 10.0, fallback_slope=0.42, fallback_intercept=0.70)
        expected = max(1.1, 10.0 * 0.42 + 0.70)
        assert abs(result[0] - expected) < 1e-6


class TestM3CalibrationHelpers:
    """M3 校正ヘルパーのテスト."""

    def test_build_m3_calibration_dataset(self) -> None:
        df = pd.DataFrame(
            {
                "race_id": ["R1", "R1", "R1", "R2", "R2"],
                "horse_number": [1, 2, 3, 1, 2],
                "pred_proba": [0.4, 0.3, 0.2, 0.5, 0.25],
                "odds": [3.0, 5.0, 8.0, 2.5, 4.0],
                "post_final_position": [1, 2, 3, 2, 1],
            }
        )
        q = pd.DataFrame(
            {
                "race_id": ["R1"],
                "horse_number_1": [1],
                "horse_number_2": [2],
                "payout_amount": [420],
            }
        )
        e = pd.DataFrame(
            {
                "race_id": ["R1"],
                "horse_number_1": [1],
                "horse_number_2": [2],
                "payout_amount": [930],
            }
        )
        out = build_m3_calibration_dataset(df, quinella_payouts=q, exacta_payouts=e, pair_topk=3)
        assert not out.empty
        hit_row = out[(out["race_id"] == "R1") & (out["horse_number_1"] == 1) & (out["horse_number_2"] == 2)].iloc[0]
        assert int(hit_row["quinella_hit"]) == 1
        assert int(hit_row["exacta_hit"]) == 1
        assert float(hit_row["quinella_payout"]) == 420.0
        assert float(hit_row["exacta_payout"]) == 930.0

    def test_pair_predict_fallback(self) -> None:
        q_prob = predict_quinella_probability(None, 0.04, fallback_multiplier=8.0, fallback_cap=0.5)
        e_prob = predict_exacta_probability(None, 0.04, fallback_multiplier=4.0, fallback_cap=0.5)
        q_odds = predict_quinella_odds(None, 10.0, fallback_multiplier=1.3)
        e_odds = predict_exacta_odds(None, 10.0, fallback_multiplier=1.7)
        assert abs(float(q_prob[0]) - 0.32) < 1e-9
        assert abs(float(e_prob[0]) - 0.16) < 1e-9
        assert abs(float(q_odds[0]) - 13.0) < 1e-9
        assert abs(float(e_odds[0]) - 17.0) < 1e-9


class TestGetWideCooccurrence:
    """ワイド共起係数のテスト."""

    def test_with_calibrators(self) -> None:
        calibrators = BetTypeCalibrators(wide_cooccurrence={"top3": 1.2, "mid": 0.9, "low": 0.7})
        assert get_wide_cooccurrence(calibrators, 1, 2) == 1.2
        assert get_wide_cooccurrence(calibrators, 1, 5) == 0.9
        assert get_wide_cooccurrence(calibrators, 3, 10) == 0.7

    def test_fallback(self) -> None:
        assert get_wide_cooccurrence(None, 1, 2) == 1.10
        assert get_wide_cooccurrence(None, 5, 5) == 0.95


class TestSaveLoadCalibrators:
    """校正モデル保存・ロードのテスト."""

    def test_round_trip(self, tmp_path: Path) -> None:
        from sklearn.isotonic import IsotonicRegression

        iso = IsotonicRegression(y_min=0.01, y_max=0.99, out_of_bounds="clip")
        iso.fit(np.array([0.1, 0.5, 0.9]), np.array([0.3, 0.6, 0.85]))
        calibrators = BetTypeCalibrators(
            show_prob=iso,
            show_odds_bins=np.array([2.0, 5.0]),
            show_odds_medians=np.array([1.5, 2.5]),
            show_odds_q20=np.array([1.2, 2.0]),
            show_odds_q80=np.array([1.8, 3.0]),
            wide_cooccurrence={"top3": 1.15, "mid": 0.90, "low": 0.75},
        )
        save_calibrators(calibrators, tmp_path)
        loaded = load_calibrators(tmp_path)
        assert loaded is not None
        assert loaded.show_prob is not None
        np.testing.assert_array_almost_equal(loaded.show_odds_bins, np.array([2.0, 5.0]))
        assert loaded.wide_cooccurrence["top3"] == 1.15

    def test_load_missing_returns_none(self, tmp_path: Path) -> None:
        assert load_calibrators(tmp_path) is None


class TestMilpSelectorDataFrame:
    """MILP ソルバ (DataFrame) のテスト."""

    def test_basic_selection(self) -> None:
        candidates = pd.DataFrame(
            {
                "race_id": ["R1"] * 4,
                "race_date": ["2024-01-01"] * 4,
                "horse_number": [1, 2, 3, 4],
                "bet_type": ["win", "show", "win", "show"],
                "ev_adj": [0.15, 0.10, 0.05, 0.08],
                "p_hit": [0.3, 0.5, 0.2, 0.4],
                "odds_adj": [5.0, 2.5, 3.0, 2.0],
                "bet_amount": [100, 100, 100, 100],
                "odds_raw": [5.5, 2.8, 3.3, 2.2],
                "ev_threshold": [0.0] * 4,
            }
        )
        params = PortfolioParams(max_bet_per_race=500, max_tickets_per_race_per_type=2)
        result = select_tickets_milp(candidates, params)
        assert len(result) >= 1
        assert result["bet_amount"].sum() <= 500

    def test_empty_candidates(self) -> None:
        candidates = pd.DataFrame()
        params = PortfolioParams()
        result = select_tickets_milp(candidates, params)
        assert result.empty

    def test_milp_applies_bet_type_spec_when_enabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """MILP 経路でも VANGUARD_BET_TYPE_SPEC=1 のとき stake が変化すること."""
        candidates = pd.DataFrame(
            {
                "race_id": ["R1"] * 2,
                "race_date": ["2024-01-01"] * 2,
                "horse_number": [1, 2],
                "bet_type": ["win", "show"],
                "ev_adj": [0.5, 0.4],
                "p_hit": [0.3, 0.5],
                "odds_adj": [5.0, 2.5],
                "bet_amount": [100, 100],
                "odds_raw": [5.5, 2.8],
                "ev_threshold": [0.0, 0.0],
            }
        )
        params = PortfolioParams(
            max_bet_per_race=5000,
            kelly_max_bet_per_ticket=5000,
            w_win=0.5,
            w_show=0.5,
            max_tickets_per_race_per_type=2,
        )
        monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "0")
        monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL", "0")
        off = select_tickets_milp(candidates, params)
        monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
        on = select_tickets_milp(candidates, params)
        assert not off.empty
        assert not on.empty
        assert not off["bet_amount"].equals(on["bet_amount"])

    def test_milp_min_spend_jpy_by_bet_type_forces_minimum_on_type(self) -> None:
        """券別下限 (L2c) ありのとき、該当券種の合計購入が floor 円未満にならない (シミュレータ用 MILP)。"""
        candidates = pd.DataFrame(
            {
                "race_id": ["R1"] * 4,
                "race_date": ["2024-01-01"] * 4,
                "horse_number": [1, 2, 1, 2],
                "bet_type": ["win", "win", "show", "show"],
                "ev_adj": [1.0, 0.9, -0.5, -0.4],
                "p_hit": [0.3, 0.2, 0.5, 0.4],
                "odds_adj": [5.0, 2.5, 3.0, 2.0],
                "bet_amount": [100, 100, 100, 100],
                "odds_raw": [5.5, 2.8, 3.3, 2.2],
                "ev_threshold": [0.0] * 4,
            }
        )
        p_loose = PortfolioParams(
            max_bet_per_race=1000,
            w_win=0.5,
            w_show=0.5,
            max_tickets_per_race_per_type=2,
        )
        r0 = select_tickets_milp(candidates, p_loose)
        show0 = int(r0.loc[r0["bet_type"] == "show", "bet_amount"].sum()) if not r0.empty else 0
        p_floored = PortfolioParams(
            max_bet_per_race=1000,
            w_win=0.5,
            w_show=0.5,
            max_tickets_per_race_per_type=2,
            milp_min_spend_jpy_by_bet_type={"show": 200},
        )
        r1 = select_tickets_milp(candidates, p_floored)
        show1 = int(r1.loc[r1["bet_type"] == "show", "bet_amount"].sum())
        assert show0 == 0
        assert show1 >= 200

    def test_milp_hard_infeasible_then_soft_second_call(self) -> None:
        """硬が None のとき 1 度 soft で `_solve_milp_dataframe` を再試行する。"""
        from vanguard.analysis import milp_selector

        one = pd.DataFrame(
            {
                "race_id": ["R1"],
                "race_date": ["2024-01-01"],
                "horse_number": [1],
                "bet_type": ["win"],
                "ev_adj": [0.2],
                "p_hit": [0.3],
                "odds_adj": [5.0],
                "bet_amount": [100],
                "odds_raw": [5.5],
                "ev_threshold": [0.0],
            }
        )
        p = PortfolioParams(
            max_bet_per_race=500,
            w_win=1.0,
            w_show=0.0,
            max_tickets_per_race_per_type=2,
            milp_min_spend_jpy_by_bet_type={"win": 100},
            milp_min_spend_mode="hard",
        )
        ok = one.copy()
        ok["bet_amount"] = [200]
        with (
            mock.patch.object(milp_selector, "_solve_milp_dataframe", side_effect=[None, ok]) as m1,
        ):
            out = milp_selector.select_tickets_milp(one, p)
        assert m1.call_count == 2
        assert m1.call_args_list[0].kwargs["min_floor_mode"] == "hard"
        assert m1.call_args_list[1].kwargs["min_floor_mode"] == "soft"
        assert len(out) == 1

    def test_milp_min_spend_jpy_rejects_negative(self) -> None:
        with pytest.raises(ValidationError):
            PortfolioParams(milp_min_spend_jpy_by_bet_type={"show": -1})

    def test_milp_type_cap_below_100_yen_prevents_spend(self) -> None:
        """`type_cap` < 100 円のとき 100 円単位 MILP は採択不能(空) (p42 §9.4.2).

        5k/18 万帯の `w_trifecta` 小 + `int(max_bet * w) < 100` の骨子に沿う。
        """
        candidates = pd.DataFrame(
            {
                "race_id": ["R1", "R1"],
                "race_date": ["2024-01-01", "2024-01-01"],
                "horse_number": [1, 2],
                "bet_type": ["trifecta", "trifecta"],
                "ev_adj": [0.5, 0.4],
                "p_hit": [0.1, 0.1],
                "odds_adj": [80.0, 90.0],
                "bet_amount": [100, 100],
                "odds_raw": [85.0, 95.0],
                "ev_threshold": [0.0, 0.0],
            }
        )
        params = PortfolioParams(
            max_bet_per_race=50,
            w_win=0.0,
            w_show=0.0,
            w_wide=0.0,
            w_frame_quinella=0.0,
            w_quinella=0.0,
            w_exacta=0.0,
            w_trio=0.0,
            w_trifecta=1.0,
            max_tickets_per_race_per_type=2,
        )
        from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights

        w = normalize_portfolio_weights(params)
        type_cap = int(50 * w["trifecta"])
        assert type_cap < 100

        out = select_tickets_milp(candidates, params)
        assert out.empty


class TestMilpSelectorApi:
    """MILP ソルバ (API) のテスト."""

    def test_basic_selection(self) -> None:
        from vanguard.models.prediction import PredictionTicket

        tickets = [
            PredictionTicket(
                race_id="R1",
                horse_number=1,
                horse_name="Horse1",
                bet_type="win",
                confidence=0.3,
                expected_return_index=1.15,
                recommended_bet_unit=100,
                reason="test",
            ),
            PredictionTicket(
                race_id="R1",
                horse_number=2,
                horse_name="Horse2",
                bet_type="show",
                confidence=0.5,
                expected_return_index=1.10,
                recommended_bet_unit=100,
                reason="test",
            ),
            PredictionTicket(
                race_id="R1",
                horse_number=3,
                horse_name="Horse3",
                bet_type="wide",
                confidence=0.4,
                expected_return_index=1.20,
                recommended_bet_unit=100,
                reason="test",
            ),
        ]
        params = PortfolioParams(max_bet_per_race=500, max_tickets_per_race_per_type=2)
        result = select_tickets_milp_api(tickets, params=params)
        assert len(result) >= 1
        assert sum(x.recommended_bet_unit for x in result) <= 500

    def test_empty_candidates(self) -> None:
        params = PortfolioParams()
        result = select_tickets_milp_api([], params=params)
        assert result == []


class TestRobustEv:
    """ロバスト EV のテスト."""

    def test_tau_params_exist(self) -> None:
        params = PortfolioParams(tau_win=0.02, tau_show=0.03, tau_wide=0.04, use_robust_ev=True)
        assert params.tau_win == 0.02
        assert params.tau_show == 0.03
        assert params.tau_wide == 0.04
        assert params.use_robust_ev is True

    def test_default_robust_off(self) -> None:
        params = PortfolioParams()
        assert params.use_robust_ev is False
        assert params.tau_win == 0.0


class TestDataLoaderWide:
    """ワイド払戻データロードのテスト."""

    def test_load_wide_payouts_function_exists(self) -> None:
        from vanguard.analysis.data_loader import load_wide_payouts

        assert callable(load_wide_payouts)


class TestDataLoaderQuinellaBracket:
    """枠連払戻データロードのテスト."""

    def test_load_quinella_bracket_payouts_function_exists(self) -> None:
        from vanguard.analysis.data_loader import load_quinella_bracket_payouts

        assert callable(load_quinella_bracket_payouts)


class TestWeeklyPipelineRetrainIntegration:
    """週次パイプラインの校正モデル再学習統合テスト."""

    def test_retrain_function_exists(self) -> None:
        from scripts.run_weekly_pipeline import _retrain_bet_type_calibrators

        assert callable(_retrain_bet_type_calibrators)

    def test_retrain_with_empty_csv(self, tmp_path: Path) -> None:
        from scripts.run_weekly_pipeline import _retrain_bet_type_calibrators

        csv_path = tmp_path / "empty.csv"
        csv_path.write_text("race_id,horse_number\n")
        _retrain_bet_type_calibrators(csv_path)
