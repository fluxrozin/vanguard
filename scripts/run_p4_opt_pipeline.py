"""P4-OPT 統合パイプライン CLI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import structlog

from vanguard.analysis.p4_gate10_tools import DEFAULT_FIRM_BOUNDED_CONFIG, DEFAULT_META_FALLBACK, MID4_WEEKS
from vanguard.analysis.p4_opt_pipeline import (
    P4OptPipelineConfig,
    default_pipeline_config,
    run_p4_opt_pipeline,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P4-OPT pipeline (priority 2>4>1>3)")
    parser.add_argument("--replay-id", default=None)
    parser.add_argument("--trials-csv", type=Path, default=None)
    parser.add_argument("--output-root", type=Path, default=None)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--audit-trials", default="1,36")
    parser.add_argument("--holdout-weeks", default=",".join(MID4_WEEKS))
    parser.add_argument("--run-optimization", action="store_true", help="OPT-1+3 最適化を実行")
    parser.add_argument("--optimization-trials", type=int, default=3)
    parser.add_argument("--input-2024", type=Path, default=None)
    parser.add_argument("--input-2023", type=Path, default=None)
    parser.add_argument("--firm-bounded-config", type=Path, default=DEFAULT_FIRM_BOUNDED_CONFIG)
    parser.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    base = default_pipeline_config(replay_id=args.replay_id)
    audit_trials = tuple(int(x.strip()) for x in str(args.audit_trials).split(",") if x.strip())
    holdout_weeks = tuple(w.strip() for w in str(args.holdout_weeks).split(",") if w.strip())
    config = P4OptPipelineConfig(
        replay_id=base.replay_id if args.replay_id is None else str(args.replay_id),
        trials_csv=args.trials_csv or base.trials_csv,
        output_root=args.output_root or base.output_root,
        holdout_weeks=holdout_weeks,
        top_k=int(args.top_k),
        audit_trial_numbers=audit_trials,
        run_optimization=bool(args.run_optimization),
        optimization_trials=int(args.optimization_trials),
        input_2024=args.input_2024 or base.input_2024,
        input_2023=args.input_2023 or base.input_2023,
        firm_bounded_config=args.firm_bounded_config,
        soft_config=args.firm_bounded_config,
        meta_fallback=args.meta_fallback,
    )
    artifact = run_p4_opt_pipeline(config)
    summary_path = config.output_root / f"p4_opt_pipeline_{config.replay_id}.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("p4_opt_pipeline_complete", path=str(summary_path))
    print(json.dumps(dict(artifact), ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
