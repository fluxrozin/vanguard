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
_P51_B1_LEG_REMOVAL: tuple[str, ...] = (
    "configs/backtest/diverse_ensemble/experiments/p51_b1_d2_extra_trees_mlp.toml",
    "configs/backtest/diverse_ensemble/experiments/p51_b1_d2_ridge_mlp.toml",
)
_P51_B2_D2_META_C: tuple[str, ...] = (
    "configs/backtest/diverse_ensemble/experiments/p51_b2_d2_meta_c_0p5.toml",
    "configs/backtest/diverse_ensemble/experiments/p51_b2_d2_meta_c_0p1.toml",
)
_P51_B3_D2_RIDGE_C: tuple[str, ...] = (
    "configs/backtest/diverse_ensemble/experiments/p51_b3_d2_ridge_c_0p5.toml",
    "configs/backtest/diverse_ensemble/experiments/p51_b3_d2_ridge_c_2p0.toml",
)
_P51_PAIR_D2_SINGLE_LEG: tuple[str, ...] = (
    "configs/backtest/diverse_ensemble/experiments/p51_pair_d2_ridge_only.toml",
    "configs/backtest/diverse_ensemble/experiments/p51_pair_d2_extra_trees_only.toml",
    "configs/backtest/diverse_ensemble/experiments/p51_pair_d2_mlp_only.toml",
)
_P51_B4_ALL_PHASE_B = "configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml"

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


@pytest.mark.parametrize("relative_path", _P51_B1_LEG_REMOVAL)
def test_p51_b1_d2_leg_removal_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert cfg.model.ensemble_diverse_stacking is True
    assert len(cfg.model.ensemble_diverse_models or ()) == 2


@pytest.mark.parametrize("relative_path", _P51_B2_D2_META_C)
def test_p51_b2_d2_meta_c_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name.startswith("p51_b2_d2_meta_c_")
    assert cfg.model.ensemble_diverse_stacking is True
    assert cfg.model.ensemble_diverse_meta_c in (0.1, 0.5)


@pytest.mark.parametrize("relative_path", _P51_B3_D2_RIDGE_C)
def test_p51_b3_d2_ridge_c_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name.startswith("p51_b3_d2_ridge_c_")
    assert cfg.model.ensemble_diverse_stacking is True
    assert cfg.model.ensemble_diverse_ridge_c in (0.5, 2.0)


@pytest.mark.parametrize("relative_path", _P51_PAIR_D2_SINGLE_LEG)
def test_p51_pair_d2_single_leg_profitability_toml_loads(relative_path: str) -> None:
    """T6-10: LGBM + 単一異種脚(ペア脚) TOML が load_config 可能であること。"""
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name.startswith("p51_pair_d2_")
    assert cfg.model.ensemble_diverse_stacking is True
    assert len(cfg.model.ensemble_diverse_models or ()) == 1


def test_p51_b4_all_phase_b_profitability_toml_loads() -> None:
    """Phase B 全科 b4 TOML が load_config 可能であること (長時間ランは別途)。"""
    path = _REPO_ROOT / _P51_B4_ALL_PHASE_B
    cfg = load_config(path)
    assert cfg.run.name == "diverse_b4_ridge_et_mlp_all_phase_b"
    assert cfg.model.ensemble_diverse_stacking is True
    assert tuple(cfg.model.ensemble_diverse_models or ()) == (
        "ridge",
        "extra_trees",
        "mlp",
        "ft_transformer",
        "node",
        "tabnet",
    )


@pytest.mark.parametrize("relative_path", _P45_CONFIGS)
def test_p45_profitability_toml_loads(relative_path: str) -> None:
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert isinstance(cfg.model.include_odds, bool)


def test_p44_sc_ablation_manifest_matches_glob() -> None:
    """manifest.csv の本数と glob 一致 (ジェネレータとワークツリーのズレを検知)。"""
    if not _P44_SC_ABLATION_CONFIGS:
        pytest.skip(
            "`configs/backtest/generated_p44_sc_ablation/*.toml` は .gitignore のため CI には無い。"
            "ローカルで `analysis:generate-p44-structured-comment-ablation-configs` 実行後に検証する"
        )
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


def test_layer1_pure_lane_reference_toml_loads() -> None:
    path = _REPO_ROOT / "configs/backtest/layer1_pure_lane_reference.toml"
    cfg = load_config(path)
    assert cfg.model.layer1_pure is True
    assert cfg.model.include_odds is False
    assert cfg.model.layer1_banned_features_json


def test_layer1_pure_h35_ensemble_xgb_calib_none_toml_loads() -> None:
    """A2 H35: H34 同型 + `ensemble_include_xgboost` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_"
        "ensemble_lgbm_w085_calib_none_xgb_20260426.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.calibration_method == "none"
    expected_run = "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb"
    assert cfg.run.name == expected_run


def test_layer1_pure_h36_ensemble_xgb_no_ranking_aux_calib_none_toml_loads() -> None:
    """A2 H36: H35 同型 + `ranking_aux_mode=none` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ensemble_lgbm_w085_"
        "calib_none_xgb_no_ranking_aux_20260428.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "none"
    assert cfg.model.calibration_method == "none"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ensemble_lgbm_w085_"
        "calib_none_xgb_no_ranking_aux"
    )
    assert cfg.run.name == expected_run
