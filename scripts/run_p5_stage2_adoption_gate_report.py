"""P5 Stage 2 Shadow 採用ゲート横断集計 (層 B).

``p5_stage2_shadow_sweep_plan.json`` の variant 別 ``portfolio_bets.csv`` から
ROI / DD / n_bets 三採用ゲートを週次・閾値別・4 週合算で集計する。

Usage:
    uv run task analysis:p5-stage2-adoption-gate-report
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.doctrine_gate1_forward import adoption_gate_drawdown_min, adoption_gate_pass
from vanguard.analysis.doctrine_layer_a_config import MVP_WEEKLY_DIR
from vanguard.analysis.metrics_utils import compute_drawdown

logger = structlog.get_logger()

DEFAULT_PLAN = Path("artifacts/decision_dataset/p5_stage2_shadow_sweep_20260527/p5_stage2_shadow_sweep_plan.json")
DEFAULT_OUTPUT_DIR = Path("artifacts/decision_dataset/p5_stage2_adoption_gate_20260527")
INITIAL_CAPITAL = 100_000.0


def _metrics_from_portfolio_bets(*, bets_path: Path) -> dict[str, float | int]:
    df = pd.read_csv(bets_path)
    if df.empty:
        return {"n_bets": 0, "roi_proxy_corrected": 0.0, "max_drawdown": 0.0}
    total_bet = float(df["bet_amount"].sum())
    slip_return = float(df["payout_slip_3pct"].sum())
    roi = slip_return / total_bet if total_bet > 0 else 0.0
    daily = df.groupby("race_date", sort=True)["profit_slip_3pct"].sum()
    max_dd = compute_drawdown(daily, initial_capital=INITIAL_CAPITAL) if not daily.empty else 0.0
    return {
        "n_bets": len(df),
        "roi_proxy_corrected": float(roi),
        "max_drawdown": float(max_dd),
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="P5 Stage 2 adoption gate report")
    p.add_argument("--plan-path", type=Path, default=DEFAULT_PLAN)
    p.add_argument("--mvp-weekly-dir", type=Path, default=MVP_WEEKLY_DIR)
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return p.parse_args()


def _bets_path(*, mvp_dir: Path, week_label: str, variant_label: str | None) -> Path:
    if variant_label is None:
        return mvp_dir / f"{week_label}_portfolio_bets.csv"
    return mvp_dir / f"{week_label}_{variant_label}_portfolio_bets.csv"


def _metrics_from_bets_path(bets_path: Path) -> dict[str, float | int]:
    if not bets_path.is_file():
        return {"n_bets": 0, "roi_proxy_corrected": 0.0, "max_drawdown": 0.0, "missing": True}
    metrics = _metrics_from_portfolio_bets(bets_path=bets_path)
    metrics["missing"] = False
    return metrics


def _aggregate_weekly_bets(bets_paths: list[Path]) -> dict[str, float | int]:
    frames: list[pd.DataFrame] = []
    for path in bets_paths:
        if not path.is_file():
            continue
        frames.append(pd.read_csv(path))
    if not frames:
        return {"n_bets": 0, "roi_proxy_corrected": 0.0, "max_drawdown": 0.0}
    df = pd.concat(frames, ignore_index=True)
    total_bet = float(df["bet_amount"].sum())
    slip_return = float(df["payout_slip_3pct"].sum())
    roi = slip_return / total_bet if total_bet > 0 else 0.0
    daily = df.groupby("race_date", sort=True)["profit_slip_3pct"].sum()
    max_dd = compute_drawdown(daily, initial_capital=INITIAL_CAPITAL) if not daily.empty else 0.0
    return {
        "n_bets": len(df),
        "roi_proxy_corrected": float(roi),
        "max_drawdown": float(max_dd),
    }


def _gate_status(metrics: dict[str, float | int]) -> dict[str, Any]:
    dd_min = adoption_gate_drawdown_min(composite_portfolio=True)
    passed = adoption_gate_pass(metrics, composite_portfolio=True)
    return {
        **metrics,
        "adoption_gate_pass": passed,
        "roi_ok": float(metrics["roi_proxy_corrected"]) >= 1.0,
        "dd_ok": float(metrics["max_drawdown"]) >= dd_min,
        "n_bets_ok": int(metrics["n_bets"]) >= 150,
    }


def _load_plan(plan_path: Path) -> dict[str, Any]:
    if not plan_path.is_file():
        msg = f"plan が見つからない: {plan_path}"
        raise FileNotFoundError(msg)
    return json.loads(plan_path.read_text(encoding="utf-8"))


def build_report(*, plan: dict[str, Any], mvp_dir: Path) -> dict[str, Any]:
    week_labels = list(plan.get("week_labels", []))
    commands: list[dict[str, Any]] = list(plan.get("commands", []))

    prod_weekly: list[dict[str, Any]] = []
    for week in week_labels:
        path = _bets_path(mvp_dir=mvp_dir, week_label=week, variant_label=None)
        prod_weekly.append({"week_label": week, **_gate_status(_metrics_from_bets_path(path))})

    prod_aggregate = _gate_status(
        _aggregate_weekly_bets([_bets_path(mvp_dir=mvp_dir, week_label=w, variant_label=None) for w in week_labels])
    )

    by_threshold: dict[str, list[dict[str, Any]]] = {}
    for entry in commands:
        thr = str(entry["threshold"])
        by_threshold.setdefault(thr, []).append(entry)

    threshold_results: list[dict[str, Any]] = []
    for thr_key in sorted(by_threshold, key=float):
        entries = by_threshold[str(thr_key)]
        weekly_rows: list[dict[str, Any]] = []
        bets_paths: list[Path] = []
        for entry in entries:
            week = str(entry["week_label"])
            variant = str(entry["variant_label"])
            path = _bets_path(mvp_dir=mvp_dir, week_label=week, variant_label=variant)
            bets_paths.append(path)
            metrics = _gate_status(_metrics_from_bets_path(path))
            weekly_rows.append({"week_label": week, "variant_label": variant, **metrics})

        aggregate = _gate_status(_aggregate_weekly_bets(bets_paths))
        n_pass_weeks = sum(1 for w in weekly_rows if w.get("adoption_gate_pass"))
        threshold_results.append(
            {
                "threshold": float(thr_key),
                "weekly": weekly_rows,
                "aggregate_4w": aggregate,
                "weeks_pass_count": n_pass_weeks,
                "weeks_total": len(weekly_rows),
                "delta_vs_prod_4w": {
                    "n_bets": int(aggregate["n_bets"]) - int(prod_aggregate["n_bets"]),
                    "roi_proxy_corrected": float(aggregate["roi_proxy_corrected"])
                    - float(prod_aggregate["roi_proxy_corrected"]),
                    "max_drawdown": float(aggregate["max_drawdown"]) - float(prod_aggregate["max_drawdown"]),
                },
            }
        )

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "week_labels": week_labels,
        "prod_baseline": {
            "weekly": prod_weekly,
            "aggregate_4w": prod_aggregate,
        },
        "thresholds": threshold_results,
    }


def main() -> None:
    args = _parse_args()
    plan = _load_plan(args.plan_path)
    report = build_report(plan=plan, mvp_dir=args.mvp_weekly_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_json = args.output_dir / "p5_stage2_adoption_gate_report.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("report_written", path=str(out_json), thresholds=len(report["thresholds"]))


if __name__ == "__main__":
    main()
