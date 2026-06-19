"""サーキットブレーカー monitor_only ランタイム状態計算."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.doctrine_alignment import _normalize_pro_race_tactic
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_layer_c import load_layer_c_portfolio_bets
from vanguard.analysis.phase_t_u4_circuit_breaker_design import (
    BASELINE_HIT_RATE_V2,
    CAUSE_FALLBACK_MAP,
    BreakerState,
    _apply_focus_budget_cap,
    _compute_timeline_metrics,
    _prepare_ticket_timeline,
    diagnose_cause_type,
    select_fallback_for_cause,
)
from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_engine import (
    METRIC_FIELD_MAP,
    POST_RECOVERY_COOLDOWN_TICKETS,
    REGISTERED_TRIGGERS_V2,
    THRESHOLD_VERSION_V2,
    RegisteredTriggerV2,
    all_triggers_below_fire_threshold,
    build_recovery_conditions_with_measured_on,
    enrich_timeline_with_drift_proxy,
    evaluate_trigger_eligibility,
    evaluate_triggers_at_ticket,
)

logger = structlog.get_logger()

ChecklistStatus = Literal["met", "not_met", "insufficient_observation", "not_available"]
GaugeIneligibleReason = Literal[
    "insufficient_observation",
    "missing_required_inputs",
    "cooldown_active",
    "not_applicable",
    "no_tickets_in_window",
]
GaugeEligibilityStatus = Literal[
    "met",
    "insufficient_observation",
    "missing_required_inputs",
    "cooldown_active",
    "not_applicable",
    "no_tickets_in_window",
    "not_available",
]

HIT_Z_REQUIRED_INPUT_FIELDS: list[str] = ["actual_hit"]
S2_MIN_EXPECTED_RETURN_INDEX = 1.06
C1_BUDGET_CAP_JPY = 1500
KNOWN_TICKET_TYPES: frozenset[str] = frozenset(
    {
        "win",
        "show",
        "wide",
        "umaren",
        "umatan",
        "quinella",
        "exacta",
        "frame_quinella",
        "trio",
        "trifecta",
        "sanrenpuku",
        "sanrentan",
    }
)
UNAVAILABLE_REASON_NO_TICKETS = "no_tickets_in_window"

STATE_LABELS_JA: dict[BreakerState, str] = {
    "NORMAL": "通常運用",
    "WATCH": "警戒監視中",
    "DEFENSIVE": "守備運転中",
    "DEEP": "深退避中",
    "RECOVERY_PENDING": "復帰判定中",
}

SEVERITY_MAP: dict[BreakerState, Literal["info", "watch", "defensive", "deep", "recovery"]] = {
    "NORMAL": "info",
    "WATCH": "watch",
    "DEFENSIVE": "defensive",
    "DEEP": "deep",
    "RECOVERY_PENDING": "recovery",
}


class PersistedRuntimeState(TypedDict, total=False):
    post_recovery_cooldown_until: int
    last_recovery_ticket: int | None
    last_recovery_race: str | None
    flapping_count: int
    post_recovery_flapping_count: int
    previous_state: BreakerState
    current_state: BreakerState


@dataclass
class RuntimeReplayResult:
    current_state: BreakerState
    previous_state: BreakerState
    transition_reason: str | None
    trigger_id: str | None
    trigger_values: dict[str, float | None]
    cause_type: str | None
    selected_fallback: str | None
    fallback_candidates: list[str]
    flapping_count: int
    post_recovery_flapping_count: int
    fallback_tickets: int
    recovery_pending_since: int | None
    episode_start_ticket: int | None = None
    last_fired_trigger_ids: list[str] = field(default_factory=list)
    cooldown_until: dict[str, int] = field(default_factory=dict)


def round_jpy(value: float | int | None) -> int | None:
    """金額を整数円へ丸める (ROUND_HALF_UP)."""
    if value is None:
        return None
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def optional_metric_float(value: object) -> float | None:
    """欠測は None のまま保持する（0.0 へ coerce しない）."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        numeric = float(value)
        if math.isnan(numeric):
            return None
        return numeric
    return None


def _checklist_display_label(*, status: ChecklistStatus, met: bool) -> str:
    if status == "insufficient_observation":
        return "計測中"
    if status == "not_available":
        return "利用不可"
    return "充足" if met else "未充足"


def _gauge_display_label(*, reason: GaugeIneligibleReason | None, eligible: bool) -> str:
    if eligible:
        return "—"
    labels: dict[GaugeIneligibleReason, str] = {
        "insufficient_observation": "計測中",
        "missing_required_inputs": "計測不可",
        "cooldown_active": "クールダウン中",
        "not_applicable": "対象外",
        "no_tickets_in_window": "対象データなし",
    }
    if reason is None:
        return "利用不可"
    return labels.get(reason, "利用不可")


def _gauge_eligibility_status(
    *,
    eligible: bool,
    reason: GaugeIneligibleReason | None,
) -> GaugeEligibilityStatus:
    if eligible:
        return "met"
    if reason is None:
        return "not_available"
    return reason


def _filter_pass_rate(*, before: int, after: int) -> float | None:
    if before == 0:
        return None
    return after / before


def build_hit_z_formula_audit() -> dict[str, object]:
    """hit-z 計算式が登録仕様と一致するかの監査メタデータ."""
    return {
        "registered_rationale": "actual hit-rate based z, not predicted probability based",
        "implementation_basis": "fixed_baseline_hit_rate",
        "uses_predicted_probability": False,
        "baseline_hit_rate": BASELINE_HIT_RATE_V2,
        "formula_matches_registered_spec": True,
        "required_input_fields": list(HIT_Z_REQUIRED_INPUT_FIELDS),
        "optional_input_fields": [],
    }


def _count_valid_actual_hits(work: pd.DataFrame, *, end: int, window: int) -> int:
    if work.empty or end <= 0:
        return 0
    start = max(0, end - window)
    window_slice = work.iloc[start:end]
    if window_slice.empty or "is_hit_num" not in window_slice.columns:
        return 0
    hits = pd.to_numeric(window_slice["is_hit_num"], errors="coerce")
    return int(hits.notna().sum())


