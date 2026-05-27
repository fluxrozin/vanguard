"""P4 Firm Shadow 層 B replay (Plan §5.4 / Gate 2 条件 #10).

Soft baseline と Firm (doctrine_alpha=0.10) 候補を w10-w13 で portfolio-audit-only 比較する。
本番 progress.json は更新しない (--no-sync-run-meta)。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

logger = structlog.get_logger()


def _max_drawdown_from_daily_profit(profit_by_day: pd.Series) -> float:
    if profit_by_day.empty:
        return 0.0
    equity = profit_by_day.cumsum()
    peak = equity.cummax()
    drawdown = equity - peak
    return float(drawdown.min())


def metrics_from_portfolio_bets(*, bets_path: Path) -> dict[str, float | int]:
    df = pd.read_csv(bets_path)
    if df.empty:
        return {"n_bets": 0, "roi_proxy_corrected": 0.0, "max_drawdown": 0.0}
    total_bet = float(df["bet_amount"].sum())
    slip_return = float(df["payout_slip_3pct"].sum())
    roi = slip_return / total_bet if total_bet > 0 else 0.0
    daily = df.groupby("race_date", sort=True)["profit_slip_3pct"].sum()
    return {
        "n_bets": len(df),
        "roi_proxy_corrected": float(roi),
        "max_drawdown": _max_drawdown_from_daily_profit(daily),
    }


DEFAULT_SOFT_CONFIG = Path("artifacts/portfolio_opt/soft_20260525/best_portfolio_config.toml")
DEFAULT_FIRM_CONFIG = Path("artifacts/portfolio_opt/firm_shadow_20260527/best_portfolio_config.toml")
DEFAULT_META_FALLBACK = Path("artifacts/portfolio_opt/soft_20260525/run_meta.json")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
MID4_WEEKS = ("2026w10", "2026w11", "2026w12", "2026w13")


@dataclass(frozen=True)
class VariantWeekResult:
    week_label: str
    variant: str
    status: str
    portfolio_config_path: str
    run_meta_path: str
    portfolio_bets_path: str | None
    n_bets: int
    roi_proxy_corrected: float
    max_drawdown: float
    error: str | None = None


def _resolve_run_meta_path(*, week_label: str, fallback: Path) -> Path:
    weekly_json = MVP_WEEKLY_DIR / f"{week_label}.json"
    if weekly_json.is_file():
        payload = json.loads(weekly_json.read_text(encoding="utf-8"))
        raw = str(payload.get("run_meta_path", "")).strip()
        if raw:
            candidate = Path(raw)
            if candidate.is_file():
                return candidate
            logger.warning("週次 JSON の run_meta が存在しない", week_label=week_label, path=str(candidate))
    if fallback.is_file():
        logger.info("run_meta フォールバックを使用", week_label=week_label, path=str(fallback))
        return fallback
    msg = f"run_meta を解決できない: week={week_label}"
    raise FileNotFoundError(msg)


def _predictions_week_path(*, week_label: str) -> Path:
    path = MVP_WEEKLY_DIR / f"{week_label}_predictions_meta_week.csv"
    if not path.is_file():
        msg = f"週次予測 CSV が存在しない: {path}"
        raise FileNotFoundError(msg)
    return path


def _run_portfolio_audit(
    *,
    week_label: str,
    run_meta_path: Path,
    portfolio_config_path: Path,
    variant_label: str,
) -> subprocess.CompletedProcess[str]:
    cmd = [
        "uv",
        "run",
        "task",
        "analysis:rerun-portfolio-audit-week",
        "--",
        "--week-label",
        week_label,
        "--run-meta-path",
        str(run_meta_path),
        "--predictions-week-path",
        str(_predictions_week_path(week_label=week_label)),
        "--portfolio-config-path",
        str(portfolio_config_path),
        "--variant-label",
        variant_label,
        "--no-sync-run-meta",
    ]
    logger.info("portfolio-audit-only 実行", week_label=week_label, variant=variant_label)
    return subprocess.run(cmd, check=False, text=True, capture_output=True)


def _artifact_bets_path(*, week_label: str, variant_label: str) -> Path:
    suffix = "" if variant_label == "primary" else f"_{variant_label}"
    return MVP_WEEKLY_DIR / f"{week_label}{suffix}_portfolio_bets.csv"


def _run_week_variant(
    *,
    week_label: str,
    run_meta_path: Path,
    portfolio_config_path: Path,
    variant_label: str,
) -> VariantWeekResult:
    result = _run_portfolio_audit(
        week_label=week_label,
        run_meta_path=run_meta_path,
        portfolio_config_path=portfolio_config_path,
        variant_label=variant_label,
    )
    bets_path = _artifact_bets_path(week_label=week_label, variant_label=variant_label)
    if result.returncode != 0:
        combined = f"{result.stdout}\n{result.stderr}".strip()
        return VariantWeekResult(
            week_label=week_label,
            variant=variant_label,
            status="FAIL",
            portfolio_config_path=str(portfolio_config_path),
            run_meta_path=str(run_meta_path),
            portfolio_bets_path=str(bets_path) if bets_path.is_file() else None,
            n_bets=0,
            roi_proxy_corrected=0.0,
            max_drawdown=0.0,
            error=combined[-2000:],
        )
    if not bets_path.is_file():
        return VariantWeekResult(
            week_label=week_label,
            variant=variant_label,
            status="FAIL",
            portfolio_config_path=str(portfolio_config_path),
            run_meta_path=str(run_meta_path),
            portfolio_bets_path=None,
            n_bets=0,
            roi_proxy_corrected=0.0,
            max_drawdown=0.0,
            error="portfolio_bets.csv が生成されなかった",
        )
    metrics = metrics_from_portfolio_bets(bets_path=bets_path)
    return VariantWeekResult(
        week_label=week_label,
        variant=variant_label,
        status="PASS",
        portfolio_config_path=str(portfolio_config_path),
        run_meta_path=str(run_meta_path),
        portfolio_bets_path=str(bets_path),
        n_bets=int(metrics["n_bets"]),
        roi_proxy_corrected=float(metrics["roi_proxy_corrected"]),
        max_drawdown=float(metrics["max_drawdown"]),
    )


def _aggregate_variant(*, weeks: list[VariantWeekResult]) -> dict[str, Any]:
    total_n = sum(w.n_bets for w in weeks)
    total_bet_weighted_roi = 0.0
    total_bet = 0.0
    for w in weeks:
        if w.n_bets <= 0:
            continue
        total_bet += float(w.n_bets)
        total_bet_weighted_roi += w.roi_proxy_corrected * float(w.n_bets)
    mean_roi = total_bet_weighted_roi / total_bet if total_bet > 0 else 0.0
    worst_dd = min((w.max_drawdown for w in weeks), default=0.0)
    return {
        "weeks": [w.__dict__ for w in weeks],
        "n_bets_total": total_n,
        "mean_roi_proxy_corrected": mean_roi,
        "worst_max_drawdown": worst_dd,
        "status": "PASS" if all(w.status == "PASS" for w in weeks) else "FAIL",
    }


def _evaluate_gate(*, soft: dict[str, Any], firm: dict[str, Any]) -> dict[str, Any]:
    """Gate 2 #10: Firm vs Soft で ROI 改善 or DD 改善 (いずれか)."""
    soft_roi = float(soft.get("mean_roi_proxy_corrected", 0.0))
    firm_roi = float(firm.get("mean_roi_proxy_corrected", 0.0))
    soft_dd = float(soft.get("worst_max_drawdown", 0.0))
    firm_dd = float(firm.get("worst_max_drawdown", 0.0))
    roi_improved = firm_roi > soft_roi
    dd_improved = firm_dd > soft_dd  # drawdown は負値; 大きい方が改善
    return {
        "soft_mean_roi": soft_roi,
        "firm_mean_roi": firm_roi,
        "roi_delta": firm_roi - soft_roi,
        "soft_worst_dd": soft_dd,
        "firm_worst_dd": firm_dd,
        "dd_delta": firm_dd - soft_dd,
        "roi_improved": roi_improved,
        "dd_improved": dd_improved,
        "gate10_pass": bool(roi_improved or dd_improved),
    }


