"""L4-L3 — H1–H5 単列特徴量 ablation レーン."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import structlog
import tomli_w

from vanguard.analysis.layer1_feature_manifest_audit import build_layer1_window_manifest
from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.stage1_l4_phase1_capability import (
    HYPOTHESIS_ROWS,
    build_hypothesis_inventory,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_TRAIN_CONFIG as DEFAULT_L4_WF_TRAIN_CONFIG,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_WORK_ROOT as DEFAULT_L4_WF_WORK_ROOT,
)

logger = structlog.get_logger()

WORK_PACKAGE_L3_ID = "L4-L3"
WORK_PACKAGE_L3_1_ID = "L4-L3-1"
PIPELINE_L3_REVIEW_ID = "20260617_stage1_l4_l3_feature_ablation"
SCENARIO_KEY = "l4_l3_feature_ablation_rescore_audit"
H1_H5_IDS: tuple[str, ...] = ("H1", "H2", "H3", "H4", "H5")

DEFAULT_L3_WORK_ROOT = Path("artifacts/monitoring/stage1_l4_l3_feature_ablation")
DEFAULT_INVENTORY_MANIFEST = "stage1_l4_l3_feature_ablation_inventory.json"
DEFAULT_COUNCIL_MANIFEST = "stage1_l4_l3_council_manifest.json"

# config_flags 名 → TOML セクション
_FLAG_TOML_SECTION: dict[str, Literal["run", "model"]] = {
    "include_rest_pattern": "run",
    "include_interval_days": "model",
    "include_course_features": "run",
    "include_distance_change_signed": "run",
    "include_optional_joins": "run",
    "include_expanded_stats": "run",
    "include_structured_comment_features": "run",
    "include_prev_time_delta": "run",
    "include_prev_last_3f": "model",
}


@dataclass(frozen=True, slots=True)
class L4L3AblationSpec:
    """単列 ablation 1 仮説分の定義."""

    hypothesis_id: str
    ablation_key: str
    title: str
    config_flag_names: tuple[str, ...]
    baseline_flag_values: dict[str, bool]
    disabled_flags: dict[str, bool]


@dataclass(frozen=True, slots=True)
class L4L3Paths:
    """L4-L3 レーンの主要パス."""

    work_root: Path
    baseline_config: Path
    configs_dir: Path
    runs_dir: Path
    inventory_manifest: Path
    council_manifest: Path
    l4_wf_work_root: Path
    l4_wf_wf5_manifest: Path


def build_l4_l3_paths(
    *,
    work_root: Path = DEFAULT_L3_WORK_ROOT,
    baseline_config: Path = DEFAULT_L4_WF_TRAIN_CONFIG,
    l4_wf_work_root: Path = DEFAULT_L4_WF_WORK_ROOT,
) -> L4L3Paths:
    """L4-L3 固有パスを組み立てる."""
    return L4L3Paths(
        work_root=work_root,
        baseline_config=baseline_config,
        configs_dir=work_root / "configs",
        runs_dir=work_root / "runs",
        inventory_manifest=work_root / DEFAULT_INVENTORY_MANIFEST,
        council_manifest=work_root / DEFAULT_COUNCIL_MANIFEST,
        l4_wf_work_root=l4_wf_work_root,
        l4_wf_wf5_manifest=l4_wf_work_root / "stage1_l4_wf_shift_wf5_manifest.json",
    )


def _baseline_flag_map(config_path: Path) -> dict[str, bool]:
    cfg = load_config(config_path)
    return {
        "include_rest_pattern": cfg.run.include_rest_pattern,
        "include_interval_days": cfg.model.include_interval_days,
        "include_course_features": cfg.run.include_course_features,
        "include_distance_change_signed": cfg.run.include_distance_change_signed,
        "include_optional_joins": cfg.run.include_optional_joins,
        "include_expanded_stats": cfg.run.include_expanded_stats,
        "include_structured_comment_features": cfg.run.include_structured_comment_features,
        "include_prev_time_delta": cfg.run.include_prev_time_delta,
        "include_prev_last_3f": cfg.model.include_prev_last_3f,
    }


def build_h1_h5_ablation_specs(
    *,
    baseline_config: Path = DEFAULT_L4_WF_TRAIN_CONFIG,
) -> tuple[L4L3AblationSpec, ...]:
    """H1–H5 の単列 ablation 定義を組み立てる（対象フラグを false に落とす）."""
    flag_map = _baseline_flag_map(baseline_config)
    specs: list[L4L3AblationSpec] = []
    for row in HYPOTHESIS_ROWS:
        hypo_id = row["id"]
        if hypo_id not in H1_H5_IDS:
            continue
        flag_names = tuple(f.strip() for f in row["config_flags"].split(",") if f.strip())
        baseline_values = {name: flag_map[name] for name in flag_names if name in flag_map}
        disabled = {name: False for name in baseline_values}
        specs.append(
            L4L3AblationSpec(
                hypothesis_id=hypo_id,
                ablation_key=row["ablation"],
                title=row["title"],
                config_flag_names=flag_names,
                baseline_flag_values=baseline_values,
                disabled_flags=disabled,
            )
        )
    return tuple(specs)


def apply_ablation_overrides(toml_dict: dict[str, Any], spec: L4L3AblationSpec) -> dict[str, Any]:
    """ベース TOML dict に ablation 上書きを適用する."""
    patched = json.loads(json.dumps(toml_dict))
    for flag_name, value in spec.disabled_flags.items():
        section = _FLAG_TOML_SECTION.get(flag_name)
        if section is None:
            msg = f"未知の config flag: {flag_name}"
            raise ValueError(msg)
        patched.setdefault(section, {})[flag_name] = value
    return patched


def write_ablation_config_toml(
    *,
    baseline_config: Path,
    spec: L4L3AblationSpec,
    output_path: Path,
) -> Path:
    """ベース設定から ablation 用 TOML を書き出す."""
    base_dict = tomllib.loads(baseline_config.read_text(encoding="utf-8"))
    patched = apply_ablation_overrides(base_dict, spec)
    run_section = patched.setdefault("run", {})
    if isinstance(run_section, dict):
        run_section["name"] = f"l4_l3_{spec.hypothesis_id.lower()}_{spec.ablation_key}_ablation"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(tomli_w.dumps(patched), encoding="utf-8")
    return output_path


def format_l4_l3_h1_h5_retrain_command(
    *,
    hypothesis_id: str,
    work_root: Path = DEFAULT_L3_WORK_ROOT,
    baseline_config: Path = DEFAULT_L4_WF_TRAIN_CONFIG,
) -> str:
    """H1–H5 ablation 用 WF 再学習コマンド正本を返す."""
    specs = build_h1_h5_ablation_specs(baseline_config=baseline_config)
    spec = next((s for s in specs if s.hypothesis_id == hypothesis_id), None)
    if spec is None:
        msg = f"未知の仮説 ID: {hypothesis_id}"
        raise ValueError(msg)
    _ = work_root
    return (
        f"uv run task analysis:stage1-l4-l3-h1-h5-ablation-retrain"
        f" -- --hypothesis {spec.hypothesis_id}"
    )


def format_l4_l3_inventory_command() -> str:
    """L4-L3 inventory の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-l3-feature-ablation-inventory"