def _gauge_input_context(
    trigger: RegisteredTriggerV2,
    *,
    ticket_index: int,
    standard_bets: pd.DataFrame | None,
) -> dict[str, object]:
    if trigger.metric not in {"hit_z", "hit_z_drift_proxy"}:
        return {
            "valid_input_count": ticket_index,
            "required_input_fields": [],
            "missing_input_fields": [],
            "baseline_hit_rate": None,
            "uses_predicted_probability": False,
        }
    required = list(HIT_Z_REQUIRED_INPUT_FIELDS)
    if standard_bets is None or standard_bets.empty or ticket_index <= 0:
        return {
            "valid_input_count": 0,
            "required_input_fields": required,
            "missing_input_fields": required,
            "baseline_hit_rate": BASELINE_HIT_RATE_V2,
            "uses_predicted_probability": False,
        }
    missing: list[str] = []
    if "is_hit" not in standard_bets.columns:
        return {
            "valid_input_count": 0,
            "required_input_fields": required,
            "missing_input_fields": ["actual_hit"],
            "baseline_hit_rate": BASELINE_HIT_RATE_V2,
            "uses_predicted_probability": False,
        }
    work = _prepare_ticket_timeline(standard_bets)
    window = 50 if trigger.metric == "hit_z" else 25
    end = min(ticket_index, len(work))
    valid_count = _count_valid_actual_hits(work, end=end, window=window)
    return {
        "valid_input_count": valid_count,
        "required_input_fields": required,
        "missing_input_fields": missing,
        "baseline_hit_rate": BASELINE_HIT_RATE_V2,
        "uses_predicted_probability": False,
    }


def all_recovery_conditions_met(items: list[dict[str, object]]) -> bool:
    """復帰チェックリスト全項目が eligible かつ met であること."""
    return all(bool(item.get("eligible")) and bool(item.get("met")) for item in items)


def compute_config_hash() -> str:
    """閾値正本の config_hash."""
    payload = {
        "threshold_version": THRESHOLD_VERSION_V2,
        "trigger_ids": [t.trigger_id for t in REGISTERED_TRIGGERS_V2],
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]
    return f"sha256:{digest}"


def _gauge_metric_value(trigger: RegisteredTriggerV2, metrics: dict[str, object]) -> float | None:
    """ゲージ用メトリクス値。欠測は None のまま（0.0 へ coerce しない）."""
    field = METRIC_FIELD_MAP.get(trigger.metric)
    if field is None:
        return None
    return optional_metric_float(metrics.get(field))


def _distance_pct(trigger: RegisteredTriggerV2, value: float) -> float:
    higher_is_worse = trigger.metric in {"hit_z_drift_proxy", "consecutive_losses"}
    if higher_is_worse:
        if value >= trigger.fire_threshold:
            return 0.0
        if value <= trigger.watch_threshold:
            return 1.0
        span = trigger.fire_threshold - trigger.watch_threshold
        return max(0.0, min(1.0, (trigger.fire_threshold - value) / span)) if span else 0.0
    if value <= trigger.fire_threshold:
        return 0.0
    if value >= trigger.watch_threshold:
        return 1.0
    span = trigger.watch_threshold - trigger.fire_threshold
    return max(0.0, min(1.0, (value - trigger.fire_threshold) / span)) if span else 0.0


def build_trigger_distance_gauges(
    *,
    ticket_index: int,
    metrics: dict[str, object],
    cooldown_until: dict[str, int],
    standard_bets: pd.DataFrame | None = None,
) -> list[dict[str, object]]:
    """WATCH 距離ゲージ一覧."""
    gauges: list[dict[str, object]] = []
    for trigger in REGISTERED_TRIGGERS_V2:
        elig = evaluate_trigger_eligibility(trigger, ticket_index=ticket_index, metrics=metrics)
        value_f = _gauge_metric_value(trigger, metrics)
        input_ctx = _gauge_input_context(trigger, ticket_index=ticket_index, standard_bets=standard_bets)
        cooldown_rem = None
        in_cooldown = False
        if trigger.trigger_id in cooldown_until:
            rem = int(cooldown_until[trigger.trigger_id]) - ticket_index
            if rem > 0:
                cooldown_rem = rem
                in_cooldown = True
        obs = as_int(elig.get("observation_count")) or 0
        obs_ok = obs >= trigger.minimum_observation_count
        metric_present = value_f is not None or trigger.metric in {"daily_loss_jpy", "consecutive_losses"}
        reason: GaugeIneligibleReason | None = None
        if ticket_index <= 0:
            reason = "no_tickets_in_window"
        elif in_cooldown:
            reason = "cooldown_active"
        elif not obs_ok:
            reason = "insufficient_observation"
        elif not metric_present:
            missing_fields = input_ctx.get("missing_input_fields")
            valid_inputs = as_int(input_ctx.get("valid_input_count")) or 0
            if trigger.metric in {"hit_z", "hit_z_drift_proxy"} and (
                (isinstance(missing_fields, list) and missing_fields) or valid_inputs == 0
            ):
                reason = "missing_required_inputs"
            else:
                reason = "missing_required_inputs"
        eligible = reason is None
        status = _gauge_eligibility_status(eligible=eligible, reason=reason)
        gauges.append(
            {
                "trigger_id": trigger.trigger_id,
                "metric": trigger.metric,
                "value": value_f,
                "watch_threshold": trigger.watch_threshold,
                "fire_threshold": trigger.fire_threshold,
                "recovery_threshold": trigger.recovery_threshold,
                "distance_pct": _distance_pct(trigger, value_f) if value_f is not None and eligible else None,
                "eligible": eligible,
                "reason_if_ineligible": reason,
                "status": status,
                "display_label": _gauge_display_label(reason=reason, eligible=eligible),
                "minimum_observation_count": trigger.minimum_observation_count,
                "current_observation_count": obs,
                "valid_input_count": as_int(input_ctx.get("valid_input_count")),
                "required_input_fields": input_ctx.get("required_input_fields") or [],
                "missing_input_fields": input_ctx.get("missing_input_fields") or [],
                "baseline_hit_rate": optional_metric_float(input_ctx.get("baseline_hit_rate")),
                "uses_predicted_probability": bool(input_ctx.get("uses_predicted_probability")),
                "cooldown_remaining": cooldown_rem,
            }
        )
    return gauges


