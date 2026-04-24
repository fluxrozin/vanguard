"""include_prev_scalar_block が interval_days のみに絞ることの検証."""

from __future__ import annotations

from vanguard.analysis.features import _PREV_AND_INTERVAL_COLS, get_feature_columns


def test_include_prev_scalar_block_default_includes_all_prev_interval() -> None:
    cols = get_feature_columns(layer1_pure=True)
    for c in _PREV_AND_INTERVAL_COLS:
        assert c in cols


def test_include_prev_scalar_block_false_drops_prev_scalars_keeps_interval() -> None:
    cols = get_feature_columns(layer1_pure=True, include_prev_scalar_block=False)
    assert "interval_days" in cols
    assert "prev_position" not in cols
    assert "prev_last_3f" not in cols
    assert "prev_speed_nishida" not in cols


def test_include_interval_days_false_keeps_prev_scalars_drops_interval() -> None:
    cols = get_feature_columns(
        layer1_pure=True,
        include_prev_scalar_block=True,
        include_interval_days=False,
    )
    assert "prev_position" in cols
    assert "prev_last_3f" in cols
    assert "prev_speed_nishida" in cols
    assert "interval_days" not in cols


def test_include_interval_days_false_ignored_when_prev_block_off() -> None:
    cols = get_feature_columns(
        layer1_pure=True,
        include_prev_scalar_block=False,
        include_interval_days=False,
    )
    assert "interval_days" in cols
    assert "prev_position" not in cols


def test_include_prev_speed_nishida_false_drops_only_that_column() -> None:
    cols = get_feature_columns(
        layer1_pure=True,
        include_prev_scalar_block=True,
        include_interval_days=True,
        include_prev_speed_nishida=False,
    )
    assert "prev_position" in cols
    assert "prev_last_3f" in cols
    assert "interval_days" in cols
    assert "prev_speed_nishida" not in cols


def test_per_column_drops_ignored_when_prev_block_off() -> None:
    cols = get_feature_columns(
        layer1_pure=True,
        include_prev_scalar_block=False,
        include_prev_position=False,
        include_prev_last_3f=False,
        include_prev_speed_nishida=False,
    )
    assert "interval_days" in cols
    assert "prev_position" not in cols
    assert "prev_last_3f" not in cols
    assert "prev_speed_nishida" not in cols
