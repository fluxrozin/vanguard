"""single_race_opt 変更の long_horizon 側副作用を週次成果物で比較検証する."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

import structlog

logger = structlog.get_logger()
WEEK_LABEL_PATTERN = re.compile(r"^\d{4}[wW]\d{2}$")


@dataclass(frozen=True)
class GuardrailThreshold:
    max_additional_stop_weeks: int
    min_n_bets_ratio: float
    max_no_bet_rate_delta: float
    min_dynamic_selection_coverage: float
    min_selected_roi_delta: float
    min_weekly_n_bets_ratio: float
    max_low_n_bets_ratio_weeks: int


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="single_race_opt 変更の shadow guardrail 検証")
    parser.add_argument(
        "--primary-progress-path",
        default="artifacts/monitoring/mvp_weekly/progress.json",
        help="primary 側 progress.json",
    )
    parser.add_argument(
        "--shadow-progress-path",
        required=True,
        help="候補(比較対象)側 progress.json",
    )
    parser.add_argument("--week-from", default=None, help="比較開始週 (YYYYwWW)")
    parser.add_argument("--week-to", default=None, help="比較終了週 (YYYYwWW)")
    parser.add_argument(
        "--max-additional-stop-weeks",
        type=int,
        default=0,
        help="primary 比で許容する stop 増分週数",
    )
    parser.add_argument(
        "--min-n-bets-ratio",
        type=float,
        default=0.5,
        help="n_bets 比率(候補/primary)の週次平均の下限(P3-6・Step5-4 テンプレと整合。厳格線は 0.8 等を明示指定)",
    )
    parser.add_argument(
        "--max-no-bet-rate-delta",
        type=float,
        default=0.05,
        help="no_bet_rate 増分(候補-primary)の上限",
    )
    parser.add_argument(
        "--min-weekly-n-bets-ratio",
        type=float,
        default=0.0,
        help="週単位 n_bets 比率(候補/primary)の下限(0 以下は無効)",
    )
    parser.add_argument(
        "--max-low-n-bets-ratio-weeks",
        type=int,
        default=-1,
        help="週単位 n_bets 比率が下限未満となる許容週数(-1 は無制限)",
    )
    parser.add_argument(
        "--require-dynamic-blend-monitoring",
        action="store_true",
        help="指定時は shadow 側で dynamic_blend_monitoring の記録を必須にする",
    )
    parser.add_argument(
        "--min-dynamic-selection-coverage",
        type=float,
        default=1.0,
        help="dynamic_blend_monitoring.selection_available が true の週比率下限",
    )
    parser.add_argument(
        "--min-selected-roi-delta",
        type=float,
        default=0.0,
        help="dynamic_blend_monitoring.selected_roi_delta の平均下限",
    )
    parser.add_argument(
        "--dynamic-monitoring-from-week",
        default="",
        help="dynamic 監査を適用する開始週 (YYYYwWW)。未指定時は比較対象の全週を対象にする。",
    )
    parser.add_argument(
        "--expected-selector-mode",
        default="",
        help="shadow 側 single_race_opt_monitoring.selector_mode の期待値。空文字で無効。",
    )
    parser.add_argument("--output-json", required=True, help="検証結果 JSON の出力先")
    parser.add_argument(
        "--no-fail-on-check",
        action="store_true",
        help="overall_ok=false でも終了コード 0 で終了する (監査 JSON のみ残す)",
    )
    return parser.parse_args()


def _read_progress(path: Path) -> dict[str, dict[str, object]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("entries", [])
    out: dict[str, dict[str, object]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        week_label = str(entry.get("week_label", ""))
        if not WEEK_LABEL_PATTERN.match(week_label):
            continue
        out[week_label] = {str(k): v for k, v in entry.items()}
    return out


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _action_of(entry: dict[str, object]) -> str:
    operation = entry.get("operation_recommendation")
    if not isinstance(operation, dict):
        return "continue"
    operation_dict = _to_object_dict(operation)
    return str(operation_dict.get("action", "continue"))


def _to_object_dict(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    return {str(k): v for k, v in value.items()}


def _filter_weeks(weeks: list[str], *, week_from: str | None, week_to: str | None) -> list[str]:
    out = sorted(weeks)
    if week_from:
        out = [week for week in out if week >= week_from]
    if week_to:
        out = [week for week in out if week <= week_to]
    return out


def _filter_weeks_from(weeks: list[str], *, week_from: str) -> list[str]:
    return [week for week in weeks if week >= week_from]


def main() -> None:
    args = _parse_args()
    threshold = GuardrailThreshold(
        max_additional_stop_weeks=int(args.max_additional_stop_weeks),
        min_n_bets_ratio=float(args.min_n_bets_ratio),
        max_no_bet_rate_delta=float(args.max_no_bet_rate_delta),
        min_dynamic_selection_coverage=float(args.min_dynamic_selection_coverage),
        min_selected_roi_delta=float(args.min_selected_roi_delta),
        min_weekly_n_bets_ratio=float(args.min_weekly_n_bets_ratio),
        max_low_n_bets_ratio_weeks=int(args.max_low_n_bets_ratio_weeks),
    )
    primary = _read_progress(Path(args.primary_progress_path))
    shadow = _read_progress(Path(args.shadow_progress_path))
    overlap_weeks = sorted(set(primary.keys()) & set(shadow.keys()))
    target_weeks = _filter_weeks(overlap_weeks, week_from=args.week_from, week_to=args.week_to)
    if not target_weeks:
        msg = "比較対象週が存在しない"
        raise ValueError(msg)

    rows: list[dict[str, object]] = []
    dynamic_enabled_weeks = 0
    dynamic_selection_available_weeks = 0
    selected_roi_delta_values: list[float] = []
    expected_selector_mode = str(args.expected_selector_mode).strip()
    selector_mode_match_weeks = 0
    selector_mode_checked_weeks = 0
    for week in target_weeks:
        p = primary[week]
        s = shadow[week]
        primary_n_bets = _to_float(p.get("n_bets", 0.0))
        shadow_n_bets = _to_float(s.get("n_bets", 0.0))
        n_bets_ratio = shadow_n_bets / primary_n_bets if primary_n_bets > 0 else 1.0
        primary_no_bet = _to_float(p.get("no_bet_rate", 0.0))
        shadow_no_bet = _to_float(s.get("no_bet_rate", 0.0))
        shadow_dynamic = _to_object_dict(s.get("dynamic_blend_monitoring", {}))
        shadow_dynamic_enabled = bool(shadow_dynamic.get("enabled", False))
        shadow_dynamic_selection_available = bool(shadow_dynamic.get("selection_available", False))
        shadow_selected_weight = shadow_dynamic.get("selected_weight")
        shadow_selected_roi_delta = _to_float(shadow_dynamic.get("selected_roi_delta"), default=0.0)
        shadow_single_race = _to_object_dict(s.get("single_race_opt_monitoring", {}))
        shadow_selector_mode = str(shadow_single_race.get("selector_mode", "")).strip()
        if shadow_dynamic_enabled:
            dynamic_enabled_weeks += 1
        if shadow_dynamic_selection_available:
            dynamic_selection_available_weeks += 1
            selected_roi_delta_values.append(shadow_selected_roi_delta)
        if expected_selector_mode:
            selector_mode_checked_weeks += 1
            if shadow_selector_mode == expected_selector_mode:
                selector_mode_match_weeks += 1
        rows.append(
            {
                "week_label": week,
                "primary_action": _action_of(p),
                "shadow_action": _action_of(s),
                "primary_n_bets": primary_n_bets,
                "shadow_n_bets": shadow_n_bets,
                "n_bets_ratio": n_bets_ratio,
                "primary_no_bet_rate": primary_no_bet,
                "shadow_no_bet_rate": shadow_no_bet,
                "no_bet_rate_delta": shadow_no_bet - primary_no_bet,
                "primary_rollback_reason": str(p.get("rollback_reason", "")),
                "shadow_rollback_reason": str(s.get("rollback_reason", "")),
                "shadow_selector_mode": shadow_selector_mode,
                "shadow_dynamic_enabled": shadow_dynamic_enabled,
                "shadow_dynamic_selection_available": shadow_dynamic_selection_available,
                "shadow_selected_weight": shadow_selected_weight,
                "shadow_selected_roi_delta": shadow_selected_roi_delta if shadow_dynamic_selection_available else None,
            }
        )

    primary_stop = sum(1 for row in rows if row["primary_action"] == "stop")
    shadow_stop = sum(1 for row in rows if row["shadow_action"] == "stop")
    additional_stop = shadow_stop - primary_stop
    mean_n_bets_ratio = sum(_to_float(row["n_bets_ratio"]) for row in rows) / len(rows)
    min_n_bets_ratio = min(_to_float(row["n_bets_ratio"]) for row in rows)
    low_n_bets_ratio_weeks = sum(
        1 for row in rows if _to_float(row["n_bets_ratio"]) < threshold.min_weekly_n_bets_ratio
    )
    mean_no_bet_delta = sum(_to_float(row["no_bet_rate_delta"]) for row in rows) / len(rows)
    dynamic_target_weeks = target_weeks
    dynamic_from_week = str(args.dynamic_monitoring_from_week).strip()
    if dynamic_from_week:
        dynamic_target_weeks = _filter_weeks_from(target_weeks, week_from=dynamic_from_week)
    dynamic_target_week_set = set(dynamic_target_weeks)
    dynamic_target_count = len(dynamic_target_weeks)
    dynamic_selection_available_target_weeks = sum(
        1
        for row in rows
        if str(row["week_label"]) in dynamic_target_week_set and bool(row["shadow_dynamic_selection_available"])
    )
    selected_roi_delta_target_values = [
        _to_float(row["shadow_selected_roi_delta"])
        for row in rows
        if str(row["week_label"]) in dynamic_target_week_set and row["shadow_selected_roi_delta"] is not None
    ]
    dynamic_selection_coverage = (
        dynamic_selection_available_target_weeks / dynamic_target_count if dynamic_target_count > 0 else 1.0
    )
    mean_selected_roi_delta = (
        sum(selected_roi_delta_target_values) / len(selected_roi_delta_target_values)
        if selected_roi_delta_target_values
        else 0.0
    )
    selector_mode_match_ratio = (
        selector_mode_match_weeks / selector_mode_checked_weeks if selector_mode_checked_weeks > 0 else 1.0
    )

    checks = [
        {
            "name": "additional_stop_weeks_within_limit",
            "ok": additional_stop <= threshold.max_additional_stop_weeks,
            "actual": additional_stop,
            "threshold": threshold.max_additional_stop_weeks,
        },
        {
            "name": "mean_n_bets_ratio_not_too_low",
            "ok": mean_n_bets_ratio >= threshold.min_n_bets_ratio,
            "actual": mean_n_bets_ratio,
            "threshold": threshold.min_n_bets_ratio,
        },
        {
            "name": "mean_no_bet_rate_delta_within_limit",
            "ok": mean_no_bet_delta <= threshold.max_no_bet_rate_delta,
            "actual": mean_no_bet_delta,
            "threshold": threshold.max_no_bet_rate_delta,
        },
    ]
    if threshold.min_weekly_n_bets_ratio > 0.0:
        if threshold.max_low_n_bets_ratio_weeks >= 0:
            checks.append(
                {
                    "name": "low_n_bets_ratio_weeks_within_limit",
                    "ok": low_n_bets_ratio_weeks <= threshold.max_low_n_bets_ratio_weeks,
                    "actual": low_n_bets_ratio_weeks,
                    "threshold": threshold.max_low_n_bets_ratio_weeks,
                    "min_weekly_n_bets_ratio": threshold.min_weekly_n_bets_ratio,
                }
            )
        else:
            checks.append(
                {
                    "name": "min_n_bets_ratio_not_too_low",
                    "ok": min_n_bets_ratio >= threshold.min_weekly_n_bets_ratio,
                    "actual": min_n_bets_ratio,
                    "threshold": threshold.min_weekly_n_bets_ratio,
                }
            )
    if bool(args.require_dynamic_blend_monitoring):
        checks.extend(
            [
                {
                    "name": "dynamic_selection_coverage_sufficient",
                    "ok": dynamic_selection_coverage >= threshold.min_dynamic_selection_coverage,
                    "actual": dynamic_selection_coverage,
                    "threshold": threshold.min_dynamic_selection_coverage,
                },
                {
                    "name": "mean_selected_roi_delta_not_negative",
                    "ok": mean_selected_roi_delta >= threshold.min_selected_roi_delta,
                    "actual": mean_selected_roi_delta,
                    "threshold": threshold.min_selected_roi_delta,
                },
            ]
        )
    if expected_selector_mode:
        checks.append(
            {
                "name": "selector_mode_matches_expected",
                "ok": selector_mode_match_ratio >= 1.0,
                "actual": selector_mode_match_ratio,
                "threshold": 1.0,
                "expected_selector_mode": expected_selector_mode,
            }
        )

    overall_ok = all(bool(check["ok"]) for check in checks)
    report = {
        "overall_ok": overall_ok,
        "weeks_compared": target_weeks,
        "summary": {
            "primary_stop_weeks": primary_stop,
            "shadow_stop_weeks": shadow_stop,
            "additional_stop_weeks": additional_stop,
            "mean_n_bets_ratio": mean_n_bets_ratio,
            "min_n_bets_ratio": min_n_bets_ratio,
            "low_n_bets_ratio_weeks": low_n_bets_ratio_weeks,
            "mean_no_bet_rate_delta": mean_no_bet_delta,
            "dynamic_enabled_weeks": dynamic_enabled_weeks,
            "dynamic_selection_available_weeks": dynamic_selection_available_weeks,
            "dynamic_target_weeks": dynamic_target_weeks,
            "dynamic_selection_coverage": dynamic_selection_coverage,
            "mean_selected_roi_delta": mean_selected_roi_delta,
            "selector_mode_match_ratio": selector_mode_match_ratio,
        },
        "checks": checks,
        "weekly_rows": rows,
    }
    output_path = Path(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("single_race_opt shadow guardrail 検証結果を出力", output_path=str(output_path), overall_ok=overall_ok)
    if not overall_ok and not bool(args.no_fail_on_check):
        msg = "single_race_opt shadow guardrail 検証に失敗した"
        raise RuntimeError(msg)


if __name__ == "__main__":
    main()
