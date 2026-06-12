"""Layer1 純粋レーン: ModelConfig の検証."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from vanguard.analysis.profitability_runner import ModelConfig, load_config

_REPO_ROOT = Path(__file__).resolve().parents[2]


def test_layer1_pure_requires_no_odds_and_json() -> None:
    with pytest.raises(ValueError, match="include_odds"):
        ModelConfig(layer1_pure=True, include_odds=True, layer1_banned_features_json="x.json")
    with pytest.raises(ValueError, match="layer1_banned_features_json"):
        ModelConfig(layer1_pure=True, include_odds=False, layer1_banned_features_json=None)
    with pytest.raises(ValueError, match="layer1_banned_features_json"):
        ModelConfig(layer1_pure=True, include_odds=False, layer1_banned_features_json="   ")
    ModelConfig(
        layer1_pure=True,
        include_odds=False,
        layer1_banned_features_json="configs/layer1_pure/banned_feature_columns.json",
    )


def test_layer1_pure_off_requires_legacy_odds_opt_in() -> None:
    """レガシー別枠 (include_odds) は allow_legacy_odds_lane=true が必要."""
    with pytest.raises(ValueError, match="allow_legacy_odds_lane"):
        ModelConfig(layer1_pure=False, include_odds=True, allow_legacy_odds_lane=False)


def test_layer1_pure_off_allows_odds_with_opt_in() -> None:
    ModelConfig(layer1_pure=False, include_odds=True, allow_legacy_odds_lane=True)


def test_layer1_pure_lane_backtest_tomls_explicitly_enabled() -> None:
    """正本 backtest TOML は layer1_pure=true を明示すること (I1 / R-011)."""
    paths = sorted((_REPO_ROOT / "configs/backtest").glob("layer1_pure*.toml"))
    assert paths
    for path in paths:
        cfg = load_config(path)
        assert cfg.model.layer1_pure is True, path.name


def test_db_pre_race_odds_snapshot_key_validated() -> None:
    with pytest.raises(ValidationError, match=r"不正な snapshot_key|snapshot_key"):
        ModelConfig(db_pre_race_odds_snapshot_key="bad")
    ModelConfig(db_pre_race_odds_snapshot_key="t12", bundle_db_pre_race_odds_in_predictions=True)


def test_layer1_pure_rejects_market_trajectory_flag() -> None:
    with pytest.raises(ValueError, match="market stage i2_\\*"):
        ModelConfig(
            layer1_pure=True,
            include_odds=False,
            layer1_banned_features_json="configs/layer1_pure/banned_feature_columns.json",
            include_odds_trajectory_t2_to_t6=True,
        )


def test_layer1_pure_rejects_non_i2_0_market_stage() -> None:
    with pytest.raises(ValueError, match="market stage i2_\\*"):
        ModelConfig(
            layer1_pure=True,
            include_odds=False,
            layer1_banned_features_json="configs/layer1_pure/banned_feature_columns.json",
            layer1_t6_market_stage="i2_2",
            use_pre_race_odds_t6_for_layer1=True,
        )