def _assert_l4_wf_prerequisites(lane_paths: L4L3Paths) -> None:
    if not lane_paths.l4_wf_wf5_manifest.is_file():
        msg = f"L4-WF-5 manifest が無い: {lane_paths.l4_wf_wf5_manifest}"
        raise FileNotFoundError(msg)
    if not lane_paths.baseline_config.is_file():
        msg = f"ベースライン設定が無い: {lane_paths.baseline_config}"
        raise FileNotFoundError(msg)


def _spec_to_manifest_row(
    spec: L4L3AblationSpec,
    *,
    config_path: Path,
    baseline_config: Path,
) -> dict[str, Any]:
    manifest = build_layer1_window_manifest(window=f"l4_l3_{spec.hypothesis_id.lower()}", config_path=config_path)
    baseline_manifest = build_layer1_window_manifest(window="l4_wf_baseline", config_path=baseline_config)
    return {
        "hypothesis_id": spec.hypothesis_id,
        "ablation_key": spec.ablation_key,
        "title": spec.title,
        "baseline_flag_values": spec.baseline_flag_values,
        "disabled_flags": spec.disabled_flags,
        "config_path": str(config_path),
        "feature_column_count": manifest["layer1_feature_column_count"],
        "baseline_feature_column_count": baseline_manifest["layer1_feature_column_count"],
        "column_delta": manifest["layer1_feature_column_count"] - baseline_manifest["layer1_feature_column_count"],
        "retrain_command": format_l4_l3_h1_h5_retrain_command(
            hypothesis_id=spec.hypothesis_id,
            work_root=config_path.parent.parent,
            baseline_config=baseline_config,
        ),
    }


