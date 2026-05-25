"""¼ Kelly 用 bankroll 月次更新 (Plan §5.1.4 / operations-guide §4.3.1)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

StakingModeRecommendation = Literal["unchanged", "fixed_halt"]


class BankrollLogEntry(TypedDict):
    updated_at: str
    month_label: str
    month_end_net_worth: int
    previous_kelly_bankroll: int
    new_kelly_bankroll: int
    initial_kelly_bankroll: int
    floor_kelly_bankroll: int
    delta_applied: int
    update_reason: str
    staking_mode_recommendation: StakingModeRecommendation
    portfolio_toml_path: str


@dataclass(frozen=True)
class BankrollUpdateResult:
    previous_kelly_bankroll: int
    new_kelly_bankroll: int
    initial_kelly_bankroll: int
    floor_kelly_bankroll: int
    delta_applied: int
    update_reason: str
    staking_mode_recommendation: StakingModeRecommendation
    changed: bool


def compute_kelly_bankroll_update(
    *,
    current_kelly_bankroll: int,
    initial_kelly_bankroll: int,
    month_end_net_worth: int,
    increase_reflect_ratio: float = 0.5,
) -> BankrollUpdateResult:
    """前月末純資金に基づき kelly_bankroll 更新値を計算する."""
    if current_kelly_bankroll < 1 or initial_kelly_bankroll < 1:
        msg = "kelly_bankroll は正の整数とする"
        raise ValueError(msg)
    if month_end_net_worth < 0:
        msg = "month_end_net_worth は 0 以上とする"
        raise ValueError(msg)

    floor = initial_kelly_bankroll // 2
    if month_end_net_worth > current_kelly_bankroll:
        delta = round((month_end_net_worth - current_kelly_bankroll) * increase_reflect_ratio)
        new_bankroll = current_kelly_bankroll + delta
        reason = "increase_50pct_reflect"
    elif month_end_net_worth < current_kelly_bankroll:
        new_bankroll = month_end_net_worth
        delta = new_bankroll - current_kelly_bankroll
        reason = "decrease_100pct_reflect"
    else:
        new_bankroll = current_kelly_bankroll
        delta = 0
        reason = "unchanged"

    staking: StakingModeRecommendation = "fixed_halt" if new_bankroll < floor else "unchanged"
    return BankrollUpdateResult(
        previous_kelly_bankroll=current_kelly_bankroll,
        new_kelly_bankroll=new_bankroll,
        initial_kelly_bankroll=initial_kelly_bankroll,
        floor_kelly_bankroll=floor,
        delta_applied=delta,
        update_reason=reason,
        staking_mode_recommendation=staking,
        changed=delta != 0,
    )


def load_initial_kelly_bankroll_from_log(log_path: Path) -> int | None:
    """ログ先頭行の initial_kelly_bankroll を返す (無い場合 None)."""
    if not log_path.is_file():
        return None
    for line in log_path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        payload = json.loads(raw)
        value = payload.get("initial_kelly_bankroll")
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
    return None


def append_bankroll_log_entry(*, log_path: Path, entry: BankrollLogEntry) -> None:
    """bankroll_log.jsonl に 1 行追記する."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def build_log_entry(
    *,
    result: BankrollUpdateResult,
    month_label: str,
    month_end_net_worth: int,
    portfolio_toml_path: Path,
) -> BankrollLogEntry:
    """更新結果からログ行 dict を構築する."""
    return BankrollLogEntry(
        updated_at=datetime.now(tz=UTC).isoformat(),
        month_label=month_label,
        month_end_net_worth=month_end_net_worth,
        previous_kelly_bankroll=result.previous_kelly_bankroll,
        new_kelly_bankroll=result.new_kelly_bankroll,
        initial_kelly_bankroll=result.initial_kelly_bankroll,
        floor_kelly_bankroll=result.floor_kelly_bankroll,
        delta_applied=result.delta_applied,
        update_reason=result.update_reason,
        staking_mode_recommendation=result.staking_mode_recommendation,
        portfolio_toml_path=str(portfolio_toml_path),
    )


_KELLY_BANKROLL_LINE = re.compile(r"^(\s*kelly_bankroll\s*=\s*)\d+(\s*(?:#.*)?)$", re.MULTILINE)


def write_kelly_bankroll_to_toml(*, toml_path: Path, new_kelly_bankroll: int) -> None:
    """TOML の kelly_bankroll 行のみを置換する."""
    text = toml_path.read_text(encoding="utf-8")
    replacement = rf"\g<1>{new_kelly_bankroll}\g<2>"
    new_text, count = _KELLY_BANKROLL_LINE.subn(replacement, text, count=1)
    if count != 1:
        msg = f"kelly_bankroll 行を 1 件特定できない: {toml_path}"
        raise ValueError(msg)
    toml_path.write_text(new_text, encoding="utf-8")
