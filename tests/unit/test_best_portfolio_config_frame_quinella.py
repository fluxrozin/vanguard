"""本番 `best_portfolio_config.toml` の枠連パラメータ整合."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.portfolio_simulator import load_params_from_toml


def test_best_portfolio_config_enables_frame_quinella() -> None:
    """リポジトリ同梱の本番 TOMLで枠連が有効であること."""
    path = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not path.is_file():
        pytest.skip("best_portfolio_config.toml が無い")
    params = load_params_from_toml(path)
    assert params.w_frame_quinella > 0.0
    assert params.ev_threshold_frame_quinella > -1.0
    assert params.min_odds_frame_quinella >= 1.0
    assert params.max_odds_frame_quinella > params.min_odds_frame_quinella
    assert params.frame_quinella_pair_topk >= 2
