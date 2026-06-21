"""profitability_runner の CLI 上書き (P4-5 感度)."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.profitability_runner import (
    ProfitabilityCliOverrides,
    apply_profitability_cli_overrides,
    load_config,
)


@pytest.fixture
def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def test_apply_profitability_cli_overrides_seed_and_suffix(repo_root: Path) -> None:
    cfg = load_config(repo_root / "configs/backtest/unified_opt_best_t67_fsd21.toml")
    o = ProfitabilityCliOverrides(seed=999, run_name_suffix="p45test")
    out = apply_profitability_cli_overrides(cfg, o)
    assert out.run.seed == 999
    assert out.run.name == "unified_opt_best_t67_fsd21_p45test"


def test_apply_profitability_cli_overrides_period(repo_root: Path) -> None:
    cfg = load_config(repo_root / "configs/backtest/unified_opt_best_t67_fsd21.toml")
    o = ProfitabilityCliOverrides(test_end="2026-01-01")
    out = apply_profitability_cli_overrides(cfg, o)
    assert out.period.test_end == "2026-01-01"
    assert out.run.name == cfg.run.name


def test_apply_profitability_cli_overrides_suffix_leading_underscore(repo_root: Path) -> None:
    cfg = load_config(repo_root / "configs/backtest/unified_opt_best_t67_fsd21.toml")
    o = ProfitabilityCliOverrides(run_name_suffix="_x")
    out = apply_profitability_cli_overrides(cfg, o)
    assert out.run.name == "unified_opt_best_t67_fsd21_x"


def test_apply_profitability_cli_overrides_single_scenario(repo_root: Path) -> None:
    cfg = load_config(repo_root / "configs/backtest/unified_opt_best_t67_fsd21.toml")
    o = ProfitabilityCliOverrides(single_ev_threshold=0.38, single_slippage_rate=0.01)
    out = apply_profitability_cli_overrides(cfg, o)
    assert out.strategy.ev_thresholds == [0.38]
    assert out.strategy.odds_slippage_rates == [0.01]


def test_apply_profitability_cli_overrides_promote_models(repo_root: Path) -> None:
    cfg = load_config(repo_root / "configs/backtest/unified_opt_best_t67_fsd21.toml")
    assert cfg.run.promote_models_to_canonical is False
    out = apply_profitability_cli_overrides(
        cfg,
        ProfitabilityCliOverrides(promote_models_to_canonical=True),
    )
    assert out.run.promote_models_to_canonical is True


def test_apply_profitability_cli_overrides_single_scenario_partial_raises(repo_root: Path) -> None:
    cfg = load_config(repo_root / "configs/backtest/unified_opt_best_t67_fsd21.toml")
    o = ProfitabilityCliOverrides(single_ev_threshold=0.38, single_slippage_rate=None)
    with pytest.raises(ValueError, match="両方指定"):
        apply_profitability_cli_overrides(cfg, o)
