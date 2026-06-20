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


def test_early_stopping_eval_frame_uses_train_inner_split_only() -> None:
    """early stopping eval が outer test 期間を含まないこと."""
    import pandas as pd

    from vanguard.analysis.model import _resolve_early_stopping_eval_frame

    dates = [f"2024-01-{d:02d}" for d in range(1, 21)]
    fit_df = pd.DataFrame(
        {
            "race_date": dates,
            "feature_a": range(20),
            "target_win": [0, 1] * 10,
        }
    )
    eval_df = _resolve_early_stopping_eval_frame(fit_df)
    assert len(eval_df) < len(fit_df)
    assert set(eval_df["race_date"]).issubset(set(fit_df["race_date"]))


def test_early_stopping_eval_frame_excludes_outer_test_dates() -> None:
    """outer test 期間の日付が early stopping eval に混入しないこと (R-leak-001)."""
    import pandas as pd

    from vanguard.analysis.model import _resolve_early_stopping_eval_frame

    fit_dates = [f"2024-01-{d:02d}" for d in range(1, 16)]
    test_dates = [f"2024-01-{d:02d}" for d in range(16, 21)]
    fit_df = pd.DataFrame(
        {
            "race_date": fit_dates,
            "feature_a": range(len(fit_dates)),
            "target_win": [0, 1] * (len(fit_dates) // 2) + [0] * (len(fit_dates) % 2),
        }
    )
    test_df = pd.DataFrame(
        {
            "race_date": test_dates,
            "feature_a": range(100, 100 + len(test_dates)),
            "target_win": [1, 0] * (len(test_dates) // 2) + [1] * (len(test_dates) % 2),
        }
    )
    eval_df = _resolve_early_stopping_eval_frame(fit_df)
    assert set(eval_df["race_date"]).isdisjoint(set(test_df["race_date"]))
