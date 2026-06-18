"""L4-L3-2 — H9 別券種専用教師 ablation."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog
import tomli_w

from vanguard.analysis.layer1_feature_manifest_audit import build_layer1_window_manifest
from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.stage1_l4_l3_feature_ablation import (
    DEFAULT_L3_WORK_ROOT,
    PIPELINE_L3_REVIEW_ID,
    SCENARIO_KEY,
    build_l4_l3_paths,
)
from vanguard.analysis.stage1_l4_l3_h1_h5_ablation_retrain import _hypothesis_completed
from vanguard.analysis.stage1_l4_phase1_capability import HYPOTHESIS_ROWS
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_TRAIN_CONFIG as DEFAULT_L4_WF_TRAIN_CONFIG,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    build_l4_wf_shift_paths,
    run_l4_wf_wf1_pipeline,
)

logger = structlog.get_logger()

WORK_PACKAGE_L3_2_ID = "L4-L3-2"
HYPOTHESIS_ID = "H9"
DEFAULT_H9_MANIFEST = "stage1_l4_l3_h9_defensive_teacher_manifest.json"
DEFAULT_H9_CONFIG_NAME = "H9_defensive_teacher_split_ablation.toml"
DEFAULT_RANKING_AUX_WEIGHT = 0.15


@dataclass(frozen=True, slots=True)
class L4L3H9Spec:
    """H9 別券種専用教師 ablation 定義."""

    hypothesis_id: str
    ablation_key: str
    title: str
    ranking_aux_mode: str
    ranking_aux_weight: float
    ranking_aux_target_col: str
    baseline_ranking_aux_mode: str
    baseline_ranking_aux_weight: float
    baseline_ranking_aux_target_col: str


def build_h9_ablation_spec(
    *,
    baseline_config: Path = DEFAULT_L4_WF_TRAIN_CONFIG,
    ranking_aux_weight: float = DEFAULT_RANKING_AUX_WEIGHT,
) -> L4L3H9Spec:
    """H9 ablation 定義を組み立てる（複勝教師 blend を有効化）."""
    row = next(h for h in HYPOTHESIS_ROWS if h["id"] == HYPOTHESIS_ID)
    cfg = load_config(baseline_config)
    return L4L3H9Spec(
        hypothesis_id=HYPOTHESIS_ID,
        ablation_key=row["ablation"],
        title=row["title"],
        ranking_aux_mode="blend",
        ranking_aux_weight=ranking_aux_weight,
        ranking_aux_target_col="target_show",
        baseline_ranking_aux_mode=cfg.model.ranking_aux_mode,
        baseline_ranking_aux_weight=cfg.model.ranking_aux_weight,
        baseline_ranking_aux_target_col=cfg.model.ranking_aux_target_col,
    )


def write_h9_ablation_config_toml(
    *,
    baseline_config: Path,
    spec: L4L3H9Spec,
    output_path: Path,
) -> Path:
    """ベース設定から H9 ablation 用 TOML を書き出す."""
    base_dict = tomllib.loads(baseline_config.read_text(encoding="utf-8"))
    model_section = base_dict.setdefault("model", {})
    if not isinstance(model_section, dict):
        msg = "TOML [model] セクションが dict でない"
        raise ValueError(msg)
    model_section["ranking_aux_mode"] = spec.ranking_aux_mode
    model_section["ranking_aux_weight"] = spec.ranking_aux_weight
    model_section["ranking_aux_target_col"] = spec.ranking_aux_target_col
    run_section = base_dict.setdefault("run", {})
    if isinstance(run_section, dict):
        run_section["name"] = f"l4_l3_{spec.hypothesis_id.lower()}_{spec.ablation_key}_ablation"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(tomli_w.dumps(base_dict), encoding="utf-8")
    return output_path


def format_l4_l3_h9_retrain_command() -> str:
    """H9 ablation WF 再学習の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-l3-h9-defensive-teacher-ablation"


