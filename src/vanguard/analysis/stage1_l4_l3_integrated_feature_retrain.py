"""L4-L3-3 — ablation 採否判定 · 改善特徴セット統合 WF 再学習."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pandas as pd
import structlog
import tomli_w

from vanguard.analysis.layer1_feature_manifest_audit import build_layer1_window_manifest
from vanguard.analysis.stage1_l4_l3_feature_ablation import (
    _FLAG_TOML_SECTION,
    DEFAULT_L3_WORK_ROOT,
    PIPELINE_L3_REVIEW_ID,
    SCENARIO_KEY,
    apply_ablation_overrides,
    build_h1_h5_ablation_specs,
    build_l4_l3_paths,
)
from vanguard.analysis.stage1_l4_l3_h1_h5_ablation_retrain import _hypothesis_completed
from vanguard.analysis.stage1_l4_l3_h9_defensive_teacher_ablation import (
    build_h9_ablation_spec,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_TRAIN_CONFIG as DEFAULT_L4_WF_TRAIN_CONFIG,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_WORK_ROOT as DEFAULT_L4_WF_WORK_ROOT,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    build_l4_wf_shift_paths,
    run_l4_wf_wf1_pipeline,
)

logger = structlog.get_logger()

WORK_PACKAGE_L3_3_ID = "L4-L3-3"
DEFAULT_INTEGRATED_MANIFEST = "stage1_l4_l3_integrated_feature_manifest.json"
DEFAULT_INTEGRATED_CONFIG_NAME = "l4_l3_integrated_improved_features.toml"
INTEGRATED_RUN_ID = "integrated"
DEFAULT_METRIC_COL = "logloss_calibrated"


@dataclass(frozen=True, slots=True)
class AblationAdoptionDecision:
    """単一仮説の採否判定."""

    hypothesis_id: str
    ablation_key: str
    title: str
    decision: Literal["adopt_ablation", "keep_baseline"]
    baseline_mean_logloss: float
    ablation_mean_logloss: float
    delta_logloss: float
    metric_col: str
    reason: str


def format_l4_l3_integrated_retrain_command() -> str:
    """L4-L3-3 統合 WF 再学習の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-l3-integrated-feature-retrain"


def _mean_logloss(fold_summary_csv: Path, *, metric_col: str = DEFAULT_METRIC_COL) -> float:
    if not fold_summary_csv.is_file():
        msg = f"fold summary が無い: {fold_summary_csv}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(fold_summary_csv)
    if metric_col not in frame.columns:
        msg = f"列 {metric_col} が fold summary に無い: {fold_summary_csv}"
        raise ValueError(msg)
    return float(frame[metric_col].mean())


def evaluate_h1_h5_adoptions(
    *,
    baseline_fold_summary: Path,
    runs_dir: Path,
    metric_col: str = DEFAULT_METRIC_COL,
) -> tuple[AblationAdoptionDecision, ...]:
    """H1–H5 単列 ablation の採否を logloss 平均で判定する."""
    baseline_ll = _mean_logloss(baseline_fold_summary, metric_col=metric_col)
    specs = build_h1_h5_ablation_specs()
    decisions: list[AblationAdoptionDecision] = []
    for spec in specs:
        ablation_ll = _mean_logloss(runs_dir / spec.hypothesis_id / "fold_summary_wf1.csv", metric_col=metric_col)
        delta = ablation_ll - baseline_ll
        if ablation_ll < baseline_ll:
            decision: Literal["adopt_ablation", "keep_baseline"] = "adopt_ablation"
            reason = f"ablation が baseline より logloss 改善 (delta={delta:+.6f})"
        else:
            decision = "keep_baseline"
            reason = f"baseline 維持 (ablation delta={delta:+.6f})"
        decisions.append(
            AblationAdoptionDecision(
                hypothesis_id=spec.hypothesis_id,
                ablation_key=spec.ablation_key,
                title=spec.title,
                decision=decision,
                baseline_mean_logloss=baseline_ll,
                ablation_mean_logloss=ablation_ll,
                delta_logloss=delta,
                metric_col=metric_col,
                reason=reason,
            )
        )
    return tuple(decisions)


def evaluate_h9_adoption(
    *,
    baseline_fold_summary: Path,
    h9_fold_summary: Path,
    metric_col: str = DEFAULT_METRIC_COL,
) -> AblationAdoptionDecision:
    """H9 別券種教師 ablation の採否を判定する."""
    baseline_ll = _mean_logloss(baseline_fold_summary, metric_col=metric_col)
    h9_ll = _mean_logloss(h9_fold_summary, metric_col=metric_col)
    delta = h9_ll - baseline_ll
    if h9_ll < baseline_ll:
        decision: Literal["adopt_ablation", "keep_baseline"] = "adopt_ablation"
        reason = f"H9 複勝教師 blend を採用 (delta={delta:+.6f})"
    else:
        decision = "keep_baseline"
        reason = f"ranking_aux 無効を維持 (H9 delta={delta:+.6f})"
    h9_spec = build_h9_ablation_spec()
    return AblationAdoptionDecision(
        hypothesis_id="H9",
        ablation_key=h9_spec.ablation_key,
        title=h9_spec.title,
        decision=decision,
        baseline_mean_logloss=baseline_ll,
        ablation_mean_logloss=h9_ll,
        delta_logloss=delta,
        metric_col=metric_col,
        reason=reason,
    )


