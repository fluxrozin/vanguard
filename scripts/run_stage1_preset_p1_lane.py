#!/usr/bin/env python3
"""P1 レーン — 堅実 shadow · L4 参戦検証 · 購入集合 Jaccard."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.guide_comparison_statistics import bet_overlap_metrics
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import apply_preset_postpurchase_gate
from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config
from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG,
    load_gate7d_bundle_from_json,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_MILP_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

DEFAULT_STEADY_REMEDIATION = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")
DEFAULT_L4_HYBRID_JSON = Path(
    "artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/focus69_gate7d21_hybrid_combo_audit.json"
)
DEFAULT_SHADOW_B5_JSON = Path("artifacts/monitoring/u4_triple_preset_shadow_bt_psy_v1_1b_v2_participation.json")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_preset_p1_lane")
DEFAULT_OUTPUT_JSON = DEFAULT_OUTPUT_ROOT / "stage1_preset_p1_lane_closure.json"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P1: 堅実 shadow · L4 参戦 · Jaccard")
    parser.add_argument("--steady-remediation", type=Path, default=DEFAULT_STEADY_REMEDIATION)
    parser.add_argument("--l4-hybrid-json", type=Path, default=DEFAULT_L4_HYBRID_JSON)
    parser.add_argument("--shadow-b5-json", type=Path, default=DEFAULT_SHADOW_B5_JSON)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--skip-steady-bt", action="store_true")
    parser.add_argument("--steady-run-id", type=str, default="steady_preset_shadow_b2")
    return parser.parse_args()


def _ticket_keys(frame: pd.DataFrame) -> set[str]:
    if frame.empty:
        return set()
    keys: set[str] = set()
    for _, row in frame.iterrows():
        keys.add(
            f"{row['race_id']}|{row['bet_type']}|{int(row['horse_number'])}|"
            f"{int(row.get('horse_number_2', 0) or 0)}|{int(row.get('horse_number_3', 0) or 0)}"
        )
    return keys


def _load_json_metrics(path: Path, preset_key: str = "standard") -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "presets" in payload:
        for preset in payload.get("presets", []):
            if isinstance(preset, dict) and preset.get("key") == preset_key:
                return {
                    "purchase_rate": float(preset.get("purchase_rate", 0.0)),
                    "roi_pct": float(preset.get("roi", 0.0)) * 100.0,
                    "n_bets": int(preset.get("n_bets", 0)),
                    "total_profit_jpy": int(preset.get("total_profit", 0)),
                }
    per_preset = payload.get("per_preset_metrics", {})
    if isinstance(per_preset, dict) and preset_key in per_preset:
        std = cast(dict[str, Any], per_preset[preset_key])
        return {
            "purchase_rate": float(std.get("purchase_rate", 0.0)),
            "roi_pct": float(std.get("overall_recovery_rate_pct", 0.0)),
            "n_bets": int(std.get("n_bets", 0)),
            "total_profit_jpy": int(std.get("slices", {}).get("overall", {}).get("total_profit_jpy", 0))
            if isinstance(std.get("slices"), dict)
            else 0,
        }
    msg = f"標準メトリクスが見つからない: {path}"
    raise ValueError(msg)


def _collect_shadow_standard_tickets(
    remediation_path: Path,
    *,
    psych_profile: str = "v1",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    cfg = PerformanceAuditConfig(
        oof_path=V2C_CALIBRATED_OOF,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    work_root = Path("artifacts/monitoring/_work_preset_p1_shadow_standard")
    eval_paths = write_eval_set_oof_window(oof_df, output_root=work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=work_root / "settlement",
    )
    remediation = load_deploy_remediation_config(remediation_path)
    standard_slot = next(s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key == "standard")
    run = collect_u4_production_audit_run(
        window_to_path=eval_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=LongtermRunConfig(normalize_budget_jpy=3000),
        slots=[standard_slot],
        remediation=remediation,
        standard_psych_profile=cast(StandardPsychProfile, psych_profile),
        standard_force_milp=False,
    )
    metrics = run.presets_out[0]
    return run.purchased_frames["standard"], {
        "purchase_rate": as_float(metrics.get("purchase_rate")),
        "roi_pct": as_float(metrics.get("roi")) * 100.0,
        "n_bets": as_int(metrics.get("n_bets")),
        "total_profit_jpy": as_int(metrics.get("total_profit")),
    }


def _collect_l4_hybrid_gated_standard(
    *,
    l4_cache_root: Path = DEFAULT_L4_MILP_CACHE_ROOT,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    hybrid_cfg = FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG
    purchased_by_key = load_l4_milp_purchased_cache(l4_cache_root)
    gate_configs, gate_meta = load_gate7d_bundle_from_json(
        hybrid_cfg.gate7d_optuna_json,
        trial_number=hybrid_cfg.gate7d_trial_number,
    )
    raw_standard = purchased_by_key["standard"]
    gated = apply_preset_postpurchase_gate(raw_standard, gate_configs["standard"])
    n_races = int(gated["race_id"].nunique()) if not gated.empty else 0
    total_bet = float(pd.to_numeric(gated.get("bet_amount", 0), errors="coerce").fillna(0).sum())
    total_profit = float(pd.to_numeric(gated.get("profit", 0), errors="coerce").fillna(0).sum())
    roi_pct = ((total_bet + total_profit) / total_bet * 100.0) if total_bet > 0 else 0.0
    return gated, {
        "purchase_rate": n_races / 4961.0,
        "roi_pct": roi_pct,
        "n_bets": len(gated),
        "total_profit_jpy": int(total_profit),
        "gate_meta": gate_meta,
    }


def _band_assessment(purchase_rate: float, band_low: float, band_high: float) -> str:
    pr_pct = purchase_rate * 100.0
    if band_low <= pr_pct <= band_high:
        return "in_band"
    if pr_pct < band_low:
        return "below_band"
    return "above_band"


def run_p1_lane(args: argparse.Namespace) -> dict[str, Any]:
    steady_bt_json = Path(f"artifacts/monitoring/u4_triple_preset_shadow_bt_{args.steady_run_id}.json")

    if not args.skip_steady_bt:
        cmd = [
            "uv",
            "run",
            "python",
            "scripts/run_u4_triple_preset_shadow_bt.py",
            "--run-id",
            args.steady_run_id,
            "--remediation-config",
            str(args.steady_remediation),
            "--psych-profile",
            "v1",
        ]
        logger.info("steady_shadow_bt_start", command=" ".join(cmd))
        subprocess.run(cmd, check=True)

    if not steady_bt_json.is_file():
        msg = f"堅実 Shadow BT JSON が無い: {steady_bt_json}"
        raise FileNotFoundError(msg)
    if not args.l4_hybrid_json.is_file():
        msg = f"L4 hybrid JSON が無い: {args.l4_hybrid_json}"
        raise FileNotFoundError(msg)

    steady_metrics = _load_json_metrics(steady_bt_json)
    l4_metrics = _load_json_metrics(args.l4_hybrid_json)
    b5_metrics = _load_json_metrics(args.shadow_b5_json) if args.shadow_b5_json.is_file() else None

    shadow_tickets, shadow_live_metrics = _collect_shadow_standard_tickets(args.steady_remediation)
    l4_tickets, l4_live_metrics = _collect_l4_hybrid_gated_standard()

    overlap_shadow_l4 = bet_overlap_metrics(_ticket_keys(shadow_tickets), _ticket_keys(l4_tickets))

    steady_band = _band_assessment(steady_metrics["purchase_rate"], 6.0, 8.0)
    l4_band = _band_assessment(l4_metrics["purchase_rate"], 10.0, 14.0)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "method": "stage1_preset_p1_lane",
        "steady_preset": {
            "label": "堅実(新規候補)",
            "remediation_config": str(args.steady_remediation),
            "psych_profile": "v1",
            "reference_band_pct": [6.0, 8.0],
            "shadow_bt_json": str(steady_bt_json),
            "metrics": steady_metrics,
            "live_collect_metrics": shadow_live_metrics,
            "band_assessment": steady_band,
            "roi_target_pct": 200.0,
            "roi_met": steady_metrics["roi_pct"] >= 200.0,
        },
        "l4_participation_preset": {
            "label": "L4 hybrid 参戦候補",
            "frame": "gate7d_milp_combo_audit · v3 OOF",
            "hybrid_json": str(args.l4_hybrid_json),
            "metrics": l4_metrics,
            "live_collect_metrics": l4_live_metrics,
            "reference_band_pct": [10.0, 14.0],
            "band_assessment": l4_band,
            "participation_10pct_met": l4_metrics["purchase_rate"] >= 0.10,
        },
        "shadow_b5_reference": b5_metrics,
        "jaccard_shadow_steady_vs_l4_hybrid": overlap_shadow_l4,
        "independence_ok": (
            overlap_shadow_l4.get("jaccard") is not None and as_float(overlap_shadow_l4.get("jaccard")) < 0.5
        ),
        "p1_done": {
            "steady_shadow_design": steady_band in {"in_band", "below_band"} and steady_metrics["roi_pct"] >= 200.0,
            "l4_participation_10pct": l4_metrics["purchase_rate"] >= 0.10,
            "jaccard_recorded": overlap_shadow_l4.get("jaccard") is not None,
        },
    }

    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    artifact["output_json"] = str(args.output_json)
    return artifact


def main() -> None:
    args = _parse_args()
    artifact = run_p1_lane(args)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("P1 レーン失敗", error=str(exc))
        sys.exit(1)
