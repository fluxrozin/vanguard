"""Layer1 純粋レーン: ModelConfig の検証."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from vanguard.analysis.profitability_runner import ModelConfig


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


def test_layer1_pure_off_allows_odds_without_json() -> None:
    ModelConfig(layer1_pure=False, include_odds=True, layer1_banned_features_json=None)


def test_db_pre_race_odds_snapshot_key_validated() -> None:
    with pytest.raises(ValidationError, match=r"不正な snapshot_key|snapshot_key"):
        ModelConfig(db_pre_race_odds_snapshot_key="bad")
    ModelConfig(db_pre_race_odds_snapshot_key="t12", bundle_db_pre_race_odds_in_predictions=True)
