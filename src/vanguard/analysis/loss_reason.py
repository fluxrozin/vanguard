"""敗因タクソノミー 6 値 (Vol.II §05 / Plan §5.10)."""

from __future__ import annotations

from typing import Literal

LossReasonCode = Literal[
    "NORMAL",
    "PACE_UNFAVOR",
    "POSITION_LOSS",
    "TROUBLE",
    "TRACK_BIAS",
    "CONDITION_OFF",
]

LOSS_REASON_CODES: tuple[LossReasonCode, ...] = (
    "NORMAL",
    "PACE_UNFAVOR",
    "POSITION_LOSS",
    "TROUBLE",
    "TRACK_BIAS",
    "CONDITION_OFF",
)


def _as_float(value: object, default: float = 0.0) -> float:
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except ValueError:
        return default


def _as_int(value: object, default: int = 0) -> int:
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


def loss_reason_taxonomy(prev_race: dict[str, object]) -> LossReasonCode:
    """直前走のメタから敗因 6 値を返す (啓発的ルール・Layer1 学習用).

    Args:
        prev_race: ``finish_position``, ``n_horses``, ``margin_lengths``, ``track_condition`` 等.
    """
    finish = _as_int(prev_race.get("finish_position"), 99)
    n_horses = _as_int(prev_race.get("n_horses"), 0)
    margin_f = _as_float(prev_race.get("margin_lengths"), 0.0)

    if finish <= 0 or finish > n_horses:
        return "CONDITION_OFF"

    if margin_f >= 3.0:
        return "TROUBLE"

    if finish == 1:
        return "NORMAL"

    if finish <= 3 and margin_f <= 0.5:
        return "POSITION_LOSS"

    track_cond = str(prev_race.get("track_condition", "")).strip()
    if track_cond in {"3", "4", "重", "不良"} and finish > (n_horses // 2):
        return "TRACK_BIAS"

    pace_hint = str(prev_race.get("pace_scenario", "")).upper()
    if pace_hint in {"HIGH", "FAST"} and finish >= 8:
        return "PACE_UNFAVOR"

    return "NORMAL"


def loss_reason_one_hot(code: LossReasonCode) -> dict[str, bool]:
    """6 値 one-hot 列名 (prev_loss_*) を返す."""
    return {f"prev_loss_{_code_suffix(label)}": code == label for label in LOSS_REASON_CODES}


def _code_suffix(code: LossReasonCode) -> str:
    mapping = {
        "NORMAL": "normal",
        "PACE_UNFAVOR": "pace",
        "POSITION_LOSS": "position",
        "TROUBLE": "trouble",
        "TRACK_BIAS": "track_bias",
        "CONDITION_OFF": "condition",
    }
    return mapping[code]
