"""L4-L3-1 — H1–H5 単列 ablation WF 再学習."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_l4_l3_feature_ablation import (
    DEFAULT_L3_WORK_ROOT,
    H1_H5_IDS,
    WORK_PACKAGE_L3_1_ID,
    L4L3Paths,
    build_l4_l3_paths,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    build_l4_wf_shift_paths,
    run_l4_wf_wf1_pipeline,
)

logger = structlog.get_logger()

DEFAULT_BATCH_MANIFEST = "stage1_l4_l3_h1_h5_ablation_manifest.json"


def format_l4_l3_h1_h5_batch_retrain_command() -> str:
    """H1–H5 ablation 一括 WF 再学習の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-l3-h1-h5-ablation-retrain"


def format_l4_l3_hypothesis_retrain_command(*, hypothesis_id: str) -> str:
    """単一仮説 ablation WF 再学習の再現コマンド正本を返す."""
    return f"{format_l4_l3_h1_h5_batch_retrain_command()} -- --hypothesis {hypothesis_id}"


def _load_inventory_manifest(inventory_path: Path) -> dict[str, Any]:
    if not inventory_path.is_file():
        msg = f"L4-L3 inventory manifest が無い: {inventory_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(inventory_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        msg = f"inventory manifest の形式が不正: {inventory_path}"
        raise ValueError(msg)
    return payload


def _inventory_row_for_hypothesis(inventory: dict[str, Any], hypothesis_id: str) -> dict[str, Any]:
    ablations = inventory.get("ablations")
    if not isinstance(ablations, list):
        msg = "inventory manifest に ablations リストが無い"
        raise ValueError(msg)
    for row in ablations:
        if isinstance(row, dict) and row.get("hypothesis_id") == hypothesis_id:
            return row
    msg = f"inventory に仮説 {hypothesis_id} が無い"
    raise ValueError(msg)


def _hypothesis_completed(run_root: Path) -> bool:
    manifest_path = run_root / "stage1_l4_wf_shift_wf1_manifest.json"
    if not manifest_path.is_file():
        return False
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    steps = payload.get("steps")
    if not isinstance(steps, dict):
        return False
    train = steps.get("train")
    if not isinstance(train, dict):
        return False
    return train.get("status") in {"completed", "skipped"}


def run_l4_l3_hypothesis_ablation_retrain(
    *,
    hypothesis_id: str,
    lane_paths: L4L3Paths | None = None,
    skip_train: bool = False,
) -> dict[str, Any]:
    """単一仮説の ablation WF 再学習を実行する."""
    if hypothesis_id not in H1_H5_IDS:
        msg = f"未対応の仮説 ID: {hypothesis_id}"
        raise ValueError(msg)
    paths = lane_paths or build_l4_l3_paths()

    inventory = _load_inventory_manifest(paths.inventory_manifest)
    row = _inventory_row_for_hypothesis(inventory, hypothesis_id)
    config_path = Path(str(row["config_path"]))
    if not config_path.is_file():
        msg = f"ablation 設定が無い: {config_path}"
        raise FileNotFoundError(msg)

    run_root = paths.runs_dir / hypothesis_id
    wf_paths = build_l4_wf_shift_paths(work_root=run_root, config_path=config_path)
    logger.info(
        "l4_l3_ablation_retrain_start",
        hypothesis_id=hypothesis_id,
        config_path=str(config_path),
        run_root=str(run_root),
    )
    wf_manifest = run_l4_wf_wf1_pipeline(
        paths=wf_paths,
        config_path=config_path,
        skip_train=skip_train,
        require_production_alignment=False,
    )
    return {
        "hypothesis_id": hypothesis_id,
        "ablation_key": row.get("ablation_key"),
        "title": row.get("title"),
        "work_package_id": WORK_PACKAGE_L3_1_ID,
        "config_path": str(config_path),
        "run_root": str(run_root),
        "wf1_manifest_json": str(wf_paths.manifest_json),
        "wf1": wf_manifest,
    }


def run_l4_l3_h1_h5_ablation_batch(
    *,
    work_root: Path = DEFAULT_L3_WORK_ROOT,
    hypothesis_ids: tuple[str, ...] | None = None,
    skip_completed: bool = True,
    skip_train: bool = False,
) -> dict[str, Any]:
    """H1–H5 ablation WF 再学習を順次実行する."""
    paths = build_l4_l3_paths(work_root=work_root)
    targets = hypothesis_ids or H1_H5_IDS
    batch_manifest_path = paths.work_root / DEFAULT_BATCH_MANIFEST
    results: list[dict[str, Any]] = []
    started_at = datetime.now(tz=UTC).isoformat()

    for hypothesis_id in targets:
        run_root = paths.runs_dir / hypothesis_id
        if skip_completed and _hypothesis_completed(run_root):
            logger.info("l4_l3_ablation_skip_completed", hypothesis_id=hypothesis_id)
            results.append(
                {
                    "hypothesis_id": hypothesis_id,
                    "status": "skipped_completed",
                    "run_root": str(run_root),
                }
            )
            continue
        try:
            result = run_l4_l3_hypothesis_ablation_retrain(
                hypothesis_id=hypothesis_id,
                lane_paths=paths,
                skip_train=skip_train,
            )
            train_status = (
                result.get("wf1", {}).get("steps", {}).get("train", {}).get("status")
                if isinstance(result.get("wf1"), dict)
                else None
            )
            results.append({**result, "status": train_status or "completed"})
        except (FileNotFoundError, ValueError, OSError) as exc:
            logger.error("l4_l3_ablation_failed", hypothesis_id=hypothesis_id, error=str(exc))
            results.append(
                {
                    "hypothesis_id": hypothesis_id,
                    "status": "failed",
                    "error": str(exc),
                    "run_root": str(run_root),
                }
            )
            break

    artifact: dict[str, Any] = {
        "work_package_id": WORK_PACKAGE_L3_1_ID,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "started_at": started_at,
        "hypothesis_ids": list(targets),
        "skip_completed": skip_completed,
        "reproduce_command": format_l4_l3_h1_h5_batch_retrain_command(),
        "results": results,
        "paths": {
            "work_root": str(paths.work_root),
            "batch_manifest": str(batch_manifest_path),
            "inventory_manifest": str(paths.inventory_manifest),
        },
    }
    batch_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    batch_manifest_path.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info("l4_l3_ablation_batch_complete", manifest=str(batch_manifest_path), n_results=len(results))
    return artifact
