"""Phase B: パラメトリック校正・分数ケリー配分のテスト."""

from __future__ import annotations

import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _build_single_candidates,
    _build_wide_candidates,
    _compute_kelly_bet_amount,
    _cooccurrence_factor,
    _select_tickets,
)


def _sample_race_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R001"] * 4,
            "race_date": pd.Timestamp("2026-03-01"),
            "horse_number": [1, 2, 3, 4],
            "pred_proba": [0.30, 0.25, 0.20, 0.10],
            "odds": [5.0, 8.0, 12.0, 25.0],
            "popularity": [1, 2, 3, 6],
            "post_final_position": [1, 3, 2, 5],
        }
    )


class TestParametricCalibrationRegression:
    """デフォルトパラメータが旧ハードコード値と同一結果を返すことの回帰テスト."""

    def test_show_probability_default_matches_old_formula(self) -> None:
        """複勝確率がデフォルトで旧近似式 min(0.98, p * 2.1) と一致すること."""
        params = PortfolioParams()
        df = _sample_race_df()
        result = _build_single_candidates(df, params, bet_type="show")
        for _, row in result.iterrows():
            pred_proba = df.loc[df["horse_number"] == row["horse_number"], "pred_proba"].iloc[0]
            expected = min(0.98, pred_proba * 2.1)
            assert row["p_hit"] == pytest.approx(expected), f"horse {row['horse_number']}"

    def test_show_odds_default_matches_old_formula(self) -> None:
        """複勝オッズがデフォルトで旧近似式 max(1.1, odds * 0.42 + 0.70) と一致すること."""
        params = PortfolioParams()
        df = _sample_race_df()
        result = _build_single_candidates(df, params, bet_type="show")
        for _, row in result.iterrows():
            odds = df.loc[df["horse_number"] == row["horse_number"], "odds"].iloc[0]
            expected = max(1.1, odds * 0.42 + 0.70)
            assert row["odds_raw"] == pytest.approx(expected), f"horse {row['horse_number']}"

    def test_cooccurrence_default_matches_old_buckets(self) -> None:
        """共起係数がデフォルトで旧バケット値 (1.10, 0.95, 0.80) と一致すること."""
        params = PortfolioParams()
        assert _cooccurrence_factor(1.0, 2.0, params) == pytest.approx(1.10)
        assert _cooccurrence_factor(1.0, 5.0, params) == pytest.approx(0.95)
        assert _cooccurrence_factor(1.0, 10.0, params) == pytest.approx(0.80)

    def test_win_candidates_unaffected_by_calibration_params(self) -> None:
        """単勝候補は校正パラメータの影響を受けないこと."""
        default_params = PortfolioParams()
        custom_params = PortfolioParams(show_prob_multiplier=3.0, show_odds_slope=0.50)
        df = _sample_race_df()
        r_default = _build_single_candidates(df, default_params, bet_type="win")
        r_custom = _build_single_candidates(df, custom_params, bet_type="win")
        pd.testing.assert_frame_equal(r_default, r_custom)


class TestParametricCalibrationCustom:
    """カスタム校正パラメータが正しく反映されること."""

    def test_custom_show_prob_multiplier(self) -> None:
        """show_prob_multiplier の変更が複勝確率に反映されること."""
        params = PortfolioParams(show_prob_multiplier=3.0)
        df = _sample_race_df()
        result = _build_single_candidates(df, params, bet_type="show")
        for _, row in result.iterrows():
            pred_proba = df.loc[df["horse_number"] == row["horse_number"], "pred_proba"].iloc[0]
            expected = min(0.98, pred_proba * 3.0)
            assert row["p_hit"] == pytest.approx(expected)

    def test_custom_show_odds_slope_intercept(self) -> None:
        """show_odds_slope / show_odds_intercept の変更が複勝オッズに反映されること."""
        params = PortfolioParams(show_odds_slope=0.50, show_odds_intercept=1.0)
        df = _sample_race_df()
        result = _build_single_candidates(df, params, bet_type="show")
        for _, row in result.iterrows():
            odds = df.loc[df["horse_number"] == row["horse_number"], "odds"].iloc[0]
            expected = max(1.1, odds * 0.50 + 1.0)
            assert row["odds_raw"] == pytest.approx(expected)

    def test_custom_cooccurrence_factors(self) -> None:
        """共起係数のカスタム値が正しく適用されること."""
        params = PortfolioParams(cooccurrence_top3=1.20, cooccurrence_mid=1.00, cooccurrence_low=0.70)
        assert _cooccurrence_factor(1.0, 3.0, params) == pytest.approx(1.20)
        assert _cooccurrence_factor(4.0, 5.0, params) == pytest.approx(1.00)
        assert _cooccurrence_factor(9.0, 12.0, params) == pytest.approx(0.70)

    def test_wide_candidates_use_calibration_params(self) -> None:
        """ワイド候補が校正パラメータを反映すること."""
        params = PortfolioParams(
            show_prob_multiplier=1.8,
            show_prob_cap=0.95,
            cooccurrence_top3=1.05,
            ev_threshold_wide=-1.0,
        )
        df = _sample_race_df()
        result = _build_wide_candidates(df, params)
        assert not result.empty
        row = result.iloc[0]
        p_show_1 = min(0.95, 0.30 * 1.8)
        p_show_2 = min(0.95, 0.25 * 1.8)
        expected_p = min(0.999, p_show_1 * p_show_2 * 1.05)
        assert row["p_hit"] == pytest.approx(expected_p)


