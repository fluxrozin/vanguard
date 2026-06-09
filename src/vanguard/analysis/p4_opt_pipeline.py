"""P4-OPT 統合パイプライン — 優先度 2>4>1>3 (Gate 4 前研究)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.p4_gate10_tools import (
    DEFAULT_FIRM_BOUNDED_CONFIG,
    DEFAULT_META_FALLBACK,
    DEFAULT_SOFT_CONFIG,
    MID4_WEEKS,
    build_hard_study_audit_candidates,
    run_gate10_audit_compare,
    select_gate10_best_from_top_k,
)
from vanguard.analysis.p4_holdout_window import DEFAULT_HOLDOUT_WEEKS
from vanguard.analysis.portfolio_optimizer import run_optimization

logger = structlog.get_logger()

APPROACH = "p4_opt_pipeline"
APPROACH_VERSION = "p4_opt_pipeline_v1"
DEFAULT_TRIALS_CSV = Path("artifacts/portfolio_opt/hard_20260528/portfolio_trials.csv")
DEFAULT_INPUT_2024 = Path("artifacts/baseline/oof_predictions_2024_2025.csv")
DEFAULT_INPUT_2023 = Path("artifacts/baseline/oof_predictions_2023_2024.csv")


class P4OptPipelineArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    priority_order: list[str]
    opt2_gate10_select: dict[str, object]
    opt4_audit: dict[str, object]
    opt1_holdout_weeks: list[str]
    opt3_interior_penalty: bool
    optimization_output_root: str | None
    notes: list[str]


@dataclass(frozen=True)
class P4OptPipelineConfig:
    """P4-OPT パイプライン実行設定."""

    replay_id: str
    trials_csv: Path
    output_root: Path
    holdout_weeks: tuple[str, ...]
    top_k: int
    audit_trial_numbers: tuple[int, ...]
    run_optimization: bool
    optimization_trials: int
    input_2024: Path
    input_2023: Path
    firm_bounded_config: Path
    soft_config: Path
    meta_fallback: Path


def run_p4_opt_pipeline(config: P4OptPipelineConfig) -> P4OptPipelineArtifact:
    """P4-OPT を 2>4>1>3 の優先順で実行する.

    1. OPT-2: OOF top-K → gate10 PASS のみ best 選定
    2. OPT-4: trial 横並び replay 監査
    3. OPT-1: (任意) holdout 窓を objective に追加して最適化
    4. OPT-3: (任意) doctrine interior penalty を有効化 (OPT-1 と同時)
    """
    config.output_root.mkdir(parents=True, exist_ok=True)
    notes: list[str] = [
        "優先度 2>4>1>3 — 本番 TOML 置換の前提にはしない",
        "gate10 PASS のみ best 化 (OPT-2)",
    ]
    opt2_summary: dict[str, object] = {}
    opt4_summary: dict[str, object] = {}
    optimization_root: str | None = None

    if config.trials_csv.is_file():
        opt2_dir = config.output_root / "opt2_gate10_select"
        opt2_summary = select_gate10_best_from_top_k(
            trials_csv=config.trials_csv,
            top_k=config.top_k,
            output_root=opt2_dir,
            replay_id=config.replay_id,
            soft_config=config.soft_config,
            week_labels=list(config.holdout_weeks or MID4_WEEKS),
            meta_fallback=config.meta_fallback,
        )
        opt2_path = opt2_dir / f"p4_opt2_gate10_select_{config.replay_id}.json"
        opt2_path.write_text(json.dumps(opt2_summary, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("p4_opt_pipeline_opt2_complete", status=opt2_summary.get("status"))
    else:
        notes.append(f"OPT-2 スキップ: trials CSV なし ({config.trials_csv})")

    if config.trials_csv.is_file():
        opt4_dir = config.output_root / "opt4_audit"
        candidates = build_hard_study_audit_candidates(
            trials_csv=config.trials_csv,
            trial_numbers=list(config.audit_trial_numbers),
            firm_bounded_config=config.firm_bounded_config,
        )
        opt4_summary = run_gate10_audit_compare(
            candidates=candidates,
            replay_id=config.replay_id,
            output_root=opt4_dir,
            soft_config=config.soft_config,
            week_labels=list(config.holdout_weeks or MID4_WEEKS),
            meta_fallback=config.meta_fallback,
        )
        opt4_path = opt4_dir / f"p4_opt4_audit_{config.replay_id}.json"
        opt4_path.write_text(json.dumps(opt4_summary, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("p4_opt_pipeline_opt4_complete", status=opt4_summary.get("status"))
    else:
        notes.append(f"OPT-4 スキップ: trials CSV なし ({config.trials_csv})")

    if config.run_optimization:
        opt_root = config.output_root / "opt1_opt3_optimization"
        run_optimization(
            input_2024=config.input_2024,
            input_2023=config.input_2023,
            output_root=opt_root,
            n_trials=config.optimization_trials,
            seed=42,
            lambda_dd=2.0,
            mu_sharpe=0.15,
            nu_turnover=0.02,
            dd_limit=-0.20,
            min_bets=150,
            doctrine_alpha_stage="hard",
            enforce_doctrine_bounds_sampling=True,
            holdout_week_labels=list(config.holdout_weeks),
            doctrine_interior_penalty=True,
        )
        optimization_root = str(opt_root)
        notes.append("OPT-1+3: holdout objective + doctrine interior penalty で最適化実行")

    return P4OptPipelineArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        priority_order=["OPT-2", "OPT-4", "OPT-1", "OPT-3"],
        opt2_gate10_select=opt2_summary,
        opt4_audit=opt4_summary,
        opt1_holdout_weeks=list(config.holdout_weeks),
        opt3_interior_penalty=config.run_optimization,
        optimization_output_root=optimization_root,
        notes=notes,
    )


def default_pipeline_config(*, replay_id: str | None = None) -> P4OptPipelineConfig:
    """デフォルト設定."""
    rid = replay_id or datetime.now(tz=UTC).strftime("%Y%m%d")
    return P4OptPipelineConfig(
        replay_id=rid,
        trials_csv=DEFAULT_TRIALS_CSV,
        output_root=Path(f"artifacts/portfolio_sim_shadow/p4_opt_pipeline_{rid}"),
        holdout_weeks=DEFAULT_HOLDOUT_WEEKS,
        top_k=5,
        audit_trial_numbers=(1, 36),
        run_optimization=False,
        optimization_trials=3,
        input_2024=DEFAULT_INPUT_2024,
        input_2023=DEFAULT_INPUT_2023,
        firm_bounded_config=DEFAULT_FIRM_BOUNDED_CONFIG,
        soft_config=DEFAULT_SOFT_CONFIG,
        meta_fallback=DEFAULT_META_FALLBACK,
    )
