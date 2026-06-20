#!/usr/bin/env python3
"""v3 監査 OOF 復元: v2c から meta 生成 → deploy 再スコア → v3 校正."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit")
DEFAULT_META_CSV = DEFAULT_OUTPUT_ROOT / "predictions_meta_from_v2c.csv"
DEFAULT_RESCORE_CSV = DEFAULT_OUTPUT_ROOT / "oof_deploy_rescore.csv"
DEFAULT_V3_JSON = Path("artifacts/monitoring/stage1_deploy_calibration_v3_pre2026_restore.json")
V2C_ENRICH_COLUMNS = ("race_date", "target_win", "fold_id", "odds", "win_payout", "place_payout")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3 監査 OOF 復元パイプライン")
    parser.add_argument("--v2c-oof", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--meta-csv", type=Path, default=DEFAULT_META_CSV)
    parser.add_argument("--rescore-csv", type=Path, default=DEFAULT_RESCORE_CSV)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_V3_JSON)
    parser.add_argument("--models-dir", type=Path, default=Path("artifacts/models"))
    parser.add_argument("--skip-rescore", action="store_true")
    parser.add_argument("--skip-calibration", action="store_true")
    parser.add_argument("--max-races", type=int, default=None)
    return parser.parse_args()


def build_meta_from_v2c(v2c_path: Path, meta_path: Path) -> dict[str, object]:
    """v2c OOF から deploy 再スコア用の最小 meta CSV を生成する."""
    if not v2c_path.is_file():
        msg = f"v2c OOF が無い: {v2c_path}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(v2c_path)
    for col in ("race_id", "horse_number"):
        if col not in frame.columns:
            msg = f"必須列が無い: {col}"
            raise ValueError(msg)
    meta = frame[["race_id", "horse_number"]].copy()
    meta["race_id"] = meta["race_id"].astype(str)
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta.to_csv(meta_path, index=False)
    return {
        "meta_csv": str(meta_path),
        "n_rows": len(meta),
        "n_races": int(meta["race_id"].nunique()),
    }


def run_rescore(
    *,
    meta_path: Path,
    rescore_path: Path,
    models_dir: Path,
    max_races: int | None,
) -> dict[str, object]:
    """artifacts/models で deploy 再スコアを実行する."""
    failures_path = rescore_path.parent / "rescore_failures_restore.json"
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/rescore_predictions_meta_deployed_stage1.py",
        "--input",
        str(meta_path),
        "--output",
        str(rescore_path),
        "--failures-path",
        str(failures_path),
        "--models-dir",
        str(models_dir),
        "--resume",
    ]
    if max_races is not None:
        cmd.extend(["--max-races", str(max_races)])
    logger.info("v3_restore_rescore_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)
    frame = pd.read_csv(rescore_path, usecols=[DEPLOY_PROBA_COLUMN])
    return {
        "rescore_csv": str(rescore_path),
        "failures_json": str(failures_path),
        "n_rows_with_deploy": int(frame[DEPLOY_PROBA_COLUMN].notna().sum()),
    }


def enrich_rescore_with_v2c_labels(*, v2c_path: Path, rescore_path: Path) -> dict[str, object]:
    """再スコア CSV に v2c の race_date / target_win 等を付与する."""
    if not rescore_path.is_file():
        msg = f"再スコア CSV が無い: {rescore_path}"
        raise FileNotFoundError(msg)
    if not v2c_path.is_file():
        msg = f"v2c OOF が無い: {v2c_path}"
        raise FileNotFoundError(msg)

    rescore = pd.read_csv(rescore_path)
    for col in ("race_id", "horse_number", DEPLOY_PROBA_COLUMN):
        if col not in rescore.columns:
            msg = f"再スコア CSV に必須列が無い: {col}"
            raise ValueError(msg)

    v2c_header = pd.read_csv(v2c_path, nrows=0).columns
    usecols = [col for col in ("race_id", "horse_number", *V2C_ENRICH_COLUMNS) if col in v2c_header]
    v2c = pd.read_csv(v2c_path, usecols=usecols)
    for col in ("race_date", "target_win"):
        if col not in v2c.columns:
            msg = f"v2c OOF に必須列が無い: {col}"
            raise ValueError(msg)

    rescore["race_id"] = rescore["race_id"].astype(str)
    v2c["race_id"] = v2c["race_id"].astype(str)
    drop_cols = [col for col in V2C_ENRICH_COLUMNS if col in rescore.columns]
    if drop_cols:
        rescore = rescore.drop(columns=drop_cols)
    enriched = rescore.merge(v2c, on=["race_id", "horse_number"], how="left", validate="one_to_one")
    missing_labels = int(enriched["race_date"].isna().sum() + enriched["target_win"].isna().sum())
    if missing_labels > 0:
        msg = f"v2c との結合でラベル欠損: {missing_labels} セル"
        raise ValueError(msg)

    enriched.to_csv(rescore_path, index=False)
    return {
        "rescore_csv": str(rescore_path),
        "n_rows": len(enriched),
        "enriched_columns": list(V2C_ENRICH_COLUMNS),
    }


def run_v3_calibration(*, rescore_path: Path, output_root: Path, json_path: Path) -> dict[str, object]:
    """pre-2026 v3 校正を fit し監査 CSV を出力する."""
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/fit_stage1_deploy_calibrator_v3.py",
        "--input",
        str(rescore_path),
        "--output-root",
        str(output_root),
        "--json-path",
        str(json_path),
    ]
    logger.info("v3_restore_calibration_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)
    audit_csv = output_root / "oof_deploy_calibrated_v3_for_audit.csv"
    return {
        "audit_csv": str(audit_csv),
        "json_path": str(json_path),
        "audit_exists": audit_csv.is_file(),
    }


def main() -> None:
    args = _parse_args()
    manifest: dict[str, object] = {
        "method": "stage1_v3_oof_restore_pipeline",
        "v2c_oof": str(args.v2c_oof),
        "output_root": str(args.output_root),
        "steps": {},
    }

    manifest["steps"]["meta"] = build_meta_from_v2c(args.v2c_oof, args.meta_csv)

    if args.skip_rescore and args.rescore_csv.is_file():
        manifest["steps"]["rescore"] = {"status": "skipped", "rescore_csv": str(args.rescore_csv)}
    else:
        manifest["steps"]["rescore"] = run_rescore(
            meta_path=args.meta_csv,
            rescore_path=args.rescore_csv,
            models_dir=args.models_dir,
            max_races=args.max_races,
        )

    manifest["steps"]["enrich"] = enrich_rescore_with_v2c_labels(
        v2c_path=args.v2c_oof,
        rescore_path=args.rescore_csv,
    )

    if args.skip_calibration:
        manifest["steps"]["calibration"] = {"status": "skipped"}
    else:
        manifest["steps"]["calibration"] = run_v3_calibration(
            rescore_path=args.rescore_csv,
            output_root=args.output_root,
            json_path=args.json_path,
        )

    manifest_path = args.output_root / "v3_oof_restore_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("v3 OOF 復元に失敗", error=str(exc))
        sys.exit(1)
