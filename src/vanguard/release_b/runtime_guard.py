"""Release B runtime guard — 予算・停止・スキップ条件."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Literal

import numpy as np

from vanguard.release_b.contract import DEFAULT_CONTRACT, ReleaseBContract
from vanguard.release_b.logging_store import append_release_b_event
from vanguard.release_b.runtime_state import ReleaseBRuntimeState, load_runtime_state, save_runtime_state

GuardAction = Literal["display_only", "no_bet", "purchase_allowed"]
ManualPurchasePhase = Literal["submitted", "result"]


@dataclass(frozen=True)
class HorseCandidateInput:
    race_id: str
    race_date: str
    horse_number: int
    detection_score_raw: float
    calibrated_score: float
    pre_race_odds_t6: float
    pre_race_popularity_t6: int | None = None
    residual_lift: float | None = None


@dataclass(frozen=True)
class HorseGuardDecision:
    horse_number: int
    action: GuardAction
    skip_rule_id: str | None
    skip_reason: str | None
    bet_amount_jpy: int
    detection_score_raw: float
    calibrated_score: float
    pre_race_odds_t6: float


@dataclass(frozen=True)
class ReleaseBGuardDecision:
    race_id: str
    race_date: str
    policy_id: str
    rollback_active: bool
    halted: bool
    halt_reason: str | None
    race_action: GuardAction
    horses: tuple[HorseGuardDecision, ...]
    total_bet_jpy: int
    daily_stake_after_jpy: int
    equity_jpy: int
    drawdown_ratio: float


@dataclass(frozen=True)
class ManualPurchaseRecordResult:
    """手動購入ログ記録結果."""

    race_id: str
    race_date: str
    horse_number: int
    phase: ManualPurchasePhase
    bet_amount_jpy: int
    daily_stake_after_jpy: int
    equity_jpy: int
    drawdown_ratio: float
    halted: bool
    halt_reason: str | None


class ReleaseBGuard:
    """Release B ガード評価 (実投票は行わない)."""

    def __init__(
        self,
        *,
        contract: ReleaseBContract = DEFAULT_CONTRACT,
        state: ReleaseBRuntimeState | None = None,
        state_path: Path | None = None,
        log_path: Path | None = None,
    ) -> None:
        self.contract = contract
        self.state_path = state_path
        self.log_path = log_path
        self.state = state or load_runtime_state(path=state_path)

    def _period_keys(self, race_date: str) -> tuple[str, str, str]:
        parsed = date.fromisoformat(race_date)
        iso = parsed.isocalendar()
        return parsed.isoformat(), f"{iso.year}-W{iso.week:02d}", f"{parsed.year:04d}-{parsed.month:02d}"

    def _budget_remaining(self, race_date: str) -> tuple[int, int, int, int]:
        day_key, week_key, month_key = self._period_keys(race_date)
        day_used = self.state.daily_stake_jpy.get(day_key, 0)
        week_used = self.state.weekly_stake_jpy.get(week_key, 0)
        month_used = self.state.monthly_stake_jpy.get(month_key, 0)
        return (
            max(0, self.contract.max_stake_per_day_jpy - day_used),
            max(0, self.contract.max_stake_per_week_jpy - week_used),
            max(0, self.contract.max_stake_per_month_jpy - month_used),
            day_used,
        )

    def _global_halt_reason(self) -> str | None:
        if self.state.rollback_active:
            return "rollback_switch"
        if self.state.halted_reason and self.state.halted_reason != "rollback_switch":
            return self.state.halted_reason
        if self.state.equity_jpy < self.contract.bankroll_floor_jpy:
            return "bankroll_floor"
        dd = self.state.current_drawdown_ratio()
        if dd <= self.contract.runtime_max_drawdown_halt:
            return "runtime_max_drawdown_halt"
        if self.state.consecutive_loss_races >= self.contract.consecutive_loss_races_halt:
            return "consecutive_loss_races_halt"
        return None

    def _select_top2(self, horses: list[HorseCandidateInput]) -> list[HorseCandidateInput]:
        ranked = sorted(horses, key=lambda h: h.detection_score_raw, reverse=True)
        return ranked[: self.contract.top_k_per_race]

    def _lift_threshold(self, horses: list[HorseCandidateInput]) -> float:
        scores = [h.detection_score_raw for h in horses]
        if not scores:
            return 0.0
        return float(np.percentile(scores, 25))

    def evaluate_race(
        self,
        horses: list[HorseCandidateInput],
        *,
        dry_run: bool = True,
        write_logs: bool = True,
        log_timestamp_utc: datetime | None = None,
    ) -> ReleaseBGuardDecision:
        """レース単位でガード判定する (デフォルト dry-run)."""
        if not horses:
            msg = "候補馬が空"
            raise ValueError(msg)
        race_id = horses[0].race_id
        race_date = horses[0].race_date
        halt_reason = self._global_halt_reason()
        top2 = self._select_top2(horses)
        max_cal = max(h.calibrated_score for h in top2)
        lift_floor = self._lift_threshold(horses)
        day_rem, week_rem, month_rem, day_used = self._budget_remaining(race_date)

        horse_decisions: list[HorseGuardDecision] = []
        race_action: GuardAction = "purchase_allowed"
        if halt_reason:
            race_action = "no_bet"
        elif max_cal < self.contract.calibrated_score_floor:
            race_action = "display_only"
        elif min(day_rem, week_rem, month_rem) <= 0:
            race_action = "no_bet"
            halt_reason = "budget_exhausted"

        running_race_stake = 0
        for horse in top2:
            action: GuardAction = race_action
            skip_rule: str | None = None
            skip_reason: str | None = None
            bet_amount = 0

            if action == "purchase_allowed":
                if horse.calibrated_score < self.contract.calibrated_score_floor:
                    action = "display_only"
                    skip_rule = "calibrated_score_floor"
                    skip_reason = "calibrated below race floor"
                elif horse.pre_race_odds_t6 < self.contract.min_odds:
                    action = "no_bet"
                    skip_rule = "min_odds"
                    skip_reason = f"odds {horse.pre_race_odds_t6} < {self.contract.min_odds}"
                elif horse.detection_score_raw < lift_floor:
                    action = "no_bet"
                    skip_rule = "residual_lift_floor"
                    skip_reason = "detection below race p25"
                else:
                    bet_amount = self.contract.stake_per_ticket_jpy
                    if running_race_stake + bet_amount > self.contract.max_stake_per_race_jpy:
                        action = "no_bet"
                        skip_rule = "max_stake_per_race"
                        skip_reason = "race cap exceeded"
                        bet_amount = 0
                    elif bet_amount > min(day_rem, week_rem, month_rem) - running_race_stake:
                        action = "no_bet"
                        skip_rule = "budget_exhausted"
                        skip_reason = "period budget exceeded"
                        bet_amount = 0
                    else:
                        action = "purchase_allowed"
                        running_race_stake += bet_amount

            horse_decisions.append(
                HorseGuardDecision(
                    horse_number=horse.horse_number,
                    action=action,
                    skip_rule_id=skip_rule if action != "purchase_allowed" else None,
                    skip_reason=skip_reason,
                    bet_amount_jpy=bet_amount,
                    detection_score_raw=horse.detection_score_raw,
                    calibrated_score=horse.calibrated_score,
                    pre_race_odds_t6=horse.pre_race_odds_t6,
                )
            )

        total_bet = sum(h.bet_amount_jpy for h in horse_decisions)
        event_type = "recommendation_generated" if race_action == "display_only" else "no_bet_decision"
        if any(h.action == "purchase_allowed" for h in horse_decisions):
            event_type = "recommendation_generated"

        if write_logs:
            for horse in horse_decisions:
                payload: dict[str, object] = {
                    "event_type": event_type if horse.action != "no_bet" else "no_bet_decision",
                    "race_id": race_id,
                    "race_date": race_date,
                    "horse_number": horse.horse_number,
                    "detection_score_raw": horse.detection_score_raw,
                    "calibrated_score": horse.calibrated_score,
                    "pre_race_odds_t6": horse.pre_race_odds_t6,
                    "pre_race_popularity_t6": next(
                        (h.pre_race_popularity_t6 for h in top2 if h.horse_number == horse.horse_number),
                        None,
                    ),
                    "skip_rule_id": horse.skip_rule_id,
                    "skip_reason": horse.skip_reason,
                    "bet_type": "win",
                    "bet_amount_jpy": horse.bet_amount_jpy,
                    "is_purchase": horse.action == "purchase_allowed",
                    "is_hit": None,
                    "payout_jpy": None,
                    "profit_jpy": None,
                    "daily_stake_cumulative_jpy": day_used + total_bet,
                    "equity_jpy": self.state.equity_jpy,
                    "dry_run": dry_run,
                }
                if log_timestamp_utc is not None:
                    payload["timestamp_utc"] = log_timestamp_utc.isoformat()
                append_release_b_event(payload, path=self.log_path)

        return ReleaseBGuardDecision(
            race_id=race_id,
            race_date=race_date,
            policy_id=self.contract.policy_id,
            rollback_active=self.state.rollback_active,
            halted=halt_reason is not None,
            halt_reason=halt_reason,
            race_action=race_action,
            horses=tuple(horse_decisions),
            total_bet_jpy=total_bet,
            daily_stake_after_jpy=day_used + total_bet,
            equity_jpy=self.state.equity_jpy,
            drawdown_ratio=self.state.current_drawdown_ratio(),
        )

    def _persist_state(self) -> None:
        if self.state_path is not None:
            save_runtime_state(self.state, path=self.state_path)

    def _apply_stake(self, race_date: str, bet_amount_jpy: int) -> int:
        day_key, week_key, month_key = self._period_keys(race_date)
        self.state.daily_stake_jpy[day_key] = self.state.daily_stake_jpy.get(day_key, 0) + bet_amount_jpy
        self.state.weekly_stake_jpy[week_key] = self.state.weekly_stake_jpy.get(week_key, 0) + bet_amount_jpy
        self.state.monthly_stake_jpy[month_key] = self.state.monthly_stake_jpy.get(month_key, 0) + bet_amount_jpy
        self._persist_state()
        return self.state.daily_stake_jpy[day_key]

    def record_manual_purchase(
        self,
        *,
        race_id: str,
        race_date: str,
        horse_number: int,
        bet_amount_jpy: int,
        bet_type: str,
        detection_score_raw: float,
        calibrated_score: float,
        pre_race_odds_t6: float,
        phase: ManualPurchasePhase,
        pre_race_popularity_t6: int | None = None,
        payout_jpy: int | None = None,
        is_hit: bool | None = None,
    ) -> ManualPurchaseRecordResult:
        """管理者の手動購入をログし、予算・資産状態を更新する (自動投票は行わない)."""
        halt_reason = self._global_halt_reason()
        day_rem, week_rem, month_rem, day_used = self._budget_remaining(race_date)
        profit_jpy: int | None = None

        if phase == "submitted":
            if bet_amount_jpy != self.contract.stake_per_ticket_jpy:
                msg = f"bet_amount_jpy must be {self.contract.stake_per_ticket_jpy}"
                raise ValueError(msg)
            if halt_reason:
                msg = f"halted: {halt_reason}"
                raise ValueError(msg)
            if bet_amount_jpy > min(day_rem, week_rem, month_rem):
                msg = "period budget exceeded"
                raise ValueError(msg)
            day_used = self._apply_stake(race_date, bet_amount_jpy)
            event_type = "purchase_submitted"
            is_purchase = True
        else:
            if payout_jpy is None or is_hit is None:
                msg = "result phase requires payout_jpy and is_hit"
                raise ValueError(msg)
            profit_jpy = payout_jpy - bet_amount_jpy
            self.state.equity_jpy += profit_jpy
            if self.state.equity_jpy > self.state.peak_equity_jpy:
                self.state.peak_equity_jpy = self.state.equity_jpy
            if is_hit:
                self.state.consecutive_loss_races = 0
            else:
                self.state.consecutive_loss_races += 1
            if self.state.equity_jpy < self.contract.bankroll_floor_jpy:
                self.state.halted_reason = "bankroll_floor"
            dd = self.state.current_drawdown_ratio()
            if dd <= self.contract.runtime_max_drawdown_halt:
                self.state.halted_reason = "runtime_max_drawdown_halt"
            if self.state.consecutive_loss_races >= self.contract.consecutive_loss_races_halt:
                self.state.halted_reason = "consecutive_loss_races_halt"
            self._persist_state()
            event_type = "purchase_result"
            is_purchase = False

        append_release_b_event(
            {
                "event_type": event_type,
                "race_id": race_id,
                "race_date": race_date,
                "horse_number": horse_number,
                "detection_score_raw": detection_score_raw,
                "calibrated_score": calibrated_score,
                "pre_race_odds_t6": pre_race_odds_t6,
                "pre_race_popularity_t6": pre_race_popularity_t6,
                "skip_rule_id": None,
                "skip_reason": None,
                "bet_type": bet_type,
                "bet_amount_jpy": bet_amount_jpy,
                "is_purchase": is_purchase,
                "is_hit": is_hit,
                "payout_jpy": payout_jpy,
                "profit_jpy": profit_jpy,
                "daily_stake_cumulative_jpy": day_used,
                "equity_jpy": self.state.equity_jpy,
                "dry_run": False,
            },
            path=self.log_path,
        )

        halt_reason = self._global_halt_reason()
        return ManualPurchaseRecordResult(
            race_id=race_id,
            race_date=race_date,
            horse_number=horse_number,
            phase=phase,
            bet_amount_jpy=bet_amount_jpy,
            daily_stake_after_jpy=day_used,
            equity_jpy=self.state.equity_jpy,
            drawdown_ratio=self.state.current_drawdown_ratio(),
            halted=halt_reason is not None,
            halt_reason=halt_reason,
        )
