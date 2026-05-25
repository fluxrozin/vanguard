"""Portfolio signed KL 列付与の単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _apply_kl_zone_ev_scale,
    attach_signed_kl_columns_to_candidates,
)


def test_attach_signed_kl_and_filter_disabled() -> None:
    """kl_filter_enabled=False では ev_adj が変わらないこと."""
    params = PortfolioParams(kl_filter_enabled=False)
    candidates = pd.DataFrame(
        {
            "popularity": [1],
            "zone": ["A"],
            "p_hit": [0.15],
            "odds_raw": [4.0],
            "ev_adj": [0.5],
        }
    )
    out = attach_signed_kl_columns_to_candidates(candidates, race_win_odds=[4.0, 8.0, 12.0], params=params)
    assert "signed_kl" in out.columns
    scaled = _apply_kl_zone_ev_scale(out, params)
    assert float(scaled["ev_adj"].iloc[0]) == pytest.approx(0.5)


def test_kl_filter_zero_multiplier_drops_candidate() -> None:
    """Cell A- は ev_adj=0 となり候補から落ちること."""
    params = PortfolioParams(kl_filter_enabled=True, kl_theta_high=0.10)
    candidates = pd.DataFrame(
        {
            "popularity": [1],
            "zone": ["A"],
            "p_hit": [0.05],
            "odds_raw": [2.0],
            "ev_adj": [0.5],
        }
    )
    out = attach_signed_kl_columns_to_candidates(candidates, race_win_odds=[2.0, 4.0], params=params)
    scaled = _apply_kl_zone_ev_scale(out, params)
    assert scaled.empty
