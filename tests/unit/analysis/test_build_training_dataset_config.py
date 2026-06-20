"""build_training_dataset RunConfig のリーク防止契約テスト (R-leak-002)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from vanguard.analysis.build_training_dataset import RunConfig


def test_exclude_t30_proxy_rows_defaults_true() -> None:
    """既定で T-30 proxy 行を除外する."""
    cfg = RunConfig()
    assert cfg.exclude_t30_proxy_rows is True


def test_exclude_t30_proxy_rows_false_is_rejected() -> None:
    """確定オッズ proxy 混入経路は RunConfig で禁止される."""
    with pytest.raises(ValidationError, match="exclude_t30_proxy_rows=False"):
        RunConfig(exclude_t30_proxy_rows=False)
