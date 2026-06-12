"""三連複/三連単の候補生成テスト."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights
from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _build_trio_trifecta_candidates,
)


def _make_race_df(n_horses: int = 6) -> pd.DataFrame:
    """テスト用のレース DataFrame を生成する."""
    rng = np.random.default_rng(42)
    probas = np.sort(rng.uniform(0.05, 0.30, n_horses))[::-1]
    odds = 1.0 / probas * 0.8
    positions = rng.permutation(n_horses) + 1
    return pd.DataFrame(
        {
            "race_id": ["R001"] * n_horses,
            "race_date": pd.Timestamp("2026-01-01"),
            "horse_number": list(range(1, n_horses + 1)),
            "pred_proba": probas,
            "odds": odds,
            "popularity": list(range(1, n_horses + 1)),
            "post_final_position": positions,
        }
    )


class TestBuildTrioTrifectaCandidates:
    """_build_trio_trifecta_candidates の基本動作を検証する."""

    def test_returns_dataframe_with_expected_columns(self) -> None:
        """正常系: 候補が生成され、必要なカラムが含まれること."""
        df = _make_race_df(6)
        params = PortfolioParams(
            trio_topk=4,
            trifecta_topk=4,
            ev_threshold_trio=-999.0,
            ev_threshold_trifecta=-999.0,
        )
        result = _build_trio_trifecta_candidates(df, params)
        assert not result.empty
        expected_cols = {
            "race_id",
            "race_date",
            "bet_type",
            "ticket_key",
            "horse_number",
            "horse_number_2",
            "horse_number_3",
            "p_hit",
            "odds_raw",
            "odds_adj",
            "ev_threshold",
            "ev_adj",
            "is_hit",
            "popularity",
        }
        assert expected_cols.issubset(set(result.columns))

    def test_trio_candidates_count_from_topk4(self) -> None:
        """topk=4 のとき trio は C(4,3) = 4 組生成される."""
        df = _make_race_df(6)
        params = PortfolioParams(
            trio_topk=4,
            trifecta_topk=0,
            w_trifecta=0.0,
            ev_threshold_trio=-999.0,
            ev_threshold_trifecta=999.0,
        )
        result = _build_trio_trifecta_candidates(df, params)
        trio = result[result["bet_type"] == "trio"]
        assert len(trio) == 4

    def test_trifecta_candidates_count_from_topk4(self) -> None:
        """topk=4 のとき trifecta は P(4,3) = 24 順列生成される."""
        df = _make_race_df(6)
        params = PortfolioParams(
            trio_topk=0,
            trifecta_topk=4,
            w_trio=0.0,
            ev_threshold_trio=999.0,
            ev_threshold_trifecta=-999.0,
        )
        result = _build_trio_trifecta_candidates(df, params)
        trifecta = result[result["bet_type"] == "trifecta"]
        assert len(trifecta) == 24

    def test_trio_hit_detection(self) -> None:
        """3 頭とも 3 着以内の場合のみ is_hit=1 になること."""
        df = pd.DataFrame(
            {
                "race_id": ["R001"] * 4,
                "race_date": pd.Timestamp("2026-01-01"),
                "horse_number": [1, 2, 3, 4],
                "pred_proba": [0.30, 0.25, 0.20, 0.15],
                "odds": [3.0, 4.0, 5.0, 6.0],
                "popularity": [1, 2, 3, 4],
                "post_final_position": [1, 2, 3, 5],
            }
        )
        params = PortfolioParams(
            trio_topk=4,
            trifecta_topk=0,
            ev_threshold_trio=-999.0,
            ev_threshold_trifecta=999.0,
        )
        result = _build_trio_trifecta_candidates(df, params)
        trio = result[result["bet_type"] == "trio"]
        hit_rows = trio[trio["is_hit"] == 1]
        assert len(hit_rows) == 1
        row = hit_rows.iloc[0]
        hit_horses = sorted([int(row["horse_number"]), int(row["horse_number_2"]), int(row["horse_number_3"])])
        assert hit_horses == [1, 2, 3]

    def test_trifecta_hit_requires_exact_order(self) -> None:
        """三連単は 1-2-3 着の順序一致が必要."""
        df = pd.DataFrame(
            {
                "race_id": ["R001"] * 4,
                "race_date": pd.Timestamp("2026-01-01"),
                "horse_number": [1, 2, 3, 4],
                "pred_proba": [0.30, 0.25, 0.20, 0.15],
                "odds": [3.0, 4.0, 5.0, 6.0],
                "popularity": [1, 2, 3, 4],
                "post_final_position": [1, 2, 3, 5],
            }
        )
        params = PortfolioParams(
            trio_topk=0,
            trifecta_topk=4,
            ev_threshold_trio=999.0,
            ev_threshold_trifecta=-999.0,
        )
        result = _build_trio_trifecta_candidates(df, params)
        trifecta = result[result["bet_type"] == "trifecta"]
        hit_rows = trifecta[trifecta["is_hit"] == 1]
        assert len(hit_rows) == 1
        assert int(hit_rows.iloc[0]["horse_number"]) == 1
        assert int(hit_rows.iloc[0]["horse_number_2"]) == 2
        assert int(hit_rows.iloc[0]["horse_number_3"]) == 3

    def test_ev_filter_excludes_low_ev(self) -> None:
        """ev_threshold が高い場合、候補がフィルタされること."""
        df = _make_race_df(6)
        params = PortfolioParams(
            trio_topk=4,
            trifecta_topk=4,
            ev_threshold_trio=100.0,
            ev_threshold_trifecta=100.0,
        )
        result = _build_trio_trifecta_candidates(df, params)
        assert result.empty

    def test_less_than_3_runners_returns_empty(self) -> None:
        """出走馬が 3 頭未満の場合は空を返す."""
        df = _make_race_df(2)
        params = PortfolioParams(trio_topk=4, trifecta_topk=4)
        result = _build_trio_trifecta_candidates(df, params)
        assert result.empty

    def test_slippage_applied(self) -> None:
        """スリッページが適用されていること."""
        df = _make_race_df(6)
        params = PortfolioParams(
            trio_topk=4,
            trifecta_topk=4,
            odds_slippage_rate_trio=0.10,
            odds_slippage_rate_trifecta=0.15,
            ev_threshold_trio=-999.0,
            ev_threshold_trifecta=-999.0,
        )
        result = _build_trio_trifecta_candidates(df, params)
        trio = result[result["bet_type"] == "trio"]
        trifecta = result[result["bet_type"] == "trifecta"]
        if not trio.empty:
            row = trio.iloc[0]
            assert float(row["odds_adj"]) == pytest.approx(float(row["odds_raw"]) * 0.90, rel=1e-4)
        if not trifecta.empty:
            row = trifecta.iloc[0]
            assert float(row["odds_adj"]) == pytest.approx(float(row["odds_raw"]) * 0.85, rel=1e-4)


class TestNormalizeWeights8BetTypes:
    """normalize_portfolio_weights が 8 券種で動作することを検証する."""

    def test_all_zero_defaults_to_win(self) -> None:
        """全重み 0 のとき win=1.0 になること."""
        params = PortfolioParams(
            w_win=0,
            w_show=0,
            w_wide=0,
            w_frame_quinella=0,
            w_quinella=0,
            w_exacta=0,
            w_trio=0,
            w_trifecta=0,
        )
        w = normalize_portfolio_weights(params)
        assert w["win"] == 1.0
        assert w["trio"] == 0.0
        assert w["trifecta"] == 0.0

    def test_8_types_sum_to_1(self) -> None:
        """8 券種の重みが合計 1.0 になること."""
        params = PortfolioParams(
            w_win=0.3,
            w_show=0.2,
            w_wide=0.15,
            w_frame_quinella=0.0,
            w_quinella=0.1,
            w_exacta=0.1,
            w_trio=0.1,
            w_trifecta=0.05,
        )
        w = normalize_portfolio_weights(params)
        assert len(w) == 8
        assert abs(sum(w.values()) - 1.0) < 1e-9
        assert "trio" in w
        assert "trifecta" in w
