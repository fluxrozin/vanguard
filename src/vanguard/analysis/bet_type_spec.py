"""券種別相対1点掛け金 (BetTypeSpec · C#25 · optimization-design §10.8.2)."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Final, cast

import structlog

from vanguard.models.prediction import BetType

if TYPE_CHECKING:
    import pandas as pd

BetTypeKey = BetType

# v1.1 (2026-06-02 合議案 B 可決). v1 (層 B FAIL) は議事録・layer B 証跡を正本とする.
STAKE_UNIT_MULTIPLIER_V1: Final[dict[BetTypeKey, float]] = {
    "win": 1.5,
    "show": 1.75,
    "frame_quinella": 1.25,
    "quinella": 1.25,
    "wide": 1.75,
    "exacta": 1.5,
    "trio": 1.0,
    "trifecta": 1.0,
}

MIN_STAKE_JPY: Final[int] = 100

_BET_TYPE_SPEC_ENV_KEY = "VANGUARD_BET_TYPE_SPEC"
_BUDGET_NEUTRAL_ENV_KEY = "VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL"

logger = structlog.get_logger()


def is_bet_type_spec_enabled() -> bool:
    """``VANGUARD_BET_TYPE_SPEC=1`` のとき券種別 multiplier を適用する (既定 OFF)."""
    raw = os.getenv(_BET_TYPE_SPEC_ENV_KEY)
    if raw is not None and raw.strip() != "":
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    from vanguard.config import settings_api

    return settings_api.bet_type_spec


def is_bet_type_spec_budget_neutral_enabled() -> bool:
    """``VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`` のとき案 C 予算中立化を適用する (SPEC=1 必須)."""
    raw = os.getenv(_BUDGET_NEUTRAL_ENV_KEY)
    if raw is not None and raw.strip() != "":
        neutral = raw.strip().lower() in {"1", "true", "yes", "on"}
    else:
        from vanguard.config import settings_api

        neutral = settings_api.bet_type_spec_budget_neutral
    if neutral and not is_bet_type_spec_enabled():
        logger.warning("bet_type_spec_budget_neutral は bet_type_spec OFF 時は無効")
        return False
    return neutral


def stake_unit_multiplier(bet_type: BetTypeKey) -> float:
    """v1.1 正本 (合議 2026-06-02 案 B). 未知券種は ValueError (サイレント 1.0 禁止)."""
    try:
        return STAKE_UNIT_MULTIPLIER_V1[bet_type]
    except KeyError as exc:
        msg = f"未知の bet_type: {bet_type!r}"
        raise ValueError(msg) from exc


def _round_down_to_bet_unit(amount_jpy: int, *, bet_unit_jpy: int = MIN_STAKE_JPY) -> int:
    if amount_jpy <= 0:
        return 0
    return max(bet_unit_jpy, int(amount_jpy // bet_unit_jpy) * bet_unit_jpy)


def apply_stake_unit_multiplier(
    base_jpy: int,
    bet_type: BetTypeKey,
    *,
    min_stake_jpy: int = MIN_STAKE_JPY,
) -> int:
    """base_jpy * multiplier を 100 円単位に丸め、min_stake_jpy 以上に clamp する."""
    if base_jpy <= 0:
        return 0
    scaled = int(base_jpy * stake_unit_multiplier(bet_type))
    return _round_down_to_bet_unit(scaled, bet_unit_jpy=min_stake_jpy)


def apply_bet_type_spec_if_enabled(
    base_jpy: int,
    bet_type: BetTypeKey | None,
    *,
    max_cap_jpy: int | None = None,
    min_stake_jpy: int = MIN_STAKE_JPY,
) -> int:
    """フラグ ON かつ bet_type 指定時のみ multiplier を適用し、任意で上限を clamp する."""
    if base_jpy <= 0:
        return 0
    amount = base_jpy
    if is_bet_type_spec_enabled() and bet_type is not None:
        amount = apply_stake_unit_multiplier(base_jpy, bet_type, min_stake_jpy=min_stake_jpy)
    if max_cap_jpy is not None and max_cap_jpy > 0:
        amount = min(amount, max_cap_jpy)
        amount = _round_down_to_bet_unit(amount, bet_unit_jpy=min_stake_jpy)
    return amount


def _apply_shaped_stakes_to_tickets(
    tickets: pd.DataFrame,
    *,
    kelly_max_bet_per_ticket: int,
) -> pd.DataFrame:
    """baseline bet_amount に券種別 multiplier を適用する (案 C 手順 2)."""
    out = tickets.copy()
    cap = kelly_max_bet_per_ticket if kelly_max_bet_per_ticket > 0 else None
    out["bet_amount"] = [
        apply_bet_type_spec_if_enabled(
            int(amt),
            cast(BetTypeKey, str(bt)),
            max_cap_jpy=cap,
        )
        for amt, bt in zip(out["bet_amount"], out["bet_type"], strict=True)
    ]
    return out[out["bet_amount"] > 0].copy()


def apply_bet_type_spec_race_stake_profile(
    tickets: pd.DataFrame,
    *,
    kelly_max_bet_per_ticket: int,
    max_bet_per_race: int,
) -> pd.DataFrame:
    """レース選抜済み tickets に BetTypeSpec (+ 任意で案 C 予算中立化) を適用する.

    - OFF: 入力をそのまま返す
    - ON: multiplier 適用後、NEUTRAL 時は Σbet を baseline 合計に合わせる
    - ON (非 NEUTRAL): Σbet が max_bet_per_race を超えるとき比例縮小
    """
    if tickets.empty or not is_bet_type_spec_enabled():
        return tickets

    out = tickets.copy()
    out["bet_amount_before_bet_type_spec"] = out["bet_amount"].astype(int)
    baseline_total = int(out["bet_amount_before_bet_type_spec"].sum())
    if baseline_total <= 0:
        return out.iloc[0:0].copy()

    shaped = _apply_shaped_stakes_to_tickets(out, kelly_max_bet_per_ticket=kelly_max_bet_per_ticket)
    if shaped.empty:
        return shaped

    if is_bet_type_spec_budget_neutral_enabled():
        from vanguard.analysis.portfolio_simulator import _scale_bet_amounts_to_exact_cap

        return _scale_bet_amounts_to_exact_cap(
            shaped,
            cap=baseline_total,
            max_per_ticket=kelly_max_bet_per_ticket if kelly_max_bet_per_ticket > 0 else None,
        )

    shaped_total = int(shaped["bet_amount"].sum())
    if max_bet_per_race > 0 and shaped_total > max_bet_per_race:
        from vanguard.analysis.portfolio_simulator import _scale_bet_amounts_to_cap

        return _scale_bet_amounts_to_cap(shaped, cap=max_bet_per_race)
    return shaped