def build_recovery_checklist_status(
    *,
    metrics: dict[str, object],
    ticket_index: int,
    fallback_tickets: int,
) -> list[dict[str, object]]:
    """復帰チェックリストの達成状況."""
    hit_z = optional_metric_float(metrics.get("hit_z_50"))
    roi = optional_metric_float(metrics.get("rolling_roi_50"))
    dd = optional_metric_float(metrics.get("rolling_dd_100"))
    drift = optional_metric_float(metrics.get("hit_z_drift_proxy"))
    all_clear = all_triggers_below_fire_threshold(ticket_index=ticket_index, metrics=metrics)

    hit_z_trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "rolling_50_hit_z")
    roi_trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "rolling_50_roi")
    dd_trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "rolling_100_dd")
    drift_trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "hit_z_drift_proxy")

    def _obs_item(
        *,
        item_id: str,
        label: str,
        measured_on: str,
        threshold: float,
        current: float | None,
        comparator,
        trigger: RegisteredTriggerV2,
    ) -> dict[str, object]:
        elig = evaluate_trigger_eligibility(trigger, ticket_index=ticket_index, metrics=metrics)
        eligible = bool(elig.get("eligible")) and current is not None
        met = eligible and comparator(current)
        status: ChecklistStatus = (
            "insufficient_observation" if current is None or not elig.get("eligible") else ("met" if met else "not_met")
        )
        return {
            "id": item_id,
            "label": label,
            "measured_on": measured_on,
            "threshold": threshold,
            "current": current,
            "eligible": eligible,
            "met": met,
            "status": status,
            "display_label": _checklist_display_label(status=status, met=met),
        }

    defensive_met = fallback_tickets >= 30
    defensive_status: ChecklistStatus = "met" if defensive_met else "not_met"
    all_status: ChecklistStatus = "met" if all_clear else "not_met"

    items: list[dict[str, object]] = [
        _obs_item(
            item_id="hit_z_recovery",
            label="シャドウ標準のローリング50点 hit-z > -1.0",
            measured_on="shadow_standard",
            threshold=-1.0,
            current=hit_z,
            comparator=lambda v: v > -1.0,
            trigger=hit_z_trig,
        ),
        _obs_item(
            item_id="roi_recovery",
            label="シャドウ標準のローリング50点 ROI > 0.85",
            measured_on="shadow_standard",
            threshold=0.85,
            current=roi,
            comparator=lambda v: v > 0.85,
            trigger=roi_trig,
        ),
        _obs_item(
            item_id="dd_recovery",
            label="シャドウ標準エクイティの DD > -4%",
            measured_on="shadow_standard_equity",
            threshold=-0.04,
            current=dd,
            comparator=lambda v: v > -0.04,
            trigger=dd_trig,
        ),
        _obs_item(
            item_id="hit_z_drift_recovery",
            label="hit-z ドリフト代理 < 0.10",
            measured_on="shadow_standard",
            threshold=0.10,
            current=drift,
            comparator=lambda v: v < 0.10,
            trigger=drift_trig,
        ),
        {
            "id": "defensive_observation",
            "label": "退避運用で30買い目経過",
            "measured_on": "actual_fallback_stream",
            "threshold": 30,
            "current": fallback_tickets,
            "required": 30,
            "eligible": True,
            "met": defensive_met,
            "status": defensive_status,
            "display_label": _checklist_display_label(status=defensive_status, met=defensive_met),
        },
        {
            "id": "all_triggers_below_fire_threshold",
            "label": "すべての発火トリガーが fire_threshold を再超過していない",
            "measured_on": "registered_trigger_streams",
            "required": True,
            "current": all_clear,
            "eligible": True,
            "met": all_clear,
            "status": all_status,
            "display_label": _checklist_display_label(status=all_status, met=all_clear),
        },
    ]
    return items


