"""外側 OOF の walk-forward 日付分割のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.model import MIN_TRAIN_DAYS, _iter_walk_forward_outer_date_splits


def test_walk_forward_outer_splits_train_precedes_test() -> None:
    """各 outer split で train 日付が test 日付より前のみであること."""
    dates = [f"2024-01-{d:02d}" for d in range(1, 46)]
    splits = _iter_walk_forward_outer_date_splits(dates, fold_size_days=7)
    assert len(splits) >= 2
    for train_dates, test_dates in splits:
        assert train_dates
        assert test_dates
        assert max(train_dates) < min(test_dates)


def test_walk_forward_outer_splits_starts_after_min_train_days() -> None:
    """最初の test 窓は MIN_TRAIN_DAYS 日目から始まること."""
    dates = list(range(50))
    splits = _iter_walk_forward_outer_date_splits(dates, fold_size_days=5)
    assert splits
    first_train, first_test = splits[0]
    assert len(first_train) == MIN_TRAIN_DAYS
    assert first_test[0] == MIN_TRAIN_DAYS


def test_walk_forward_outer_splits_non_overlapping_test_windows() -> None:
    """test 窓が重複せず fold_size_days ずつ進むこと."""
    dates: list[int] = list(range(40))
    fold_size = 5
    splits = _iter_walk_forward_outer_date_splits(dates, fold_size_days=fold_size)
    prev_test_end: int | None = None
    for _train, test in splits:
        assert len(test) <= fold_size
        if prev_test_end is not None:
            assert test[0] == prev_test_end
        prev_test_end = test[-1] + 1
