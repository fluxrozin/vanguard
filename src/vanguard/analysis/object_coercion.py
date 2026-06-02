"""dict[str, object] 等からの安全な値取り出し."""

from __future__ import annotations

from typing import cast


def as_float(value: object, default: float = 0.0) -> float:
    """object を float に変換する."""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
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
    try:
        return int(str(value).strip())
    except ValueError:
        return default


def as_dict(value: object) -> dict[str, object]:
    """object を dict[str, object] に変換する."""
    if isinstance(value, dict):
        return cast(dict[str, object], value)
    return {}


def as_list(value: object) -> list[object]:
    """object を list[object] に変換する."""
    if isinstance(value, list):
        return cast(list[object], value)
    return []


def as_str(value: object, default: str = "") -> str:
    """object を str に変換する."""
    if value is None:
        return default
    return str(value)
