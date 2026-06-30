"""PATB-1PR gate7d warm-start params の単体テスト."""

from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import (
    DEFAULT_PATB1_GATE7D_JSON,
    PATB1_GATE7D_BEST_TRIAL,
    build_patb1pr_pr_tune_trial_params,
    gate_configs_from_bundle_trial_params,
    load_gate_v7_trial_params,
)


def test_load_patb1_gate79_params() -> None:
    """PATB-1 gate #79 params を JSON から読み込める."""
    params = load_gate_v7_trial_params(DEFAULT_PATB1_GATE7D_JSON, PATB1_GATE7D_BEST_TRIAL)
    configs = gate_configs_from_bundle_trial_params(params)
    std = configs["standard"]
    assert std.exclude_odds_5_10 is True
    assert std.halt_month_10 is True


def test_build_patb1pr_pr_tune_params() -> None:
    """PR-TUNE warm-start は #79 から standard 10月 stake 0.25 に差し替える."""
    params = build_patb1pr_pr_tune_trial_params()
    configs = gate_configs_from_bundle_trial_params(params)
    std = configs["standard"]
    assert std.halt_month_10 is False
    assert std.stake_scale_month_10 == 0.25
    assert std.exclude_odds_5_10 is True
