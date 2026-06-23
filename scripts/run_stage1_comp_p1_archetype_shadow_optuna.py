#!/usr/bin/env python3
"""COMP-P1 WP-1: アーキタイプ単位 Shadow Optuna (候補生成窓 · v2c)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_comp_p1_archetype_manifest import (
    COMP_P1_OPTUNA_ARCHETYPE_IDS,
    DEFAULT_BASE_REMEDIATION,
    DEFAULT_MANIFEST_PATH,
    DEFAULT_STEADY_REMEDIATION,
    write_comp_p1_archetype_manifest,
)
from vanguard.analysis.stage1_comp_p1_archetype_optuna import (
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_ROI_FLOOR_PCT,
    DEFAULT_SEED,
    DEFAULT_TRIALS,
    run_comp_p1_all_archetypes,
    run_comp_p1_archetype_baseline,
    run_comp_p1_archetype_shadow_optuna,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="COMP-P1 アーキタイプ Shadow Optuna")
    parser.add_argument(
        "--archetype",
        choices=[*COMP_P1_OPTUNA_ARCHETYPE_IDS, "AT-04", "ALL"],
        default="ALL",
        help="ALL=Optuna 対象 5 件 + AT-04 baseline",
    )
    parser.add_argument("--manifest-only", action="store_true", help="WP-0 manifest のみ書き出して終了")
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--base-remediation-config", type=Path, default=DEFAULT_BASE_REMEDIATION)
    parser.add_argument("--steady-remediation-config", type=Path, default=DEFAULT_STEADY_REMEDIATION)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--roi-floor-pct", type=float, default=DEFAULT_ROI_FLOOR_PCT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    write_comp_p1_archetype_manifest(path=args.manifest_path, oof_path=args.oof_path)
    if args.manifest_only:
        print(json.dumps({"manifest_path": str(args.manifest_path), "status": "manifest_only"}, ensure_ascii=False))  # noqa: T201
        return

    if args.archetype == "ALL":
        payload = run_comp_p1_all_archetypes(
            manifest_path=args.manifest_path,
            output_root=args.output_root,
            trials=args.trials,
            seed=args.seed,
            roi_floor_pct=args.roi_floor_pct,
        )
        print(json.dumps({"summary_path": payload["summary_path"]}, ensure_ascii=False))  # noqa: T201
        return

    if args.archetype == "AT-04":
        artifact = run_comp_p1_archetype_baseline(archetype_id="AT-04", output_root=args.output_root)
    else:
        artifact = run_comp_p1_archetype_shadow_optuna(
            archetype_id=args.archetype,
            oof_path=args.oof_path,
            base_remediation_path=args.base_remediation_config,
            steady_remediation_path=args.steady_remediation_config,
            output_root=args.output_root,
            trials=args.trials,
            seed=args.seed,
            roi_floor_pct=args.roi_floor_pct,
        )
    best = artifact.get("best_pick", artifact.get("baseline"))
    print(json.dumps({"archetype_id": args.archetype, "best_pick": best}, ensure_ascii=False))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("COMP-P1 Shadow Optuna に失敗", error=str(exc))
        sys.exit(1)
