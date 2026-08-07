"""週次運用向けの ISO 週ローカル・ガードレール評価.

全期間 walk-forward の scenario_summary を週次 rollback に流用すると、
過去の連敗発火が以降の全週を汚染する(F1)。本モジュールは bets_detail を
ISO 週に限定して再シミュレーションし、運用正本の guardrail_triggered を返す。
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GuardrailSimResult:
    """ガードレール再シミュレーション結果."""

    guardrail_triggered: bool
    guardrail_reasons: str
    guardrail_blocked_races: int
    max_loss_streak: int
    n_bets: int


def infer_iso_week_date_range(week_label: str) -> tuple[date, date] | None:
    """`2026w30` 形式から ISO 週の月曜〜日曜を返す."""
    match = re.search(r"(?P<year>\d{4})[wW](?P<week>\d{1,2})", week_label)
    if not match:
        return None
    year = int(match.group("year"))
    week = int(match.group("week"))
    start = date.fromisocalendar(year, week, 1)
    end = date.fromisocalendar(year, week, 7)
    return start, end


def _parse_race_date(raw: str) -> date | None:
    text = str(raw).strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text[:19], fmt).date()
        except ValueError:
            continue
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def load_operations_stop_thresholds(run_meta_path: Path) -> tuple[float, int]:
    """run_meta / config_snapshot から日次停止閾値を読む."""
    loss_rate = -1.01
    consecutive = 6
    if not run_meta_path.is_file():
        return loss_rate, consecutive
    try:
        payload = json.loads(run_meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return loss_rate, consecutive
    if not isinstance(payload, dict):
        return loss_rate, consecutive

    candidates: list[dict[str, Any]] = []
    for key in ("operations", "config_snapshot"):
        raw = payload.get(key)
        if isinstance(raw, dict):
            ops = raw.get("operations") if key == "config_snapshot" else raw
            if isinstance(ops, dict):
                candidates.append(ops)
    checks = payload.get("operation_checks")
    if isinstance(checks, dict):
        candidates.append(checks)

    def _read_float(ops: dict[str, Any], key: str, current: float) -> float:
        if key not in ops:
            return current
        try:
            return float(ops[key])
        except (TypeError, ValueError):
            return current

    def _read_int(ops: dict[str, Any], key: str, current: int) -> int:
        if key not in ops:
            return current
        try:
            return int(ops[key])
        except (TypeError, ValueError):
            return current

    for ops in candidates:
        loss_rate = _read_float(ops, "daily_stop_loss_rate", loss_rate)
        loss_rate = _read_float(ops, "daily_stop_loss_rate_threshold", loss_rate)
        consecutive = _read_int(ops, "daily_stop_consecutive_losses", consecutive)
        consecutive = _read_int(ops, "daily_stop_consecutive_losses_threshold", consecutive)
    return loss_rate, consecutive


def simulate_daily_stop_guardrail(
    *,
    bets: list[dict[str, Any]],
    daily_stop_loss_rate: float | None,
    daily_stop_consecutive_losses: int | None,
) -> GuardrailSimResult:
    """meta_model_runner と同趣旨の日次停止シミュレーション(週スコープ入力向け).

    日付切替では day_* / halted_today のみリセットし、loss_streak は日をまたいで蓄積する
    (現行 meta_model_runner 実装に合わせる。日次リセットは別案 A3)。
    """
    if not bets:
        return GuardrailSimResult(
            guardrail_triggered=False,
            guardrail_reasons="",
            guardrail_blocked_races=0,
            max_loss_streak=0,
            n_bets=0,
        )

    def sort_key(row: dict[str, Any]) -> tuple[date, str, float]:
        race_day = _parse_race_date(str(row.get("race_date", ""))) or date.min
        race_id = str(row.get("race_id", ""))
        try:
            pred = -float(row.get("pred_return", 0.0) or 0.0)
        except (TypeError, ValueError):
            pred = 0.0
        return race_day, race_id, pred

    ordered = sorted(bets, key=sort_key)
    # group by (race_date, race_id) preserving order
    groups: list[tuple[date, str, list[dict[str, Any]]]] = []
    for row in ordered:
        race_day = _parse_race_date(str(row.get("race_date", "")))
        if race_day is None:
            continue
        race_id = str(row.get("race_id", ""))
        if not groups or groups[-1][0] != race_day or groups[-1][1] != race_id:
            groups.append((race_day, race_id, [row]))
        else:
            groups[-1][2].append(row)

    blocked_races = 0
    guardrail_reasons: set[str] = set()
    current_date: date | None = None
    day_bet = 0.0
    day_profit = 0.0
    halted_today = False
    loss_streak = 0
    max_loss_streak = 0
    executed_n = 0

    for race_day, _race_id, race_bets in groups:
        if current_date is None or race_day != current_date:
            current_date = race_day
            day_bet = 0.0
            day_profit = 0.0
            halted_today = False

        if halted_today:
            blocked_races += 1
            continue

        for row in race_bets:
            try:
                amount = float(row.get("bet_amount", 0.0) or 0.0)
            except (TypeError, ValueError):
                amount = 0.0
            try:
                profit = float(row.get("profit", 0.0) or 0.0)
            except (TypeError, ValueError):
                profit = 0.0
            day_bet += amount
            day_profit += profit
            executed_n += 1
            if profit < 0.0:
                loss_streak += 1
            else:
                loss_streak = 0
            max_loss_streak = max(max_loss_streak, loss_streak)

        triggered = False
        if daily_stop_loss_rate is not None and day_bet > 0.0:
            day_loss_rate = day_profit / day_bet
            if day_loss_rate <= float(daily_stop_loss_rate):
                triggered = True
                guardrail_reasons.add("daily_stop_loss_rate")
        if daily_stop_consecutive_losses is not None and loss_streak >= int(daily_stop_consecutive_losses):
            triggered = True
            guardrail_reasons.add("daily_stop_consecutive_losses")
        if triggered:
            halted_today = True

    return GuardrailSimResult(
        guardrail_triggered=bool(guardrail_reasons),
        guardrail_reasons="|".join(sorted(guardrail_reasons)),
        guardrail_blocked_races=int(blocked_races),
        max_loss_streak=int(max_loss_streak),
        n_bets=int(executed_n),
    )


def _read_bets_detail_rows(bets_detail_path: Path) -> list[dict[str, Any]]:
    if not bets_detail_path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    with bets_detail_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if isinstance(row, dict):
                rows.append(dict(row))
    return rows


def extract_full_period_guardrail_from_scenario(run_meta_path: Path) -> dict[str, Any]:
    """scenario_summary.csv 先頭行から全期間ガードレールを読む(監査用)."""
    scenario_summary_path = run_meta_path.parent / "scenario_summary.csv"
    empty = {
        "scenario_summary_path": str(scenario_summary_path),
        "guardrail_triggered": False,
        "guardrail_reasons": "",
        "guardrail_blocked_races": 0,
    }
    if not scenario_summary_path.is_file():
        return empty
    with scenario_summary_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        first = next(reader, None)
    if not isinstance(first, dict):
        return empty
    triggered_raw = str(first.get("guardrail_triggered", "")).strip().lower()
    triggered = triggered_raw in {"true", "1", "yes"}
    reasons = str(first.get("guardrail_reasons", "")).strip()
    try:
        blocked = int(float(str(first.get("guardrail_blocked_races", 0))))
    except ValueError:
        blocked = 0
    return {
        "scenario_summary_path": str(scenario_summary_path),
        "guardrail_triggered": triggered,
        "guardrail_reasons": reasons,
        "guardrail_blocked_races": blocked,
    }


def build_guardrail_monitoring_for_week(
    *,
    run_meta_path: Path,
    week_label: str,
) -> dict[str, Any]:
    """週次 JSON 向け guardrail_monitoring を構築する.

    運用正本の `guardrail_triggered` は ISO 週ローカル結果を使う。
    全期間 scenario は `full_period` に併記する(A2)。
    """
    full_period = extract_full_period_guardrail_from_scenario(run_meta_path)
    week_range = infer_iso_week_date_range(week_label)
    loss_rate, consecutive = load_operations_stop_thresholds(run_meta_path)
    bets_detail_path = run_meta_path.parent / "bets_detail.csv"

    week_local: dict[str, Any] = {
        "scope_status": "unavailable",
        "week_label": week_label,
        "week_start": None,
        "week_end": None,
        "bets_detail_path": str(bets_detail_path),
        "guardrail_triggered": False,
        "guardrail_reasons": "",
        "guardrail_blocked_races": 0,
        "max_loss_streak": 0,
        "n_bets": 0,
        "daily_stop_loss_rate": loss_rate,
        "daily_stop_consecutive_losses": consecutive,
    }

    if week_range is None:
        week_local["scope_status"] = "invalid_week_label"
    elif not bets_detail_path.is_file():
        week_local["scope_status"] = "bets_detail_missing"
        week_local["week_start"] = week_range[0].isoformat()
        week_local["week_end"] = week_range[1].isoformat()
    else:
        start, end = week_range
        week_local["week_start"] = start.isoformat()
        week_local["week_end"] = end.isoformat()
        all_rows = _read_bets_detail_rows(bets_detail_path)
        week_rows = [
            row
            for row in all_rows
            if (parsed := _parse_race_date(str(row.get("race_date", "")))) is not None and start <= parsed <= end
        ]
        sim = simulate_daily_stop_guardrail(
            bets=week_rows,
            daily_stop_loss_rate=loss_rate,
            daily_stop_consecutive_losses=consecutive,
        )
        week_local.update(
            {
                "scope_status": "ok",
                "guardrail_triggered": sim.guardrail_triggered,
                "guardrail_reasons": sim.guardrail_reasons,
                "guardrail_blocked_races": sim.guardrail_blocked_races,
                "max_loss_streak": sim.max_loss_streak,
                "n_bets": sim.n_bets,
            }
        )

    if week_local["scope_status"] == "ok":
        ops_triggered = bool(week_local["guardrail_triggered"])
        ops_reasons = str(week_local["guardrail_reasons"])
        ops_blocked = int(week_local["guardrail_blocked_races"])
        scope = "iso_week"
    else:
        # bets が無い週は全期間へフォールバック(レガシー週の監査継続)
        ops_triggered = bool(full_period["guardrail_triggered"])
        ops_reasons = str(full_period["guardrail_reasons"])
        ops_blocked = int(full_period["guardrail_blocked_races"])
        scope = f"full_period_fallback:{week_local['scope_status']}"

    return {
        "scenario_summary_path": full_period["scenario_summary_path"],
        "scope": scope,
        "guardrail_triggered": ops_triggered,
        "guardrail_reasons": ops_reasons,
        "guardrail_blocked_races": ops_blocked,
        "full_period": full_period,
        "week_local": week_local,
    }