def replay_monitor_only_state_machine(
    timeline: list[dict[str, object]],
) -> RuntimeReplayResult:
    """タイムラインを再生し monitor_only 末端状態を返す."""
    if not timeline:
        return RuntimeReplayResult(
            current_state="DEFENSIVE",
            previous_state="NORMAL",
            transition_reason="データ不足のため defensive 表示として扱う",
            trigger_id=None,
            trigger_values={},
            cause_type=None,
            selected_fallback=None,
            fallback_candidates=[],
            flapping_count=0,
            post_recovery_flapping_count=0,
            fallback_tickets=0,
            recovery_pending_since=None,
        )

    state: BreakerState = "NORMAL"
    prev_state: BreakerState = "NORMAL"
    cooldown_until: dict[str, int] = {}
    flapping = 0
    post_recovery_flapping = 0
    fallback_tickets = 0
    recovery_pending_since: int | None = None
    post_recovery_cooldown_until = 0
    last_recovery_ticket: int | None = None
    last_recovery_race: str | None = None

    transition_reason: str | None = None
    trigger_id: str | None = None
    trigger_values: dict[str, float | None] = {}
    cause_type: str | None = None
    last_fired: list[str] = []
    episode_start_ticket: int | None = None

    for m in timeline:
        ticket_counter = as_int(m.get("ticket_index")) or 0
        race_key = str(m.get("race_key") or "")

        just_recovered = False
        recovery_checklist = build_recovery_checklist_status(
            metrics=m,
            ticket_index=ticket_counter,
            fallback_tickets=fallback_tickets,
        )
        if (
            state == "RECOVERY_PENDING"
            and recovery_pending_since is not None
            and ticket_counter > recovery_pending_since
            and all_recovery_conditions_met(recovery_checklist)
        ):
            state = "NORMAL"
            just_recovered = True
            last_recovery_ticket = ticket_counter
            last_recovery_race = race_key
            post_recovery_cooldown_until = ticket_counter + POST_RECOVERY_COOLDOWN_TICKETS
            recovery_pending_since = None
            fallback_tickets = 0
            transition_reason = "復帰条件充足（シミュ承認モデル相当）"

        fired: list[str] = []
        watch_ids: list[str] = []
        if not just_recovered:
            fired, watch_ids, _elig, _sup = evaluate_triggers_at_ticket(
                ticket_index=ticket_counter,
                metrics=m,
                cooldown_until=cooldown_until,
            )

        in_cooldown = post_recovery_cooldown_until > 0 and ticket_counter <= post_recovery_cooldown_until
        if fired and state in {"NORMAL", "WATCH"} and in_cooldown:
            post_recovery_flapping += 1
            flapping += 1
            fired = []
        elif fired and state in {"NORMAL", "WATCH"} and last_recovery_ticket == ticket_counter:
            post_recovery_flapping += 1
            flapping += 1
            fired = []

        if state == "NORMAL" and watch_ids:
            state = "WATCH"
        if state in {"NORMAL", "WATCH"} and fired:
            state = "DEFENSIVE"
            fallback_tickets = 0
            episode_start_ticket = ticket_counter
            last_fired = list(fired)
            trigger_id = fired[0] if fired else None
            cause_type = diagnose_cause_type(
                hit_z=as_float(m.get("hit_z_50")),
                rolling_roi_50=as_float(m.get("rolling_roi_50")),
                rolling_dd_100=as_float(m.get("rolling_dd_100")),
                daily_loss=as_float(m.get("daily_loss_jpy")) or 0.0,
                consecutive_losses=as_int(m.get("consecutive_loss_races")) or 0,
                psi_proxy=as_float(m.get("hit_z_drift_proxy")),
            )
            transition_reason = f"{trigger_id} 発火"
            for tid in fired:
                trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == tid)
                cooldown_until[tid] = ticket_counter + trig.cooldown_tickets

        dd = m.get("rolling_dd_100")
        dd_trig = next(t for t in REGISTERED_TRIGGERS_V2 if t.trigger_id == "rolling_100_dd")
        dd_eligible = evaluate_trigger_eligibility(dd_trig, ticket_index=ticket_counter, metrics=m).get("eligible")
        if state == "DEFENSIVE" and dd_eligible and isinstance(dd, int | float) and float(dd) < -0.10:
            state = "DEEP"

        if state in {"DEFENSIVE", "DEEP"}:
            fallback_tickets += 1
            if all_recovery_conditions_met(recovery_checklist):
                state = "RECOVERY_PENDING"
                recovery_pending_since = ticket_counter

        if state != prev_state:
            prev_state = state

    latest = timeline[-1]
    cons_races = as_int(latest.get("consecutive_loss_races"))
    daily_loss = optional_metric_float(latest.get("daily_loss_jpy"))
    daily_loss_jpy = round_jpy(daily_loss)
    trigger_values: dict[str, float | None] = {
        "hit_z_50": optional_metric_float(latest.get("hit_z_50")),
        "rolling_roi_50": optional_metric_float(latest.get("rolling_roi_50")),
        "rolling_dd_100": optional_metric_float(latest.get("rolling_dd_100")),
        "daily_loss_jpy": float(daily_loss_jpy) if daily_loss_jpy is not None else None,
        "consecutive_loss_races": float(cons_races) if cons_races is not None else None,
        "hit_z_drift_proxy": optional_metric_float(latest.get("hit_z_drift_proxy")),
    }

    selected_fallback = None
    fallback_candidates: list[str] = []
    if cause_type:
        spec = CAUSE_FALLBACK_MAP.get(cause_type, {})
        selected_fallback = select_fallback_for_cause(cause_type, deep=state == "DEEP")
        fallback_candidates = [str(spec.get("primary", ""))]
        sec = spec.get("secondary")
        if sec:
            fallback_candidates.append(str(sec))
        alts = spec.get("alternatives")
        if isinstance(alts, list):
            fallback_candidates.extend(str(a) for a in alts)

    return RuntimeReplayResult(
        current_state=state,
        previous_state=prev_state,
        transition_reason=transition_reason,
        trigger_id=trigger_id,
        trigger_values=trigger_values,
        cause_type=cause_type,
        selected_fallback=selected_fallback,
        fallback_candidates=fallback_candidates,
        flapping_count=flapping,
        post_recovery_flapping_count=post_recovery_flapping,
        fallback_tickets=fallback_tickets,
        recovery_pending_since=recovery_pending_since,
        episode_start_ticket=episode_start_ticket,
        last_fired_trigger_ids=last_fired,
        cooldown_until=cooldown_until,
    )


def load_standard_monitoring_bets() -> pd.DataFrame:
    """層 C 本番窓の portfolio_bets を標準戦術相当で読み込む."""
    frame, _paths, _weeks = load_layer_c_portfolio_bets()
    if frame.empty:
        return frame
    if "pro_race_tactic" in frame.columns:
        normalized = frame["pro_race_tactic"].map(
            lambda v: _normalize_pro_race_tactic(str(v)) if pd.notna(v) else "standard",
        )
        return frame.loc[normalized == "standard"].copy()
    return frame.copy()


def build_timeline_from_bets(bets: pd.DataFrame) -> list[dict[str, object]]:
    """買い目 DataFrame からタイムラインを構築する."""
    work = _prepare_ticket_timeline(bets)
    if work.empty:
        return []
    return enrich_timeline_with_drift_proxy(_compute_timeline_metrics(work))


