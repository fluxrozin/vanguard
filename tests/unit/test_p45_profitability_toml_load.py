"""P4-5 格子・前走パイロット ablation 用 profitability_runner TOML が load_config 可能であることの検証."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from vanguard.analysis.profitability_runner import load_config

_REPO_ROOT = Path(__file__).resolve().parents[2]
_P44_SC_ABLATION_DIR = _REPO_ROOT / "configs/backtest/generated_p44_sc_ablation"
_P44_SC_ABLATION_CONFIGS: tuple[str, ...] = tuple(
    str(p.relative_to(_REPO_ROOT))
    for p in sorted(_P44_SC_ABLATION_DIR.glob("unified_opt_best_t67_fsd21_p44_drop_*.toml"))
)
_P44_STAGE2_EV_LO2 = (
    "configs/backtest/p44_stage2_ev_threshold_low_extend/unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_ev_lo2.toml",
    "configs/backtest/p44_stage2_ev_threshold_low_extend/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev_lo2.toml",
    "configs/backtest/p44_stage2_ev_threshold_low_extend/unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_ev_lo2.toml",
)
_P44_STAGE2_MIN_ODDS_250 = (
    "configs/backtest/p44_stage2_min_odds_sensitivity/unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_min_odds_250.toml",
    "configs/backtest/p44_stage2_min_odds_sensitivity/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_min_odds_250.toml",
    "configs/backtest/p44_stage2_min_odds_sensitivity/unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_min_odds_250.toml",
)
_P44_STAGE2_SLIP004 = (
    "configs/backtest/p44_stage2_slippage_extend/unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_slip004.toml",
    "configs/backtest/p44_stage2_slippage_extend/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_slip004.toml",
    "configs/backtest/p44_stage2_slippage_extend/unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_slip004.toml",
)
_P44_STAGE2_GATE_EXPLORE_DIR = _REPO_ROOT / "configs/backtest/p44_stage2_gate_explore"
_P44_STAGE2_GATE_EXPLORE: tuple[str, ...] = tuple(
    str(p.relative_to(_REPO_ROOT)) for p in sorted(_P44_STAGE2_GATE_EXPLORE_DIR.glob("*.toml"))
)
_P44_STAGE2_HIGH_N_CELL_DIR = _REPO_ROOT / "configs/backtest/p44_stage2_high_n_cell"
_P44_STAGE2_HIGH_N_CELL: tuple[str, ...] = tuple(
    str(p.relative_to(_REPO_ROOT)) for p in sorted(_P44_STAGE2_HIGH_N_CELL_DIR.glob("*.toml"))
)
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


def test_ensemble_three_leg_phase0_profitability_toml_loads() -> None:
    """P4-1 フォロー: 3 脚フェーズ 0 スモーク TOML が load_config 可能であること."""
    rel = "configs/backtest/ensemble_three_leg/unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050.toml"
    path = _REPO_ROOT / rel
    cfg = load_config(path)
    assert cfg.run.name == "unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050"
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ensemble_lgbm_weight == pytest.approx(0.9)
    assert cfg.model.ensemble_catboost_share_of_secondary == pytest.approx(0.5)


@pytest.mark.parametrize("relative_path", _P45_CONFIGS)
def test_p45_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)


def test_p44_sc_ablation_manifest_matches_glob() -> None:
    """manifest.csv の本数と glob 一致 (ジェネレータと CI のズレを検知)。"""
    manifest = _P44_SC_ABLATION_DIR / "manifest.csv"
    with manifest.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    n_manifest = len(rows)
    assert len(_P44_SC_ABLATION_CONFIGS) == n_manifest
    assert len(_P44_SC_ABLATION_CONFIGS) == 11


@pytest.mark.parametrize("relative_path", _P44_SC_ABLATION_CONFIGS)
def test_p44_sc_ablation_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)


@pytest.mark.parametrize("relative_path", _P44_STAGE2_EV_LO2)
def test_p44_stage2_ev_lo2_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)


@pytest.mark.parametrize("relative_path", _P44_STAGE2_MIN_ODDS_250)
def test_p44_stage2_min_odds_250_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)


@pytest.mark.parametrize("relative_path", _P44_STAGE2_SLIP004)
def test_p44_stage2_slip004_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)


def test_p44_stage2_gate_explore_toml_count() -> None:
    assert len(_P44_STAGE2_GATE_EXPLORE) == 6


def test_p44_stage2_high_n_cell_toml_count() -> None:
    assert len(_P44_STAGE2_HIGH_N_CELL) == 3


@pytest.mark.parametrize("relative_path", _P44_STAGE2_GATE_EXPLORE)
def test_p44_stage2_gate_explore_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)


@pytest.mark.parametrize("relative_path", _P44_STAGE2_HIGH_N_CELL)
def test_p44_stage2_high_n_cell_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)