def write_integrated_config_toml(
    *,
    baseline_config: Path,
    h1_h5_decisions: tuple[AblationAdoptionDecision, ...],
    h9_decision: AblationAdoptionDecision,
    output_path: Path,
) -> Path:
    """採否結果を反映した統合 Layer1 TOML を書き出す."""
    base_dict = tomllib.loads(baseline_config.read_text(encoding="utf-8"))
    specs = {s.hypothesis_id: s for s in build_h1_h5_ablation_specs(baseline_config=baseline_config)}
    for row in h1_h5_decisions:
        if row.decision != "adopt_ablation":
            continue
        spec = specs.get(row.hypothesis_id)
        if spec is None:
            continue
        base_dict = apply_ablation_overrides(base_dict, spec)

    if h9_decision.decision == "adopt_ablation":
        h9_spec = build_h9_ablation_spec(baseline_config=baseline_config)
        model_section = base_dict.setdefault("model", {})
        if isinstance(model_section, dict):
            model_section["ranking_aux_mode"] = h9_spec.ranking_aux_mode
            model_section["ranking_aux_weight"] = h9_spec.ranking_aux_weight
            model_section["ranking_aux_target_col"] = h9_spec.ranking_aux_target_col

    run_section = base_dict.setdefault("run", {})
    if isinstance(run_section, dict):
        run_section["name"] = "l4_l3_integrated_improved_features"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(tomli_w.dumps(base_dict), encoding="utf-8")
    return output_path


def _decisions_to_json(
    h1_h5: tuple[AblationAdoptionDecision, ...],
    h9: AblationAdoptionDecision,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in (*h1_h5, h9):
        rows.append(
            {
                "hypothesis_id": row.hypothesis_id,
                "ablation_key": row.ablation_key,
                "title": row.title,
                "decision": row.decision,
                "baseline_mean_logloss": row.baseline_mean_logloss,
                "ablation_mean_logloss": row.ablation_mean_logloss,
                "delta_logloss": row.delta_logloss,
                "metric_col": row.metric_col,
                "reason": row.reason,
            }
        )
    return rows


def run_l4_l3_integrated_feature_retrain(
    *,
    work_root: Path = DEFAULT_L3_WORK_ROOT,
    baseline_config: Path = DEFAULT_L4_WF_TRAIN_CONFIG,
    l4_wf_work_root: Path = DEFAULT_L4_WF_WORK_ROOT,
    skip_train: bool = False,
    run_wf: bool = True,
) -> dict[str, Any]:
    """L4-L3-3: 採否判定 · 統合 TOML · WF 再学習."""
    paths = build_l4_l3_paths(work_root=work_root, baseline_config=baseline_config, l4_wf_work_root=l4_wf_work_root)
    baseline_fold = l4_wf_work_root / "fold_summary_wf1.csv"
    if not baseline_fold.is_file():
        msg = f"L4-WF baseline fold summary が無い: {baseline_fold}"
        raise FileNotFoundError(msg)

    h1_h5_decisions = evaluate_h1_h5_adoptions(baseline_fold_summary=baseline_fold, runs_dir=paths.runs_dir)
    h9_decision = evaluate_h9_adoption(
        baseline_fold_summary=baseline_fold,
        h9_fold_summary=paths.runs_dir / "H9" / "fold_summary_wf1.csv",
    )
    config_path = paths.configs_dir / DEFAULT_INTEGRATED_CONFIG_NAME
    write_integrated_config_toml(
        baseline_config=baseline_config,
        h1_h5_decisions=h1_h5_decisions,
        h9_decision=h9_decision,
        output_path=config_path,
    )
    integrated_manifest = build_layer1_window_manifest(window="l4_l3_integrated", config_path=config_path)
    adoption_rows = _decisions_to_json(h1_h5_decisions, h9_decision)

    run_root = paths.runs_dir / INTEGRATED_RUN_ID
    wf_manifest: dict[str, Any] | None = None
    train_status = "planned"
    if run_wf:
        if skip_train and _hypothesis_completed(run_root):
            train_status = "skipped_completed"
        else:
            wf_paths = build_l4_wf_shift_paths(work_root=run_root, config_path=config_path)
            logger.info("l4_l3_integrated_retrain_start", config_path=str(config_path), run_root=str(run_root))
            wf_manifest = run_l4_wf_wf1_pipeline(
                paths=wf_paths,
                config_path=config_path,
                skip_train=skip_train,
                require_production_alignment=False,
            )
            train_status = (
                wf_manifest.get("steps", {}).get("train", {}).get("status")
                if isinstance(wf_manifest.get("steps"), dict)
                else "completed"
            ) or "completed"

    artifact: dict[str, Any] = {
        "work_package_id": WORK_PACKAGE_L3_3_ID,
        "pipeline_review_id": PIPELINE_L3_REVIEW_ID,
        "scenario_key": SCENARIO_KEY,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "baseline_config": str(baseline_config),
        "baseline_fold_summary": str(baseline_fold),
        "integrated_config": str(config_path),
        "integrated_manifest": integrated_manifest,
        "adoption_decisions": adoption_rows,
        "adopted_hypotheses": [r["hypothesis_id"] for r in adoption_rows if r["decision"] == "adopt_ablation"],
        "run_root": str(run_root),
        "train_status": train_status,
        "reproduce_command": format_l4_l3_integrated_retrain_command(),
        "flag_toml_section_map": _FLAG_TOML_SECTION,
    }
    if wf_manifest is not None:
        artifact["wf1"] = wf_manifest
        artifact["wf1_manifest_json"] = str(run_root / "stage1_l4_wf_shift_wf1_manifest.json")

    manifest_path = paths.work_root / DEFAULT_INTEGRATED_MANIFEST
    manifest_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["manifest_json"] = str(manifest_path)
    logger.info(
        "l4_l3_integrated_complete",
        adopted=artifact["adopted_hypotheses"],
        manifest=str(manifest_path),
    )
    return artifact
