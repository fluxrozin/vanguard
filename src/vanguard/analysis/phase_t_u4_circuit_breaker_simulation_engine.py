"""Phase T U4 — サーキットブレーカー シミュレーションエンジン v2."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Literal, TypedDict, cast

import pandas as pd

from vanguard.analysis.auto_halt import (
    build_auto_halt_history_from_bet_rows,
    count_consecutive_losses,
)
from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.metrics_utils import compute_drawdown
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.phase_t_u4_circuit_breaker_design import (
    POLICY_SPECS,
    BreakerState,
    _prepare_ticket_timeline,
    diagnose_cause_type,
)

SIMULATION_ENGINE_VERSION = "u4_cb_sim_v2"
THRESHOLD_VERSION_V2 = "u4_cb_thresholds_v2"
SIMULATION_RECOVERY_APPROVAL_MODEL = "auto_approve_when_checklist_met"
AUTO_HALT_CONSECUTIVE_LOSS_THRESHOLD = 20
FALLBACK_OBSERVATION_TICKETS = 30
POST_RECOVERY_COOLDOWN_TICKETS = 10
TERMINAL_STATUS = "design_adopted_monitor_only_auto_switch_deferred"

CooldownUnit = Literal["tickets", "races"]


@dataclass(frozen=True)
class RegisteredTriggerV2:
    trigger_id: str
    metric: str
    window: int | None
    watch_threshold: float
    fire_threshold: float
    recovery_threshold: float
    minimum_observation_count: int
    cooldown_tickets: int
    cooldown_unit: CooldownUnit
    rationale: str

    def to_dict(self) -> dict[str, object]:
        return {
            "trigger_id": self.trigger_id,
            "metric": self.metric,
            "window": self.window,
            "watch_threshold": self.watch_threshold,
            "fire_threshold": self.fire_threshold,
            "recovery_threshold": self.recovery_threshold,
            "minimum_observation_count": self.minimum_observation_count,
            "cooldown": self.cooldown_tickets,
            "cooldown_unit": self.cooldown_unit,
            "rationale": self.rationale,
            "registered_before_evaluation": True,
        }


REGISTERED_TRIGGERS_V2: tuple[RegisteredTriggerV2, ...] = (
    RegisteredTriggerV2(
        trigger_id="rolling_50_hit_z",
        metric="hit_z",
        window=50,
        watch_threshold=-1.5,
        fire_threshold=-2.0,
        recovery_threshold=-1.0,
        minimum_observation_count=50,
        cooldown_tickets=10,
        cooldown_unit="tickets",
        rationale="実績的中率ベースの較正 z。予測確率ではなく買い目実績から算出する。",
    ),
    RegisteredTriggerV2(
        trigger_id="rolling_50_roi",
        metric="rolling_roi",
        window=50,
        watch_threshold=0.90,
        fire_threshold=0.75,
        recovery_threshold=0.85,
        minimum_observation_count=50,
        cooldown_tickets=10,
        cooldown_unit="tickets",
        rationale="直近50買い目の ROI 平均。単独ではなく DD と併用する。",
    ),
    RegisteredTriggerV2(
        trigger_id="rolling_100_dd",
        metric="rolling_dd",
        window=100,
        watch_threshold=-0.06,
        fire_threshold=-0.08,
        recovery_threshold=-0.04,
        minimum_observation_count=100,
        cooldown_tickets=20,
        cooldown_unit="tickets",
        rationale="直近100買い目窓のトレーリング DD（負値）。",
    ),
    RegisteredTriggerV2(
        trigger_id="daily_loss_jpy",
        metric="daily_loss_jpy",
        window=None,
        watch_threshold=-30_000.0,
        fire_threshold=-50_000.0,
        recovery_threshold=-20_000.0,
        minimum_observation_count=1,
        cooldown_tickets=0,
        cooldown_unit="tickets",
        rationale=(
            "当日累積損失。本番想定日次露出100,000円規模を前提に -50,000円を fire とする。"
            "ホールドアウト上の実投下額では発火頻度が低いため、monitor_only で実測校正する。"
        ),
    ),
    RegisteredTriggerV2(
        trigger_id="consecutive_losses",
        metric="consecutive_losses",
        window=None,
        watch_threshold=12.0,
        fire_threshold=18.0,
        recovery_threshold=6.0,
        minimum_observation_count=18,
        cooldown_tickets=5,
        cooldown_unit="races",
        rationale="レース単位連敗（買い目単位ではない）。深DD型の補助。",
    ),
    RegisteredTriggerV2(
        trigger_id="hit_z_drift_proxy",
        metric="hit_z_drift_proxy",
        window=50,
        watch_threshold=0.14,
        fire_threshold=0.20,
        recovery_threshold=0.10,
        minimum_observation_count=50,
        cooldown_tickets=15,
        cooldown_unit="tickets",
        rationale=(
            "hit-z の短期変化に基づく独自ドリフト代理指標。"
            "特徴量分布 PSI ではない。v1 閾値は monitor_only 蓄積後に再校正する。"
        ),
    ),
)

METRIC_FIELD_MAP: dict[str, str] = {
    "hit_z": "hit_z_50",
    "rolling_roi": "rolling_roi_50",
    "rolling_dd": "rolling_dd_100",
    "daily_loss_jpy": "daily_loss_jpy",
    "consecutive_losses": "consecutive_loss_races",
    "hit_z_drift_proxy": "hit_z_drift_proxy",
}


class SimulationResult(TypedDict, total=False):
    policy_key: str
    policy_label: str
    available: bool
    activation_count: int
    episode_count: int
    total_profit_jpy: int
    total_bet_jpy: int
    standard_total_profit_jpy: int
    roi_pct: float | None
    max_drawdown: float
    standard_max_drawdown: float
    worst_episode_drawdown: float
    max_losing_streak_races: int
    episode_profit_jpy: int | None
    avoided_loss_vs_standard_jpy: int | None
    foregone_gain_vs_standard_jpy: int | None
    false_positive_loss_jpy: int | None
    metric_applicability: dict[str, object]
    shadow_standard_jpy: int
    shadow_s2_jpy: int
    shadow_c1_jpy: int
    shadow_focus_cap_jpy: int
    flapping_count: int
    cooldown_suppressed_count: int
    recovery_pending_count: int
    manual_approval_modeled_count: int
    trigger_episodes: list[dict[str, object]]
    state_transition_log: list[dict[str, object]]


def build_metric_definitions() -> dict[str, object]:
    """派生指標の定義と符号規約。"""
    return {
        "sign_convention": (
            "正値はユーザーにとっての量の大きさ。"
            "avoided_loss の正値=損失回避、foregone_gain の正値=利益逸失、"
            "false_positive_loss の正値=誤発動による不利。"
        ),
        "avoided_loss_vs_standard_jpy": {
            "definition": (
                "エピソード期間中の max(0, tested_policy_profit_jpy - standard_policy_profit_jpy)。"
                "標準が損失のとき、テストポリシーが軽減した分を正値で表す（案A）。"
            ),
            "formula": "max(0, episode_profit_tested - episode_profit_standard)",
            "sign_convention": "正値=損失回避",
        },
        "foregone_gain_vs_standard_jpy": {
            "definition": (
                "エピソード内で標準が正利益だった区間のうち、退避により取り逃した利益合計。全期間差分とは分離する。"
            ),
            "formula": "sum(max(0, std_race_profit) - max(0, tested_race_profit)) over episode races where std_race_profit > 0",
            "sign_convention": "正値=利益逸失",
        },
        "false_positive_loss_jpy": {
            "definition": ("ブレーカー発動区間で標準継続の方が良かった区間の相対損失合計。"),
            "formula": "sum(max(0, std_race_profit - tested_race_profit)) over episode races where std_race_profit > tested_race_profit",
            "sign_convention": "正値=誤発動による不利",
        },
    }


def build_recovery_conditions_with_measured_on() -> list[dict[str, object]]:
    """復帰条件と測定ストリームの正本。"""
    return [
        {
            "id": "hit_z_recovery",
            "label": "シャドウ標準のローリング50点 hit-z > -1.0",
            "measured_on": "shadow_standard",
            "threshold": -1.0,
        },
        {
            "id": "roi_recovery",
            "label": "シャドウ標準のローリング50点 ROI > 0.85",
            "measured_on": "shadow_standard",
            "threshold": 0.85,
        },
        {
            "id": "dd_recovery",
            "label": "シャドウ標準エクイティの DD > -4%",
            "measured_on": "shadow_standard_equity",
            "threshold": -0.04,
        },
        {
            "id": "hit_z_drift_recovery",
            "label": "hit-z ドリフト代理 < 0.10",
            "measured_on": "shadow_standard",
            "threshold": 0.10,
        },
        {
            "id": "defensive_observation",
            "label": "退避運用で30買い目経過",
            "measured_on": "actual_fallback_stream",
            "threshold": FALLBACK_OBSERVATION_TICKETS,
        },
        {
            "id": "all_triggers_below_fire_threshold",
            "label": "すべての発火トリガーが fire_threshold を再超過していない",
            "measured_on": "registered_trigger_streams",
            "required": True,
        },
    ]


def build_post_recovery_cooldown_spec() -> dict[str, object]:
    """復帰直後の再発火防止クールダウン仕様。"""
    return {
        "enabled": True,
        "unit": "tickets",
        "duration": POST_RECOVERY_COOLDOWN_TICKETS,
        "blocks_same_ticket_refire": True,
        "blocks_same_race_refire": True,
        "counts_as_flapping_if_refire_attempted": True,
    }


def build_flapping_definition() -> dict[str, object]:
    """flapping_count の定義正本。"""
    return {
        "counts": [
            "RECOVERY_PENDING → NORMAL 後、同一 ticket での再発火試行",
            "RECOVERY_PENDING → NORMAL 後、同一 race での再発火試行",
            "post_recovery_cooldown 中の再発火試行",
            "NORMAL → DEFENSIVE → RECOVERY_PENDING → NORMAL → DEFENSIVE の短距離往復",
        ],
        "post_recovery_cooldown": build_post_recovery_cooldown_spec(),
    }


def build_future_auto_switch_adoption_criteria() -> dict[str, object]:
    """将来の自動切替有効化採用基準。"""
    return {
        "must_beat_no_breaker": True,
        "must_beat_auto_halt_reference": True,
        "metrics": [
            "total_profit_jpy",
            "max_drawdown",
            "flapping_count",
            "false_positive_loss_jpy",
            "foregone_gain_vs_standard_jpy",
            "operator_ux_risk",
        ],
        "rationale": (
            "no_breaker に勝つだけでは不十分。"
            "auto_halt_reference に対して損益・DD・フラッピング・誤発動・逸失利益の総合で優位であること。"
        ),
    }


def build_daily_loss_jpy_scale_note() -> dict[str, object]:
    """daily_loss_jpy 閾値のスケール根拠。"""
    return {
        "fire_threshold_jpy": -50_000,
        "assumed_daily_exposure_jpy": 100_000,
        "holdout_note": (
            "daily_loss_jpy はホールドアウト実額に対しては発火しにくい。"
            "本番想定資金スケールに依存するため、monitor_only 期間で再校正する。"
        ),
        "production_rationale": ("本番想定日次露出100,000円規模を前提に -50,000円を fire とする。"),
    }


def build_monitor_only_definition() -> dict[str, object]:
    """monitor_only 実装モードの定義。"""
    return {
        "mode": "monitor_only",
        "computes_breaker_state": True,
        "shows_watch_gauges": True,
        "records_shadow_comparison": True,
        "writes_audit_log": True,
        "auto_switches_effective_preset": False,
        "feature_flag_auto_switch": "OFF",
        "rationale": [
            "現行 v1 シミュレーション欠陥修正後も、ホールドアウト窓での循環論法リスクがある。",
            "実効発動数が少なく、発動ポリシー比較の標本が不足している。",
            "閾値 v2 は monitor_only 蓄積後に本番校正する。",
            "初期実装は状態表示・シャドウ比較・監査ログのみとする。",
        ],
    }


def _observation_count(
    trigger: RegisteredTriggerV2,
    *,
    ticket_index: int,
    metrics: Mapping[str, object],
) -> int:
    if trigger.cooldown_unit == "races":
        return as_int(metrics.get("consecutive_loss_races")) or 0
    return ticket_index


def _metric_value(trigger: RegisteredTriggerV2, metrics: Mapping[str, object]) -> float | None:
    field_name = METRIC_FIELD_MAP.get(trigger.metric)
    if field_name is None:
        return None
    return as_float(metrics.get(field_name))


def evaluate_trigger_eligibility(
    trigger: RegisteredTriggerV2,
    *,
    ticket_index: int,
    metrics: Mapping[str, object],
) -> dict[str, object]:
    """トリガーが判定可能かを返す。"""
    obs = _observation_count(trigger, ticket_index=ticket_index, metrics=metrics)
    required = trigger.minimum_observation_count
    value = _metric_value(trigger, metrics)
    metric_ready = value is not None or trigger.metric in {"daily_loss_jpy", "consecutive_losses"}
    eligible = obs >= required and metric_ready
    reason = "eligible" if eligible else "minimum_observation_count_not_met"
    return {
        "trigger_id": trigger.trigger_id,
        "eligible": eligible,
        "reason": reason,
        "observation_count": obs,
        "required": required,
        "cooldown_unit": trigger.cooldown_unit,
        "value": value,
    }


def _trigger_watch_fire(
    trigger: RegisteredTriggerV2,
    value: float,
) -> tuple[bool, bool]:
    """lower-is-worse / higher-is-worse に応じた watch / fire 判定。"""
    higher_is_worse = trigger.metric in {"hit_z_drift_proxy", "consecutive_losses"}
    if higher_is_worse:
        return value >= trigger.watch_threshold, value >= trigger.fire_threshold
    return value <= trigger.watch_threshold, value <= trigger.fire_threshold


def evaluate_triggers_at_ticket(
    *,
    ticket_index: int,
    metrics: Mapping[str, object],
    cooldown_until: Mapping[str, int],
) -> tuple[list[str], list[str], list[dict[str, object]], int]:
    """eligible トリガーの watch / fire と eligibility 一覧を返す。"""
    fired: list[str] = []
    watch_ids: list[str] = []
    eligibility: list[dict[str, object]] = []
    suppressed = 0

    for trigger in REGISTERED_TRIGGERS_V2:
        elig = evaluate_trigger_eligibility(trigger, ticket_index=ticket_index, metrics=metrics)
        eligibility.append(elig)
        if not elig.get("eligible"):
            continue
        value = _metric_value(trigger, metrics)
        if value is None:
            continue
        in_cooldown = ticket_index <= (cooldown_until.get(trigger.trigger_id) or 0)
        watch, fire = _trigger_watch_fire(trigger, value)
        if watch:
            watch_ids.append(trigger.trigger_id)
        if fire:
            if in_cooldown:
                suppressed += 1
            else:
                fired.append(trigger.trigger_id)
    return fired, watch_ids, eligibility, suppressed


def all_triggers_below_fire_threshold(
    *,
    ticket_index: int,
    metrics: Mapping[str, object],
) -> bool:
    """登録済みトリガーがすべて fire 閾値を下回っている（復帰承認用）。"""
    for trigger in REGISTERED_TRIGGERS_V2:
        elig = evaluate_trigger_eligibility(trigger, ticket_index=ticket_index, metrics=metrics)
        if not elig.get("eligible"):
            continue
        value = _metric_value(trigger, metrics)
        if value is None:
            continue
        _watch, fire = _trigger_watch_fire(trigger, value)
        if fire:
            return False
    return True


def _recovery_satisfied_shadow(
    shadow_metrics: Mapping[str, object],
    *,
    fallback_tickets: int,
    ticket_index: int,
    require_all_triggers_clear: bool = False,
) -> bool:
    """シャドウ標準系で復帰チェックリストを評価する。"""
    hit_z = as_float(shadow_metrics.get("hit_z_50"))
    roi = as_float(shadow_metrics.get("rolling_roi_50"))
    dd = as_float(shadow_metrics.get("rolling_dd_100"))
    drift = as_float(shadow_metrics.get("hit_z_drift_proxy"))
    checks = [
        hit_z is not None and hit_z > -1.0,
        roi is not None and roi > 0.85,
        dd is not None and dd > -0.04,
        drift is None or drift < 0.10,
        fallback_tickets >= FALLBACK_OBSERVATION_TICKETS,
    ]
    shadow_ok = sum(checks) >= 4
    if require_all_triggers_clear:
        return shadow_ok and all_triggers_below_fire_threshold(ticket_index=ticket_index, metrics=shadow_metrics)
    return shadow_ok


def _profit_for_race(
    race_key: str,
    stream_key: str | None,
    *,
    lookups: Mapping[str, Mapping[str, tuple[float, float]]],
    stop: bool,
) -> tuple[float, float]:
    if stop or stream_key is None:
        return 0.0, 0.0
    pair = lookups.get(stream_key, {}).get(race_key)
    if pair is None:
        return 0.0, 0.0
    return pair


def _equity_metrics(
    race_profits: Sequence[tuple[str, float]],
) -> dict[str, float | int]:
    """レース日次損益系列から DD 指標を算出する。"""
    if not race_profits:
        return {
            "max_drawdown": 0.0,
            "worst_episode_drawdown": 0.0,
            "max_losing_streak_races": 0,
        }
    daily: dict[str, float] = {}
    for day, profit in race_profits:
        daily[day] = daily.get(day, 0.0) + profit
    daily_series = pd.Series(daily).sort_index()
    max_dd = compute_drawdown(daily_series, initial_capital=INITIAL_CAPITAL_JPY) if not daily_series.empty else 0.0

    streak = 0
    max_streak = 0
    for _day, profit in race_profits:
        if profit < 0:
            streak += 1
            max_streak = max(max_streak, streak)
        else:
            streak = 0

    cumulative = float(INITIAL_CAPITAL_JPY)
    peak = cumulative
    worst_dd = 0.0
    for _day, profit in race_profits:
        cumulative += profit
        peak = max(peak, cumulative)
        dd = (cumulative - peak) / peak if peak > 0 else 0.0
        worst_dd = min(worst_dd, dd)

    return {
        "max_drawdown": round(max_dd, 4),
        "worst_episode_drawdown": round(worst_dd, 4),
        "max_losing_streak_races": max_streak,
    }


@dataclass
class _EpisodeState:
    start_ticket_index: int
    start_date: str
    trigger_ids: list[str]
    cause_type: str
    state_progression: list[str] = field(default_factory=list)
    end_ticket_index: int | None = None
    end_date: str | None = None


def run_policy_simulation_v2(
    *,
    policy: Mapping[str, object],
    standard: pd.DataFrame,
    streams: Mapping[str, pd.DataFrame],
    timeline: Sequence[Mapping[str, object]],
    race_order: pd.DataFrame,
    lookups: Mapping[str, Mapping[str, tuple[float, float]]],
) -> SimulationResult:
    """統一状態機械でポリシー評価を行う（買い目 index = timeline ticket_index）。"""
    policy_key = str(policy.get("key") or "")
    ticket_work = _prepare_ticket_timeline(standard)
    if ticket_work.empty:
        return {"policy_key": policy_key, "available": False}
    _ = race_order

    defensive_stream = str(policy.get("defensive") or "") or None
    deep_stream = str(policy.get("deep") or "") or None
    stop_on_deep = bool(policy.get("stop_on_deep"))
    use_auto_halt = bool(policy.get("use_auto_halt"))
    monitor_only = policy_key in {"monitor_only", "no_breaker"}

    state: BreakerState = "NORMAL"
    prev_state: BreakerState = "NORMAL"
    cooldown_until: dict[str, int] = {}

    activations = 0
    flapping = 0
    post_recovery_flapping = 0
    cooldown_suppressed = 0
    recovery_pending_count = 0
    manual_approval_modeled = 0
    post_recovery_cooldown_until = 0
    last_recovery_ticket: int | None = None
    last_recovery_race: str | None = None

    total_profit = 0.0
    total_bet = 0.0
    standard_total = 0.0
    episode_profit = 0.0
    standard_episode_profit = 0.0
    foregone_gain = 0.0
    false_positive_loss = 0.0
    s2_shadow = 0.0
    c1_shadow = 0.0
    focus_shadow = 0.0

    policy_race_profits: list[tuple[str, float]] = []
    standard_race_profits: list[tuple[str, float]] = []
    episode_race_profits: list[tuple[str, float]] = []

    active_episode: _EpisodeState | None = None
    episodes: list[dict[str, object]] = []
    transition_log: list[dict[str, object]] = []

    fallback_tickets = 0
    auto_halt_active = False
    auto_halt_activations = 0
    recovery_pending_since: int | None = None

    races_accounted: set[str] = set()

    for ticket_counter, (_, ticket_row) in enumerate(ticket_work.iterrows(), start=1):
        race_key = str(ticket_row["race_key"])
        race_date = (
            str(ticket_row["race_date"].date())
            if hasattr(ticket_row["race_date"], "date")
            else str(ticket_row["race_date"])
        )
        shadow_m = next((t for t in timeline if t.get("ticket_index") == ticket_counter), {})

        std_p, std_b = _profit_for_race(race_key, "standard", lookups=lookups, stop=False)
        if race_key not in races_accounted:
            standard_total += std_p
            standard_race_profits.append((race_date, std_p))

        stream_key: str | None = "standard"
        stop = False

        if use_auto_halt:
            ticket_hist_rows: list[dict[str, str]] = []
            for _, tr in ticket_work.iloc[:ticket_counter].iterrows():
                ticket_hist_rows.append(
                    {
                        "bet_amount": str(tr["bet_num"]),
                        "profit": str(tr["profit_num"]),
                    }
                )
            halt_hist = build_auto_halt_history_from_bet_rows(ticket_hist_rows)
            next_halt = count_consecutive_losses(halt_hist.bet_wins) >= AUTO_HALT_CONSECUTIVE_LOSS_THRESHOLD
            if next_halt and not auto_halt_active:
                auto_halt_activations += 1
                transition_log.append(
                    {
                        "ticket_index": ticket_counter,
                        "from_state": "NORMAL",
                        "to_state": "AUTO_HALT",
                        "trigger_ids": ["auto_halt_consecutive_losses"],
                    }
                )
            auto_halt_active = next_halt
            stream_key = "standard"
            stop = auto_halt_active
        else:
            just_recovered_this_ticket = False
            if (
                state == "RECOVERY_PENDING"
                and recovery_pending_since is not None
                and ticket_counter > recovery_pending_since
                and _recovery_satisfied_shadow(
                    shadow_m,
                    fallback_tickets=fallback_tickets,
                    ticket_index=ticket_counter,
                    require_all_triggers_clear=True,
                )
            ):
                state = "NORMAL"
                manual_approval_modeled += 1
                just_recovered_this_ticket = True
                last_recovery_ticket = ticket_counter
                last_recovery_race = race_key
                post_recovery_cooldown_until = ticket_counter + POST_RECOVERY_COOLDOWN_TICKETS
                if active_episode is not None:
                    active_episode.end_ticket_index = ticket_counter
                    active_episode.end_date = race_date
                    episodes.append(
                        {
                            "start_ticket_index": active_episode.start_ticket_index,
                            "end_ticket_index": active_episode.end_ticket_index,
                            "start_date": active_episode.start_date,
                            "end_date": active_episode.end_date,
                            "trigger_ids": active_episode.trigger_ids,
                            "cause_type": active_episode.cause_type,
                            "state_progression": active_episode.state_progression,
                        }
                    )
                    active_episode = None
                recovery_pending_since = None
                fallback_tickets = 0
                transition_log.append(
                    {
                        "ticket_index": ticket_counter,
                        "from_state": "RECOVERY_PENDING",
                        "to_state": "NORMAL",
                        "approval": "simulated_auto",
                        "all_triggers_below_fire_threshold": True,
                        "post_recovery_cooldown_until": post_recovery_cooldown_until,
                    }
                )

            fired: list[str] = []
            watch_ids: list[str] = []
            if not just_recovered_this_ticket:
                fired, watch_ids, _elig, suppressed = evaluate_triggers_at_ticket(
                    ticket_index=ticket_counter,
                    metrics=shadow_m,
                    cooldown_until=cooldown_until,
                )
                cooldown_suppressed += suppressed

            in_post_recovery_cooldown = (
                post_recovery_cooldown_until > 0 and ticket_counter <= post_recovery_cooldown_until
            )
            refire_attempt = bool(fired) and state in {"NORMAL", "WATCH"}
            if refire_attempt and in_post_recovery_cooldown:
                post_recovery_flapping += 1
                flapping += 1
                transition_log.append(
                    {
                        "ticket_index": ticket_counter,
                        "from_state": state,
                        "to_state": state,
                        "event": "post_recovery_refire_suppressed",
                        "trigger_ids": fired,
                        "post_recovery_cooldown_until": post_recovery_cooldown_until,
                    }
                )
                fired = []
            elif refire_attempt and last_recovery_ticket == ticket_counter:
                post_recovery_flapping += 1
                flapping += 1
                transition_log.append(
                    {
                        "ticket_index": ticket_counter,
                        "from_state": state,
                        "to_state": state,
                        "event": "same_ticket_refire_suppressed",
                        "trigger_ids": fired,
                    }
                )
                fired = []
            elif refire_attempt and last_recovery_race == race_key and in_post_recovery_cooldown:
                post_recovery_flapping += 1
                flapping += 1
                transition_log.append(
                    {
                        "ticket_index": ticket_counter,
                        "from_state": state,
                        "to_state": state,
                        "event": "same_race_refire_suppressed",
                        "trigger_ids": fired,
                        "race_key": race_key,
                    }
                )
                fired = []

            if state == "NORMAL" and watch_ids:
                state = "WATCH"
            if state in {"NORMAL", "WATCH"} and fired:
                fire_from_state = state
                state = "DEFENSIVE"
                activations += 1
                fallback_tickets = 0
                cause = diagnose_cause_type(
                    hit_z=as_float(shadow_m.get("hit_z_50")),
                    rolling_roi_50=as_float(shadow_m.get("rolling_roi_50")),
                    rolling_dd_100=as_float(shadow_m.get("rolling_dd_100")),
                    daily_loss=as_float(shadow_m.get("daily_loss_jpy")) or 0.0,
                    consecutive_losses=as_int(shadow_m.get("consecutive_loss_races")) or 0,
                    psi_proxy=as_float(shadow_m.get("hit_z_drift_proxy")),
                )
                active_episode = _EpisodeState(
                    start_ticket_index=ticket_counter,
                    start_date=race_date,
                    trigger_ids=fired,
                    cause_type=cause,
                    state_progression=["WATCH", "DEFENSIVE"],
                )
                for tid in fired:
                    trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == tid)
                    cooldown_until[tid] = ticket_counter + trig.cooldown_tickets
                transition_log.append(
                    {
                        "ticket_index": ticket_counter,
                        "from_state": fire_from_state,
                        "to_state": "DEFENSIVE",
                        "trigger_ids": fired,
                        "cause_type": cause,
                    }
                )
                if (
                    last_recovery_ticket is not None
                    and ticket_counter - last_recovery_ticket <= POST_RECOVERY_COOLDOWN_TICKETS * 2
                ):
                    flapping += 1

            dd = as_float(shadow_m.get("rolling_dd_100"))
            dd_trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "rolling_100_dd")
            dd_eligible = evaluate_trigger_eligibility(
                dd_trig,
                ticket_index=ticket_counter,
                metrics=shadow_m,
            ).get("eligible")
            if state == "DEFENSIVE" and dd_eligible and dd is not None and dd < -0.10:
                state = "DEEP"
                if active_episode is not None and "DEEP" not in active_episode.state_progression:
                    active_episode.state_progression.append("DEEP")
                transition_log.append(
                    {
                        "ticket_index": ticket_counter,
                        "from_state": "DEFENSIVE",
                        "to_state": "DEEP",
                        "trigger_ids": ["rolling_100_dd"],
                    }
                )

            if state in {"DEFENSIVE", "DEEP"}:
                fallback_tickets += 1
                if _recovery_satisfied_shadow(
                    shadow_m,
                    fallback_tickets=fallback_tickets,
                    ticket_index=ticket_counter,
                ):
                    state = "RECOVERY_PENDING"
                    recovery_pending_since = ticket_counter
                    recovery_pending_count += 1
                    if active_episode is not None:
                        active_episode.state_progression.append("RECOVERY_PENDING")
                    from_st = "DEEP" if active_episode and "DEEP" in active_episode.state_progression else "DEFENSIVE"
                    transition_log.append(
                        {
                            "ticket_index": ticket_counter,
                            "from_state": from_st,
                            "to_state": "RECOVERY_PENDING",
                            "recovery_model": SIMULATION_RECOVERY_APPROVAL_MODEL,
                        }
                    )

            if monitor_only:
                stream_key = "standard"
                stop = False
            elif state in {"DEFENSIVE", "RECOVERY_PENDING"}:
                stream_key = defensive_stream or "def_s2_wide_exclude"
                stop = False
            elif state == "DEEP":
                stream_key = deep_stream
                stop = stop_on_deep or stream_key is None
            elif state == "WATCH":
                stream_key = "standard"
                stop = False
            else:
                stream_key = "standard"
                stop = False

        if race_key not in races_accounted:
            races_accounted.add(race_key)
            if use_auto_halt:
                act_p = 0.0 if auto_halt_active else std_p
                act_b = 0.0 if auto_halt_active else std_b
            else:
                act_p, act_b = _profit_for_race(
                    race_key,
                    stream_key if stream_key else None,
                    lookups=lookups,
                    stop=stop,
                )
            apply_race_profit = True
        else:
            act_p, act_b = 0.0, 0.0
            apply_race_profit = False

        if state != prev_state:
            if prev_state in {"DEFENSIVE", "DEEP"} and state in {"NORMAL", "WATCH"}:
                flapping += 1
            prev_state = state

        in_episode = active_episode is not None
        if apply_race_profit:
            total_profit += act_p
            total_bet += act_b
            policy_race_profits.append((race_date, act_p))
            if in_episode:
                episode_profit += act_p
                standard_episode_profit += std_p
                episode_race_profits.append((race_date, act_p))
                s2_p, _ = _profit_for_race(race_key, "def_s2_wide_exclude", lookups=lookups, stop=False)
                c1_p, _ = _profit_for_race(race_key, "def_c1_half_budget", lookups=lookups, stop=False)
                foc_p, _ = _profit_for_race(race_key, "focus_cap", lookups=lookups, stop=False)
                s2_shadow += s2_p
                c1_shadow += c1_p
                focus_shadow += foc_p
                if std_p > 0 and act_p < std_p:
                    foregone_gain += std_p - act_p
                if std_p > act_p:
                    false_positive_loss += std_p - act_p

    if active_episode is not None:
        last_date = policy_race_profits[-1][0] if policy_race_profits else active_episode.start_date
        episodes.append(
            {
                "start_ticket_index": active_episode.start_ticket_index,
                "end_ticket_index": ticket_counter,
                "start_date": active_episode.start_date,
                "end_date": last_date,
                "trigger_ids": active_episode.trigger_ids,
                "cause_type": active_episode.cause_type,
                "state_progression": active_episode.state_progression,
                "open_at_window_end": True,
            }
        )

    policy_eq = _equity_metrics(policy_race_profits)
    standard_eq = _equity_metrics(standard_race_profits)
    episode_eq = _equity_metrics(episode_race_profits) if episode_race_profits else {"worst_episode_drawdown": 0.0}

    avoided = max(0, round(episode_profit - standard_episode_profit))
    roi = (total_bet + total_profit) / total_bet if total_bet > 0 else None

    activation_out = auto_halt_activations if use_auto_halt else activations

    episode_metrics_na = use_auto_halt
    result: dict[str, object] = {
        "policy_key": policy_key,
        "policy_label": policy.get("label"),
        "available": True,
        "activation_count": activation_out,
        "episode_count": len(episodes),
        "total_profit_jpy": round(total_profit),
        "total_bet_jpy": round(total_bet),
        "standard_total_profit_jpy": round(standard_total),
        "roi_pct": round((roi or 0.0) * 100.0, 4) if roi is not None else None,
        "max_drawdown": policy_eq["max_drawdown"],
        "standard_max_drawdown": standard_eq["max_drawdown"],
        "worst_episode_drawdown": episode_eq.get("worst_episode_drawdown", 0.0),
        "max_losing_streak_races": int(policy_eq["max_losing_streak_races"]),
        "flapping_count": flapping,
        "post_recovery_flapping_count": post_recovery_flapping,
        "cooldown_suppressed_count": cooldown_suppressed,
        "recovery_pending_count": recovery_pending_count,
        "manual_approval_modeled_count": manual_approval_modeled,
        "trigger_episodes": episodes,
        "state_transition_log": transition_log,
    }
    if episode_metrics_na:
        result.update(
            {
                "episode_profit_jpy": None,
                "avoided_loss_vs_standard_jpy": None,
                "foregone_gain_vs_standard_jpy": None,
                "false_positive_loss_jpy": None,
                "shadow_standard_jpy": None,
                "shadow_s2_jpy": None,
                "shadow_c1_jpy": None,
                "shadow_focus_cap_jpy": None,
                "metric_applicability": {
                    "episode_metrics": "not_applicable",
                    "reason": ("auto_halt_reference はサーキットブレーカー状態機械とは別系統の参考停止機構であるため"),
                },
            }
        )
    else:
        result.update(
            {
                "episode_profit_jpy": round(episode_profit),
                "avoided_loss_vs_standard_jpy": avoided,
                "foregone_gain_vs_standard_jpy": round(foregone_gain),
                "false_positive_loss_jpy": round(false_positive_loss),
                "shadow_standard_jpy": round(standard_episode_profit),
                "shadow_s2_jpy": round(s2_shadow),
                "shadow_c1_jpy": round(c1_shadow),
                "shadow_focus_cap_jpy": round(focus_shadow),
            }
        )

    return cast(SimulationResult, result)


def run_reference_simulation_v2(
    *,
    standard: pd.DataFrame,
    streams: Mapping[str, pd.DataFrame],
    timeline: Sequence[Mapping[str, object]],
    race_order: pd.DataFrame,
    lookups: Mapping[str, Mapping[str, tuple[float, float]]],
) -> dict[str, object]:
    """全ポリシー + monitor_only の固定シミュレーションを実行する。"""
    monitor_spec: dict[str, object] = {
        "key": "monitor_only",
        "label": "monitor_only（自動切替なし）",
        "defensive": None,
        "deep": None,
        "stop_on_deep": False,
    }
    specs = [monitor_spec, *POLICY_SPECS]
    rows = [
        run_policy_simulation_v2(
            policy=spec,
            standard=standard,
            streams=streams,
            timeline=timeline,
            race_order=race_order,
            lookups=lookups,
        )
        for spec in specs
    ]
    # 代表エピソードは monitor_only の遷移ログから（状態機械はポリシー非依存）
    ref = next((r for r in rows if r.get("policy_key") == "monitor_only"), rows[0])
    return {
        "policy_comparison_fixed": rows,
        "trigger_episodes": ref.get("trigger_episodes") or [],
        "state_transition_log": ref.get("state_transition_log") or [],
        "reference_policy_key": "monitor_only",
    }


def enrich_timeline_with_drift_proxy(metrics: list[dict[str, object]]) -> list[dict[str, object]]:
    """タイムラインに hit_z_drift_proxy を付与する（旧 psi_proxy 互換）。"""
    out: list[dict[str, object]] = []
    for m in metrics:
        item = dict(m)
        if "hit_z_drift_proxy" not in item:
            item["hit_z_drift_proxy"] = item.get("psi_proxy")
        out.append(item)
    return out