def run_replay(
    *,
    replay_id: str,
    week_labels: list[str],
    soft_config: Path,
    firm_config: Path,
    meta_fallback: Path,
    output_root: Path,
) -> dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    soft_variant = f"p4_firm_{replay_id}_soft"
    firm_variant = f"p4_firm_{replay_id}_firm"
    soft_weeks: list[VariantWeekResult] = []
    firm_weeks: list[VariantWeekResult] = []

    for week_label in week_labels:
        run_meta_path = _resolve_run_meta_path(week_label=week_label, fallback=meta_fallback)
        soft_weeks.append(
            _run_week_variant(
                week_label=week_label,
                run_meta_path=run_meta_path,
                portfolio_config_path=soft_config,
                variant_label=soft_variant,
            )
        )
        firm_weeks.append(
            _run_week_variant(
                week_label=week_label,
                run_meta_path=run_meta_path,
                portfolio_config_path=firm_config,
                variant_label=firm_variant,
            )
        )

    soft_agg = _aggregate_variant(weeks=soft_weeks)
    firm_agg = _aggregate_variant(weeks=firm_weeks)
    gate = _evaluate_gate(soft=soft_agg, firm=firm_agg)
    summary: dict[str, Any] = {
        "replay_id": replay_id,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "layer": "B",
        "week_labels": week_labels,
        "soft_portfolio_config": str(soft_config),
        "firm_portfolio_config": str(firm_config),
        "variants": {"soft": soft_variant, "firm": firm_variant},
        "soft": soft_agg,
        "firm": firm_agg,
        "gate10_evaluation": gate,
        "status": "PASS" if soft_agg["status"] == "PASS" and firm_agg["status"] == "PASS" else "FAIL",
        "prod_go": False,
    }
    return summary


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P4 Firm Shadow 層 B replay を実行する")
    parser.add_argument("--replay-id", default=datetime.now(tz=UTC).strftime("%Y%m%d"))
    parser.add_argument("--weeks", default=",".join(MID4_WEEKS), help="カンマ区切り週ラベル")
    parser.add_argument("--soft-config", type=Path, default=DEFAULT_SOFT_CONFIG)
    parser.add_argument("--firm-config", type=Path, default=DEFAULT_FIRM_CONFIG)
    parser.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    parser.add_argument("--output-root", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    replay_id = str(args.replay_id).strip()
    week_labels = [w.strip() for w in str(args.weeks).split(",") if w.strip()]
    output_root = args.output_root or Path(f"artifacts/portfolio_sim_shadow/p4_firm_shadow_{replay_id}")
    summary = run_replay(
        replay_id=replay_id,
        week_labels=week_labels,
        soft_config=args.soft_config,
        firm_config=args.firm_config,
        meta_fallback=args.meta_fallback,
        output_root=output_root,
    )
    summary_path = output_root / f"p4_firm_shadow_{replay_id}.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("P4 Firm replay 集計を出力", path=str(summary_path), status=summary["status"])
    print(  # noqa: T201
        json.dumps(
            {"status": summary["status"], "gate10_pass": summary["gate10_evaluation"]["gate10_pass"]},
            ensure_ascii=False,
        )
    )
    if summary["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
