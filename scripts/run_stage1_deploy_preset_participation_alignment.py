#!/usr/bin/env python3
"""PG-8: 3 系 MILP 参戦率すり合わせ Optuna."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_REMEDIATION_CONFIG,
    DEFAULT_TRIALS,
    run_participation_alignment_optuna,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-8: 3 系 MILP 参戦率すり合わせ Optuna")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument(
        "--max-races",
        type=int,
        default=0,
        help="探索時の 1 window あたり最大レース数 (0=全件 · 短縮探索用)",
    )
    parser.add_argument(
        "--study-mode",
        choices=["full", "focus_throttle", "standard_uplift"],
        default="full",
        help="full=3系 · focus_throttle=集中抑制 (Stage 1) · standard_uplift=標準引上げ (Stage 2)",
    )
    parser.add_argument(
        "--fixed-focus-config",
        type=Path,
        default=None,
        help="standard_uplift 時の Stage 1 focus remediation JSON パス",
    )
    parser.add_argument(
        "--reevaluate-json",
        type=Path,
        default=None,
        help="Optuna 成果 JSON から best trial の knobs を読み込み全窓再評価する",
    )
    parser.add_argument(
        "--trial-number",
        type=int,
        default=None,
        help="--reevaluate-json 使用時 · 読み込む trial 番号 (省略時は best_trial)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.reevaluate_json is not None:
        from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
            focus_throttle_knobs_from_dict,
            participation_knobs_from_dict,
            run_focus_throttle_full_reevaluation,
            run_participation_reevaluation,
        )

        raw = json.loads(args.reevaluate_json.read_text(encoding="utf-8"))
        study_mode = str(raw.get("study_mode", "full"))
        trial_no = args.trial_number
        if trial_no is None:
            best = raw.get("best_trial")
            if not isinstance(best, dict):
                msg = "best_trial が無い JSON"
                raise ValueError(msg)
            trial_no = int(best.get("number", -1))
            knobs_raw = best.get("knobs")
        else:
            summaries = raw.get("trial_summaries")
            if not isinstance(summaries, list):
                msg = "trial_summaries が無い JSON"
                raise ValueError(msg)
            match = next((row for row in summaries if int(row.get("trial", -1)) == trial_no), None)
            if not isinstance(match, dict):
                msg = f"trial {trial_no} が JSON に無い"
                raise ValueError(msg)
            knobs_raw = match.get("params")
        if not isinstance(knobs_raw, dict):
            msg = "knobs / params が dict でない"
            raise ValueError(msg)

        if study_mode == "focus_throttle":
            focus_knobs = focus_throttle_knobs_from_dict(knobs_raw)
            artifact = run_focus_throttle_full_reevaluation(
                focus_knobs,
                oof_path=args.oof_path,
                remediation_config_path=args.remediation_config,
                output_root=args.output_root,
                trial_number=trial_no,
                label=f"reeval_trial_{trial_no}_full",
            )
        elif study_mode == "standard_uplift":
            from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
                run_standard_uplift_full_reevaluation,
                standard_uplift_knobs_from_reeval_row,
            )

            fixed_focus_fallback = raw.get("fixed_focus_knobs")
            fallback_map = (
                cast(dict[str, object], fixed_focus_fallback) if isinstance(fixed_focus_fallback, dict) else None
            )
            if trial_no is None:
                best = raw.get("best_trial")
                if not isinstance(best, dict):
                    msg = "best_trial が無い JSON"
                    raise ValueError(msg)
                row = cast(dict[str, object], best)
            else:
                summaries = raw.get("trial_summaries")
                if not isinstance(summaries, list):
                    msg = "trial_summaries が無い JSON"
                    raise ValueError(msg)
                match = next((row for row in summaries if int(row.get("trial", -1)) == trial_no), None)
                if not isinstance(match, dict):
                    msg = f"trial {trial_no} が JSON に無い"
                    raise ValueError(msg)
                row = cast(dict[str, object], match)
            standard, fixed_focus = standard_uplift_knobs_from_reeval_row(
                row,
                fixed_focus_fallback=fallback_map,
            )
            artifact = run_standard_uplift_full_reevaluation(
                standard,
                fixed_focus,
                oof_path=args.oof_path,
                remediation_config_path=args.remediation_config,
                output_root=args.output_root,
                trial_number=trial_no,
                label=f"reeval_trial_{trial_no}_full",
            )
        else:
            knobs = participation_knobs_from_dict(knobs_raw)
            artifact = run_participation_reevaluation(
                knobs,
                oof_path=args.oof_path,
                remediation_config_path=args.remediation_config,
                output_root=args.output_root,
                trial_number=trial_no,
                label=f"reeval_trial_{trial_no}_full",
            )
        print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201
        return

    if args.study_mode == "standard_uplift":
        from vanguard.analysis.stage1_deploy_preset_participation_alignment import run_standard_uplift_optuna

        artifact = run_standard_uplift_optuna(
            oof_path=args.oof_path,
            remediation_config_path=args.remediation_config,
            output_root=args.output_root,
            n_trials=args.trials,
            seed=args.seed,
            max_races_per_window=args.max_races,
            fixed_focus_config_path=args.fixed_focus_config,
        )
    else:
        artifact = run_participation_alignment_optuna(
            oof_path=args.oof_path,
            remediation_config_path=args.remediation_config,
            output_root=args.output_root,
            n_trials=args.trials,
            seed=args.seed,
            max_races_per_window=args.max_races,
            study_mode=args.study_mode,
        )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("参戦率すり合わせ Optuna に失敗", error=str(exc))
        sys.exit(1)
