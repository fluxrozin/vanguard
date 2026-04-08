"""P4-5 格子・前走パイロット ablation 用 profitability_runner TOML が load_config 可能であることの検証."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.profitability_runner import load_config

_REPO_ROOT = Path(__file__).resolve().parents[2]
_P45_CONFIGS = (
    "configs/backtest/unified_opt_best_t67_fsd21.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_explore_ev_p002.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_explore_ev_p004.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot.toml",
    "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot.toml",
)


@pytest.mark.parametrize("relative_path", _P45_CONFIGS)
def test_p45_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)
