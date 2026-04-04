"""週次運用判定の簡易ヘルスチェックを行う."""

from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

import structlog

logger = structlog.get_logger()

WEEK_LABEL_PATTERN = re.compile(r"^\d{4}[wW]\d{2}$")


def _json_safe_sanitize(obj: object) -> object:
    """JSON 準拠出力用に NaN/Inf を null にし、dict/list を再帰する."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, dict):
        return {str(k): _json_safe_sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe_sanitize(v) for v in obj]
    return obj


@dataclass(frozen=True)
class CheckConfig:
    min_bets_ratio: float
    max_no_bet_rate_increase: float
    max_cf_drift_rate: float
    allowed_cf_drift_statuses: tuple[str, ...]
    max_psi: float
    max_ece: float
    max_brier_increase: float
    lookback_weeks: int
    allowed_actions: tuple[str, ...]


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="週次運用判定のヘルスチェックを行う")
    parser.add_argument(
        "--progress-path",
        default="artifacts/monitoring/mvp_weekly/progress.json",
        help="progress.json のパス",
    )
    parser.add_argument(
        "--week-label",
        default=None,
        help="対象週ラベル。未指定時は canonical 週の最新を使用する",
    )
    parser.add_argument(
        "--min-bets-ratio",
        type=float,
        default=0.5,
        help="直近比較基準に対する n_bets 下限比率(既定: 0.5)",
    )
    parser.add_argument(
        "--max-no-bet-rate-increase",
        type=float,
        default=0.10,
        help="直近比較基準に対する no_bet_rate の許容増分(既定: +0.10)",
    )
    parser.add_argument(
        "--max-cf-drift-rate",
        type=float,
        default=0.12,
        help="cf_drift_rate の許容上限(既定: 0.12)",
    )
    parser.add_argument(
        "--allow-cf-drift-statuses",
        default="ok,warn",
        help="許容する cf_drift_status のカンマ区切り(既定: ok,warn)",
    )
    parser.add_argument(
        "--max-psi",
        type=float,
        default=0.20,
        help="drift_monitoring.psi の許容上限(既定: 0.20)",
    )
    parser.add_argument(
        "--max-ece",
        type=float,
        default=0.08,
        help="drift_monitoring.ece の許容上限(既定: 0.08)",
    )
    parser.add_argument(
        "--max-brier-increase",
        type=float,
        default=0.03,
        help="drift_monitoring.brier_score の直近中央値に対する許容増分(既定: +0.03)",
    )
    parser.add_argument(
        "--lookback-weeks",
        type=int,
        default=4,
        help="比較基準に使う過去週数(既定: 4)",
    )
    parser.add_argument(
        "--allow-actions",
        default="continue,shrink",
        help="許容 action のカンマ区切り(既定: continue,shrink)",
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="判定結果 JSON の出力先(任意)",
    )
    parser.add_argument(
        "--no-fail-on-check",
        action="store_true",
        help="overall_ok が false でも終了コード 0 で終了する (P0-B スナップショット取得用)",
    )
    return parser.parse_args()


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


def _to_int(value: object, *, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default
    return default


def _as_str_object_dict(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    return {str(k): v for k, v in value.items()}


def _canonical_week_entries(entries: list[dict[str, object]]) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for entry in entries:
        week_label = str(entry.get("week_label", ""))
        if WEEK_LABEL_PATTERN.match(week_label):
            out.append(entry)
    return out


def _select_target_index(entries: list[dict[str, object]], week_label: str | None) -> int:
    if not entries:
        msg = "canonical 週エントリが存在しない"
        raise ValueError(msg)
    if week_label is None:
        return len(entries) - 1
    for idx, entry in enumerate(entries):
        if str(entry.get("week_label", "")) == week_label:
            return idx
    msg = f"指定週が見つからない: {week_label}"
    raise ValueError(msg)


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    sorted_values = sorted(values)
    n = len(sorted_values)
    mid = n // 2
    if n % 2 == 1:
        return float(sorted_values[mid])
    return float((sorted_values[mid - 1] + sorted_values[mid]) / 2.0)


def _build_report(
    *,
    target: dict[str, object],
    previous_entries: list[dict[str, object]],
    config: CheckConfig,
) -> dict[str, object]:
    operation = _as_str_object_dict(target.get("operation_recommendation", {}))
    action = str(operation.get("action", "continue"))
    reason = str(operation.get("reason", ""))
    rollback_reason = str(target.get("rollback_reason", ""))
    guardrail_reasons = str(target.get("guardrail_reasons", ""))
    n_bets = _to_int(target.get("n_bets", 0))
    no_bet_rate = _to_float(target.get("no_bet_rate", 0.0))
    cf_drift_rate = _to_float(target.get("cf_drift_rate", 0.0))
    cf_drift_status = str(target.get("cf_drift_status", ""))
    drift_monitoring = _as_str_object_dict(target.get("drift_monitoring", {}))

    prev_n_bets = [_to_float(e.get("n_bets", 0.0)) for e in previous_entries]
    prev_no_bet_rate = [_to_float(e.get("no_bet_rate", 0.0)) for e in previous_entries]
    prev_brier = [
        _to_float(_as_str_object_dict(e.get("drift_monitoring", {})).get("brier_score", 0.0))
        for e in previous_entries
        if _as_str_object_dict(e.get("drift_monitoring", {}))
    ]
    baseline_n_bets = _median(prev_n_bets)
    baseline_no_bet_rate = _median(prev_no_bet_rate)
    baseline_brier = _median(prev_brier)

    findings: list[dict[str, object]] = []

    action_ok = action in config.allowed_actions
    findings.append(
        {
            "check": "recommended_action_allowed",
            "ok": action_ok,
            "actual": action,
            "allowed": list(config.allowed_actions),
        }
    )
    cf_drift_rate_ok = cf_drift_rate <= config.max_cf_drift_rate
    findings.append(
        {
            "check": "cf_drift_rate_not_exceeded",
            "ok": cf_drift_rate_ok,
            "actual": cf_drift_rate,
            "threshold": config.max_cf_drift_rate,
        }
    )
    cf_drift_status_ok = cf_drift_status in config.allowed_cf_drift_statuses
    findings.append(
        {
            "check": "cf_drift_status_allowed",
            "ok": cf_drift_status_ok,
            "actual": cf_drift_status,
            "allowed": list(config.allowed_cf_drift_statuses),
        }
    )

    rollback_ok = not rollback_reason.endswith("_streak")
    findings.append(
        {
            "check": "rollback_not_streak",
            "ok": rollback_ok,
            "actual": rollback_reason,
        }
    )

    if baseline_n_bets > 0:
        bets_ratio = float(n_bets) / baseline_n_bets
        bets_ok = bets_ratio >= config.min_bets_ratio
        findings.append(
            {
                "check": "n_bets_not_too_low",
                "ok": bets_ok,
                "actual": n_bets,
                "baseline_median": baseline_n_bets,
                "ratio": bets_ratio,
                "threshold_ratio": config.min_bets_ratio,
            }
        )
    else:
        findings.append(
            {
                "check": "n_bets_not_too_low",
                "ok": True,
                "actual": n_bets,
                "baseline_median": baseline_n_bets,
                "note": "baseline_missing",
            }
        )

    no_bet_diff = no_bet_rate - baseline_no_bet_rate
    no_bet_ok = no_bet_diff <= config.max_no_bet_rate_increase
    findings.append(
        {
            "check": "no_bet_rate_not_worsened",
            "ok": no_bet_ok,
            "actual": no_bet_rate,
            "baseline_median": baseline_no_bet_rate,
            "diff": no_bet_diff,
            "threshold_diff": config.max_no_bet_rate_increase,
        }
    )
    if drift_monitoring:
        psi = _to_float(drift_monitoring.get("psi", 0.0))
        ece = _to_float(drift_monitoring.get("ece", 0.0))
        brier = _to_float(drift_monitoring.get("brier_score", 0.0))
        psi_ok = psi <= config.max_psi
        ece_ok = ece <= config.max_ece
        findings.append(
            {
                "check": "drift_psi_not_exceeded",
                "ok": psi_ok,
                "actual": psi,
                "threshold": config.max_psi,
            }
        )
        findings.append(
            {
                "check": "drift_ece_not_exceeded",
                "ok": ece_ok,
                "actual": ece,
                "threshold": config.max_ece,
            }
        )
        if baseline_brier > 0:
            brier_diff = brier - baseline_brier
            brier_ok = brier_diff <= config.max_brier_increase
            findings.append(
                {
                    "check": "drift_brier_not_worsened",
                    "ok": brier_ok,
                    "actual": brier,
                    "baseline_median": baseline_brier,
                    "diff": brier_diff,
                    "threshold_diff": config.max_brier_increase,
                }
            )
        else:
            findings.append(
                {
                    "check": "drift_brier_not_worsened",
                    "ok": True,
                    "actual": brier,
                    "baseline_median": baseline_brier,
                    "note": "baseline_missing",
                }
            )
    else:
        findings.append(
            {
                "check": "drift_monitoring_present",
                "ok": True,
                "note": "drift_monitoring_missing",
            }
        )

    overall_ok = all(bool(finding.get("ok", False)) for finding in findings)

    return {
        "week_label": str(target.get("week_label", "")),
        "recommended_action": action,
        "operation_reason": reason,
        "rollback_reason": rollback_reason,
        "guardrail_reasons": guardrail_reasons,
        "n_bets": n_bets,
        "no_bet_rate": no_bet_rate,
        "cf_drift_rate": cf_drift_rate,
        "cf_drift_status": cf_drift_status,
        "lookback_weeks": config.lookback_weeks,
        "overall_ok": overall_ok,
        "findings": findings,
    }


def main() -> None:
    args = _parse_args()
    progress_path = Path(args.progress_path)
    if not progress_path.exists():
        msg = f"progress が存在しない: {progress_path}"
        raise FileNotFoundError(msg)

    progress = json.loads(progress_path.read_text(encoding="utf-8"))
    entries_raw = progress.get("entries", [])
    entries = [_as_str_object_dict(e) for e in entries_raw if isinstance(e, dict)]
    canonical_entries = _canonical_week_entries(entries)
    target_index = _select_target_index(canonical_entries, args.week_label)

    if args.lookback_weeks < 1:
        msg = "lookback_weeks は 1 以上である必要がある"
        raise ValueError(msg)
    allowed_actions = tuple(x.strip() for x in str(args.allow_actions).split(",") if x.strip())
    if not allowed_actions:
        msg = "allow_actions が空である"
        raise ValueError(msg)
    allowed_cf_drift_statuses = tuple(x.strip() for x in str(args.allow_cf_drift_statuses).split(",") if x.strip())
    if not allowed_cf_drift_statuses:
        msg = "allow_cf_drift_statuses が空である"
        raise ValueError(msg)

    config = CheckConfig(
        min_bets_ratio=float(args.min_bets_ratio),
        max_no_bet_rate_increase=float(args.max_no_bet_rate_increase),
        max_cf_drift_rate=float(args.max_cf_drift_rate),
        allowed_cf_drift_statuses=allowed_cf_drift_statuses,
        max_psi=float(args.max_psi),
        max_ece=float(args.max_ece),
        max_brier_increase=float(args.max_brier_increase),
        lookback_weeks=int(args.lookback_weeks),
        allowed_actions=allowed_actions,
    )

    target = canonical_entries[target_index]
    start = max(0, target_index - config.lookback_weeks)
    previous_entries = canonical_entries[start:target_index]
    report = _build_report(target=target, previous_entries=previous_entries, config=config)

    logger.info("週次運用ヘルスチェック結果", report=report)

    if args.output_json:
        output_path = Path(args.output_json)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        safe = _json_safe_sanitize(report)
        output_path.write_text(json.dumps(safe, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("週次運用ヘルスチェックJSONを出力", output_path=str(output_path))

    if not bool(report.get("overall_ok", False)) and not bool(args.no_fail_on_check):
        msg = "週次運用ヘルスチェックで異常を検知した"
        raise RuntimeError(msg)


if __name__ == "__main__":
    main()
