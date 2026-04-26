"""ゲート A 次レーン用 `gate_a_lane` TOML が `profitability_runner.load_config` で読めることの検証."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.profitability_runner import load_config

_REPO_ROOT = Path(__file__).resolve().parents[2]
_GATE_A_NEXT_LANE_CONFIGS: tuple[str, ...] = (
    "configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_roi_proxy_linear.toml",
    "configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_roi_proxy_sqrt.toml",
    "configs/backtest/gate_a_lane/unified_opt_best_t67_fsd21_p44_stage2_c03_roi_proxy_linear_gate_a_lane4_20260425.toml",
    "configs/backtest/gate_a_lane/unified_opt_best_t67_fsd21_p44_stage2_c03_roi_proxy_sqrt_gate_a_lane4_20260425.toml",
    "configs/backtest/gate_a_lane/unified_opt_best_t67_fsd21_p44_stage2_c03_sc_trim_body_gate_a_lane5a_20260425.toml",
    "configs/backtest/gate_a_lane/unified_opt_best_t67_fsd21_p44_stage2_c03_sc_drop_prev_excuse_pair_gate_a_lane5b_20260425.toml",
    "configs/backtest/gate_a_lane/unified_opt_best_t67_fsd21_p44_stage2_c03_rankblend_w005_gate_a_lane6a_20260426.toml",
    "configs/backtest/gate_a_lane/unified_opt_best_t67_fsd21_p44_stage2_c03_rankblend_w010_gate_a_lane6b_20260426.toml",
    "configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_rankblend_w0.toml",
    "configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_rankblend_w10.toml",
    "configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_rankblend_w15.toml",
)


@pytest.mark.parametrize("relative_path", _GATE_A_NEXT_LANE_CONFIGS)
def test_gate_a_next_lane_profitability_toml_loads(relative_path: str) -> None:
    """ゲート A 次レーン TOML が load_config 可能であること."""
    path = _REPO_ROOT / relative_path
    cfg = load_config(path)
    assert cfg.run.name
    assert cfg.model.calibration_method == "none"


def test_gate_a_roi_proxy_linear_model_flags() -> None:
    """ROI Proxy linear レーンの主要フラグが意図どおりであること."""
    path = _REPO_ROOT / "configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_roi_proxy_linear.toml"
    cfg = load_config(path)
    assert cfg.model.roi_proxy_weight_mode == "linear"
    assert cfg.model.include_odds is True


def test_gate_a_rankblend_w0_disables_aux() -> None:
    """rank blend w0 レーンで補助 ranker が無効であること."""
    path = _REPO_ROOT / "configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_rankblend_w0.toml"
    cfg = load_config(path)
    assert cfg.model.ranking_aux_mode == "none"
    assert cfg.model.ranking_aux_weight == pytest.approx(0.0)
