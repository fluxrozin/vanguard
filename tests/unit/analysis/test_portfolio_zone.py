"""Portfolio simulator の Zone 列付与テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _apply_zone_ev_filter,
    _build_single_candidates,
    attach_zone_columns_to_candidates,
    compute_zone_share,
)


def _sample_race_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R001"] * 4,
            "race_date": pd.Timestamp("2026-03-01"),
            "horse_number": [1, 2, 3, 4],
            "pred_proba": [0.30, 0.25, 0.20, 0.10],
            "odds": [5.0, 8.0, 12.0, 25.0],
            "popularity": [1, 2, 3, 4],
            "post_final_position": [1, 3, 2, 4],
        }
    )


class TestAttachZoneColumns:
    def test_win_candidates_receive_zone_columns(self) -> None:
        params = PortfolioParams(ev_threshold_win=-1.0)
        candidates = _build_single_candidates(_sample_race_df(), params, bet_type="win")
        enriched = attach_zone_columns_to_candidates(candidates, n_horses=4)
        assert "rank_ratio" in enriched.columns
        assert "zone" in enriched.columns
        assert set(enriched["zone"].tolist()) <= {"A", "B", "C"}

    def test_popularity_one_is_zone_a(self) -> None:
        params = PortfolioParams(ev_threshold_win=-1.0)
        candidates = _build_single_candidates(_sample_race_df(), params, bet_type="win")
        enriched = attach_zone_columns_to_candidates(candidates, n_horses=4)
        fav = enriched.loc[enriched["popularity"] == 1.0].iloc[0]
        assert fav["zone"] == "A"
        assert fav["rank_ratio"] == pytest.approx(0.25)


class TestZoneEvFilterRegression:
    def test_zone_filter_disabled_leaves_candidates_unchanged(self) -> None:
        params = PortfolioParams(ev_threshold_win=-1.0, zone_filter_enabled=False)
        candidates = _build_single_candidates(_sample_race_df(), params, bet_type="win")
        enriched = attach_zone_columns_to_candidates(candidates, n_horses=4)
        filtered = _apply_zone_ev_filter(enriched, params)
        pd.testing.assert_frame_equal(filtered, enriched)

    def test_zone_filter_enabled_may_reduce_rows(self) -> None:
        params = PortfolioParams(ev_threshold_win=-1.0, zone_filter_enabled=True, zone_min_ev_c=999.0)
        candidates = _build_single_candidates(_sample_race_df(), params, bet_type="win")
        enriched = attach_zone_columns_to_candidates(candidates, n_horses=4)
        filtered = _apply_zone_ev_filter(enriched, params)
        assert len(filtered) <= len(enriched)


class TestComputeZoneShare:
    def test_zone_share_sums_to_one(self) -> None:
        tickets = pd.DataFrame(
            {
                "zone": ["A", "B", "C"],
                "bet_amount": [1000, 2000, 2000],
            }
        )
        share = compute_zone_share(tickets)
        assert share["A"] == pytest.approx(0.2)
        assert share["B"] == pytest.approx(0.4)
        assert share["C"] == pytest.approx(0.4)
        assert sum(share.values()) == pytest.approx(1.0)
