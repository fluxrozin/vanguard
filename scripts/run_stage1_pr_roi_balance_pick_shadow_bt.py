#!/usr/bin/env python3
"""パレート曲線上の1点を remediation JSON に固定し Shadow BT を再実行する."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.stage1_deploy_remediation import (
    DeployRemediationConfig,
    load_deploy_remediation_config,
    save_deploy_remediation_config,
    standard_participation_to_dict,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import volume_v2_knobs_from_dict

logger = structlog.get_logger()

DEFAULT_BASE_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json"
)
DEFAULT_GRID_JSON = Path("artifacts/monitoring/stage1_standard_pr_roi_balance_grid_v2c_extended.json")
DEFAULT_OPTUNA_JSON = Path("artifacts/monitoring/stage1_deploy_standard_volume_v2/pr_roi_balance_optuna_v3.json")
DEFAULT_SHADOW_OPTUNA_JSON = Path("artifacts/monitoring/stage1_standard_pg8_shadow_optuna/pg8_shadow_optuna_v2c.json")
DEFAULT_OUTPUT_REMEDIATION = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_pr_roi_balance_pick.json"
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="パレート最適点を remediation に固定して Shadow BT")
    parser.add_argument(
        "--source",
        choices=["grid", "optuna", "shadow-optuna", "manual"],
        default="grid",
    )
    parser.add_argument("--grid-json", type=Path, default=DEFAULT_GRID_JSON)
    parser.add_argument("--optuna-json", type=Path, default=DEFAULT_OPTUNA_JSON)
    parser.add_argument("--shadow-optuna-json", type=Path, default=DEFAULT_SHADOW_OPTUNA_JSON)
    parser.add_argument("--trial-number", type=int, default=None)
    parser.add_argument("--base-config", type=Path, default=DEFAULT_BASE_CONFIG)
    parser.add_argument("--output-remediation", type=Path, default=DEFAULT_OUTPUT_REMEDIATION)
    parser.add_argument("--roi-floor-pct", type=float, default=130.0)
    parser.add_argument("--run-id", type=str, default="pr_roi_balance_pick")
    parser.add_argument("--psych-profile", choices=["v1", "v2", "off"], default="v2")
    parser.add_argument("--skip-bt", action="store_true")
    parser.add_argument(
        "--manual-eri",
        type=float,
        default=None,
    )
    parser.add_argument("--manual-ev", type=float, default=None)
    parser.add_argument("--manual-max-tickets", type=int, default=None)
    parser.add_argument("--manual-gate-min", type=int, default=None)
    parser.add_argument("--manual-force-milp", action="store_true")
    return parser.parse_args()


def _pick_from_grid(rows: list[dict[str, Any]], *, roi_floor_pct: float) -> dict[str, Any]:
    """ROI 下限を満たす中で utility 最大のグリッド点を選ぶ."""
    ok = [r for r in rows if float(r.get("roi_pct", 0.0)) >= roi_floor_pct]
    if not ok:
        ok = rows
    return max(ok, key=lambda r: float(r.get("utility_pr_x_excess_roi", 0.0)))


def _pick_from_shadow_optuna(
    payload: dict[str, Any],
    *,
    trial_number: int | None,
    roi_floor_pct: float,
) -> dict[str, Any]:
    """Shadow BT 同一契約 Optuna (PG-8 only) から選点する."""
    summaries = payload.get("trial_summaries")
    if not isinstance(summaries, list):
        msg = "trial_summaries が無い"
        raise ValueError(msg)
    rows: list[dict[str, Any]] = []
    for t in summaries:
        if not isinstance(t, dict):
            continue
        pr = t.get("purchase_rate")
        roi = t.get("roi_pct")
        if pr is None or roi is None:
            continue
        rows.append(
            {
                "trial": t.get("trial"),
                "purchase_rate": float(pr),
                "roi_pct": float(roi),
                "utility_pr_x_excess_roi": float(t.get("utility_pr_x_excess_roi", 0.0)),
                "min_eri_delta": t.get("min_eri_delta"),
                "ev_threshold_relief": t.get("ev_threshold_relief"),
                "max_tickets_total": t.get("max_tickets_total"),
                "gate_min_ticket_count": t.get("gate_min_ticket_count"),
                "force_milp": t.get("force_milp"),
            }
        )
    if trial_number is not None:
        match = next((r for r in rows if int(r.get("trial", -1)) == trial_number), None)
        if match is None:
            msg = f"shadow optuna trial #{trial_number} が見つからない"
            raise ValueError(msg)
        return match
    ok = [r for r in rows if float(r.get("roi_pct", 0.0)) >= roi_floor_pct]
    if not ok:
        ok = rows
    return max(ok, key=lambda r: float(r.get("utility_pr_x_excess_roi", 0.0)))


def _pick_from_optuna(payload: dict[str, Any], *, trial_number: int | None, roi_floor_pct: float) -> dict[str, Any]:
    summaries = payload.get("trial_summaries")
    if not isinstance(summaries, list):
        msg = "trial_summaries が無い"
        raise ValueError(msg)
    rows: list[dict[str, Any]] = []
    for t in summaries:
        if not isinstance(t, dict):
            continue
        metrics_raw = t.get("per_preset_metrics")
        if not isinstance(metrics_raw, dict):
            continue
        std = metrics_raw.get("standard")
        if not isinstance(std, dict):
            continue
        pr = std.get("purchase_rate")
        roi = std.get("overall_recovery_rate_pct")
        if roi is None:
            roi = std.get("recovery_rate_pct")
        if pr is None or roi is None:
            continue
        pr_f = float(pr)
        roi_f = float(roi)
        rows.append(
            {
                "trial": t.get("trial"),
                "purchase_rate": pr_f,
                "roi_pct": roi_f,
                "utility_pr_x_excess_roi": pr_f * (roi_f - 100.0),
                "params": t.get("params"),
            }
        )
    if trial_number is not None:
        match = next((r for r in rows if int(r.get("trial", -1)) == trial_number), None)
        if match is None:
            msg = f"optuna trial #{trial_number} が見つからない"
            raise ValueError(msg)
        return match
    ok = [r for r in rows if float(r.get("roi_pct", 0.0)) >= roi_floor_pct]
    if not ok:
        ok = rows
    return max(ok, key=lambda r: float(r.get("utility_pr_x_excess_roi", 0.0)))


def _apply_grid_pick(base: DeployRemediationConfig, pick: dict[str, Any]) -> DeployRemediationConfig:
    if base.standard is None:
        msg = "base standard が無い"
        raise ValueError(msg)
    std = replace(
        base.standard,
        min_eri_delta=float(pick["min_eri_delta"]),
        ev_threshold_relief=float(pick["ev_threshold_relief"]),
        max_tickets_total=int(pick["max_tickets_total"]),
        gate_min_ticket_count=int(pick["gate_min_ticket_count"]),
    )
    return DeployRemediationConfig(
        focus=base.focus,
        standard=std,
        defensive=base.defensive,
        calibrated_oof_path=base.calibrated_oof_path,
        generated_at=datetime.now(UTC).isoformat(),
        notes=f"pr_roi_balance_pick grid combo_index={pick.get('combo_index')} force_milp={pick.get('force_milp')}",
    )


def _apply_optuna_pick(base: DeployRemediationConfig, pick: dict[str, Any]) -> DeployRemediationConfig:
    """volume_v2 optuna の best を extended JSON 経由で載せる."""
    from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import knobs_to_volume_v2_remediation_config

    params_raw = pick.get("params")
    if not isinstance(params_raw, dict):
        msg = "volume_v2_params が無い"
        raise ValueError(msg)
    knobs = volume_v2_knobs_from_dict(cast(dict[str, object], params_raw))
    return knobs_to_volume_v2_remediation_config(
        knobs,
        base=base,
        oof_path=base.calibrated_oof_path,
    )


def _apply_manual_pick(
    base: DeployRemediationConfig,
    args: argparse.Namespace,
) -> DeployRemediationConfig:
    if base.standard is None:
        msg = "base standard が無い"
        raise ValueError(msg)
    std = base.standard
    if args.manual_eri is not None:
        std = replace(std, min_eri_delta=args.manual_eri)
    if args.manual_ev is not None:
        std = replace(std, ev_threshold_relief=args.manual_ev)
    if args.manual_max_tickets is not None:
        std = replace(std, max_tickets_total=args.manual_max_tickets)
    if args.manual_gate_min is not None:
        std = replace(std, gate_min_ticket_count=args.manual_gate_min)
    return DeployRemediationConfig(
        focus=base.focus,
        standard=std,
        defensive=base.defensive,
        calibrated_oof_path=base.calibrated_oof_path,
        generated_at=datetime.now(UTC).isoformat(),
        notes="pr_roi_balance_pick manual",
    )


def main() -> None:
    args = _parse_args()
    base = load_deploy_remediation_config(args.base_config)
    pick_meta: dict[str, Any]
    force_milp = False

    if args.source == "grid":
        payload = json.loads(args.grid_json.read_text(encoding="utf-8"))
        rows_raw = payload.get("rows")
        if not isinstance(rows_raw, list) or not rows_raw:
            msg = f"グリッド結果が空: {args.grid_json}"
            raise ValueError(msg)
        pick = _pick_from_grid(cast(list[dict[str, Any]], rows_raw), roi_floor_pct=args.roi_floor_pct)
        remediation = _apply_grid_pick(base, pick)
        force_milp = bool(pick.get("force_milp"))
        pick_meta = {"source": "grid", "pick": pick}
    elif args.source == "optuna":
        payload = json.loads(args.optuna_json.read_text(encoding="utf-8"))
        pick = _pick_from_optuna(payload, trial_number=args.trial_number, roi_floor_pct=args.roi_floor_pct)
        remediation = _apply_optuna_pick(base, pick)
        pick_meta = {"source": "optuna", "pick": pick}
    elif args.source == "shadow-optuna":
        payload = json.loads(args.shadow_optuna_json.read_text(encoding="utf-8"))
        pick = _pick_from_shadow_optuna(payload, trial_number=args.trial_number, roi_floor_pct=args.roi_floor_pct)
        remediation = _apply_grid_pick(base, pick)
        force_milp = bool(pick.get("force_milp"))
        pick_meta = {"source": "shadow-optuna", "pick": pick}
    else:
        remediation = _apply_manual_pick(base, args)
        force_milp = args.manual_force_milp
        pick_meta = {
            "source": "manual",
            "standard": standard_participation_to_dict(remediation.standard)
            if remediation.standard is not None
            else None,
        }

    save_deploy_remediation_config(args.output_remediation, remediation)
    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "method": "pr_roi_balance_pick_shadow_bt",
        "roi_floor_pct": args.roi_floor_pct,
        "remediation_config": str(args.output_remediation),
        "pick_meta": pick_meta,
        "force_milp": force_milp,
    }
    manifest_path = args.output_remediation.with_name("pr_roi_balance_pick_manifest.json")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")

    if args.skip_bt:
        print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201
        return

    cmd = [
        "uv",
        "run",
        "python",
        "scripts/run_u4_triple_preset_shadow_bt.py",
        "--run-id",
        args.run_id,
        "--remediation-config",
        str(args.output_remediation),
        "--psych-profile",
        args.psych_profile,
    ]
    if force_milp:
        cmd.append("--standard-force-milp")
    logger.info("shadow_bt_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)
    bt_json = Path(f"artifacts/monitoring/u4_triple_preset_shadow_bt_{args.run_id}.json")
    manifest["shadow_bt_json"] = str(bt_json) if bt_json.is_file() else None
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("パレート点 Shadow BT に失敗", error=str(exc))
        sys.exit(1)