def run_l4_l3_feature_ablation_inventory(
    *,
    lane_paths: L4L3Paths | None = None,
    write_configs: bool = True,
) -> dict[str, Any]:
    """L4-L3-1: H1–H5 ablation 計画 · 設定 · manifest を生成する."""
    paths = lane_paths or build_l4_l3_paths()
    _assert_l4_wf_prerequisites(paths)
    paths.work_root.mkdir(parents=True, exist_ok=True)
    paths.configs_dir.mkdir(parents=True, exist_ok=True)
    paths.runs_dir.mkdir(parents=True, exist_ok=True)

    baseline_inventory = build_hypothesis_inventory(layer1_config_path=paths.baseline_config)
    specs = build_h1_h5_ablation_specs(baseline_config=paths.baseline_config)
    ablation_rows: list[dict[str, Any]] = []
    for spec in specs:
        config_path = paths.configs_dir / f"{spec.hypothesis_id}_{spec.ablation_key}_ablation.toml"
        if write_configs:
            write_ablation_config_toml(
                baseline_config=paths.baseline_config,
                spec=spec,
                output_path=config_path,
            )
        ablation_rows.append(
            _spec_to_manifest_row(spec, config_path=config_path, baseline_config=paths.baseline_config)
        )

    generated_at = datetime.now(tz=UTC).isoformat()
    artifact: dict[str, Any] = {
        "work_package_id": WORK_PACKAGE_L3_1_ID,
        "pipeline_review_id": PIPELINE_L3_REVIEW_ID,
        "scenario_key": SCENARIO_KEY,
        "generated_at": generated_at,
        "baseline_config": str(paths.baseline_config),
        "baseline_inventory": baseline_inventory,
        "ablations": ablation_rows,
        "reproduce_command": format_l4_l3_inventory_command(),
        "paths": {
            "work_root": str(paths.work_root),
            "configs_dir": str(paths.configs_dir),
            "runs_dir": str(paths.runs_dir),
            "inventory_manifest": str(paths.inventory_manifest),
        },
    }
    paths.inventory_manifest.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    council_artifact = {
        "work_package_id": WORK_PACKAGE_L3_ID,
        "council_status": "approved",
        "approved_at": generated_at,
        "minutes_md": "docs/analysis/evidence/stage1_l4_l3_feature_ablation_council_minutes_20260617.md",
        "entry_md": "docs/analysis/evidence/stage1_l4_l3_feature_ablation_council_entry_20260617.md",
        "inventory_manifest": str(paths.inventory_manifest),
    }
    paths.council_manifest.write_text(
        json.dumps(council_artifact, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    logger.info(
        "L4-L3 inventory 完了",
        n_ablations=len(ablation_rows),
        manifest=str(paths.inventory_manifest),
    )
    return artifact
