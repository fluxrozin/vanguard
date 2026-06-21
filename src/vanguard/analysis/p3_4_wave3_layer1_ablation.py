"""P3-4 第3波 — Layer1 pure 単列 ablation shadow WF バッチ."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog
import tomli_w

from vanguard.analysis.guide_backtest_metrics import _race_ndcg
from vanguard.analysis.layer1_feature_manifest_audit import build_layer1_window_manifest
from vanguard.analysis.profitability_runner import run as run_profitability_backtest

logger = structlog.get_logger()

EXPERIMENT_ID = "p3_4_wave3_layer1_ablation"
DEFAULT_BASELINE_CONFIG = Path(
    "configs/backtest/layer1_pure/exp_ai_pr01_baseline_20260619.toml",
)
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/p3_4_wave3_layer1_ablation")
DEFAULT_MANIFEST = "p3_4_wave3_ablation_manifest.json"
LOGLOSS_SUCCESS_REL = 0.01
NDCG3_MAX_DEGRADATION = 0.01


@dataclass(frozen=True, slots=True)
class Wave3CandidateSpec:
    """Wave3 1 候補の定義."""

    candidate_id: str
    label: str
    shortlist_columns: tuple[str, ...]
    model_overrides: dict[str, bool]
    run_overrides: dict[str, bool]


WAVE3_CANDIDATES: tuple[Wave3CandidateSpec, ...] = (
    Wave3CandidateSpec(
        candidate_id="W3-C1",
        label="prev_k_pilot",
        shortlist_columns=(
            "prev1_position",
            "prev2_position",
            "prev3_position",
            "prev4_position",
            "prev5_position",
            "prev_runs_available_5",
        ),
        model_overrides={"include_prev_k_pilot": True},
        run_overrides={},
    ),
    Wave3CandidateSpec(
        candidate_id="W3-C2",
        label="sire_stats",
        shortlist_columns=("sire_cd", "dam_sire_cd"),
        model_overrides={"include_sire_stats": True},
        run_overrides={},
    ),
    Wave3CandidateSpec(
        candidate_id="W3-C3",
        label="expanded_stats",
        shortlist_columns=("horse_total_prize",),
        model_overrides={"include_expanded": True},
        run_overrides={},
    ),
    Wave3CandidateSpec(
        candidate_id="W3-C4",
        label="cross_features",
        shortlist_columns=(),
        model_overrides={"include_cross": True},
        run_overrides={},
    ),
    Wave3CandidateSpec(
        candidate_id="W3-C5",
        label="mining_predictions",
        shortlist_columns=(),
        model_overrides={"include_mining": True},
        run_overrides={"include_mining_predictions": True},
    ),
)


def _mean_logloss(fold_summary_csv: Path) -> float:
    frame = pd.read_csv(fold_summary_csv)
    if "logloss_calibrated" not in frame.columns:
        msg = f"logloss_calibrated 列が無い: {fold_summary_csv}"
        raise ValueError(msg)
    return float(frame["logloss_calibrated"].mean())


def _ndcg_at_3(predictions_csv: Path) -> float | None:
    if not predictions_csv.is_file():
        return None
    frame = pd.read_csv(predictions_csv)
    if "pred_proba" not in frame.columns or "target_win" not in frame.columns:
        return None
    ndcg_values: list[float] = []
    for _, race_df in frame.groupby("race_id", observed=True):
        if len(race_df) < 2:
            continue
        value = _race_ndcg(race_df, k=3)
        if value is not None:
            ndcg_values.append(value)
    if not ndcg_values:
        return None
    return float(sum(ndcg_values) / len(ndcg_values))


def _apply_overrides(
    toml_dict: dict[str, Any],
    *,
    model_overrides: dict[str, bool],
    run_overrides: dict[str, bool],
) -> dict[str, Any]:
    patched = json.loads(json.dumps(toml_dict))
    if model_overrides:
        patched.setdefault("model", {}).update(model_overrides)
    if run_overrides:
        patched.setdefault("run", {}).update(run_overrides)
    return patched


def write_candidate_config(
    *,
    baseline_config: Path,
    spec: Wave3CandidateSpec,
    output_path: Path,
) -> Path:
    """ベース TOML から候補用 TOML を書き出す."""
    base_dict = tomllib.loads(baseline_config.read_text(encoding="utf-8"))
    patched = _apply_overrides(
        base_dict,
        model_overrides=spec.model_overrides,
        run_overrides=spec.run_overrides,
    )
    run_section = patched.setdefault("run", {})
    if isinstance(run_section, dict):
        run_section["name"] = f"p3_4_wave3_{spec.candidate_id.lower()}_{spec.label}"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(tomli_w.dumps(patched), encoding="utf-8")
    return output_path


def _collect_run_metrics(run_dir: Path) -> dict[str, Any]:
    fold_summary = run_dir / "fold_summary.csv"
    predictions = run_dir / "predictions.csv"
    mean_logloss = _mean_logloss(fold_summary) if fold_summary.is_file() else None
    ndcg3 = _ndcg_at_3(predictions)
    n_features: int | None = None
    columns_path = run_dir / "models" / "stage1_feature_columns.json"
    if not columns_path.is_file():
        columns_path = run_dir / "stage1_feature_columns.json"
    if columns_path.is_file():
        cols = json.loads(columns_path.read_text(encoding="utf-8"))
        if isinstance(cols, list):
            n_features = len(cols)
    return {
        "run_dir": str(run_dir),
        "mean_logloss_calibrated": mean_logloss,
        "ndcg_at_3_mean": ndcg3,
        "n_features": n_features,
    }


def _verdict(
    *,
    baseline_logloss: float,
    candidate_logloss: float,
    baseline_ndcg3: float | None,
    candidate_ndcg3: float | None,
) -> dict[str, Any]:
    rel_improvement = (baseline_logloss - candidate_logloss) / baseline_logloss
    logloss_pass = rel_improvement >= LOGLOSS_SUCCESS_REL
    ndcg_delta: float | None = None
    ndcg_pass = True
    if baseline_ndcg3 is not None and candidate_ndcg3 is not None:
        ndcg_delta = candidate_ndcg3 - baseline_ndcg3
        ndcg_pass = ndcg_delta >= -NDCG3_MAX_DEGRADATION
    stage_a = "PASS" if logloss_pass and ndcg_pass else "FAIL"
    return {
        "logloss_rel_improvement": rel_improvement,
        "logloss_pass": logloss_pass,
        "ndcg_delta": ndcg_delta,
        "ndcg_pass": ndcg_pass,
        "stage_a_verdict": stage_a,
    }


def build_wave3_inventory(
    *,
    work_root: Path = DEFAULT_WORK_ROOT,
    baseline_config: Path = DEFAULT_BASELINE_CONFIG,
    write_configs: bool = True,
) -> dict[str, Any]:
    """候補 TOML と inventory manifest を生成する."""
    configs_dir = work_root / "configs"
    rows: list[dict[str, Any]] = []
    for spec in WAVE3_CANDIDATES:
        config_path = configs_dir / f"{spec.candidate_id.lower()}_{spec.label}.toml"
        if write_configs:
            write_candidate_config(
                baseline_config=baseline_config,
                spec=spec,
                output_path=config_path,
            )
        manifest = build_layer1_window_manifest(
            window=f"p3_4_wave3_{spec.candidate_id.lower()}",
            config_path=config_path,
        )
        rows.append(
            {
                "candidate_id": spec.candidate_id,
                "label": spec.label,
                "shortlist_columns": list(spec.shortlist_columns),
                "model_overrides": spec.model_overrides,
                "run_overrides": spec.run_overrides,
                "config_path": str(config_path),
                "layer1_feature_column_count": manifest["layer1_feature_column_count"],
            }
        )
    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "baseline_config": str(baseline_config),
        "success_criteria": {
            "logloss_rel_improvement_min": LOGLOSS_SUCCESS_REL,
            "ndcg3_max_degradation": NDCG3_MAX_DEGRADATION,
        },
        "candidates": rows,
    }
    work_root.mkdir(parents=True, exist_ok=True)
    manifest_path = work_root / DEFAULT_MANIFEST
    manifest_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("p3_4_wave3_inventory_written", manifest=str(manifest_path), n_candidates=len(rows))
    return artifact


def _latest_run_dir(output_root: Path, run_name: str) -> Path:
    base = output_root / run_name
    if not base.is_dir():
        msg = f"run ディレクトリが無い: {base}"
        raise FileNotFoundError(msg)
    subdirs = sorted([p for p in base.iterdir() if p.is_dir()], key=lambda p: p.name)
    if not subdirs:
        msg = f"run サブディレクトリが無い: {base}"
        raise FileNotFoundError(msg)
    return subdirs[-1]


def run_wave3_ablation_batch(
    *,
    work_root: Path = DEFAULT_WORK_ROOT,
    baseline_config: Path = DEFAULT_BASELINE_CONFIG,
    output_root: Path = Path("artifacts/backtest"),
    skip_baseline: bool = False,
    skip_completed: bool = True,
    candidate_ids: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """baseline + 上位 5 候補の shadow WF ablation を順次実行する."""
    inventory = build_wave3_inventory(work_root=work_root, baseline_config=baseline_config)
    base_dict = tomllib.loads(baseline_config.read_text(encoding="utf-8"))
    baseline_run_name = str(base_dict.get("run", {}).get("name", "p3_4_wave3_baseline"))

    runs: list[dict[str, Any]] = []
    baseline_metrics: dict[str, Any] | None = None

    if not skip_baseline:
        logger.info("p3_4_wave3_baseline_start", config=str(baseline_config))
        run_profitability_backtest(config_path=baseline_config, output_root=output_root)
        baseline_dir = _latest_run_dir(output_root, baseline_run_name)
        baseline_metrics = _collect_run_metrics(baseline_dir)
        runs.append({"arm": "baseline", "config": str(baseline_config), **baseline_metrics})
    else:
        baseline_dir = _latest_run_dir(output_root, baseline_run_name)
        baseline_metrics = _collect_run_metrics(baseline_dir)
        runs.append({"arm": "baseline", "config": str(baseline_config), **baseline_metrics, "reused": True})

    if baseline_metrics.get("mean_logloss_calibrated") is None:
        msg = "baseline mean_logloss_calibrated が取得できない"
        raise RuntimeError(msg)

    baseline_ll = float(baseline_metrics["mean_logloss_calibrated"])
    baseline_ndcg = baseline_metrics.get("ndcg_at_3_mean")

    selected = WAVE3_CANDIDATES
    if candidate_ids:
        selected = tuple(c for c in WAVE3_CANDIDATES if c.candidate_id in candidate_ids)

    candidate_results: list[dict[str, Any]] = []
    for spec in selected:
        config_path = work_root / "configs" / f"{spec.candidate_id.lower()}_{spec.label}.toml"
        cand_dict = tomllib.loads(config_path.read_text(encoding="utf-8"))
        run_name = str(cand_dict.get("run", {}).get("name", spec.label))
        existing = output_root / run_name
        if skip_completed and existing.is_dir() and any(existing.iterdir()):
            logger.info("p3_4_wave3_skip_completed", candidate=spec.candidate_id, run_name=run_name)
            run_dir = _latest_run_dir(output_root, run_name)
        else:
            logger.info("p3_4_wave3_candidate_start", candidate=spec.candidate_id, config=str(config_path))
            run_profitability_backtest(config_path=config_path, output_root=output_root)
            run_dir = _latest_run_dir(output_root, run_name)

        metrics = _collect_run_metrics(run_dir)
        if metrics.get("mean_logloss_calibrated") is None:
            msg = f"{spec.candidate_id} mean_logloss_calibrated が取得できない"
            raise RuntimeError(msg)
        verdict = _verdict(
            baseline_logloss=baseline_ll,
            candidate_logloss=float(metrics["mean_logloss_calibrated"]),
            baseline_ndcg3=baseline_ndcg if isinstance(baseline_ndcg, float) else None,
            candidate_ndcg3=metrics.get("ndcg_at_3_mean") if isinstance(metrics.get("ndcg_at_3_mean"), float) else None,
        )
        row = {
            "candidate_id": spec.candidate_id,
            "label": spec.label,
            "config_path": str(config_path),
            **metrics,
            **verdict,
        }
        candidate_results.append(row)
        runs.append({"arm": spec.candidate_id, **row})

    tier_s = [r for r in candidate_results if r["stage_a_verdict"] == "PASS"]
    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "baseline_config": str(baseline_config),
        "baseline_metrics": baseline_metrics,
        "inventory": inventory,
        "candidate_results": candidate_results,
        "tier_s_count": len(tier_s),
        "lane_verdict": "tier_s_found" if tier_s else "all_fail",
        "runs": runs,
    }
    result_path = work_root / "p3_4_wave3_ablation_results.json"
    result_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "p3_4_wave3_ablation_complete",
        tier_s=len(tier_s),
        result=str(result_path),
    )
    return artifact
