#!/usr/bin/env python3
"""標準スロット PG-8 4 レバー + selector 拡張グリッド (v2c · Shadow BT フレーム)."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from datetime import UTC, datetime
from itertools import product
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_deploy_remediation import (
    DeployRemediationConfig,
    load_deploy_remediation_config,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    collect_u4_production_audit_run,
)

logger = structlog.get_logger()

DEFAULT_BASE_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json"
)
DEFAULT_OUTPUT_JSON = Path("artifacts/monitoring/stage1_standard_pr_roi_balance_grid_v2c_extended.json")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/_work_pr_roi_balance_grid_extended")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="標準 PG-8 4 レバー + selector 拡張グリッド")
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--base-config", type=Path, default=DEFAULT_BASE_CONFIG)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--psych-profile", choices=["v1", "v2", "off"], default="v2")
    parser.add_argument(
        "--eri-grid",
        type=float,
        nargs="+",
        default=[-0.10, -0.22, -0.35],
    )
    parser.add_argument(
        "--ev-grid",
        type=float,
        nargs="+",
        default=[0.08, 0.20, 0.32],
    )
    parser.add_argument(
        "--max-tickets-grid",
        type=int,
        nargs="+",
        default=[8, 20, 32],
    )
    parser.add_argument(
        "--gate-min-grid",
        type=int,
        nargs="+",
        default=[1, 2],
    )
    return parser.parse_args()


def _pareto_frontier(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    frontier: list[dict[str, Any]] = []
    for r in rows:
        dominated = False
        for o in rows:
            if o is r:
                continue
            if (
                o["purchase_rate"] >= r["purchase_rate"]
                and o["total_profit_jpy"] >= r["total_profit_jpy"]
                and (o["purchase_rate"] > r["purchase_rate"] or o["total_profit_jpy"] > r["total_profit_jpy"])
            ):
                dominated = True
                break
        if not dominated:
            frontier.append(r)
    frontier.sort(key=lambda x: x["purchase_rate"])
    return frontier


def _write_artifact(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def run_grid(args: argparse.Namespace) -> dict[str, Any]:
    cfg = PerformanceAuditConfig(
        oof_path=args.oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, coverage = load_performance_audit_oof(cfg)
    eval_paths = write_eval_set_oof_window(oof_df, output_root=args.work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=args.work_root / "settlement",
    )

    base_remediation = load_deploy_remediation_config(args.base_config)
    if base_remediation.standard is None:
        msg = f"standard ブロックが無い: {args.base_config}"
        raise ValueError(msg)
    base_std = base_remediation.standard
    standard_slot = next(s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key == "standard")
    lt_cfg = LongtermRunConfig(normalize_budget_jpy=3000)

    selectors = [False, True]
    combos = list(product(args.eri_grid, args.ev_grid, args.max_tickets_grid, args.gate_min_grid, selectors))

    rows: list[dict[str, Any]] = []
    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "method": "standard_pr_roi_balance_grid_extended",
        "oof_path": str(args.oof_path),
        "base_remediation_config": str(args.base_config),
        "psych_profile": args.psych_profile,
        "coverage": coverage,
        "grid": {
            "min_eri_delta": list(args.eri_grid),
            "ev_threshold_relief": list(args.ev_grid),
            "max_tickets_total": list(args.max_tickets_grid),
            "gate_min_ticket_count": list(args.gate_min_grid),
            "force_milp": [False, True],
        },
        "n_combos": len(combos),
        "rows": rows,
    }
    _write_artifact(args.output_json, artifact)

    for idx, (eri, ev, max_tickets, gate_min, force_milp) in enumerate(combos, start=1):
        std = replace(
            base_std,
            min_eri_delta=eri,
            ev_threshold_relief=ev,
            max_tickets_total=max_tickets,
            gate_min_ticket_count=gate_min,
        )
        remediation = DeployRemediationConfig(
            focus=base_remediation.focus,
            standard=std,
            defensive=base_remediation.defensive,
            calibrated_oof_path=base_remediation.calibrated_oof_path,
            generated_at=base_remediation.generated_at,
            notes=base_remediation.notes,
        )
        run = collect_u4_production_audit_run(
            window_to_path=eval_paths,
            params_toml=DEFAULT_PARAMS_TOML,
            settlement_supplements=supplements,
            config=lt_cfg,
            slots=[standard_slot],
            remediation=remediation,
            standard_psych_profile=args.psych_profile,
            standard_force_milp=force_milp,
        )
        m = run.presets_out[0]
        pr = as_float(m.get("purchase_rate"))
        roi_pct = as_float(m.get("roi")) * 100.0
        profit = as_int(m.get("total_profit"))
        row = {
            "combo_index": idx,
            "min_eri_delta": eri,
            "ev_threshold_relief": ev,
            "max_tickets_total": max_tickets,
            "gate_min_ticket_count": gate_min,
            "force_milp": force_milp,
            "selector_mode": "milp" if force_milp else "greedy",
            "purchase_rate": pr,
            "roi_pct": roi_pct,
            "total_profit_jpy": profit,
            "n_bets": as_int(m.get("n_bets")),
            "utility_pr_x_excess_roi": pr * (roi_pct - 100.0),
        }
        rows.append(row)
        artifact["rows"] = rows
        artifact["pareto_frontier"] = _pareto_frontier(rows)
        artifact["n_unique_outcomes"] = len({(r["purchase_rate"], r["roi_pct"], r["total_profit_jpy"]) for r in rows})
        _write_artifact(args.output_json, artifact)
        logger.info(
            "grid_combo_done",
            idx=idx,
            total=len(combos),
            purchase_rate=pr,
            roi_pct=roi_pct,
            profit=profit,
            force_milp=force_milp,
        )

    artifact["completed_at"] = datetime.now(UTC).isoformat()
    artifact["pareto_frontier"] = _pareto_frontier(rows)
    _write_artifact(args.output_json, artifact)
    return artifact


def main() -> None:
    args = _parse_args()
    artifact = run_grid(args)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("拡張グリッドに失敗", error=str(exc))
        sys.exit(1)