def run_l4_l3_h9_defensive_teacher_ablation(
    *,
    work_root: Path = DEFAULT_L3_WORK_ROOT,
    baseline_config: Path = DEFAULT_L4_WF_TRAIN_CONFIG,
    skip_train: bool = False,
    write_config: bool = True,
) -> dict[str, Any]:
    """L4-L3-2: H9 別券種専用教師 ablation WF 再学習を実行する."""
    paths = build_l4_l3_paths(work_root=work_root, baseline_config=baseline_config)
    if not paths.inventory_manifest.is_file():
        msg = f"L4-L3 inventory manifest が無い: {paths.inventory_manifest}"
        raise FileNotFoundError(msg)

    spec = build_h9_ablation_spec(baseline_config=baseline_config)
    config_path = paths.configs_dir / DEFAULT_H9_CONFIG_NAME
    if write_config:
        write_h9_ablation_config_toml(baseline_config=baseline_config, spec=spec, output_path=config_path)

    run_root = paths.runs_dir / HYPOTHESIS_ID
    manifest_path = paths.work_root / DEFAULT_H9_MANIFEST
    if skip_train and _hypothesis_completed(run_root):
        logger.info("l4_l3_h9_skip_completed", run_root=str(run_root))
        return {
            "work_package_id": WORK_PACKAGE_L3_2_ID,
            "hypothesis_id": HYPOTHESIS_ID,
            "status": "skipped_completed",
            "run_root": str(run_root),
            "manifest_json": str(manifest_path),
        }

    wf_paths = build_l4_wf_shift_paths(work_root=run_root, config_path=config_path)
    logger.info(
        "l4_l3_h9_ablation_retrain_start",
        config_path=str(config_path),
        run_root=str(run_root),
        ranking_aux_target_col=spec.ranking_aux_target_col,
    )
    wf_manifest = run_l4_wf_wf1_pipeline(
        paths=wf_paths,
        config_path=config_path,
        skip_train=skip_train,
        require_production_alignment=False,
    )
    baseline_manifest = build_layer1_window_manifest(window="l4_wf_baseline", config_path=baseline_config)
    h9_manifest = build_layer1_window_manifest(window="l4_l3_h9", config_path=config_path)
    train_status = (
        wf_manifest.get("steps", {}).get("train", {}).get("status")
        if isinstance(wf_manifest.get("steps"), dict)
        else None
    )
    artifact: dict[str, Any] = {
        "work_package_id": WORK_PACKAGE_L3_2_ID,
        "pipeline_review_id": PIPELINE_L3_REVIEW_ID,
        "scenario_key": SCENARIO_KEY,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "hypothesis_id": HYPOTHESIS_ID,
        "ablation_key": spec.ablation_key,
        "title": spec.title,
        "status": train_status or "completed",
        "config_path": str(config_path),
        "run_root": str(run_root),
        "baseline_config": str(baseline_config),
        "h9_spec": {
            "ranking_aux_mode": spec.ranking_aux_mode,
            "ranking_aux_weight": spec.ranking_aux_weight,
            "ranking_aux_target_col": spec.ranking_aux_target_col,
            "baseline_ranking_aux_mode": spec.baseline_ranking_aux_mode,
            "baseline_ranking_aux_weight": spec.baseline_ranking_aux_weight,
            "baseline_ranking_aux_target_col": spec.baseline_ranking_aux_target_col,
        },
        "feature_column_count": h9_manifest["layer1_feature_column_count"],
        "baseline_feature_column_count": baseline_manifest["layer1_feature_column_count"],
        "wf1_manifest_json": str(wf_paths.manifest_json),
        "wf1": wf_manifest,
        "reproduce_command": format_l4_l3_h9_retrain_command(),
    }
    manifest_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("l4_l3_h9_ablation_complete", manifest=str(manifest_path))
    artifact["manifest_json"] = str(manifest_path)
    return artifact
