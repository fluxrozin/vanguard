"""P1-1 Step2: Stage2 メタモデル単変量スクリーニング."""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis import meta_model_runner
from vanguard.analysis.meta_model_runner import RunnerOverrides

logger = structlog.get_logger()

DEFAULT_CONFIG = "configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml"
DEFAULT_CANDIDATE_CSV = "artifacts/feature_exploration/feature_column_inventory_shortlist.csv"
DEFAULT_OUTPUT_DIR = "artifacts/feature_exploration/meta_single_column_screening"
DEFAULT_CORE_COLUMNS = "pred_proba,odds_t30,base_ev"


@dataclass(frozen=True)
class RunMetrics:
    run_dir: str
    roi_proxy_corrected: float
    roi: float
    n_bets: int
    max_drawdown: float
    mean_mae: float
    mean_pr_auc: float
    n_features: int


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage2 単変量スクリーニング")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="meta_model_runner 用 TOML")
    parser.add_argument(
        "--candidate-columns-csv",
        default=DEFAULT_CANDIDATE_CSV,
        help="候補カラム一覧 CSV(column_name 列を読む)",
    )
    parser.add_argument("--candidate-field", default="column_name", help="候補列名が入ったカラム名")
    parser.add_argument("--max-candidates", type=int, default=20, help="今回評価する候補数の上限")
    parser.add_argument(
        "--mode",
        choices=["single_add", "ablation"],
        default="ablation",
        help="single_add: core+1列, ablation: 全特徴量から1列除外",
    )
    parser.add_argument(
        "--core-columns",
        default=DEFAULT_CORE_COLUMNS,
        help="常時残すコア特徴量(カンマ区切り)",
    )
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_OUTPUT_DIR,
        help="集計結果の出力ディレクトリ",
    )
    parser.add_argument(
        "--run-output-root",
        default="artifacts/meta_model",
        help="meta_model_runner の成果物ルート",
    )
    return parser.parse_args()


def _parse_csv_list(raw: str) -> list[str]:
    return [x.strip() for x in raw.split(",") if x.strip()]


def _safe_suffix(value: str, *, max_len: int = 60) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_]+", "_", value).strip("_")
    if not normalized:
        normalized = "col"
    return normalized[:max_len]


def _load_candidate_columns(path: Path, *, field_name: str) -> list[str]:
    if not path.exists():
        logger.warning("候補CSVが存在しないため空リストで開始", path=str(path))
        return []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if field_name not in (reader.fieldnames or []):
            msg = f"候補CSVに '{field_name}' 列が存在しない"
            raise ValueError(msg)
        cols = [str(row[field_name]).strip() for row in reader if str(row[field_name]).strip()]
    # 順序維持で重複排除
    deduped = list(dict.fromkeys(cols))
    return deduped


def _resolve_feature_columns(config_path: Path) -> tuple[meta_model_runner.MetaModelConfig, list[str]]:
    cfg = meta_model_runner.load_config(config_path)
    df = pd.read_csv(cfg.data.input_path)
    scoped = meta_model_runner._filter_period(df, cfg.period)
    feature_cols = meta_model_runner._build_feature_columns(
        scoped,
        target_col=cfg.data.target_column,
        aux_target_col=cfg.data.aux_target_column,
    )
    feature_cols = meta_model_runner._apply_feature_control(feature_cols, cfg.feature_control)
    return cfg, feature_cols


def _extract_metrics(run_dir: Path) -> RunMetrics:
    run_meta_path = run_dir / "run_meta.json"
    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
    best = run_meta["best_scenario"]
    return RunMetrics(
        run_dir=str(run_dir),
        roi_proxy_corrected=float(run_meta["best_roi_proxy_corrected"]),
        roi=float(best["roi"]),
        n_bets=int(best["n_bets"]),
        max_drawdown=float(best["max_drawdown"]),
        mean_mae=float(run_meta["mean_mae"]),
        mean_pr_auc=float(run_meta["mean_pr_auc"]),
        n_features=int(run_meta["n_features"]),
    )


def _run_with_active_columns(
    *,
    config_path: Path,
    run_output_root: Path,
    run_name: str,
    all_feature_columns: list[str],
    active_columns: list[str],
) -> RunMetrics:
    active_set = set(active_columns)
    drop_columns = [c for c in all_feature_columns if c not in active_set]
    overrides = RunnerOverrides(run_name=run_name, drop_feature_columns=drop_columns)
    run_dir = meta_model_runner.run(config_path, run_output_root, overrides=overrides)
    return _extract_metrics(run_dir)


