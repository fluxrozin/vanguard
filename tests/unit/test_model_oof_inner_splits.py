"""inner OOF の walk-forward 日付分割のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.model import _iter_walk_forward_inner_date_splits


def test_walk_forward_inner_splits_train_precedes_val() -> None:
    """各 inner split で train 日付が val 日付より前のみであること."""
    dates = [f"2024-01-{d:02d}" for d in range(1, 13)]
    splits = _iter_walk_forward_inner_date_splits(dates, n_splits=3)
    assert len(splits) == 2
    for train_dates, val_dates in splits:
        assert train_dates.isdisjoint(val_dates)
        assert max(train_dates) < min(val_dates)


def test_walk_forward_inner_splits_skips_empty_train() -> None:
    """先頭チャンクのみ val の分割は含めないこと."""
    dates = list(range(6))
    splits = _iter_walk_forward_inner_date_splits(dates, n_splits=3)
    assert len(splits) == 2
