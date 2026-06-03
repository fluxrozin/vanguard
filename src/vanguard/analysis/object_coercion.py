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
