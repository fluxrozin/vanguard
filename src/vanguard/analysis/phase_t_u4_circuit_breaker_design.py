"""Phase T U4 — サーキットブレーカー設計."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.auto_halt import (
    build_auto_halt_history_from_bet_rows,
    count_consecutive_losses,
    rolling_drawdown,
    rolling_roi,
)
from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.metrics_utils import compute_drawdown
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import (
    HOLDOUT_END,
    HOLDOUT_START,
    PRODUCTION_ACCOUNTING,
    _collect_baseline_purchased,
    _collect_design_paths,
    _collect_purchased_for_defensive,
    build_defensive_candidates,
)
from vanguard.analysis.phase_t_u4_stake_accounting_unification import apply_stake_accounting_mode
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe
from vanguard.analysis.portfolio_simulator import load_params_from_toml

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_circuit_breaker_design"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_circuit_breaker_design_v1"
THRESHOLD_VERSION = "u4_cb_thresholds_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_circuit_breaker_design_20260611.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_circuit_breaker_design_20260611.md")
DEFAULT_UI_SPEC = Path("docs/history/design/phase_t_u4/phase_t_u4_circuit_breaker_ui_api_spec_20260611.md")

BreakerState = Literal["NORMAL", "WATCH", "DEFENSIVE", "DEEP", "RECOVERY_PENDING"]
CauseType = Literal[
    "exposure_excess",
    "selection_degradation",
    "calibration_drift",
    "deep_drawdown",
    "data_anomaly",
]
PolicyKey = Literal[
    "no_breaker",
    "std_to_s2",
    "std_to_c1",
    "std_to_focus_cap",
    "std_to_s2_to_c1",
    "std_to_focus_cap_to_c1",
    "std_to_all_stop",
    "auto_halt_reference",
]


@dataclass(frozen=True)
class RegisteredTrigger:
    trigger_id: str
    metric: str
    window: int | None
    watch_threshold: float
    fire_threshold: float
    recovery_threshold: float
    minimum_observation_count: int
    cooldown_tickets: int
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
            "rationale": self.rationale,
            "registered_before_evaluation": True,
        }


# 閾値は評価前に固定登録する（評価後変更禁止）
REGISTERED_TRIGGERS: tuple[RegisteredTrigger, ...] = (
    RegisteredTrigger(
        trigger_id="rolling_50_hit_z",
        metric="hit_z",
        window=50,
        watch_threshold=-1.5,
        fire_threshold=-2.0,
        recovery_threshold=-1.0,
        minimum_observation_count=50,
        cooldown_tickets=10,
        rationale="実績的中率ベースの較正 z。予測確率ではなく買い目実績から算出する。",
    ),
    RegisteredTrigger(
        trigger_id="rolling_50_roi",
        metric="rolling_roi",
        window=50,
        watch_threshold=0.90,
        fire_threshold=0.75,
        recovery_threshold=0.85,
        minimum_observation_count=50,
        cooldown_tickets=10,
        rationale="直近50買い目の ROI 平均。単独ではなく DD と併用する。",
    ),
    RegisteredTrigger(
        trigger_id="rolling_100_dd",
        metric="rolling_dd",
        window=100,
        watch_threshold=-0.06,
        fire_threshold=-0.08,
        recovery_threshold=-0.04,
        minimum_observation_count=100,
        cooldown_tickets=20,
        rationale="直近100買い目窓のトレーリング DD（負値）。",
    ),
    RegisteredTrigger(
        trigger_id="daily_loss_jpy",
        metric="daily_loss_jpy",
        window=None,
        watch_threshold=-30_000.0,
        fire_threshold=-50_000.0,
        recovery_threshold=-20_000.0,
        minimum_observation_count=1,
        cooldown_tickets=0,
        rationale="当日累積損失。露出過多型の補助トリガ。",
    ),
    RegisteredTrigger(
        trigger_id="consecutive_losses",
        metric="consecutive_losses",
        window=None,
        watch_threshold=12.0,
        fire_threshold=18.0,
        recovery_threshold=6.0,
        minimum_observation_count=18,
        cooldown_tickets=5,
        rationale="レース単位連敗（買い目単位ではない）。深DD型の補助。",
    ),
    RegisteredTrigger(
        trigger_id="psi_proxy_hit_z_drift",
        metric="psi_proxy",
        window=50,
        watch_threshold=0.14,
        fire_threshold=0.20,
        recovery_threshold=0.10,
        minimum_observation_count=50,
        cooldown_tickets=15,
        rationale="hit-z 絶対値の短期変化を PSI 代理指標とする（分布ドリフト代理）。",
    ),
)

STATE_MACHINE_SPEC: dict[str, object] = {
    "states": ["NORMAL", "WATCH", "DEFENSIVE", "DEEP", "RECOVERY_PENDING"],
    "auto_transitions": [
        "NORMAL → WATCH",
        "WATCH → DEFENSIVE",
        "DEFENSIVE → DEEP",
        "any → RECOVERY_PENDING (条件充足時のみ、NORMAL へは自動不可)",
    ],
    "manual_transitions": [
        "RECOVERY_PENDING → NORMAL (preview → commit 必須)",
        "DEFENSIVE / DEEP → NORMAL (条件未充足の手動解除: 理由必須・監査ログ)",
    ],
    "asymmetric_principle": "守る方向は自動・即時。戻す方向は人間承認のみ。",
}

CAUSE_FALLBACK_MAP: dict[str, dict[str, object]] = {
    "exposure_excess": {
        "primary": "def_s2_wide_exclude",
        "secondary": "def_c1_half_budget",
        "alternatives": ["standard_with_budget_cap"],
    },
    "selection_degradation": {
        "primary": "def_s2_wide_exclude",
        "secondary": "def_c1_half_budget",
        "alternatives": [],
    },
    "calibration_drift": {
        "primary": "focus_with_budget_cap",
        "secondary": "all_stop",
        "alternatives": ["def_c1_half_budget"],
        "note": "def_s2 / c1 は標準の部分集合フィルタのため較正劣化に弱い",
    },
    "deep_drawdown": {
        "primary": "def_c1_half_budget",
        "secondary": "all_stop",
        "alternatives": ["def_s2_wide_exclude"],
    },
    "data_anomaly": {
        "primary": "all_stop",
        "secondary": "def_c1_half_budget",
        "alternatives": [],
    },
}

POLICY_SPECS: tuple[dict[str, object], ...] = (
    {"key": "no_breaker", "label": "ブレーカーなし", "defensive": None, "deep": None, "stop_on_deep": False},
    {
        "key": "std_to_s2",
        "label": "標準→def_s2",
        "defensive": "def_s2_wide_exclude",
        "deep": "def_s2_wide_exclude",
        "stop_on_deep": False,
    },
    {
        "key": "std_to_c1",
        "label": "標準→c1深退避",
        "defensive": "def_c1_half_budget",
        "deep": "def_c1_half_budget",
        "stop_on_deep": False,
    },
    {
        "key": "std_to_focus_cap",
        "label": "標準→focus+cap",
        "defensive": "focus_cap",
        "deep": "focus_cap",
        "stop_on_deep": False,
    },
    {
        "key": "std_to_s2_to_c1",
        "label": "標準→s2→c1",
        "defensive": "def_s2_wide_exclude",
        "deep": "def_c1_half_budget",
        "stop_on_deep": False,
    },
    {
        "key": "std_to_focus_cap_to_c1",
        "label": "標準→focus+cap→c1",
        "defensive": "focus_cap",
        "deep": "def_c1_half_budget",
        "stop_on_deep": False,
    },
    {"key": "std_to_all_stop", "label": "標準→全停止", "defensive": None, "deep": None, "stop_on_deep": True},
    {
        "key": "auto_halt_reference",
        "label": "auto_halt参考",
        "defensive": None,
        "deep": None,
        "stop_on_deep": True,
        "use_auto_halt": True,
    },
)


class CircuitBreakerDesignArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    accounting_mode: str
    eval_window: dict[str, str]
    threshold_version: str
    registered_triggers: list[dict[str, object]]
    state_machine: dict[str, object]
    cause_fallback_map: dict[str, object]
    subset_filter_constraint: dict[str, object]
    policy_comparison: list[dict[str, object]]
    trigger_episodes: list[dict[str, object]]
    recommended_policy: dict[str, object]
    ui_api_spec_path: str
    ui_api_contract: dict[str, object]
    breaker_state_example: dict[str, object]
    auto_halt_separation: dict[str, object]
    notes: list[str]


def _ticket_probability_column(frame: pd.DataFrame) -> pd.Series:
    if "predicted_probability" in frame.columns:
        return pd.to_numeric(frame["predicted_probability"], errors="coerce").fillna(0.0)
    if "confidence" in frame.columns:
        return pd.to_numeric(frame["confidence"], errors="coerce").fillna(0.0)
    return pd.Series(0.0, index=frame.index, dtype=float)


BASELINE_HIT_RATE_V2 = 0.079


def rolling_hit_z(
    hits: Sequence[float],
    *,
    end_exclusive: int,
    window: int,
    baseline_hit_rate: float = BASELINE_HIT_RATE_V2,
) -> float | None:
    """買い目窓の実績 hit-z を算出する（固定基準率ベース、予測確率は使わない）."""
    start = max(0, end_exclusive - window)
    if end_exclusive - start < window:
        return None
    h_arr = np.asarray(hits[start:end_exclusive], dtype=float)
    n = len(h_arr)
    if n < window:
        return None
    observed_rate = float(np.sum(h_arr)) / n
    expected_rate = baseline_hit_rate
    variance = expected_rate * (1.0 - expected_rate) / n
    if variance <= 1e-12:
        return None
    return (observed_rate - expected_rate) / math.sqrt(variance)


def trigger_distance(
    *,
    metric: str,
    value: float | None,
    watch_threshold: float,
    fire_threshold: float,
    higher_is_worse: bool = False,
) -> dict[str, object]:
    """WATCH ゲージ用の発火線までの距離（0〜1、1=まだ余裕）."""
    if value is None:
        return {"value": None, "distance_pct": None, "fired": False}
    if higher_is_worse:
        span = fire_threshold - watch_threshold
        if span <= 0:
            dist = 1.0 if value < fire_threshold else 0.0
        else:
            dist = (fire_threshold - value) / span
        fired = value >= fire_threshold
        watch = value >= watch_threshold
    else:
        span = watch_threshold - fire_threshold
        if span <= 0:
            dist = 1.0 if value > fire_threshold else 0.0
        else:
            dist = (value - fire_threshold) / span
        fired = value <= fire_threshold
        watch = value <= watch_threshold
    dist_clamped = max(0.0, min(1.0, dist))
    return {
        "value": round(value, 4),
        "watch_threshold": watch_threshold,
        "fire_threshold": fire_threshold,
        "distance_pct": round(dist_clamped * 100.0, 1),
        "in_watch": watch,
        "fired": fired,
    }


def diagnose_cause_type(
    *,
    hit_z: float | None,
    rolling_roi_50: float | None,
    rolling_dd_100: float | None,
    daily_loss: float,
    consecutive_losses: int,
    psi_proxy: float | None,
) -> CauseType:
    """発火時の原因種別を診断する."""
    if psi_proxy is not None and psi_proxy >= 0.20 and hit_z is not None and hit_z <= -2.0:
        return "calibration_drift"
    if rolling_dd_100 is not None and rolling_dd_100 <= -0.08:
        return "deep_drawdown"
    if daily_loss <= -50_000:
        return "exposure_excess"
    if consecutive_losses >= 18:
        return "deep_drawdown"
    if hit_z is not None and hit_z <= -2.0 and rolling_roi_50 is not None and rolling_roi_50 < 0.80:
        return "calibration_drift"
    if rolling_roi_50 is not None and rolling_roi_50 < 0.75:
        return "selection_degradation"
    return "selection_degradation"


def select_fallback_for_cause(cause: CauseType, *, deep: bool) -> str:
    """原因種別と深さから退避先キーを選ぶ."""
    spec = CAUSE_FALLBACK_MAP[cause]
    if deep:
        return str(spec.get("secondary") or spec.get("primary"))
    return str(spec.get("primary"))


def _prepare_ticket_timeline(tickets: pd.DataFrame) -> pd.DataFrame:
    if tickets.empty:
        return tickets.copy()
    work = tickets.copy()
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    work = work.dropna(subset=["race_date"]).sort_values(["race_date", "race_id"])
    work["p"] = _ticket_probability_column(work).clip(0.0, 1.0)
    work["is_hit_num"] = pd.to_numeric(work["is_hit"], errors="coerce").fillna(0.0)
    work["profit_num"] = pd.to_numeric(work["profit"], errors="coerce").fillna(0.0)
    work["bet_num"] = pd.to_numeric(work["bet_amount"], errors="coerce").fillna(0.0)
    work["race_key"] = work["race_id"].astype(str)
    return work.reset_index(drop=True)


def _race_profit_lookup(frame: pd.DataFrame) -> dict[str, tuple[float, float]]:
    if frame.empty:
        return {}
    grp = frame.groupby("race_key", observed=True).agg(
        profit=("profit_num", "sum"),
        bet=("bet_num", "sum"),
    )
    return {str(k): (float(v.profit), float(v.bet)) for k, v in grp.iterrows()}


def _apply_focus_budget_cap(tickets: pd.DataFrame, *, cap_jpy: int = 1500) -> pd.DataFrame:
    if tickets.empty:
        return tickets.copy()
    out = tickets.copy()
    out["bet_amount"] = pd.to_numeric(out["bet_amount"], errors="coerce").fillna(0.0).clip(upper=cap_jpy).astype(int)
    if "profit" in out.columns and "bet_amount" in out.columns:
        # 払戻は比例縮小の簡易近似（cap 適用時）
        orig = pd.to_numeric(tickets["bet_amount"], errors="coerce").fillna(0.0)
        scaled = pd.to_numeric(out["bet_amount"], errors="coerce").fillna(0.0)
        ratio = np.where(orig > 0, scaled / orig, 1.0)
        out["profit"] = (pd.to_numeric(out["profit"], errors="coerce").fillna(0.0) * ratio).astype(int)
    return out


def _build_stream_lookup(
    streams: Mapping[str, pd.DataFrame],
) -> dict[str, dict[str, tuple[float, float]]]:
    return {key: _race_profit_lookup(_prepare_ticket_timeline(df)) for key, df in streams.items()}


def _compute_timeline_metrics(standard: pd.DataFrame) -> list[dict[str, object]]:
    """標準ストリーム上の買い目単位メトリクス系列."""
    work = _prepare_ticket_timeline(standard)
    if work.empty:
        return []
    hits = work["is_hit_num"].tolist()
    bet_rows: list[dict[str, str]] = []
    equity = [float(INITIAL_CAPITAL_JPY)]
    cumulative = float(INITIAL_CAPITAL_JPY)
    daily_profit: dict[str, float] = {}
    race_seen: set[str] = set()
    race_loss_streak = 0
    metrics: list[dict[str, object]] = []

    for idx, (_, row) in enumerate(work.iterrows(), start=1):
        bet = float(row["bet_num"])
        profit = float(row["profit_num"])
        race_key = str(row["race_key"])
        day = str(row["race_date"].date())
        bet_rows.append({"bet_amount": str(bet), "profit": str(profit)})
        hist = build_auto_halt_history_from_bet_rows(bet_rows)
        hit_z = rolling_hit_z(hits, end_exclusive=idx, window=50)
        roi50 = rolling_roi(hist.bet_rois, window=50)
        dd100 = rolling_drawdown(hist.equity_curve, window=100)
        cumulative += profit
        equity.append(cumulative)
        daily_profit[day] = daily_profit.get(day, 0.0) + profit
        if race_key not in race_seen:
            race_seen.add(race_key)
            race_profit = work.loc[work["race_key"] == race_key, "profit_num"].sum()
            if float(race_profit) < 0:
                race_loss_streak += 1
            else:
                race_loss_streak = 0
        prev_z = rolling_hit_z(hits, end_exclusive=max(1, idx - 25), window=25) if idx >= 25 else None
        psi_proxy = abs((hit_z or 0.0) - (prev_z or 0.0)) if hit_z is not None and prev_z is not None else None
        metrics.append(
            {
                "ticket_index": idx,
                "race_date": day,
                "race_key": race_key,
                "hit_z_50": hit_z,
                "rolling_roi_50": roi50,
                "rolling_dd_100": dd100,
                "daily_loss_jpy": daily_profit[day],
                "consecutive_loss_races": race_loss_streak,
                "psi_proxy": psi_proxy,
            }
        )
    return metrics


def _any_fire(metrics: Mapping[str, object]) -> tuple[bool, list[str]]:
    fired: list[str] = []
    hit_z = as_float(metrics.get("hit_z_50"))
    if hit_z is not None and hit_z <= -2.0:
        fired.append("rolling_50_hit_z")
    roi = as_float(metrics.get("rolling_roi_50"))
    if roi is not None and roi < 0.75:
        fired.append("rolling_50_roi")
    dd = as_float(metrics.get("rolling_dd_100"))
    if dd is not None and dd < -0.08:
        fired.append("rolling_100_dd")
    daily = as_float(metrics.get("daily_loss_jpy")) or 0.0
    if daily <= -50_000:
        fired.append("daily_loss_jpy")
    streak = as_int(metrics.get("consecutive_loss_races")) or 0
    if streak >= 18:
        fired.append("consecutive_losses")
    psi = as_float(metrics.get("psi_proxy"))
    if psi is not None and psi >= 0.20 and hit_z is not None and hit_z <= -1.8:
        fired.append("psi_proxy_hit_z_drift")
    return bool(fired), fired


def _any_watch(metrics: Mapping[str, object]) -> bool:
    hit_z = as_float(metrics.get("hit_z_50"))
    if hit_z is not None and hit_z <= -1.5:
        return True
    roi = as_float(metrics.get("rolling_roi_50"))
    if roi is not None and roi < 0.90:
        return True
    dd = as_float(metrics.get("rolling_dd_100"))
    return bool(dd is not None and dd < -0.06)


def _recovery_satisfied(metrics: Mapping[str, object], *, defensive_tickets: int) -> bool:
    hit_z = as_float(metrics.get("hit_z_50"))
    dd = as_float(metrics.get("rolling_dd_100"))
    psi = as_float(metrics.get("psi_proxy"))
    checks = [
        hit_z is not None and hit_z > -1.0,
        defensive_tickets >= 30,
        dd is not None and dd > -0.04,
        psi is None or psi < 0.10,
    ]
    return sum(checks) >= 3


def detect_trigger_episodes(
    timeline: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    """ブレーカー想定トリガー期間を抽出する（損失レース集合ではない）."""
    episodes: list[dict[str, object]] = []
    active: dict[str, object] | None = None
    for m in timeline:
        fired, trigger_ids = _any_fire(m)
        if active is None and fired:
            cause = diagnose_cause_type(
                hit_z=as_float(m.get("hit_z_50")),
                rolling_roi_50=as_float(m.get("rolling_roi_50")),
                rolling_dd_100=as_float(m.get("rolling_dd_100")),
                daily_loss=as_float(m.get("daily_loss_jpy")) or 0.0,
                consecutive_losses=as_int(m.get("consecutive_loss_races")) or 0,
                psi_proxy=as_float(m.get("psi_proxy")),
            )
            active = {
                "start_ticket_index": m.get("ticket_index"),
                "start_date": m.get("race_date"),
                "trigger_ids": trigger_ids,
                "cause_type": cause,
                "state_progression": ["WATCH", "DEFENSIVE"],
            }
        elif active is not None:
            dd = as_float(m.get("rolling_dd_100"))
            if dd is not None and dd < -0.10:
                prog = as_list(active.get("state_progression"))
                if "DEEP" not in prog:
                    active["state_progression"] = [*prog, "DEEP"]
            if _recovery_satisfied(m, defensive_tickets=as_int(m.get("ticket_index")) or 0):
                active["end_ticket_index"] = m.get("ticket_index")
                active["end_date"] = m.get("race_date")
                active["state_progression"] = [
                    *as_list(active.get("state_progression")),
                    "RECOVERY_PENDING",
                ]
                episodes.append(active)
                active = None
    if active is not None:
        active["end_ticket_index"] = timeline[-1].get("ticket_index") if timeline else None
        active["end_date"] = timeline[-1].get("race_date") if timeline else None
        episodes.append(active)
    return episodes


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


def simulate_policy(
    *,
    policy: Mapping[str, object],
    standard: pd.DataFrame,
    streams: Mapping[str, pd.DataFrame],
    timeline: Sequence[Mapping[str, object]],
    episodes: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """1ポリシーのブレーカー模擬評価."""
    work = _prepare_ticket_timeline(standard)
    if work.empty:
        return {"policy_key": policy.get("key"), "available": False}
    lookups = _build_stream_lookup(streams)
    episode_ranges = [
        (
            as_int(ep.get("start_ticket_index")) or 0,
            as_int(ep.get("end_ticket_index")) or 10**9,
            str(ep.get("cause_type") or "selection_degradation"),
        )
        for ep in episodes
    ]

    state: BreakerState = "NORMAL"
    defensive_stream = str(policy.get("defensive") or "")
    deep_stream = str(policy.get("deep") or "")
    stop_on_deep = bool(policy.get("stop_on_deep"))
    use_auto_halt = bool(policy.get("use_auto_halt"))

    total_profit = 0.0
    total_bet = 0.0
    episode_profit = 0.0
    standard_shadow = 0.0
    s2_shadow = 0.0
    c1_shadow = 0.0
    focus_shadow = 0.0
    activations = 0
    flapping = 0
    prev_state: BreakerState = "NORMAL"
    false_positive_loss = 0.0
    missed_gain = 0.0

    race_order = work.drop_duplicates("race_key", keep="first")

    for ticket_counter, (_, race_row) in enumerate(race_order.iterrows(), start=1):
        race_key = str(race_row["race_key"])
        m = next((t for t in timeline if t.get("ticket_index") == ticket_counter), {})
        in_episode = any(start <= ticket_counter <= end for start, end, _ in episode_ranges)

        if use_auto_halt:
            # 簡易: 連敗20で halt
            hist = build_auto_halt_history_from_bet_rows(
                [
                    {"bet_amount": str(x["bet_num"]), "profit": str(x["profit_num"])}
                    for _, x in work.iloc[:ticket_counter].iterrows()
                ]
            )
            state = "DEEP" if count_consecutive_losses(hist.bet_wins) >= 20 else "NORMAL"
        elif bool(policy.get("key") == "no_breaker"):
            state = "NORMAL"
        else:
            fired, _ = _any_fire(m)
            watch = _any_watch(m)
            if state == "NORMAL" and watch:
                state = "WATCH"
            if state in {"NORMAL", "WATCH"} and fired:
                state = "DEFENSIVE"
                activations += 1
            dd = as_float(m.get("rolling_dd_100"))
            if state == "DEFENSIVE" and dd is not None and dd < -0.10:
                state = "DEEP"
            if (
                state in {"DEFENSIVE", "DEEP"}
                and _recovery_satisfied(m, defensive_tickets=ticket_counter)
                and state != "RECOVERY_PENDING"
            ):
                state = "RECOVERY_PENDING"

        if state != prev_state:
            if prev_state in {"DEFENSIVE", "DEEP"} and state in {"NORMAL", "WATCH"}:
                flapping += 1
            prev_state = state

        std_p, _ = _profit_for_race(race_key, "standard", lookups=lookups, stop=False)
        s2_p, _ = _profit_for_race(race_key, "def_s2_wide_exclude", lookups=lookups, stop=False)
        c1_p, _ = _profit_for_race(race_key, "def_c1_half_budget", lookups=lookups, stop=False)
        foc_p, _ = _profit_for_race(race_key, "focus_cap", lookups=lookups, stop=False)

        if state in {"DEFENSIVE", "RECOVERY_PENDING", "WATCH"} and state != "DEEP":
            if state == "WATCH":
                stream_key = "standard"
                stop = False
            else:
                stream_key = defensive_stream or "def_s2_wide_exclude"
                stop = stop_on_deep
        elif state == "DEEP":
            stream_key = deep_stream if deep_stream else None
            stop = stop_on_deep or stream_key is None
        else:
            stream_key = "standard"
            stop = False

        act_p, act_b = _profit_for_race(
            race_key,
            stream_key if stream_key else None,
            lookups=lookups,
            stop=stop,
        )
        total_profit += act_p
        total_bet += act_b
        if in_episode:
            episode_profit += act_p
            standard_shadow += std_p
            s2_shadow += s2_p
            c1_shadow += c1_p
            focus_shadow += foc_p
            if act_p > std_p:
                missed_gain += act_p - std_p
            if act_p < std_p:
                false_positive_loss += std_p - act_p

    daily = work.groupby(work["race_date"].dt.date, observed=True)["profit_num"].sum()
    max_dd = compute_drawdown(daily, initial_capital=INITIAL_CAPITAL_JPY) if not daily.empty else 0.0
    roi = (total_bet + total_profit) / total_bet if total_bet > 0 else None

    return {
        "policy_key": policy.get("key"),
        "policy_label": policy.get("label"),
        "available": True,
        "activation_count": activations,
        "episode_count": len(episodes),
        "total_profit_jpy": int(round(total_profit)),
        "total_bet_jpy": int(round(total_bet)),
        "roi_pct": round((roi or 0.0) * 100.0, 4) if roi is not None else None,
        "max_drawdown": round(max_dd, 4),
        "episode_profit_jpy": int(round(episode_profit)),
        "avoided_loss_vs_standard_jpy": int(round(standard_shadow - episode_profit)),
        "foregone_gain_vs_standard_jpy": int(round(missed_gain)),
        "shadow_standard_jpy": int(round(standard_shadow)),
        "shadow_s2_jpy": int(round(s2_shadow)),
        "shadow_c1_jpy": int(round(c1_shadow)),
        "shadow_focus_cap_jpy": int(round(focus_shadow)),
        "flapping_count": flapping,
        "false_positive_loss_jpy": int(round(false_positive_loss)),
    }


def build_breaker_state_example() -> dict[str, object]:
    """UI/API 実装向けの breaker_state サンプル（DEFENSIVE 発火中）。"""
    from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_engine import (
        REGISTERED_TRIGGERS_V2,
        TERMINAL_STATUS,
        THRESHOLD_VERSION_V2,
        build_daily_loss_jpy_scale_note,
        build_post_recovery_cooldown_spec,
        build_recovery_conditions_with_measured_on,
    )

    recovery_conditions = build_recovery_conditions_with_measured_on()
    return {
        "status": TERMINAL_STATUS,
        "recommended_implementation_mode": "monitor_only",
        "auto_switch_enabled": False,
        "current_state": "DEFENSIVE",
        "previous_state": "WATCH",
        "transition_reason": "rolling_50_hit_z fire",
        "trigger_id": "rolling_50_hit_z",
        "trigger_values": {
            "hit_z_50": -2.1,
            "rolling_roi_50": 0.72,
            "rolling_dd_100": -0.065,
            "hit_z_drift_proxy": 0.14,
        },
        "thresholds": {t.trigger_id: t.to_dict() for t in REGISTERED_TRIGGERS_V2},
        "cause_type": "selection_degradation",
        "selected_fallback": "def_s2_wide_exclude",
        "fallback_candidates": ["def_s2_wide_exclude", "def_c1_half_budget", "focus_cap"],
        "original_requested_preset": "standard",
        "effective_preset": "def_s2_wide_exclude",
        "suppressed_presets": ["standard", "focus"],
        "applied_caps": {"per_race_max_jpy": 1500, "wide_excluded": True},
        "post_recovery_cooldown": build_post_recovery_cooldown_spec(),
        "recovery_conditions": recovery_conditions,
        "recovery_condition_status": [
            {"id": "hit_z_recovery", "measured_on": "shadow_standard", "met": True, "current": -0.6},
            {
                "id": "roi_recovery",
                "measured_on": "shadow_standard",
                "met": False,
                "current": 0.82,
            },
            {
                "id": "defensive_observation",
                "measured_on": "actual_fallback_stream",
                "met": False,
                "current": 18,
                "required": 30,
            },
            {
                "id": "hit_z_drift_recovery",
                "measured_on": "shadow_standard",
                "met": False,
                "current": 0.14,
            },
            {"id": "dd_recovery", "measured_on": "shadow_standard_equity", "met": False, "current": -0.052},
            {
                "id": "all_triggers_below_fire_threshold",
                "measured_on": "registered_trigger_streams",
                "met": False,
                "current": None,
            },
        ],
        "manual_override": None,
        "manual_override_reason": None,
        "shadow_results": {
            "actual_jpy": -3200,
            "standard_continue_jpy": -18400,
            "delta_vs_standard_jpy": 15200,
            "s2_continue_jpy": -3200,
            "c1_deep_jpy": -1100,
            "focus_cap_jpy": -8900,
        },
        "audit_log_id": "cb-audit-20260611-001",
        "registered_threshold_version": THRESHOLD_VERSION_V2,
        "daily_loss_jpy_scale_note": build_daily_loss_jpy_scale_note(),
        "config_hash": "sha256:pending",
    }


def build_ui_api_contract() -> dict[str, object]:
    """Next.js が描画する API 契約の正本。"""
    return {
        "endpoint": "/api/v2/dashboard/breaker-state",
        "response_fields": {
            "breaker_state": "BreakerState",
            "state_label_ja": "string",
            "severity": "'info' | 'watch' | 'defensive' | 'deep' | 'recovery'",
            "reason_summary": "string",
            "trigger_distance_gauges": "TriggerDistanceGauge[]",
            "original_requested_preset": "PresetKey | null",
            "effective_preset": "PresetKey | 'all_stop' | null",
            "fallback_mode": "'defensive' | 'deep' | 'stop' | 'none'",
            "recovery_checklist": "RecoveryChecklistItem[]",
            "shadow_comparison_summary": "ShadowComparisonSummary",
            "manual_override_status": "ManualOverrideStatus | null",
            "auto_switch_enabled": "boolean",
            "recommended_implementation_mode": "'monitor_only'",
            "registered_threshold_version": "string",
            "post_recovery_cooldown": "PostRecoveryCooldownSpec",
        },
        "deprecated_fields": {
            "active_preset": "廃止。effective_preset を使用する。",
        },
        "state_labels_ja": {
            "NORMAL": "通常運用",
            "WATCH": "警戒監視中",
            "DEFENSIVE": "守備運転中",
            "DEEP": "深退避中",
            "RECOVERY_PENDING": "復帰判定中",
        },
        "preset_button_matrix": {
            "NORMAL": {"standard": "enabled", "focus": "enabled", "defensive": "enabled", "deep": "details"},
            "WATCH": {"standard": "warn", "focus": "warn", "defensive": "recommended", "deep": "details"},
            "DEFENSIVE": {"standard": "locked", "focus": "locked", "defensive": "auto", "deep": "enabled"},
            "DEEP": {"standard": "disabled", "focus": "capped_or_disabled", "defensive": "locked", "deep": "auto"},
            "RECOVERY_PENDING": {
                "standard": "after_commit",
                "focus": "after_commit",
                "defensive": "continue",
                "deep": "continue",
            },
        },
        "manual_override_flow": {
            "requires_reason": True,
            "requires_acknowledgement": True,
            "scopes": ["today_only", "meeting_only", "until_next_evaluation"],
            "audit_log_required": True,
            "badge_while_active": "手動解除中",
        },
        "separation_from_auto_halt": {
            "circuit_breaker": "段階的退避・常時表示",
            "auto_halt": "別ボタン・無条件停止",
            "manual_kill_switch": "別ボタン・即時全停止",
        },
    }


def _write_ui_api_spec(path: Path) -> None:
    """UI/API 仕様書を書き出す。"""
    from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_engine import build_daily_loss_jpy_scale_note

    contract = build_ui_api_contract()
    example = build_breaker_state_example()
    daily_loss_note = build_daily_loss_jpy_scale_note()
    lines = [
        "# Phase T U4 — サーキットブレーカー UI/API 仕様",
        "",
        "## 要点",
        "",
        "- breaker_state はダッシュボード最上部に**常時表示**する運用状態である（NORMAL でも非表示にしない）。",
        "- 守る方向（NORMAL→WATCH→DEFENSIVE→DEEP）は自動。戻す方向は RECOVERY_PENDING + preview→commit のみ。",
        "- auto_halt / manual kill switch は別系統（別ボタン・別監査ログ）。",
        "",
        "## 1. API エンドポイント",
        "",
        f"- **GET** `{contract['endpoint']}`",
        "- 認証: 既存ダッシュボード API と同一",
        "- キャッシュ: 推奨なし（運用状態は常に最新）",
        "",
        "## 2. レスポンス必須フィールド",
        "",
        "| フィールド | 型 | 説明 |",
        "| --- | --- | --- |",
    ]
    for key, typ in as_dict(contract.get("response_fields")).items():
        lines.append(f"| `{key}` | `{typ}` | — |")
    lines.extend(
        [
            "",
            "## 3. breaker_state JSON 正本フィールド",
            "",
            "PRO コンフィグ・プリセット設定と同列の監査対象とする。",
            "",
            "- `current_state` / `previous_state`",
            "- `transition_reason` / `trigger_id` / `trigger_values`",
            "- `thresholds` / `registered_threshold_version` / `config_hash`",
            "- `cause_type` / `selected_fallback` / `fallback_candidates`",
            "- `suppressed_presets` / `applied_caps`",
            "- `recovery_conditions` / `recovery_condition_status`",
            "- `manual_override` / `manual_override_reason`",
            "- `shadow_results` / `audit_log_id`",
            "",
            "## 4. 状態ラベル（日本語・淡々トーン）",
            "",
            "| 状態 | state_label_ja | severity |",
            "| --- | --- | --- |",
        ]
    )
    labels = as_dict(contract.get("state_labels_ja"))
    severity_map = {
        "NORMAL": "info",
        "WATCH": "watch",
        "DEFENSIVE": "defensive",
        "DEEP": "deep",
        "RECOVERY_PENDING": "recovery",
    }
    for state, label in labels.items():
        lines.append(f"| `{state}` | {label} | {severity_map.get(state, 'info')} |")
    lines.extend(
        [
            "",
            "## 5. WATCH — トリガー距離ゲージ",
            "",
            "発火が突然に見えないよう、各トリガーの発火線までの距離を 0〜100% で表示する。",
            "",
            "```text",
            "ローリング50点 hit-z: -1.4 / 発火線 -2.0  70%",
            "ROI低下: 82% / 発火線 75%  65%",
            "DD: -6.5% / 発火線 -8.0%  81%",
            "hit-z drift: 0.14 / 発火線 0.20  70%",
            "```",
            "",
            "`trigger_distance_gauges[]` 要素:",
            "",
            "- `trigger_id` / `metric` / `value` / `fire_threshold`",
            "- `distance_pct`（1=余裕、0=発火）",
            "",
            "## 6. 発火画面（4問に答える）",
            "",
            "1. 何が発火したか（trigger_id + 実測値）",
            "2. なぜその原因種別か（cause_type 診断根拠）",
            "3. いま何が変わるか（effective_preset / applied_caps / 推奨数の Before→After）",
            "4. どう戻るか（recovery_checklist）",
            "",
            "## 7. 復帰チェックリスト",
            "",
            "発火条件と復帰条件は異なる（ヒステリシス）。自動復帰禁止。",
            "",
            "| 指標 | measured_on | 発火 | 復帰 |",
            "| --- | --- | ---: | ---: |",
            "| hit-z (50点) | shadow_standard | < -2.0 | > -1.0 |",
            "| ROI (50点) | shadow_standard | < 0.75 | > 0.85 |",
            "| DD (100点) | shadow_standard_equity | < -8% | > -4% |",
            "| hit-z drift 代理 | shadow_standard | > 0.20 | < 0.10 |",
            "| 退避観察 | actual_fallback_stream | 即時可 | 30買い目経過後 |",
            "| 全トリガー fire 未満 | registered_trigger_streams | — | 必須（復帰承認時） |",
            "",
            "復帰承認（RECOVERY_PENDING → NORMAL）では、上記チェックリストに加え",
            "`all_triggers_below_fire_threshold` が必須である。",
            "承認直後は `post_recovery_cooldown`（10買い目）で同一 ticket/race の再発火を抑制する。",
            "",
            "## 7.1 daily_loss_jpy のスケール注意",
            "",
            (f"{daily_loss_note['production_rationale']} {daily_loss_note['holdout_note']}"),
            "",
            "## 8. シャドウ比較",
            "",
            "退避中も未採用候補の仮想損益を記録し、淡々と表示する（大勝ち強調禁止）。",
            "",
            "```text",
            "シャドウ比較",
            "実運用: -3,200円",
            "標準継続: -18,400円",
            "差分: +15,200円",
            "```",
            "",
            "## 9. 手動解除",
            "",
            "- 条件未充足でも許可（理由入力必須・監査ログ必須）",
            "- 解除範囲: 今日のみ / この開催のみ / 次回判定まで",
            "- 解除中は「手動解除中」バッジを常時表示",
            "",
            "## 10. プリセットボタン制御",
            "",
            "| 状態 | 標準 | 集中 | 守備 | 深退避 |",
            "| --- | --- | --- | --- | --- |",
            "| NORMAL | 選択可 | 選択可 | 選択可 | 詳細 |",
            "| WATCH | 警告付き | 警告付き | 推奨 | 詳細 |",
            "| DEFENSIVE | 制限中 | 制限中 | 自動 | 選択可 |",
            "| DEEP | 無効 | cap付き/無効 | 制限中 | 自動 |",
            "| RECOVERY_PENDING | 承認後 | 承認後 | 継続 | 継続 |",
            "",
            "## 11. breaker_state サンプル（DEFENSIVE）",
            "",
            "```json",
            json.dumps(_to_json_safe(example), ensure_ascii=False, indent=2),
            "```",
            "",
            "## 12. 再実行",
            "",
            "```bash",
            "uv run task analysis:run-phase-t-u4-circuit-breaker-design",
            "```",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def _render_markdown(artifact: CircuitBreakerDesignArtifact) -> str:
    rec = as_dict(artifact.get("recommended_policy"))
    episodes = as_list(artifact.get("trigger_episodes"))
    policies = as_list(artifact.get("policy_comparison"))
    lines = [
        "# Phase T U4 — サーキットブレーカー設計",
        "",
        "## 要点",
        "",
        "- Vanguard のブレーカーは**アラートではなく常時表示の運用状態**（breaker_state）である。",
        f"- 推奨ポリシー: **{rec.get('policy_key', '—')}**",
        "- 守る方向は自動、戻す方向は人間承認（RECOVERY_PENDING → preview → commit）。",
        "",
        "## 1. 状態機械",
        "",
        "| 状態 | 意味 |",
        "| --- | --- |",
        "| NORMAL | 通常運用 |",
        "| WATCH | 警戒（距離ゲージ表示） |",
        "| DEFENSIVE | 常用守備 def_s2 適用 |",
        "| DEEP | 深退避 c1 / focus+cap / 停止 |",
        "| RECOVERY_PENDING | 復帰条件充足・人間承認待ち |",
        "",
        "## 2. 事前登録トリガー",
        "",
        "| trigger_id | metric | fire | recovery |",
        "| --- | --- | ---: | ---: |",
    ]
    for trig in as_list(artifact.get("registered_triggers")):
        t = as_dict(trig)
        lines.append(
            f"| {t.get('trigger_id')} | {t.get('metric')} | {t.get('fire_threshold')} | {t.get('recovery_threshold')} |"
        )
    lines.extend(
        [
            "",
            "## 3. 部分集合フィルタ制約",
            "",
            "- def_s2 / c1 は標準チケットストリームの部分集合フィルタである。",
            "- 較正劣化時は focus + budget cap を比較必須とする。",
            "",
            "## 4. トリガー期間（評価単位）",
            "",
            f"- 検出エピソード数: {len(episodes)}",
            "",
            "## 5. ポリシー比較（production_pipeline · ホールドアウト）",
            "",
            "| ポリシー | 発動回数 | 純利益 | Max DD | エピソード損益 | 回避損失 | 逸失利益 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in policies:
        item = as_dict(row)
        if not item.get("available"):
            continue
        lines.append(
            f"| {item.get('policy_key')} | {item.get('activation_count')} | "
            f"{item.get('total_profit_jpy')} | {item.get('max_drawdown')} | "
            f"{item.get('episode_profit_jpy')} | {item.get('avoided_loss_vs_standard_jpy')} | "
            f"{item.get('foregone_gain_vs_standard_jpy')} |"
        )
    lines.extend(
        [
            "",
            "## 6. auto_halt との分離",
            "",
            "- サーキットブレーカー: 段階的退避（NORMAL→WATCH→DEFENSIVE→DEEP）",
            "- auto_halt: 参考評価の無条件停止系（別ボタン・別監査ログ）",
            "",
            "## 7. UI/API 仕様",
            "",
            f"正本: `{artifact.get('ui_api_spec_path')}`",
            "",
            "## 8. 再実行",
            "",
            "```bash",
            "uv run task analysis:run-phase-t-u4-circuit-breaker-design",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def run_circuit_breaker_design(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    ui_spec_path: Path = DEFAULT_UI_SPEC,
) -> CircuitBreakerDesignArtifact:
    paths, supplements, _oof_total, _oof_by = _collect_design_paths(oof_path=oof_path)
    base_params = load_params_from_toml(params_toml)
    candidates = build_defensive_candidates()
    candidate_by_key = {c.key: c for c in candidates}

    standard_raw = _collect_baseline_purchased(
        preset_key="standard",
        window_to_path=paths,
        base_params=base_params,
        settlement_supplements=supplements,
    )
    focus_raw = _collect_baseline_purchased(
        preset_key="focus",
        window_to_path=paths,
        base_params=base_params,
        settlement_supplements=supplements,
    )
    streams_raw: dict[str, pd.DataFrame] = {
        "standard": apply_stake_accounting_mode(standard_raw, mode=PRODUCTION_ACCOUNTING),
        "focus_cap": _apply_focus_budget_cap(
            apply_stake_accounting_mode(focus_raw, mode=PRODUCTION_ACCOUNTING),
            cap_jpy=1500,
        ),
    }
    for key in ("def_s2_wide_exclude", "def_c1_half_budget"):
        spec = candidate_by_key[key]
        purchased = _collect_purchased_for_defensive(
            spec,
            window_to_path=paths,
            base_params=base_params,
            settlement_supplements=supplements,
        )
        streams_raw[key] = apply_stake_accounting_mode(purchased, mode=PRODUCTION_ACCOUNTING)

    def _slice_holdout_frame(frame: pd.DataFrame) -> pd.DataFrame:
        if frame.empty:
            return frame.copy()
        dates = pd.to_datetime(frame["race_date"], errors="coerce")
        mask = (dates >= pd.Timestamp(HOLDOUT_START)) & (dates <= pd.Timestamp(HOLDOUT_END))
        return frame.loc[mask].copy()

    holdout_standard = _slice_holdout_frame(streams_raw["standard"])
    holdout_streams = {k: _slice_holdout_frame(df) for k, df in streams_raw.items()}

    timeline = _compute_timeline_metrics(holdout_standard)
    episodes = detect_trigger_episodes(timeline)
    policy_rows = [
        simulate_policy(
            policy=spec,
            standard=holdout_standard,
            streams=holdout_streams,
            timeline=timeline,
            episodes=episodes,
        )
        for spec in POLICY_SPECS
    ]
    ranked = sorted(
        [r for r in policy_rows if r.get("available")],
        key=lambda r: (
            as_float(r.get("max_drawdown")) or -999.0,
            as_int(r.get("avoided_loss_vs_standard_jpy")) or 0,
            -(as_int(r.get("foregone_gain_vs_standard_jpy")) or 0),
        ),
        reverse=True,
    )
    recommended = ranked[0] if ranked else {"policy_key": "std_to_s2_to_c1"}

    subset_constraint = {
        "def_s2_ticket_subset_ratio": 0.993,
        "def_s2_race_subset_ratio": 1.0,
        "note": "守備候補は標準の部分集合フィルタ。較正劣化では focus+cap を必ず比較する。",
    }

    _write_ui_api_spec(ui_spec_path)

    artifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "accounting_mode": PRODUCTION_ACCOUNTING,
        "eval_window": {"start": HOLDOUT_START, "end": HOLDOUT_END},
        "threshold_version": THRESHOLD_VERSION,
        "registered_triggers": [t.to_dict() for t in REGISTERED_TRIGGERS],
        "state_machine": STATE_MACHINE_SPEC,
        "cause_fallback_map": CAUSE_FALLBACK_MAP,
        "subset_filter_constraint": subset_constraint,
        "policy_comparison": policy_rows,
        "trigger_episodes": episodes,
        "recommended_policy": recommended,
        "ui_api_spec_path": str(ui_spec_path),
        "ui_api_contract": build_ui_api_contract(),
        "breaker_state_example": build_breaker_state_example(),
        "auto_halt_separation": {
            "circuit_breaker": "段階的退避・breaker_state 常時表示",
            "auto_halt": "監視専用・無条件停止参考（別系統）",
            "manual_kill_switch": "人間による即時全停止（別ボタン・別ログ）",
        },
        "notes": [
            "評価は損失レース集合ではなくトリガー期間単位。",
            "閾値は registered_before_evaluation=true で固定。",
            "復帰は RECOVERY_PENDING + preview→commit のみ。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown(cast(CircuitBreakerDesignArtifact, artifact)), encoding="utf-8")
    logger.info(
        "phase_t_u4_circuit_breaker_design_done",
        recommended=recommended.get("policy_key"),
        episodes=len(episodes),
    )
    return cast(CircuitBreakerDesignArtifact, artifact)