class TestKellyBetAmount:
    """分数 Kelly によるベット額算出のテスト."""

    def test_positive_ev_returns_nonzero(self) -> None:
        """正の EV でベット額が非ゼロになること."""
        params = PortfolioParams(kelly_fraction=0.25, kelly_bankroll=100_000, kelly_max_bet_per_ticket=1000)
        amount = _compute_kelly_bet_amount(0.5, 3.0, params=params)
        assert amount > 0
        assert amount % 100 == 0

    def test_negative_ev_returns_zero(self) -> None:
        """負の EV でベット額が 0 になること."""
        params = PortfolioParams(kelly_fraction=0.25, kelly_bankroll=100_000, kelly_max_bet_per_ticket=1000)
        amount = _compute_kelly_bet_amount(0.1, 2.0, params=params)
        assert amount == 0

    def test_odds_at_one_returns_zero(self) -> None:
        """オッズ 1.0 (b=0) でベット額が 0 になること."""
        params = PortfolioParams(kelly_fraction=0.25, kelly_bankroll=100_000)
        assert _compute_kelly_bet_amount(0.5, 1.0, params=params) == 0

    def test_max_bet_cap(self) -> None:
        """kelly_max_bet_per_ticket でキャップされること."""
        params = PortfolioParams(kelly_fraction=0.5, kelly_bankroll=1_000_000, kelly_max_bet_per_ticket=500)
        amount = _compute_kelly_bet_amount(0.8, 5.0, params=params)
        assert amount <= 500

    def test_100yen_rounding(self) -> None:
        """ベット額が 100 円単位に丸められること."""
        params = PortfolioParams(kelly_fraction=0.25, kelly_bankroll=100_000, kelly_max_bet_per_ticket=5000)
        amount = _compute_kelly_bet_amount(0.4, 4.0, params=params)
        assert amount % 100 == 0

    def test_formula_matches_specification(self) -> None:
        """§5A.4 の式 f_star = (p*b - (1-p)) / b と一致すること."""
        params = PortfolioParams(kelly_fraction=0.25, kelly_bankroll=100_000, kelly_max_bet_per_ticket=5000)
        p, odds_adj = 0.4, 5.0
        b = odds_adj - 1.0
        f_star = (p * b - (1.0 - p)) / b
        f_exec = max(0.0, f_star) * 0.25
        expected = min(int(100_000 * f_exec // 100) * 100, 5000)
        assert _compute_kelly_bet_amount(p, odds_adj, params=params) == expected


class TestStakingModeSwitch:
    """staking_mode 切替が _select_tickets に正しく反映されること."""

    def _make_candidates(self, params: PortfolioParams) -> pd.DataFrame:
        df = _sample_race_df()
        candidates = [
            _build_single_candidates(df, params, bet_type="win"),
            _build_single_candidates(df, params, bet_type="show"),
        ]
        return pd.concat([c for c in candidates if not c.empty], ignore_index=True)

    def test_fixed_mode_uses_fixed_bet_amount(self) -> None:
        """fixed モードで fixed_bet_amount ベースの購入額になること."""
        params = PortfolioParams(staking_mode="fixed", fixed_bet_amount=200, ev_threshold_win=-1.0)
        candidates = self._make_candidates(params)
        if candidates.empty:
            pytest.skip("候補なし")
        selected = _select_tickets(candidates, params)
        assert not selected.empty
        assert all(selected["bet_amount"] <= 200)

    def test_kelly_mode_uses_kelly_formula(self) -> None:
        """fractional_kelly モードで Kelly 式に基づく購入額になること."""
        params = PortfolioParams(
            staking_mode="fractional_kelly",
            kelly_fraction=0.25,
            kelly_bankroll=100_000,
            kelly_max_bet_per_ticket=1000,
            max_bet_per_race=50000,
            ev_threshold_win=-1.0,
            ev_threshold_show=-1.0,
        )
        candidates = self._make_candidates(params)
        if candidates.empty:
            pytest.skip("候補なし")
        selected = _select_tickets(candidates, params)
        assert not selected.empty
        for _, row in selected.iterrows():
            kelly_amount = _compute_kelly_bet_amount(float(row["p_hit"]), float(row["odds_adj"]), params=params)
            assert int(row["bet_amount"]) <= kelly_amount

    def test_default_staking_mode_is_fixed(self) -> None:
        """デフォルトの staking_mode が 'fixed' であること."""
        params = PortfolioParams()
        assert params.staking_mode == "fixed"

    def test_halt_mode_selects_no_tickets(self) -> None:
        """halt モードでは購入候補を空にすること."""
        candidates = pd.DataFrame(
            {
                "bet_type": ["win"],
                "ev_adj": [0.5],
                "p_hit": [0.4],
                "odds_adj": [3.0],
            }
        )
        params = PortfolioParams(staking_mode="halt", ev_threshold_win=-1.0)
        selected = _select_tickets(candidates, params)
        assert selected.empty


class TestSimulatorServiceConsistency:
    """portfolio_simulator と prediction_service の推定式が一致すること."""

    def test_show_probability_consistency(self, mocker: MockerFixture) -> None:
        """複勝確率の推定式が simulator と service で一致すること."""
        mocker.patch("vanguard.services.prediction_service.get_bet_type_calibrators", return_value=None)
        from vanguard.services.prediction_service import _estimate_show_probability

        params = PortfolioParams(show_prob_multiplier=2.5, show_prob_cap=0.95)
        win_p = 0.35
        service_result = _estimate_show_probability(win_p, params=params)
        expected = min(params.show_prob_cap, win_p * params.show_prob_multiplier)
        assert service_result == pytest.approx(expected)

    def test_show_odds_consistency(self, mocker: MockerFixture) -> None:
        """複勝オッズの推定式が simulator と service で一致すること."""
        mocker.patch("vanguard.services.prediction_service.get_bet_type_calibrators", return_value=None)
        from vanguard.services.prediction_service import _estimate_show_odds

        params = PortfolioParams(show_odds_slope=0.50, show_odds_intercept=0.80)
        win_odds = 10.0
        service_result = _estimate_show_odds(win_odds, params=params)
        expected = max(1.1, win_odds * params.show_odds_slope + params.show_odds_intercept)
        assert service_result == pytest.approx(expected)

    def test_cooccurrence_factor_consistency(self) -> None:
        """共起係数が simulator と service で一致すること."""
        from vanguard.services.prediction_service import (
            _cooccurrence_factor as service_cooccurrence,
        )

        params = PortfolioParams(cooccurrence_top3=1.15, cooccurrence_mid=0.90, cooccurrence_low=0.75)
        test_cases = [(1.0, 2.0), (4.0, 7.0), (10.0, 15.0)]
        for pop_i, pop_j in test_cases:
            sim = _cooccurrence_factor(pop_i, pop_j, params)
            svc = service_cooccurrence(pop_i, pop_j, params)
            assert sim == pytest.approx(svc), f"pop ({pop_i}, {pop_j})"

    def test_kelly_bet_amount_consistency(self) -> None:
        """Kelly ベット額が simulator と service で一致すること."""
        from vanguard.services.prediction_service import (
            _compute_kelly_bet_amount as service_kelly,
        )

        params = PortfolioParams(kelly_fraction=0.25, kelly_bankroll=100_000, kelly_max_bet_per_ticket=1000)
        test_cases = [(0.4, 5.0), (0.1, 2.0), (0.8, 3.0)]
        for p_hit, odds_adj in test_cases:
            sim = _compute_kelly_bet_amount(p_hit, odds_adj, params=params)
            svc = service_kelly(p_hit, odds_adj, params=params)
            assert sim == svc, f"p={p_hit}, odds={odds_adj}"

    def test_wide_probability_consistency(self, mocker: MockerFixture) -> None:
        """ワイド確率の推定式が simulator と service で一致すること."""
        mocker.patch("vanguard.services.prediction_service.get_bet_type_calibrators", return_value=None)
        from vanguard.services.prediction_service import (
            _estimate_show_probability,
            _estimate_wide_pair_probability,
        )

        params = PortfolioParams(show_prob_multiplier=2.1, cooccurrence_top3=1.10)
        wp_1, wp_2 = 0.30, 0.25
        pop_1, pop_2 = 1.0, 2.0
        sp_1 = _estimate_show_probability(wp_1, params=params)
        sp_2 = _estimate_show_probability(wp_2, params=params)
        service_result = _estimate_wide_pair_probability(
            sp_1,
            sp_2,
            params=params,
            popularity_1=pop_1,
            popularity_2=pop_2,
        )
        sim_p_1 = min(params.show_prob_cap, wp_1 * params.show_prob_multiplier)
        sim_p_2 = min(params.show_prob_cap, wp_2 * params.show_prob_multiplier)
        sim_corr = _cooccurrence_factor(pop_1, pop_2, params)
        sim_result = min(0.999, sim_p_1 * sim_p_2 * sim_corr)
        assert service_result == pytest.approx(sim_result)
