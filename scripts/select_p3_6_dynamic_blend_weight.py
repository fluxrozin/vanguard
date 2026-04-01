"""P3-6: 可変重み方針で blend weight を選定し監査ログを出力する."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import structlog

logger = structlog.get_logger()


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


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P3-6 可変重み選定")
    parser.add_argument("--report-json", required=True, help="run_p3_5_predictions_redesign.py の report JSON")
    parser.add_argument("--roi-delta-min", type=float, default=-0.02, help="ROI 差分下限")
    parser.add_argument("--n-bets-ratio-min", type=float, default=0.9, help="件数比下限")
    parser.add_argument("--p10-delta-min", type=float, default=-0.02, help="下位分位差分下限")
    parser.add_argument("--max-drawdown-delta-min", type=float, default=-0.03, help="DD 差分下限")
    parser.add_argument("--output-json", default=None, help="選定結果 JSON 出力先")
    return parser.parse_args()


def _default_output_json(report_json: Path) -> Path:
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return report_json.parent / f"dynamic_weight_selection_{ts}.json"


def _is_feasible(
    cand: dict[str, object],
    *,
    roi_delta_min: float,
    n_bets_ratio_min: float,
    p10_delta_min: float,
    max_drawdown_delta_min: float,
) -> bool:
    return (
        _to_float(cand["roi_delta"]) >= roi_delta_min
        and _to_float(cand["n_bets_ratio"]) >= n_bets_ratio_min
        and _to_float(cand["p10_delta"]) >= p10_delta_min
        and _to_float(cand["max_drawdown_delta"]) >= max_drawdown_delta_min
    )


def main() -> None:
    args = _parse_args()
    report_path = Path(args.report_json)
    if not report_path.exists():
        msg = f"report json が存在しない: {report_path}"
        raise FileNotFoundError(msg)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    candidates = list(report.get("all_candidates", []))
    if not candidates:
        msg = f"候補が空である: {report_path}"
        raise ValueError(msg)

    feasible = [
        cand
        for cand in candidates
        if _is_feasible(
            cand,
            roi_delta_min=float(args.roi_delta_min),
            n_bets_ratio_min=float(args.n_bets_ratio_min),
            p10_delta_min=float(args.p10_delta_min),
            max_drawdown_delta_min=float(args.max_drawdown_delta_min),
        )
    ]
    if feasible:
        selected = max(
            feasible,
            key=lambda c: (
                _to_float(c["roi_delta"]),
                _to_float(c["n_bets_ratio"]),
                _to_float(c["max_drawdown_delta"]),
            ),
        )
        selection_reason = "feasible_max_roi_delta"
    else:
        selected = max(
            candidates,
            key=lambda c: (
                _to_float(c["roi_delta"]),
                _to_float(c["n_bets_ratio"]),
                _to_float(c["p10_delta"]),
            ),
        )
        selection_reason = "fallback_max_roi_delta"

    output = {
        "report_json": str(report_path),
        "thresholds": {
            "roi_delta_min": float(args.roi_delta_min),
            "n_bets_ratio_min": float(args.n_bets_ratio_min),
            "p10_delta_min": float(args.p10_delta_min),
            "max_drawdown_delta_min": float(args.max_drawdown_delta_min),
        },
        "n_candidates": len(candidates),
        "n_feasible": len(feasible),
        "selection_reason": selection_reason,
        "selected": selected,
    }
    output_path = Path(args.output_json) if args.output_json else _default_output_json(report_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info(
        "P3-6 可変重み選定を完了",
        report_json=str(report_path),
        output_json=str(output_path),
        n_feasible=len(feasible),
        selected_weight=_to_float(selected["blend_weight_teacher"]),
        selection_reason=selection_reason,
    )


if __name__ == "__main__":
    main()
