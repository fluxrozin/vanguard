"""C#25 BetTypeSpec 層 B replay (ON vs OFF).

``analysis:rerun-portfolio-audit-week`` を OFF/ON で実行し、
portfolio_bets CSV から ROI・max_drawdown を比較する。

Usage:
    uv run python scripts/run_bet_type_spec_layer_b.py
    uv run python scripts/run_bet_type_spec_layer_b.py --week-labels 2026w10,2026w11
    # 案 C (予算中立)
    uv run python scripts/run_bet_type_spec_layer_b.py --budget-neutral \\
        --output-dir artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_neutral_20260602
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pandas as pd
import structlog

from vanguard.analysis.metrics_utils import compute_drawdown

logger = structlog.get_logger()

DEFAULT_WEEKS: tuple[str, ...] = ("2026w10", "2026w11", "2026w12", "2026w13")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_PORTFOLIO_TOML = Path("configs/portfolio/budget_profile_5000_180000.toml")
DEFAULT_RUN_META = Path(
    "artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260601-221724/run_meta.json"
)
DEFAULT_OUT = Path("artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_20260602")
ROI_REL_TOL = 0.05


@dataclass(frozen=True, slots=True)
class WeekVariantMetrics:
    """1 週・1 フラグの replay 指標."""

    week_label: str
    variant: Literal["off", "on", "on_neutral"]
    bet_type_spec_enabled: bool
    n_bets: int
    total_bet: int
    total_return: int
    roi: float
    roi_slippage_3pct: float
    max_drawdown: float
    mean_bet_amount: float
    bets_csv_path: str


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="BetTypeSpec 層 B replay")
    p.add_argument("--week-labels", default=",".join(DEFAULT_WEEKS))
    p.add_argument("--portfolio-config-path", type=Path, default=DEFAULT_PORTFOLIO_TOML)
    p.add_argument("--run-meta-path", type=Path, default=DEFAULT_RUN_META)
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    p.add_argument("--mvp-weekly-dir", type=Path, default=MVP_WEEKLY_DIR)
    p.add_argument(
        "--budget-neutral",
        action="store_true",
        help="ON 側に VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1 (案 C) を付与し variant を on_neutral にする",
    )
    return p.parse_args()


def _metrics_from_bets_csv(
    *,
    week_label: str,
    variant: Literal["off", "on", "on_neutral"],
    bets_path: Path,
) -> WeekVariantMetrics:
    if not bets_path.is_file():
        msg = f"portfolio_bets が見つかりません: {bets_path}"
        raise FileNotFoundError(msg)

    tickets = pd.read_csv(bets_path)
    if tickets.empty:
        return WeekVariantMetrics(
            week_label=week_label,
            variant=variant,
            bet_type_spec_enabled=variant in {"on", "on_neutral"},
            n_bets=0,
            total_bet=0,
            total_return=0,
            roi=0.0,
            roi_slippage_3pct=0.0,
            max_drawdown=0.0,
            mean_bet_amount=0.0,
            bets_csv_path=str(bets_path),
        )

    bet = pd.to_numeric(tickets["bet_amount"], errors="coerce").fillna(0)
    payout = pd.to_numeric(tickets["payout"], errors="coerce").fillna(0)
    payout_slip = pd.to_numeric(tickets.get("payout_slip_3pct", payout), errors="coerce").fillna(0)
    total_bet = int(bet.sum())
    total_return = int(payout.sum())
    total_return_slip = int(payout_slip.sum())
    roi = float(total_return / total_bet) if total_bet > 0 else 0.0
    roi_slip = float(total_return_slip / total_bet) if total_bet > 0 else 0.0

    if "race_date" in tickets.columns and "profit" in tickets.columns:
        daily = tickets.groupby("race_date", as_index=False)["profit"].sum().sort_values("race_date")
        max_dd = float(compute_drawdown(daily["profit"], initial_capital=100_000.0))
    else:
        profit = payout - bet
        max_dd = float(compute_drawdown(profit, initial_capital=100_000.0))

    return WeekVariantMetrics(
        week_label=week_label,
        variant=variant,
        bet_type_spec_enabled=variant in {"on", "on_neutral"},
        n_bets=len(tickets),
        total_bet=total_bet,
        total_return=total_return,
        roi=roi,
        roi_slippage_3pct=roi_slip,
        max_drawdown=max_dd,
        mean_bet_amount=float(bet.mean()),
        bets_csv_path=str(bets_path),
    )


def _run_portfolio_audit_subprocess(
    *,
    week_label: str,
    variant: Literal["off", "on", "on_neutral"],
    portfolio_config_path: Path,
    run_meta_path: Path,
    mvp_weekly_dir: Path,
) -> Path:
    variant_label = "bet_type_spec_on_neutral" if variant == "on_neutral" else f"bet_type_spec_{variant}"
    env = os.environ.copy()
    env["VANGUARD_BET_TYPE_SPEC"] = "1" if variant in {"on", "on_neutral"} else "0"
    if variant == "on_neutral":
        env["VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL"] = "1"
    else:
        env.pop("VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL", None)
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
        "--portfolio-config-path",
        str(portfolio_config_path),
        "--variant-label",
        variant_label,
        "--no-sync-run-meta",
    ]
    logger.info("portfolio audit 実行", week_label=week_label, variant=variant, cmd=" ".join(cmd))
    result = subprocess.run(cmd, check=False, text=True, capture_output=True, env=env)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)

    bets_path = mvp_weekly_dir / f"{week_label}_{variant_label}_portfolio_bets.csv"
    if not bets_path.is_file():
        msg = f"期待した bets CSV が生成されませんでした: {bets_path}"
        raise FileNotFoundError(msg)
    return bets_path


def _roi_rel_delta(roi_off: float, roi_on: float) -> float:
    if roi_off > 0:
        return (roi_on - roi_off) / roi_off
    return 0.0 if roi_on >= roi_off else -1.0


def _stake_profile_changed(*, off_path: Path, on_path: Path) -> bool:
    """週次 bets CSV 間で bet_amount が 1 件でも異なれば形状変更とみなす."""
    off_df = pd.read_csv(off_path)
    on_df = pd.read_csv(on_path)
    if len(off_df) != len(on_df):
        return True
    if "bet_amount" not in off_df.columns or "bet_amount" not in on_df.columns:
        return True
    return bool((off_df["bet_amount"].values != on_df["bet_amount"].values).any())


def _evaluate_week(off: WeekVariantMetrics, on: WeekVariantMetrics) -> dict[str, Any]:
    roi_off = off.roi_slippage_3pct
    roi_on = on.roi_slippage_3pct
    roi_rel_delta = _roi_rel_delta(roi_off, roi_on)
    roi_pass = roi_rel_delta >= -ROI_REL_TOL
    dd_pass = on.max_drawdown >= off.max_drawdown
    n_bets_delta = on.n_bets - off.n_bets
    stake_changed = _stake_profile_changed(
        off_path=Path(off.bets_csv_path),
        on_path=Path(on.bets_csv_path),
    )
    total_bet_delta = on.total_bet - off.total_bet
    return {
        "roi_off": roi_off,
        "roi_on": roi_on,
        "roi_rel_delta": roi_rel_delta,
        "roi_pass": roi_pass,
        "max_drawdown_off": off.max_drawdown,
        "max_drawdown_on": on.max_drawdown,
        "max_drawdown_delta": on.max_drawdown - off.max_drawdown,
        "max_drawdown_pass": dd_pass,
        "n_bets_off": off.n_bets,
        "n_bets_on": on.n_bets,
        "n_bets_delta": n_bets_delta,
        "mean_bet_amount_off": off.mean_bet_amount,
        "mean_bet_amount_on": on.mean_bet_amount,
        "total_bet_delta": total_bet_delta,
        "stake_profile_changed": stake_changed,
        "week_pass": roi_pass and dd_pass and stake_changed,
    }


def _aggregate_pooled(rows: list[WeekVariantMetrics]) -> dict[str, float | int]:
    total_bet = sum(r.total_bet for r in rows)
    total_return = sum(r.total_return for r in rows)
    roi = float(total_return / total_bet) if total_bet > 0 else 0.0
    return {
        "n_bets": sum(r.n_bets for r in rows),
        "total_bet": total_bet,
        "total_return": total_return,
        "roi": roi,
        "mean_max_drawdown": float(sum(r.max_drawdown for r in rows) / len(rows)) if rows else 0.0,
    }


def run_layer_b(
    *,
    week_labels: list[str],
    portfolio_config_path: Path,
    run_meta_path: Path,
    output_dir: Path,
    mvp_weekly_dir: Path,
    budget_neutral: bool = False,
) -> dict[str, Any]:
    on_variant: Literal["on", "on_neutral"] = "on_neutral" if budget_neutral else "on"
    output_dir.mkdir(parents=True, exist_ok=True)
    week_evals: dict[str, Any] = {}

    for week_label in week_labels:
        pred_path = mvp_weekly_dir / f"{week_label}_predictions_meta_week.csv"
        if not pred_path.is_file():
            msg = f"週次予測 CSV が見つかりません: {pred_path}"
            raise FileNotFoundError(msg)

        off_bets = _run_portfolio_audit_subprocess(
            week_label=week_label,
            variant="off",
            portfolio_config_path=portfolio_config_path,
            run_meta_path=run_meta_path,
            mvp_weekly_dir=mvp_weekly_dir,
        )
        on_bets = _run_portfolio_audit_subprocess(
            week_label=week_label,
            variant=on_variant,
            portfolio_config_path=portfolio_config_path,
            run_meta_path=run_meta_path,
            mvp_weekly_dir=mvp_weekly_dir,
        )
        off_m = _metrics_from_bets_csv(week_label=week_label, variant="off", bets_path=off_bets)
        on_m = _metrics_from_bets_csv(week_label=week_label, variant=on_variant, bets_path=on_bets)
        week_evals[week_label] = {
            "off": asdict(off_m),
            "on": asdict(on_m),
            "evaluation": _evaluate_week(off_m, on_m),
        }

    off_rows = [WeekVariantMetrics(**week_evals[w]["off"]) for w in week_labels]
    on_rows = [WeekVariantMetrics(**week_evals[w]["on"]) for w in week_labels]
    pooled_off = _aggregate_pooled(off_rows)
    pooled_on = _aggregate_pooled(on_rows)
    pooled_roi_off = float(pooled_off["roi"])
    pooled_roi_on = float(pooled_on["roi"])
    pooled_roi_rel_delta = _roi_rel_delta(pooled_roi_off, pooled_roi_on)
    pooled_dd_off = float(pooled_off["mean_max_drawdown"])
    pooled_dd_on = float(pooled_on["mean_max_drawdown"])
    weeks_pass = sum(1 for w in week_labels if week_evals[w]["evaluation"]["week_pass"])
    all_weeks_pass = weeks_pass == len(week_labels)
    pooled_pass = pooled_roi_rel_delta >= -ROI_REL_TOL and pooled_dd_on >= pooled_dd_off
    layer_b_pass = all_weeks_pass and pooled_pass

    summary: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "week_labels": week_labels,
        "on_variant": on_variant,
        "bet_type_spec_budget_neutral": budget_neutral,
        "portfolio_config_path": str(portfolio_config_path),
        "run_meta_path": str(run_meta_path),
        "roi_tolerance_relative": ROI_REL_TOL,
        "weeks": week_evals,
        "pooled": {
            "off": pooled_off,
            "on": pooled_on,
            "roi_rel_delta": pooled_roi_rel_delta,
            "roi_pass": pooled_roi_rel_delta >= -ROI_REL_TOL,
            "max_drawdown_pass": pooled_dd_on >= pooled_dd_off,
            "pass": pooled_pass,
        },
        "gate": {
            "weeks_pass_count": weeks_pass,
            "weeks_total": len(week_labels),
            "all_weeks_pass": all_weeks_pass,
            "pooled_pass": pooled_pass,
            "layer_b_pass": layer_b_pass,
        },
    }
    out_json = output_dir / "bet_type_spec_layer_b_summary.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("層 B サマリを出力", path=str(out_json), layer_b_pass=layer_b_pass)
    return summary


def main() -> None:
    args = _parse_args()
    week_labels = [w.strip() for w in str(args.week_labels).split(",") if w.strip()]
    summary = run_layer_b(
        week_labels=week_labels,
        portfolio_config_path=args.portfolio_config_path,
        run_meta_path=args.run_meta_path,
        output_dir=args.output_dir,
        mvp_weekly_dir=args.mvp_weekly_dir,
        budget_neutral=bool(args.budget_neutral),
    )
    if not summary["gate"]["layer_b_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