def main() -> None:
    args = _parse_args()
    config_path = Path(args.config)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_output_root = Path(args.run_output_root)

    cfg, all_feature_columns = _resolve_feature_columns(config_path)
    core_columns = [c for c in _parse_csv_list(args.core_columns) if c in all_feature_columns]
    if not core_columns:
        msg = "有効な core_columns が 1 つもない"
        raise ValueError(msg)

    candidate_raw = _load_candidate_columns(Path(args.candidate_columns_csv), field_name=args.candidate_field)
    candidate_columns = [c for c in candidate_raw if c in all_feature_columns and c not in core_columns]
    candidate_columns = candidate_columns[: max(0, args.max_candidates)]
    if not candidate_columns:
        msg = "評価対象の候補カラムが存在しない"
        raise ValueError(msg)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_prefix = f"{cfg.run.name}_singlecol_{timestamp}"
    logger.info(
        "単変量スクリーニング開始",
        config=str(config_path),
        total_features=len(all_feature_columns),
        core_columns=core_columns,
        candidate_count=len(candidate_columns),
    )

    baseline_name = f"{run_prefix}_baseline"
    baseline_active_columns = core_columns if args.mode == "single_add" else all_feature_columns
    baseline_metrics = _run_with_active_columns(
        config_path=config_path,
        run_output_root=run_output_root,
        run_name=baseline_name,
        all_feature_columns=all_feature_columns,
        active_columns=baseline_active_columns,
    )

    rows: list[dict[str, object]] = []
    failures: list[dict[str, str]] = []
    for idx, candidate in enumerate(candidate_columns, start=1):
        safe = _safe_suffix(candidate)
        run_name = f"{run_prefix}_{idx:03d}_{safe}"
        if args.mode == "single_add":
            active = [*core_columns, candidate]
        else:
            active = [c for c in all_feature_columns if c != candidate]
        try:
            metrics = _run_with_active_columns(
                config_path=config_path,
                run_output_root=run_output_root,
                run_name=run_name,
                all_feature_columns=all_feature_columns,
                active_columns=active,
            )
            rows.append(
                {
                    "candidate_column": candidate,
                    "mode": args.mode,
                    "active_columns": ",".join(active),
                    "delta_roi_proxy_corrected": metrics.roi_proxy_corrected - baseline_metrics.roi_proxy_corrected,
                    "delta_roi": metrics.roi - baseline_metrics.roi,
                    "delta_n_bets": metrics.n_bets - baseline_metrics.n_bets,
                    "delta_max_drawdown": metrics.max_drawdown - baseline_metrics.max_drawdown,
                    "delta_mean_mae": metrics.mean_mae - baseline_metrics.mean_mae,
                    "delta_mean_pr_auc": metrics.mean_pr_auc - baseline_metrics.mean_pr_auc,
                    "roi_proxy_corrected": metrics.roi_proxy_corrected,
                    "roi": metrics.roi,
                    "n_bets": metrics.n_bets,
                    "max_drawdown": metrics.max_drawdown,
                    "mean_mae": metrics.mean_mae,
                    "mean_pr_auc": metrics.mean_pr_auc,
                    "n_features": metrics.n_features,
                    "run_dir": metrics.run_dir,
                }
            )
            logger.info(
                "候補評価完了",
                idx=idx,
                candidate=candidate,
                delta_roi_proxy_corrected=rows[-1]["delta_roi_proxy_corrected"],
                delta_n_bets=rows[-1]["delta_n_bets"],
            )
        except (FileNotFoundError, ValueError, KeyError, TypeError, OSError) as e:
            failures.append({"candidate_column": candidate, "error": str(e)})
            logger.warning("候補評価失敗", idx=idx, candidate=candidate, error=str(e))

    result_df = pd.DataFrame(rows).sort_values(
        ["delta_roi_proxy_corrected", "delta_n_bets"],
        ascending=[False, False],
    )
    result_path = output_dir / f"single_column_screening_{timestamp}.csv"
    result_df.to_csv(result_path, index=False)

    summary = {
        "timestamp": timestamp,
        "config_path": str(config_path),
        "mode": args.mode,
        "baseline": {
            "core_columns": core_columns,
            "active_columns": baseline_active_columns,
            "run_dir": baseline_metrics.run_dir,
            "roi_proxy_corrected": baseline_metrics.roi_proxy_corrected,
            "roi": baseline_metrics.roi,
            "n_bets": baseline_metrics.n_bets,
            "max_drawdown": baseline_metrics.max_drawdown,
            "mean_mae": baseline_metrics.mean_mae,
            "mean_pr_auc": baseline_metrics.mean_pr_auc,
            "n_features": baseline_metrics.n_features,
        },
        "candidate_count": len(candidate_columns),
        "success_count": len(rows),
        "failure_count": len(failures),
        "result_csv_path": str(result_path),
        "failures": failures,
    }
    summary_path = output_dir / f"single_column_screening_{timestamp}.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info(
        "単変量スクリーニング完了",
        result_csv_path=str(result_path),
        summary_path=str(summary_path),
        success_count=len(rows),
        failure_count=len(failures),
    )


if __name__ == "__main__":
    main()
