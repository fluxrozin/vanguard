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
    expected_run = "layer1_pure_lane_reference_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux"
    assert cfg.run.name == expected_run


def test_layer1_pure_h37_ensemble_xgb_blend_w010_calib_none_toml_loads() -> None:
    """A2 H37: H35 三脚同型 + `ranking_aux_weight=0.10` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_"
        "ensemble_lgbm_w085_calib_none_xgb_20260429.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.10
    assert cfg.model.calibration_method == "none"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w010_ensemble_lgbm_w085_calib_none_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h38_ensemble_xgb_blend_w0125_calib_none_toml_loads() -> None:
    """A2 H38: H35 三脚同型 + `ranking_aux_weight=0.125` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_"
        "ensemble_lgbm_w085_calib_none_xgb_20260429.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.125
    assert cfg.model.calibration_method == "none"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0125_ensemble_lgbm_w085_calib_none_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h39_ensemble_xgb_blend_w01375_calib_none_toml_loads() -> None:
    """A2 H39: H35 三脚同型 + `ranking_aux_weight=0.1375` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_"
        "ensemble_lgbm_w085_calib_none_xgb_20260430.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1375
    assert cfg.model.calibration_method == "none"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01375_ensemble_lgbm_w085_calib_none_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h40_ensemble_xgb_blend_w01125_calib_none_toml_loads() -> None:
    """A2 H40: H35 三脚同型 + `ranking_aux_weight=0.1125` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01125_"
        "ensemble_lgbm_w085_calib_none_xgb_20260501.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1125
    assert cfg.model.calibration_method == "none"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01125_ensemble_lgbm_w085_calib_none_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h41_ensemble_xgb_blend_w013125_calib_none_toml_loads() -> None:
    """A2 H41: H35 三脚同型 + `ranking_aux_weight=0.13125` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w013125_"
        "ensemble_lgbm_w085_calib_none_xgb_20260502.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.13125
    assert cfg.model.calibration_method == "none"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w013125_ensemble_lgbm_w085_calib_none_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h42_ensemble_xgb_blend_w014375_calib_none_toml_loads() -> None:
    """A2 H42: H35 三脚同型 + `ranking_aux_weight=0.14375` (TOML 正本が load_config 可能であること)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014375_"
        "ensemble_lgbm_w085_calib_none_xgb_20260503.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.14375
    assert cfg.model.calibration_method == "none"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h43_ensemble_xgb_blend_w015_calib_isotonic_toml_loads() -> None:
    """A2 H43: H35 三脚同型 + `ranking_aux_weight=0.15` 固定で `calibration_method=isotonic`."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260504.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15
    assert cfg.model.calibration_method == "isotonic"
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h44_ensemble_xgb_blend_w015_lgbm_w075_calib_isotonic_toml_loads() -> None:
    """A2 H44: H43 同型 + `ensemble_lgbm_weight=0.75` (0.15 固定の [model] 比較)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_"
        "calib_isotonic_xgb_20260505.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.75
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h45_ensemble_xgb_blend_w015_lgbm_w095_calib_isotonic_toml_loads() -> None:
    """A2 H45: H43 同型 + `ensemble_lgbm_weight=0.95` (0.15 固定の [model] 比較)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_"
        "calib_isotonic_xgb_20260506.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.95
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h46_ensemble_xgb_blend_w015_lgbm_w085_calib_platt_toml_loads() -> None:
    """A2 H46: H43 同型 + `calibration_method=platt` (0.15 固定の [model] 比較)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_"
        "calib_platt_xgb_20260507.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h47_ensemble_xgb_blend_w0146875_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H47: H43 同型 + `ranking_aux_weight=0.146875` (0.15 近傍再微調整)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260508.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.146875
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h48_ensemble_xgb_blend_w0153125_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H48: H43 同型 + `ranking_aux_weight=0.153125` (0.15 近傍再微調整)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260509.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.153125
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h49_ensemble_no_xgb_blend_w015_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H49: H43 同型 + `ensemble_include_xgboost=false` (0.15 固定の [model] 比較)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_"
        "calib_isotonic_no_xgb_20260510.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is False
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_no_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h50_ensemble_xgb_blend_w014875_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H50: H43 同型 + `ranking_aux_weight=0.14875` (Optuna 提案の手動検証)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260511.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.14875
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h51_ensemble_xgb_blend_w015366176_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H51: H43 同型 + `ranking_aux_weight=0.15366176145774935` (Optuna 再現点の手動検証)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260512.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15366176145774935
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h52_ensemble_xgb_blend_w0153125_lgbm_w080_calib_isotonic_toml_loads() -> None:
    """A2 H52: `ranking_aux_weight=0.153125` 固定 + `ensemble_lgbm_weight=0.80` 別次元検証."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_"
        "calib_isotonic_xgb_20260513.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.153125
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.80
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h53_ensemble_xgb_blend_w0153125_lgbm_w090_calib_isotonic_toml_loads() -> None:
    """A2 H53: `ranking_aux_weight=0.153125` 固定 + `ensemble_lgbm_weight=0.90` 別次元検証."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_"
        "calib_isotonic_xgb_20260514.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.153125
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.90
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h54_ensemble_xgb_blend_w0153125_lgbm_w085_calib_platt_toml_loads() -> None:
    """A2 H54: `ranking_aux_weight=0.153125` 固定 + `calibration_method=platt` 別次元検証."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_"
        "calib_platt_xgb_20260515.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.153125
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run
    assert cfg.run.include_prev_loss_features is True
    assert cfg.model.include_prev_loss_block is True
    assert cfg.model.include_prev_loss_counts is True
    assert cfg.model.include_prev_loss_pace is False
    assert cfg.model.allow_prev_loss_one_hot_layer1 is False


def test_layer1_pure_p10_ablation_one_hot_toml_loads_with_allow_flag() -> None:
    """P10 1 列 ablation TOML は allow_prev_loss_one_hot_layer1 で load 可能であること."""
    rel = "configs/backtest/layer1_pure_P10_prev_loss_pace_only_20260527.toml"
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.include_prev_loss_pace is True
    assert cfg.model.allow_prev_loss_one_hot_layer1 is True


def test_layer1_pure_h57_ensemble_xgb_blend_w015335265884_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H57: H56 昇格 trial 22 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015335265884_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260516.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15335265883971566
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015335265884_ensemble_lgbm_w085_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h58_ensemble_xgb_blend_w015398043800_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H58: H56 昇格 trial 3 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015398043800_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260517.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.153980438
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015398043800_ensemble_lgbm_w085_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h59_ensemble_xgb_blend_w015401726673_lgbm_w085_calib_isotonic_toml_loads() -> None:
    """A2 H59: H56 昇格 trial 8 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015401726673_ensemble_lgbm_w085_"
        "calib_isotonic_xgb_20260518.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15401726673
    assert cfg.model.calibration_method == "isotonic"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015401726673_ensemble_lgbm_w085_"
        "calib_isotonic_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h60_ensemble_xgb_blend_w014502773510_lgbm_w085_calib_platt_toml_loads() -> None:
    """A2 H60: H60 方針 platt 昇格 trial 11 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014502773510_ensemble_lgbm_w085_"
        "calib_platt_xgb_20260519.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1450277350973914
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014502773510_ensemble_lgbm_w085_"
        "calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h61_ensemble_xgb_blend_w014511985150_lgbm_w085_calib_platt_toml_loads() -> None:
    """A2 H61: H60 方針 platt 昇格 trial 16 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014511985150_ensemble_lgbm_w085_"
        "calib_platt_xgb_20260520.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1451198514976578
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014511985150_ensemble_lgbm_w085_"
        "calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h62_ensemble_xgb_blend_w014506859715_lgbm_w085_calib_platt_toml_loads() -> None:
    """A2 H62: H60 方針 platt 昇格 trial 26 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014506859715_ensemble_lgbm_w085_"
        "calib_platt_xgb_20260521.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1450685971463634
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014506859715_ensemble_lgbm_w085_"
        "calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h63_ensemble_xgb_blend_strategy_platt_trial15_toml_loads() -> None:
    """A2 H63: H63 方針 platt+戦略、昇格 trial 15 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015577570573_ev0p3274491986390601_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260522.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1557757057321263
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.3274491986390601]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015577570573_ev0p3274491986390601_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h64_ensemble_xgb_blend_strategy_platt_trial18_toml_loads() -> None:
    """A2 H64: H63 方針 platt+戦略、昇格 trial 18 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015992072936_ev0p3388912410314886_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260523.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1599207293631829
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.3388912410314886]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015992072936_ev0p3388912410314886_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h65_ensemble_xgb_blend_strategy_platt_trial17_toml_loads() -> None:
    """A2 H65: H63 方針 platt+戦略、昇格 trial 17 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015970352320_ev0p3382853341015034_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260524.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1597035231980097
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.3382853341015034]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015970352320_ev0p3382853341015034_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h66_ensemble_xgb_blend_strategy_platt_trial4_toml_loads() -> None:
    """A2 H66: H63 方針 platt+戦略、昇格 trial 4 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015401672518_ev0p32496870933552546_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260527.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15401672517614812
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.32496870933552546]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015401672518_ev0p32496870933552546_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h67_ensemble_xgb_blend_strategy_platt_trial11_toml_loads() -> None:
    """A2 H67: H63 方針 platt+戦略、昇格 trial 11 の手動再現."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015388949437_ev0p32647838408953656_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260528.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1538894943695223
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.32647838408953656]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015388949437_ev0p32647838408953656_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h68_ensemble_xgb_blend_strategy_platt_r2_trial14_toml_loads() -> None:
    """A2 H68: H63 第2帯 R2 Optuna の昇格 trial 14(platt + 戦略単点の手動再現)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015705925507_ev0p32625951366384764_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260529.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.157059255067218
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.32625951366384764]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015705925507_ev0p32625951366384764_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h69_ensemble_xgb_blend_strategy_platt_r2_trial3_toml_loads() -> None:
    """A2 H69: H63 第2帯 R2 Optuna の昇格 trial 3(platt + 戦略単点の手動再現)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015732872170_ev0p3235290553070851_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260530.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.1573287217047842
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.3235290553070851]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015732872170_ev0p3235290553070851_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h70_ensemble_xgb_blend_strategy_platt_r2_trial10_toml_loads() -> None:
    """A2 H70: H63 第2帯 R2 Optuna の昇格 trial 10(platt + 戦略単点の手動再現)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015732819206_ev0p32200737363765375_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260531.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15732819205921603
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.32200737363765375]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015732819206_ev0p32200737363765375_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h71_ensemble_xgb_blend_strategy_platt_r2_trial12_toml_loads() -> None:
    """A2 H71: H63 第2帯 R2 Optuna の昇格 trial 12(platt + 戦略単点の手動再現)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015718468809_ev0p32262883807507425_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260601.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15718468808778158
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.32262883807507425]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015718468809_ev0p32262883807507425_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run


def test_layer1_pure_h72_ensemble_xgb_blend_strategy_platt_r2_trial11_toml_loads() -> None:
    """A2 H72: H63 第2帯 R2 Optuna の昇格 trial 11(platt + 戦略単点の手動再現)."""
    rel = (
        "configs/backtest/"
        "layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015749236797_ev0p3218652669013102_"
        "ensemble_lgbm_w085_calib_platt_xgb_20260602.toml"
    )
    cfg = load_config(_REPO_ROOT / rel)
    assert cfg.model.layer1_pure is True
    assert cfg.model.ensemble is True
    assert cfg.model.ensemble_include_xgboost is True
    assert cfg.model.ranking_aux_mode == "blend"
    assert cfg.model.ranking_aux_weight == 0.15749236796912788
    assert cfg.model.calibration_method == "platt"
    assert cfg.model.ensemble_lgbm_weight == 0.85
    assert cfg.strategy.ev_thresholds == [0.3218652669013102]
    expected_run = (
        "layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015749236797_ev0p3218652669013102_"
        "ensemble_lgbm_w085_calib_platt_xgb"
    )
    assert cfg.run.name == expected_run