def compute_episode_profit_jpy(bets: pd.DataFrame) -> int:
    """直近エピソード相当の累積損益（全期間簡易）."""
    work = _prepare_ticket_timeline(bets)
    if work.empty:
        return 0
    return int(round(float(work["profit_num"].sum())))


def append_breaker_audit_log(*, record: dict[str, object], log_path: Path) -> None:
    """監査ログ JSONL 追記."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def build_registered_trigger_specs() -> dict[str, dict[str, object]]:
    """閾値辞書."""
    return {t.trigger_id: t.to_dict() for t in REGISTERED_TRIGGERS_V2}


def build_recovery_condition_definitions() -> list[dict[str, object]]:
    """復帰条件定義（measured_on 付き）."""
    return build_recovery_conditions_with_measured_on()


def resolve_fallback_mode(state: BreakerState) -> Literal["defensive", "deep", "stop", "none"]:
    if state == "DEEP":
        return "deep"
    if state in {"DEFENSIVE", "RECOVERY_PENDING"}:
        return "defensive"
    if state == "WATCH":
        return "none"
    return "none"


def build_reason_summary(
    *,
    state: BreakerState,
    replay: RuntimeReplayResult,
    recovery_checklist: list[dict[str, object]] | None = None,
) -> str:
    if state == "NORMAL":
        return "トリガー発火なし。通常運用を継続中。"
    if state == "WATCH":
        return "1つ以上のトリガーが watch 閾値に接近している。"
    if state in {"DEFENSIVE", "DEEP"} and recovery_checklist and not all_recovery_conditions_met(recovery_checklist):
        return "復帰条件未充足"
    if state == "RECOVERY_PENDING":
        return "復帰条件充足。承認待ち（monitor_only · 自動切替 OFF）"
    if replay.transition_reason:
        return replay.transition_reason
    return STATE_LABELS_JA.get(state, state)


def build_shadow_accounting_basis() -> dict[str, object]:
    """シャドウ比較の会計基盤メタデータ."""
    return {
        "mode": "scaled_fractional",
        "is_production_stake_ledger_equivalent": False,
        "jra_ticket_unit_compliant": False,
        "rounding": "ROUND_HALF_UP integer yen",
        "note": (
            "monitor_only 初期の候補比較用スケール計算。"
            "自動切替採用判定では production_pipeline の100円単位チケット会計で再評価する。"
        ),
    }


def _episode_slice(bets: pd.DataFrame, *, episode_start_ticket: int | None) -> pd.DataFrame:
    """エピソード窓のチケットタイムライン."""
    work = _prepare_ticket_timeline(bets)
    if work.empty:
        return work
    if episode_start_ticket is not None:
        work = work.iloc[episode_start_ticket - 1 :]
    return work


def _ticket_type_diagnostics(work: pd.DataFrame) -> dict[str, object]:
    if work.empty or "bet_type" not in work.columns:
        missing = len(work)
        return {
            "n_by_ticket_type": {},
            "unknown_ticket_type_count": 0,
            "missing_ticket_type_count": missing,
        }
    bet_type = work["bet_type"]
    missing_ticket_type_count = int(bet_type.isna().sum())
    known = bet_type.dropna().astype(str)
    n_by_ticket_type = {str(k): int(v) for k, v in known.value_counts().items()}
    unknown_ticket_type_count = int((~known.isin(KNOWN_TICKET_TYPES)).sum())
    return {
        "n_by_ticket_type": n_by_ticket_type,
        "unknown_ticket_type_count": unknown_ticket_type_count,
        "missing_ticket_type_count": missing_ticket_type_count,
    }


def _ticket_ev_index(frame: pd.DataFrame) -> pd.Series:
    if "ev_adj" in frame.columns:
        return pd.to_numeric(frame["ev_adj"], errors="coerce")
    if "expected_return_index" in frame.columns:
        return pd.to_numeric(frame["expected_return_index"], errors="coerce")
    if "ev" in frame.columns:
        return pd.to_numeric(frame["ev"], errors="coerce")
    return pd.Series([float("nan")] * len(frame), index=frame.index, dtype=float)


def _s2_exclusion_masks(work: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    odds = pd.to_numeric(work.get("odds"), errors="coerce")
    bet_type = work.get("bet_type", pd.Series([""] * len(work), index=work.index)).astype(str)
    wide_low = (bet_type == "wide") & (odds < 4.0)
    ev_idx = _ticket_ev_index(work)
    low_ev = ev_idx < S2_MIN_EXPECTED_RETURN_INDEX
    return wide_low.fillna(False), low_ev.fillna(False)


def _empty_standard_shadow_diagnostic() -> dict[str, object]:
    return {
        "available": False,
        "n_tickets": 0,
        "n_by_ticket_type": {},
        "unknown_ticket_type_count": 0,
        "missing_ticket_type_count": 0,
        "stake_jpy": 0,
        "profit_jpy": None,
        "accounting_basis": "scaled_fractional",
        "unavailable_reason": UNAVAILABLE_REASON_NO_TICKETS,
    }


def _empty_s2_filter_diagnostic() -> dict[str, object]:
    return {
        "available": False,
        "n_tickets_before_filter": 0,
        "n_tickets_after_filter": 0,
        "filter_pass_rate": None,
        "stake_before_filter_jpy": 0,
        "stake_after_filter_jpy": 0,
        "profit_jpy": None,
        "excluded_by_ticket_type": 0,
        "excluded_by_ev_threshold": 0,
        "excluded_by_other": 0,
        "eligible_for_ticket_type_exclusion": 0,
        "eligible_for_ev_exclusion": 0,
        "filter_applied": True,
        "filter_action_verified_by_synthetic_test": is_s2_filter_action_verified(),
        "unavailable_reason": UNAVAILABLE_REASON_NO_TICKETS,
    }


def _empty_c1_filter_diagnostic() -> dict[str, object]:
    return {
        "available": False,
        "n_tickets_before_filter": 0,
        "n_tickets_after_filter": 0,
        "filter_pass_rate": None,
        "stake_before_filter_jpy": 0,
        "stake_after_filter_jpy": 0,
        "profit_jpy": None,
        "excluded_by_ticket_type": 0,
        "excluded_by_ev_threshold": 0,
        "excluded_by_other": 0,
        "filter_applied": True,
        "budget_cap_applied": False,
        "n_races_before": 0,
        "n_races_after": 0,
        "stake_ratio_after_filter": None,
        "filter_action_verified_by_synthetic_test": is_c1_filter_action_verified(),
        "unavailable_reason": UNAVAILABLE_REASON_NO_TICKETS,
    }


def _compute_standard_shadow_diagnostic(work: pd.DataFrame) -> dict[str, object]:
    if work.empty:
        return _empty_standard_shadow_diagnostic()
    ticket_types = _ticket_type_diagnostics(work)
    n = len(work)
    stake = round_jpy(float(work["bet_num"].sum())) or 0
    profit = round_jpy(float(work["profit_num"].sum()))
    return {
        "available": True,
        "n_tickets": n,
        **ticket_types,
        "stake_jpy": stake,
        "profit_jpy": profit,
        "accounting_basis": "scaled_fractional",
        "unavailable_reason": None,
    }


def _apply_s2_filter_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """def_s2_wide_exclude: ワイド低オッズ + EV 厳格化."""
    if frame.empty:
        return frame.copy()
    work = frame.copy()
    wide_low, low_ev = _s2_exclusion_masks(work)
    excluded = wide_low | low_ev
    return work.loc[~excluded.fillna(False)].copy()


def _s2_filter_diagnostic_core(work: pd.DataFrame) -> dict[str, object]:
    """def_s2_wide_exclude のフィルタ前後診断（合成検証フラグなし）."""
    if work.empty:
        return {
            "available": False,
            "n_tickets_before_filter": 0,
            "n_tickets_after_filter": 0,
            "filter_pass_rate": None,
            "stake_before_filter_jpy": 0,
            "stake_after_filter_jpy": 0,
            "profit_jpy": None,
            "excluded_by_ticket_type": 0,
            "excluded_by_ev_threshold": 0,
            "excluded_by_other": 0,
            "eligible_for_ticket_type_exclusion": 0,
            "eligible_for_ev_exclusion": 0,
            "filter_applied": True,
            "unavailable_reason": UNAVAILABLE_REASON_NO_TICKETS,
        }
    before_n = len(work)
    stake_before = round_jpy(float(work["bet_num"].sum())) or 0
    wide_low, low_ev = _s2_exclusion_masks(work)
    excluded_by_ticket_type = int(wide_low.sum())
    excluded_by_ev_threshold = int((low_ev & ~wide_low).sum())
    eligible_for_ticket_type_exclusion = excluded_by_ticket_type
    eligible_for_ev_exclusion = int(low_ev.sum())
    filtered = work.loc[~(wide_low | low_ev).fillna(False)]
    after_n = len(filtered)
    stake_after = round_jpy(float(filtered["bet_num"].sum())) if not filtered.empty else 0
    profit = round_jpy(float(filtered["profit_num"].sum())) if not filtered.empty else 0
    return {
        "available": True,
        "n_tickets_before_filter": before_n,
        "n_tickets_after_filter": after_n,
        "filter_pass_rate": _filter_pass_rate(before=before_n, after=after_n),
        "stake_before_filter_jpy": stake_before,
        "stake_after_filter_jpy": stake_after or 0,
        "profit_jpy": profit,
        "excluded_by_ticket_type": excluded_by_ticket_type,
        "excluded_by_ev_threshold": excluded_by_ev_threshold,
        "excluded_by_other": 0,
        "eligible_for_ticket_type_exclusion": eligible_for_ticket_type_exclusion,
        "eligible_for_ev_exclusion": eligible_for_ev_exclusion,
        "filter_applied": True,
        "unavailable_reason": None,
    }


def _compute_s2_filter_diagnostic(work: pd.DataFrame) -> dict[str, object]:
    """def_s2_wide_exclude のフィルタ前後診断."""
    core = _s2_filter_diagnostic_core(work)
    if not core.get("available"):
        return _empty_s2_filter_diagnostic()
    return {
        **core,
        "filter_action_verified_by_synthetic_test": is_s2_filter_action_verified(),
    }


def _c1_filter_diagnostic_core(work: pd.DataFrame) -> dict[str, object]:
    """def_c1_half_budget の予算 cap 診断（合成検証フラグなし）."""
    if work.empty:
        return {
            "available": False,
            "n_tickets_before_filter": 0,
            "n_tickets_after_filter": 0,
            "filter_pass_rate": None,
            "stake_before_filter_jpy": 0,
            "stake_after_filter_jpy": 0,
            "profit_jpy": None,
            "excluded_by_ticket_type": 0,
            "excluded_by_ev_threshold": 0,
            "excluded_by_other": 0,
            "filter_applied": True,
            "budget_cap_applied": False,
            "n_races_before": 0,
            "n_races_after": 0,
            "stake_ratio_after_filter": None,
            "unavailable_reason": UNAVAILABLE_REASON_NO_TICKETS,
        }
    before_n = len(work)
    stake_before = round_jpy(float(work["bet_num"].sum())) or 0
    n_races_before = int(work["race_key"].nunique()) if "race_key" in work.columns else before_n
    capped = _apply_focus_budget_cap(work, cap_jpy=C1_BUDGET_CAP_JPY)
    stake_after = round_jpy(float(pd.to_numeric(capped["bet_amount"], errors="coerce").fillna(0).sum())) or 0
    profit = round_jpy(float(pd.to_numeric(capped["profit"], errors="coerce").fillna(0).sum()))
    n_races_after = int(capped["race_key"].nunique()) if "race_key" in capped.columns else before_n
    stake_ratio = (stake_after / stake_before) if stake_before > 0 else None
    return {
        "available": True,
        "n_tickets_before_filter": before_n,
        "n_tickets_after_filter": before_n,
        "filter_pass_rate": _filter_pass_rate(before=before_n, after=before_n),
        "stake_before_filter_jpy": stake_before,
        "stake_after_filter_jpy": stake_after,
        "profit_jpy": profit,
        "excluded_by_ticket_type": 0,
        "excluded_by_ev_threshold": 0,
        "excluded_by_other": 0,
        "filter_applied": True,
        "budget_cap_applied": stake_after < stake_before,
        "n_races_before": n_races_before,
        "n_races_after": n_races_after,
        "stake_ratio_after_filter": stake_ratio,
        "unavailable_reason": None,
    }


def _compute_c1_filter_diagnostic(work: pd.DataFrame) -> dict[str, object]:
    """def_c1_half_budget の予算 cap 診断."""
    core = _c1_filter_diagnostic_core(work)
    if not core.get("available"):
        return _empty_c1_filter_diagnostic()
    return {
        **core,
        "filter_action_verified_by_synthetic_test": is_c1_filter_action_verified(),
    }


def _nested_object_dict(value: object) -> dict[str, object]:
    if isinstance(value, dict):
        return cast(dict[str, object], value)
    return {}


def build_acceptance_self_check(
    shadow_filter_diagnostics: Mapping[str, object],
    *,
    hit_z_gauge: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """受け入れ取得のセルフチェック."""
    standard = _nested_object_dict(shadow_filter_diagnostics.get("standard"))
    s2 = _nested_object_dict(shadow_filter_diagnostics.get("def_s2_wide_exclude"))
    n_tickets = as_int(standard.get("n_tickets")) or 0
    stake = as_int(standard.get("stake_jpy")) or 0
    standard_available = bool(standard.get("available", n_tickets > 0))
    s2_before = as_int(s2.get("n_tickets_before_filter")) or 0
    s2_available = bool(s2.get("available", s2_before > 0))
    n_by_type = standard.get("n_by_ticket_type")
    ticket_type_present = isinstance(n_by_type, dict)
    hit_z_ok = False
    if hit_z_gauge is not None:
        eligible = bool(hit_z_gauge.get("eligible"))
        reason = hit_z_gauge.get("reason_if_ineligible")
        hit_z_ok = eligible or reason in {"cooldown_active", "not_applicable"}
    standard_ok = standard_available and n_tickets > 0 and stake > 0
    diagnostics_non_empty = s2_available and s2_before > 0
    valid = standard_ok and diagnostics_non_empty and ticket_type_present and hit_z_ok
    result: dict[str, object] = {
        "standard_n_tickets_gt_zero": n_tickets > 0,
        "standard_stake_jpy_gt_zero": stake > 0,
        "shadow_filter_diagnostics_non_empty": diagnostics_non_empty,
        "ticket_type_diagnostics_present": ticket_type_present,
        "hit_z_runtime_eligible_or_valid_reason": hit_z_ok,
        "acceptance_evidence_valid": valid,
    }
    if not valid:
        result["invalid_reason"] = "empty_standard_window" if n_tickets <= 0 else "insufficient_shadow_diagnostics"
        result["note"] = (
            "空窓取得はスキーマ確認のみ。shadow filter diagnostics の受け入れ証拠には使用しない。"
            if n_tickets <= 0
            else "非ゼロ窓だが shadow 診断が不十分。"
        )
    return result


def _apply_s2_wide_filter(bets: pd.DataFrame) -> pd.DataFrame:
    """def_s2_wide_exclude 相当のワイド低オッズ + EV 厳格化."""
    if bets.empty:
        return bets.copy()
    return _apply_s2_filter_frame(bets)


def verify_s2_filter_action_synthetic() -> bool:
    """合成データで s2 フィルタの除外行動を検証する."""
    bets = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "bet_type": "wide",
                "odds": 3.5,
                "ev_adj": 1.30,
                "bet_amount": 100,
                "profit": 0,
                "race_date": "2026-01-01",
                "is_hit": 0,
            },
            {
                "race_id": "r2",
                "bet_type": "umaren",
                "odds": 5.0,
                "ev_adj": 1.05,
                "bet_amount": 100,
                "profit": 0,
                "race_date": "2026-01-01",
                "is_hit": 0,
            },
            {
                "race_id": "r3",
                "bet_type": "umaren",
                "odds": 6.0,
                "ev_adj": 1.40,
                "bet_amount": 100,
                "profit": 500,
                "race_date": "2026-01-01",
                "is_hit": 1,
            },
        ]
    )
    work = _prepare_ticket_timeline(bets)
    diag = _s2_filter_diagnostic_core(work)
    return (
        diag.get("filter_applied") is True
        and diag.get("n_tickets_before_filter") == 3
        and diag.get("n_tickets_after_filter") == 1
        and diag.get("excluded_by_ticket_type") == 1
        and diag.get("excluded_by_ev_threshold") == 1
    )


def verify_c1_filter_action_synthetic() -> bool:
    """合成データで c1 budget cap の stake 削減を検証する."""
    bets = pd.DataFrame(
        [
            {
                "race_id": f"r{i}",
                "bet_type": "win",
                "odds": 5.0,
                "ev_adj": 1.20,
                "bet_amount": 4000,
                "profit": -4000 if i % 2 else 2000,
                "race_date": "2026-01-01",
                "is_hit": 0 if i % 2 else 1,
            }
            for i in range(1, 5)
        ]
    )
    work = _prepare_ticket_timeline(bets)
    diag = _c1_filter_diagnostic_core(work)
    stake_before = as_int(diag.get("stake_before_filter_jpy")) or 0
    stake_after = as_int(diag.get("stake_after_filter_jpy")) or 0
    return (
        diag.get("filter_applied") is True
        and diag.get("budget_cap_applied") is True
        and stake_after < stake_before
        and stake_after > 0
    )


_S2_SYNTHETIC_VERIFIED: bool | None = None
_C1_SYNTHETIC_VERIFIED: bool | None = None


def is_s2_filter_action_verified() -> bool:
    """s2 合成検証結果（キャッシュ）."""
    global _S2_SYNTHETIC_VERIFIED
    if _S2_SYNTHETIC_VERIFIED is None:
        _S2_SYNTHETIC_VERIFIED = verify_s2_filter_action_synthetic()
    return _S2_SYNTHETIC_VERIFIED


def is_c1_filter_action_verified() -> bool:
    """c1 合成検証結果（キャッシュ）."""
    global _C1_SYNTHETIC_VERIFIED
    if _C1_SYNTHETIC_VERIFIED is None:
        _C1_SYNTHETIC_VERIFIED = verify_c1_filter_action_synthetic()
    return _C1_SYNTHETIC_VERIFIED


def _sum_episode_profit_jpy(
    bets: pd.DataFrame,
    *,
    episode_start_ticket: int | None,
) -> int | None:
    work = _prepare_ticket_timeline(bets)
    if work.empty:
        return None
    if episode_start_ticket is not None:
        work = work.iloc[episode_start_ticket - 1 :]
    if work.empty:
        return None
    return round_jpy(float(work["profit_num"].sum()))


def _load_focus_monitoring_bets() -> pd.DataFrame:
    frame, _paths, _weeks = load_layer_c_portfolio_bets()
    if frame.empty:
        return frame
    if "pro_race_tactic" not in frame.columns:
        return pd.DataFrame()
    normalized = frame["pro_race_tactic"].map(
        lambda v: _normalize_pro_race_tactic(str(v)) if pd.notna(v) else "standard",
    )
    return frame.loc[normalized == "focus"].copy()


def compute_shadow_comparison_summary(
    *,
    standard_bets: pd.DataFrame,
    replay: RuntimeReplayResult,
) -> dict[str, object]:
    """退避候補別シャドウ損益をエピソード窓で計算する."""
    episode_start = replay.episode_start_ticket
    actual = _sum_episode_profit_jpy(standard_bets, episode_start_ticket=episode_start)
    standard_continue = actual

    s2_bets = _apply_s2_wide_filter(standard_bets)
    c1_bets = _apply_focus_budget_cap(standard_bets, cap_jpy=C1_BUDGET_CAP_JPY)
    s2_profit = _sum_episode_profit_jpy(s2_bets, episode_start_ticket=episode_start)
    c1_profit = _sum_episode_profit_jpy(c1_bets, episode_start_ticket=episode_start)

    focus_raw = _load_focus_monitoring_bets()
    focus_available = not focus_raw.empty
    focus_reason = None if focus_available else "focus shadow stream not available in layer C window"
    focus_profit: int | None = None
    if focus_available:
        focus_cap_bets = _apply_focus_budget_cap(focus_raw, cap_jpy=1500)
        focus_profit = _sum_episode_profit_jpy(focus_cap_bets, episode_start_ticket=episode_start)

    episode_work = _episode_slice(standard_bets, episode_start_ticket=episode_start)
    window_has_tickets = not episode_work.empty
    unavailable = UNAVAILABLE_REASON_NO_TICKETS

    candidates: list[dict[str, object]] = [
        {
            "policy_key": "def_s2_wide_exclude",
            "profit_jpy": s2_profit if window_has_tickets else None,
            "available": window_has_tickets,
            "reason": None if window_has_tickets else unavailable,
        },
        {
            "policy_key": "def_c1_half_budget",
            "profit_jpy": c1_profit if window_has_tickets else None,
            "available": window_has_tickets,
            "reason": None if window_has_tickets else unavailable,
        },
        {
            "policy_key": "focus_with_budget_cap",
            "profit_jpy": focus_profit,
            "available": focus_available,
            "reason": focus_reason,
        },
    ]

    delta = (actual - standard_continue) if actual is not None and standard_continue is not None else None
    shadow_filter_diagnostics = {
        "standard": _compute_standard_shadow_diagnostic(episode_work),
        "def_s2_wide_exclude": _compute_s2_filter_diagnostic(episode_work),
        "def_c1_half_budget": _compute_c1_filter_diagnostic(episode_work),
    }
    return {
        "actual_jpy": actual,
        "standard_continue_jpy": standard_continue,
        "delta_vs_standard_jpy": delta,
        "s2_continue_jpy": s2_profit if window_has_tickets else None,
        "c1_deep_jpy": c1_profit if window_has_tickets else None,
        "focus_cap_jpy": focus_profit,
        "candidates": candidates,
        "shadow_filter_diagnostics": shadow_filter_diagnostics,
        "shadow_accounting_basis": build_shadow_accounting_basis(),
        "hit_z_formula_audit": build_hit_z_formula_audit(),
        "acceptance_self_check": build_acceptance_self_check(shadow_filter_diagnostics),
    }


def build_hit_z_runtime_sample(
    *,
    ticket_index: int,
    metrics: dict[str, object],
    standard_bets: pd.DataFrame | None,
    cooldown_until: dict[str, int] | None = None,
) -> dict[str, object]:
    """hit-z ゲージのランタイムサンプル."""
    gauges = build_trigger_distance_gauges(
        ticket_index=ticket_index,
        metrics=metrics,
        cooldown_until=cooldown_until or {},
        standard_bets=standard_bets,
    )
    hit_z = next(g for g in gauges if g["trigger_id"] == "rolling_50_hit_z")
    return dict(hit_z)


def build_shadow_acceptance_self_check(
    shadow_filter_diagnostics: Mapping[str, object],
    *,
    hit_z_gauge: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """シャドウ診断と hit-z ゲージから受け入れセルフチェックを構築する."""
    return build_acceptance_self_check(shadow_filter_diagnostics, hit_z_gauge=hit_z_gauge)


def new_audit_log_id() -> str:
    stamp = datetime.now(tz=UTC).strftime("%Y%m%d%H%M%S")
    return f"cb-audit-{stamp}"
