"""Release B ランタイム状態 (本番 TOML とは独立した var 配下 JSON)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from vanguard.release_b.contract import DEFAULT_CONTRACT


@dataclass
class ReleaseBRuntimeState:
    """予算・停止・rollback の実行時状態."""

    rollback_active: bool = False
    initial_bankroll_jpy: int = DEFAULT_CONTRACT.initial_bankroll_jpy
    equity_jpy: int = DEFAULT_CONTRACT.initial_bankroll_jpy
    peak_equity_jpy: int = DEFAULT_CONTRACT.initial_bankroll_jpy
    consecutive_loss_races: int = 0
    halted_reason: str | None = None
    daily_stake_jpy: dict[str, int] = field(default_factory=dict)
    weekly_stake_jpy: dict[str, int] = field(default_factory=dict)
    monthly_stake_jpy: dict[str, int] = field(default_factory=dict)
    updated_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def current_drawdown_ratio(self) -> float:
        if self.peak_equity_jpy <= 0:
            return 0.0
        return (self.equity_jpy - self.peak_equity_jpy) / float(self.peak_equity_jpy)


def default_state_path() -> Path:
    from vanguard.config import settings_api

    return settings_api.release_b_runtime_state_path


def load_runtime_state(*, path: Path | None = None) -> ReleaseBRuntimeState:
    """状態 JSON を読み込む。無ければ初期状態."""
    target = path or default_state_path()
    if not target.is_file():
        return ReleaseBRuntimeState()
    data = json.loads(target.read_text(encoding="utf-8"))
    return ReleaseBRuntimeState(
        rollback_active=bool(data.get("rollback_active", False)),
        initial_bankroll_jpy=int(data.get("initial_bankroll_jpy", DEFAULT_CONTRACT.initial_bankroll_jpy)),
        equity_jpy=int(data.get("equity_jpy", DEFAULT_CONTRACT.initial_bankroll_jpy)),
        peak_equity_jpy=int(data.get("peak_equity_jpy", DEFAULT_CONTRACT.initial_bankroll_jpy)),
        consecutive_loss_races=int(data.get("consecutive_loss_races", 0)),
        halted_reason=data.get("halted_reason"),
        daily_stake_jpy={str(k): int(v) for k, v in dict(data.get("daily_stake_jpy", {})).items()},
        weekly_stake_jpy={str(k): int(v) for k, v in dict(data.get("weekly_stake_jpy", {})).items()},
        monthly_stake_jpy={str(k): int(v) for k, v in dict(data.get("monthly_stake_jpy", {})).items()},
        updated_at=str(data.get("updated_at", datetime.now(UTC).isoformat())),
    )


def save_runtime_state(state: ReleaseBRuntimeState, *, path: Path | None = None) -> Path:
    """状態 JSON を保存する."""
    target = path or default_state_path()
    state.updated_at = datetime.now(UTC).isoformat()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(asdict(state), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


def set_rollback_active(
    *,
    active: bool,
    path: Path | None = None,
    log_timestamp_utc: datetime | None = None,
) -> ReleaseBRuntimeState:
    """即時 rollback スイッチを切り替える."""
    from vanguard.release_b.logging_store import append_release_b_event

    state = load_runtime_state(path=path)
    state.rollback_active = active
    if active:
        state.halted_reason = "rollback_switch"
    elif state.halted_reason == "rollback_switch":
        state.halted_reason = None
    save_runtime_state(state, path=path)
    rollback_event: dict[str, object] = {
        "event_type": "rollback_triggered",
        "race_id": "__rollback__",
        "race_date": (log_timestamp_utc or datetime.now(UTC)).date().isoformat(),
        "horse_number": 0,
        "detection_score_raw": 0.0,
        "calibrated_score": 0.0,
        "pre_race_odds_t6": 1.0,
        "pre_race_popularity_t6": None,
        "skip_rule_id": "rollback_switch" if active else None,
        "skip_reason": "rollback activated" if active else "rollback cleared",
        "bet_type": "none",
        "bet_amount_jpy": 0,
        "is_purchase": False,
        "is_hit": None,
        "payout_jpy": None,
        "profit_jpy": None,
        "daily_stake_cumulative_jpy": 0,
        "equity_jpy": state.equity_jpy,
        "dry_run": True,
    }
    if log_timestamp_utc is not None:
        rollback_event["timestamp_utc"] = log_timestamp_utc.isoformat()
    append_release_b_event(rollback_event, path=None)
    return state
