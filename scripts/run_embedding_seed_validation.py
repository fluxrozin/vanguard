"""Embedding候補のseed頑健性検証を実行する."""

from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()


@dataclass(frozen=True)
class ValidationCase:
    case_id: str
    target_columns: list[str]
    n_components: int
    drop_feature_prefixes: list[str]


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Embedding候補のseed頑健性検証")
    parser.add_argument("--config", required=True, help="meta_model_runner ベース設定")
    parser.add_argument("--baseline-run-meta", required=True, help="比較基準 run_meta.json")
    parser.add_argument("--seeds", default="7,21,42,84,168", help="検証seed(カンマ区切り)")
    parser.add_argument(
        "--output-dir",
        default="artifacts/meta_model/embedding_seed_validation",
        help="検証結果の出力ディレクトリ",
    )
    return parser.parse_args()


def _latest_run_dir(root: Path) -> Path:
    candidates = [p for p in root.iterdir() if p.is_dir()]
    if not candidates:
        msg = f"実行ディレクトリが見つからない: {root}"
        raise FileNotFoundError(msg)
    return sorted(candidates)[-1]


def _parse_seeds(raw: str) -> list[int]:
    seeds: list[int] = []
    for token in raw.split(","):
        s = token.strip()
        if not s:
            continue
        seeds.append(int(s))
    return seeds


def _build_cases() -> list[ValidationCase]:
    return [
        ValidationCase(
            case_id="kb_training_brief_pca16",
            target_columns=["kb_training_brief"],
            n_components=16,
            drop_feature_prefixes=[],
        ),
        ValidationCase(
            case_id="kb_stable_comment_pca4_no_sc",
            target_columns=["kb_stable_comment_extracted"],
            n_components=4,
            drop_feature_prefixes=["sc_"],
        ),
        ValidationCase(
            case_id="kb_training_brief_pca16_no_sc",
            target_columns=["kb_training_brief"],
            n_components=16,
            drop_feature_prefixes=["sc_"],
        ),
    ]


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _to_int(value: object, *, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default
    return default


def _run_case(base_config: str, case: ValidationCase, seed: int) -> dict[str, object]:
    run_name = f"meta_model_emb_seed_{case.case_id}_s{seed}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    cmd = [
        "uv",
        "run",
        "task",
        "analysis:meta-model-run",
        "--",
        "--config",
        base_config,
        "--override-run-name",
        run_name,
        "--override-seed",
        str(seed),
        "--embedding-enabled",
        "true",
        "--embedding-target-columns",
        ",".join(case.target_columns),
        "--embedding-n-components",
        str(case.n_components),
    ]
    if case.drop_feature_prefixes:
        cmd.extend(["--drop-feature-prefixes", ",".join(case.drop_feature_prefixes)])
    logger.info("seed検証ケース実行", case_id=case.case_id, seed=seed, command=" ".join(cmd))
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        logger.error(
            "seed検証ケース失敗",
            case_id=case.case_id,
            seed=seed,
            returncode=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
        )
        msg = f"ケース失敗: {case.case_id} seed={seed}"
        raise RuntimeError(msg)
    run_dir = _latest_run_dir(Path("artifacts/meta_model") / run_name)
    run_meta = json.loads((run_dir / "run_meta.json").read_text(encoding="utf-8"))
    best = run_meta["best_scenario"]
    return {
        "case_id": case.case_id,
        "seed": seed,
        "run_name": run_name,
        "run_dir": str(run_dir),
        "target_columns": "+".join(case.target_columns),
        "n_components": case.n_components,
        "drop_feature_prefixes": ",".join(case.drop_feature_prefixes),
        "mean_mae": run_meta["mean_mae"],
        "mean_pr_auc": run_meta["mean_pr_auc"],
        "n_bets": int(best["n_bets"]),
        "roi": float(best["roi"]),
        "roi_proxy_corrected": float(run_meta["best_roi_proxy_corrected"]),
        "max_drawdown": float(best["max_drawdown"]),
    }


def main() -> None:
    args = _parse_args()
    seeds = _parse_seeds(args.seeds)
    if not seeds:
        msg = "--seeds が空である"
        raise ValueError(msg)

    baseline = json.loads(Path(args.baseline_run_meta).read_text(encoding="utf-8"))
    base_best = baseline["best_scenario"]
    base_mean_mae = float(baseline["mean_mae"])
    base_mean_pr_auc = float(baseline["mean_pr_auc"])
    base_roi = float(base_best["roi"])
    base_roi_proxy = float(baseline["best_roi_proxy_corrected"])
    base_n_bets = int(base_best["n_bets"])

    detail_rows: list[dict[str, object]] = []
    for case in _build_cases():
        for seed in seeds:
            row = _run_case(args.config, case, seed)
            row["delta_mean_mae"] = _to_float(row.get("mean_mae")) - base_mean_mae
            row["delta_mean_pr_auc"] = _to_float(row.get("mean_pr_auc")) - base_mean_pr_auc
            row["delta_n_bets"] = _to_int(row.get("n_bets")) - base_n_bets
            row["delta_roi"] = _to_float(row.get("roi")) - base_roi
            row["delta_roi_proxy_corrected"] = _to_float(row.get("roi_proxy_corrected")) - base_roi_proxy
            detail_rows.append(row)

    detail_df = pd.DataFrame(detail_rows)
    summary_df = (
        detail_df.groupby("case_id", as_index=False)
        .agg(
            n_runs=("seed", "count"),
            median_delta_roi_proxy_corrected=("delta_roi_proxy_corrected", "median"),
            mean_delta_roi_proxy_corrected=("delta_roi_proxy_corrected", "mean"),
            std_delta_roi_proxy_corrected=("delta_roi_proxy_corrected", "std"),
            median_delta_roi=("delta_roi", "median"),
            mean_delta_roi=("delta_roi", "mean"),
            std_delta_roi=("delta_roi", "std"),
            median_delta_mean_pr_auc=("delta_mean_pr_auc", "median"),
            mean_delta_mean_pr_auc=("delta_mean_pr_auc", "mean"),
            std_delta_mean_pr_auc=("delta_mean_pr_auc", "std"),
            median_n_bets=("n_bets", "median"),
            median_roi_proxy_corrected=("roi_proxy_corrected", "median"),
            median_roi=("roi", "median"),
            worst_delta_roi_proxy_corrected=("delta_roi_proxy_corrected", "min"),
            best_delta_roi_proxy_corrected=("delta_roi_proxy_corrected", "max"),
        )
        .sort_values(
            ["median_delta_roi_proxy_corrected", "worst_delta_roi_proxy_corrected", "std_delta_roi_proxy_corrected"],
            ascending=[False, False, True],
        )
    )

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    detail_path = output_dir / "seed_validation_detail.csv"
    summary_path = output_dir / "seed_validation_summary.csv"
    detail_df.to_csv(detail_path, index=False)
    summary_df.to_csv(summary_path, index=False)
    logger.info(
        "seed検証完了",
        detail_path=str(detail_path),
        summary_path=str(summary_path),
        n_rows=len(detail_df),
    )


if __name__ == "__main__":
    main()
