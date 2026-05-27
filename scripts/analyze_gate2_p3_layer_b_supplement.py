"""Gate 2 層 B 補完: P3 Cell B+ ROI・Cell A- 事後検証・Decision スコア計測.

``run_doctrine_gate2_rehearsal.py`` の出力 JSON と variant 付き portfolio_bets を入力とする。
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import structlog

logger = structlog.get_logger()

MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_REHEARSAL_JSON = Path("artifacts/portfolio_sim_shadow/gate2_rehearsal_20260527/gate2_rehearsal_20260527.json")


def _ticket_roi(df: pd.DataFrame) -> dict[str, float]:
    if df.empty:
        return {"n_bets": 0, "roi": 0.0, "hit_rate": 0.0, "total_profit": 0.0}
    profit = pd.to_numeric(df["profit"], errors="coerce").fillna(0.0)
    bet = pd.to_numeric(df["bet_amount"], errors="coerce").fillna(0.0)
    total_bet = float(bet.sum())
    total_profit = float(profit.sum())
    hits = pd.to_numeric(df.get("is_hit", 0), errors="coerce").fillna(0).astype(int)
    n = len(df)
    return {
        "n_bets": n,
        "roi": float((total_bet + total_profit) / total_bet) if total_bet > 0 else 0.0,
        "hit_rate": float(hits.sum() / n) if n > 0 else 0.0,
        "total_profit": total_profit,
    }


def _mask_cell_b_plus(df: pd.DataFrame) -> pd.Series:
    zone = df["zone"].astype(str)
    skl = pd.to_numeric(df["signed_kl"], errors="coerce").fillna(0.0)
    return (zone == "B") & (skl >= 0.0)


def _mask_cell_a_minus(df: pd.DataFrame) -> pd.Series:
    zone = df["zone"].astype(str)
    skl = pd.to_numeric(df["signed_kl"], errors="coerce").fillna(0.0)
    return (zone == "A") & (skl < 0.0)


def _analyze_week_pair(*, prod_path: Path, p3_path: Path) -> dict[str, Any]:
    prod = pd.read_csv(prod_path)
    p3 = pd.read_csv(p3_path)
    prod_b_plus = prod.loc[_mask_cell_b_plus(prod)]
    p3_b_plus = p3.loc[_mask_cell_b_plus(p3)]
    prod_a_minus = prod.loc[_mask_cell_a_minus(prod)]
    # P3 で Cell C- 相当が skip された分: prod にあって p3 にない ticket_key
    if "ticket_key" in prod.columns and "ticket_key" in p3.columns:
        prod_keys = set(prod["ticket_key"].astype(str))
        p3_keys = set(p3["ticket_key"].astype(str))
        skipped_keys = prod_keys - p3_keys
        skipped_df = prod[prod["ticket_key"].astype(str).isin(skipped_keys)]
    else:
        skipped_df = pd.DataFrame()
    skipped_roi = _ticket_roi(skipped_df)
    a_minus_roi = _ticket_roi(prod_a_minus)
    return {
        "prod_path": str(prod_path),
        "p3_path": str(p3_path),
        "cell_b_plus_prod": _ticket_roi(prod_b_plus),
        "cell_b_plus_p3": _ticket_roi(p3_b_plus),
        "cell_a_minus_prod_only": a_minus_roi,
        "p3_skipped_tickets": skipped_roi,
        "b_plus_roi_delta": _ticket_roi(p3_b_plus)["roi"] - _ticket_roi(prod_b_plus)["roi"],
    }


def _benchmark_decision_scorer(*, predictions_path: Path, model_path: Path, repeats: int) -> dict[str, float]:
    from vanguard.analysis.decision_scorer import score_predictions

    pred = pd.read_csv(predictions_path)
    if len(pred) > 2000:
        pred = pred.head(2000).copy()
    times: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        score_predictions(pred, model_path, threshold=0.5)
        times.append(time.perf_counter() - t0)
    arr = np.array(times)
    return {
        "n_rows": len(pred),
        "repeats": repeats,
        "mean_sec": float(arr.mean()),
        "p95_sec": float(np.percentile(arr, 95)),
    }


def _benchmark_portfolio_row_count(*, week_label: str) -> dict[str, int]:
    pred_path = MVP_WEEKLY_DIR / f"{week_label}_predictions_meta_week.csv"
    if not pred_path.is_file():
        return {"n_prediction_rows": 0}
    pred = pd.read_csv(pred_path)
    return {"n_prediction_rows": len(pred)}


def _benchmark_portfolio_audit_sec(*, week_label: str, shadow_kl_toml: Path, variant: str) -> float | None:
    """代表週で P3 KL portfolio audit の wall time を計測する (層 B・1 回)."""
    import subprocess

    meta_fallback = Path("artifacts/portfolio_opt/soft_20260525/run_meta.json")
    cmd = [
        "uv",
        "run",
        "task",
        "analysis:rerun-portfolio-audit-week",
        "--",
        "--week-label",
        week_label,
        "--run-meta-path",
        str(meta_fallback),
        "--predictions-week-path",
        str(MVP_WEEKLY_DIR / f"{week_label}_predictions_meta_week.csv"),
        "--portfolio-config-path",
        str(shadow_kl_toml),
        "--variant-label",
        variant,
        "--no-sync-run-meta",
    ]
    t0 = time.perf_counter()
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    elapsed = time.perf_counter() - t0
    if result.returncode != 0:
        logger.warning("portfolio audit ベンチ失敗", week=week_label, elapsed_sec=elapsed)
        return None
    return float(elapsed)


def run_analysis(
    *,
    rehearsal_json: Path,
    benchmark_week: str,
    model_path: Path,
    benchmark_repeats: int,
) -> dict[str, Any]:
    payload = json.loads(rehearsal_json.read_text(encoding="utf-8"))
    weeks_out: list[dict[str, Any]] = []
    b_plus_deltas: list[float] = []
    for stratum in payload.get("strata", {}).values():
        for week in stratum.get("weeks", []):
            prod_path = week.get("prod", {}).get("portfolio_bets_path")
            p3_path = week.get("p3_shadow", {}).get("portfolio_bets_path")
            if not prod_path or not p3_path:
                continue
            pp, p3p = Path(prod_path), Path(p3_path)
            if not pp.is_file() or not p3p.is_file():
                logger.warning("portfolio_bets 欠落", week=week.get("week_label"))
                continue
            analysis = _analyze_week_pair(prod_path=pp, p3_path=p3p)
            analysis["week_label"] = week.get("week_label")
            weeks_out.append(analysis)
            b_plus_deltas.append(float(analysis["b_plus_roi_delta"]))

    mid4 = [w for w in weeks_out if w["week_label"] in ("2026w10", "2026w11", "2026w12", "2026w13")]
    mid4_positive = sum(1 for w in mid4 if w["b_plus_roi_delta"] > 0)
    benchmark: dict[str, Any] = {"week_label": benchmark_week}
    p3_shadow = Path("configs/portfolio/budget_profile_5000_180000_shadow_kl.toml")
    audit_sec = _benchmark_portfolio_audit_sec(
        week_label=benchmark_week,
        shadow_kl_toml=p3_shadow,
        variant="gate2_bench_p3_kl_supplement",
    )
    benchmark["portfolio_audit_p3_kl_sec"] = audit_sec
    benchmark["predictions"] = _benchmark_portfolio_row_count(week_label=benchmark_week)
    prod_toml = Path("configs/portfolio/budget_profile_5000_180000.toml")
    prod_sec = _benchmark_portfolio_audit_sec(
        week_label=benchmark_week,
        shadow_kl_toml=prod_toml,
        variant="gate2_bench_prod_supplement",
    )
    benchmark["portfolio_audit_prod_sec"] = prod_sec
    benchmark["time_constraint_ratio"] = (
        float(audit_sec / prod_sec) if audit_sec is not None and prod_sec and prod_sec > 0 else None
    )
    benchmark["pass_time_heuristic"] = (
        audit_sec is not None and prod_sec is not None and prod_sec > 0 and audit_sec <= prod_sec * 1.3
    )
    if model_path.is_file():
        pred_path = MVP_WEEKLY_DIR / f"{benchmark_week}_predictions_meta_week.csv"
        benchmark["decision_scorer"] = _benchmark_decision_scorer(
            predictions_path=pred_path,
            model_path=model_path,
            repeats=benchmark_repeats,
        )
        n_rows = benchmark["decision_scorer"]["n_rows"]
        mean_ms = benchmark["decision_scorer"]["mean_sec"] * 1000.0
        benchmark["interpretation"] = {
            "decision_ms_per_1k_rows": float(mean_ms * 1000.0 / n_rows) if n_rows > 0 else 0.0,
            "gate2_time_constraint_note": (
                "P3 KL は portfolio_simulator 内 ev_adj 乗算。週次 audit 1 回が §3.2.1 #5 の実測。"
            ),
        }
    else:
        benchmark["decision_scorer"] = {"status": "model_missing", "path": str(model_path)}
        benchmark["interpretation"] = {
            "gate2_time_constraint_note": "OOF Decision pickle 未生成のため scorer 計測は保留。"
        }

    return {
        "rehearsal_id": payload.get("rehearsal_id"),
        "layer": "B",
        "weeks": weeks_out,
        "cell_b_plus_summary": {
            "n_weeks": len(weeks_out),
            "mid4_weeks": len(mid4),
            "mid4_positive_roi_delta_weeks": mid4_positive,
            "mean_b_plus_roi_delta": float(np.mean(b_plus_deltas)) if b_plus_deltas else 0.0,
            "pass_heuristic": mid4_positive >= 2 or float(np.mean(b_plus_deltas)) > 0,
        },
        "benchmark": benchmark,
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Gate 2 P3 層 B 補完分析")
    p.add_argument("--rehearsal-json", type=Path, default=DEFAULT_REHEARSAL_JSON)
    p.add_argument("--benchmark-week", default="2026w10")
    p.add_argument(
        "--model-path",
        type=Path,
        default=Path("artifacts/decision_dataset/v0_2_shadow_20260527/decision_lgbm_v0_2.pkl"),
    )
    p.add_argument("--benchmark-repeats", type=int, default=5)
    p.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/portfolio_sim_shadow/gate2_rehearsal_20260527/p3_layer_b_supplement.json"),
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    summary = run_analysis(
        rehearsal_json=args.rehearsal_json,
        benchmark_week=str(args.benchmark_week),
        model_path=args.model_path,
        benchmark_repeats=int(args.benchmark_repeats),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("補完分析を出力", path=str(args.output))
    print(json.dumps({"output": str(args.output), "pass_heuristic": summary["cell_b_plus_summary"]["pass_heuristic"]}))  # noqa: T201


if __name__ == "__main__":
    main()
