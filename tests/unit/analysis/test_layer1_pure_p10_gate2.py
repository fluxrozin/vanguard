"""P10 Gate 2 案 B: layer1_pure では prev_loss one-hot を Layer1 に載せない."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from vanguard.analysis.profitability_runner import ModelConfig


def _layer1_pure_base(
    *,
    include_prev_loss_pace: bool = False,
    include_prev_loss_counts: bool = True,
    allow_prev_loss_one_hot_layer1: bool = False,
) -> ModelConfig:
    return ModelConfig(
        layer1_pure=True,
        layer1_banned_features_json="configs/layer1_pure/banned_feature_columns.json",
        include_odds=False,
        include_prev_loss_block=True,
        include_prev_loss_pace=include_prev_loss_pace,
        include_prev_loss_normal=False,
        include_prev_loss_position=False,
        include_prev_loss_trouble=False,
        include_prev_loss_track_bias=False,
        include_prev_loss_condition=False,
        include_prev_loss_counts=include_prev_loss_counts,
        allow_prev_loss_one_hot_layer1=allow_prev_loss_one_hot_layer1,
    )


def test_layer1_pure_counts_only_accepted() -> None:
    cfg = _layer1_pure_base()
    assert cfg.include_prev_loss_counts is True
    assert cfg.allow_prev_loss_one_hot_layer1 is False


def test_layer1_pure_rejects_one_hot_without_allow() -> None:
    with pytest.raises(ValidationError, match="one-hot 6 列は Layer1 禁止"):
        _layer1_pure_base(include_prev_loss_pace=True, include_prev_loss_counts=False)


def test_layer1_pure_one_hot_allowed_for_ablation() -> None:
    cfg = _layer1_pure_base(
        include_prev_loss_pace=True,
        include_prev_loss_counts=False,
        allow_prev_loss_one_hot_layer1=True,
    )
    assert cfg.include_prev_loss_pace is True
