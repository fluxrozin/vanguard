"""dict[str, object] 等からの安全な値取り出し."""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast


def _scalar_item(value: object) -> object | None:
    item_fn = getattr(value, "item", None)
    if callable(item_fn):
        try:
            return item_fn()
        except (AttributeError, TypeError, ValueError):
            return None
    return None


def as_float(value: object, default: float = 0.0) -> float:
    """object を float に変換する."""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    scalar = _scalar_item(value)
    if scalar is not None:
        return as_float(scalar, default)
    try:
        return float(str(value).strip())
    except ValueError:
        return default


def as_int(value: object, default: int = 0) -> int:
    """object を int に変換する."""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    scalar = _scalar_item(value)
    if scalar is not None:
        return as_int(scalar, default)
    try:
        return int(str(value).strip())
    except ValueError:
        return default


def as_dict(value: object) -> dict[str, object]:
    """object を dict[str, object] に変換する."""
    if isinstance(value, dict):
        return cast(dict[str, object], value)
    return {}


def as_mapping(value: object) -> Mapping[str, object]:
    """object を Mapping[str, object] に変換する."""
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def as_list(value: object) -> list[object]:
    """object を list[object] に変換する."""
    if isinstance(value, list):
        return cast(list[object], value)
    return []


def as_dict_list(value: object) -> list[dict[str, object]]:
    """object を dict 行の list に変換する."""
    return [cast(dict[str, object], item) for item in as_list(value) if isinstance(item, dict)]


def as_str(value: object, default: str = "") -> str:
    """object を str に変換する."""
    if value is None:
        return default
    return str(value)


def pandas_scalar_float(value: object, default: float = 0.0) -> float:
    """pandas / numpy 集約結果を float に変換する."""
    return as_float(value, default)


def pandas_scalar_int(value: object, default: int = 0) -> int:
    """pandas / numpy 集約結果を int に変換する."""
    return as_int(value, default)


def screening_effective_from_inversion(excluded_beats_remaining: object) -> bool | None:
    """除外群 ROI > 残存群 ROI の inverted フラグから、スクリーニング有効性を返す."""
    if not isinstance(excluded_beats_remaining, bool):
        return None
    return not excluded_beats_remaining


def fmt_screening_effective(value: object) -> str:
    """スクリーニング有効 (remaining >= excluded) を OK/NG で表示する."""
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "OK" if value else "NG"
    return str(value)
