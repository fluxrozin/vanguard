"""P1-1 Step3: Stage2 メタモデルの特徴量グループ探索."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis import meta_model_runner
from vanguard.analysis.meta_model_runner import RunnerOverrides

logger = structlog.get_logger()

DEFAULT_CONFIG = "configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml"
DEFAULT_OUTPUT_DIR = "artifacts/feature_exploration/meta_group_screening"

GROUP_DEFINITIONS: dict[str, list[str]] = {
    "odds_and_value": [
        "implied_prob",
        "implied_prob_rank_pct",
        "odds_confirmed",
        "odds_rank",
        "odds_rank_t30",
        "odds_t30",
        "odds_t30_log",
        "base_ev",
        "base_ev_rank_pct",
        "confidence_gap",
        "confidence_gap_rank_pct",
        "confidence_gap_zscore_race",
        "gap_to_race_confidence_gap_max",
        "race_confidence_gap_max",
        "race_confidence_gap_p75",
        "race_confidence_gap_p90",
        "race_confidence_gap_top2_spread",
        "race_implied_prob_std",
        "race_odds_cv",
    ],
    "mining_scores": [
        "dm_time_error_range",
        "dm_time_sec",
        "dm_time_zscore",
        "tm_score",
        "tm_score_zscore",
    ],
    "burden_physics": [
        "burden_ratio",
        "weight_change_rate",
    ],
    "ranking_context": [
        "base_pred_proba_rank",
        "pred_proba_zscore_race",
        "pred_rank",
        "rank_gap",
        "starter_count",
    ],
    "course_calendar": [
        "course_cd",
        "track_cd",
        "distance",
        "month",
        "venue_cd",
    ],
    "structured_comment_min": [
        "sc_body_mention_ord",
        "sc_confidence",
        "sc_equipment_change",
    ],
    "domain_guard": [
        "loss_domain_odds5to10_pop4to6",
    ],
}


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
    parser = argparse.ArgumentParser(description="Stage2 特徴量グループ探索")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="meta_model_runner 用 TOML")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="集計結果の出力先")
    parser.add_argument("--run-output-root", default="artifacts/meta_model", help="meta_model_runner の出力ルート")
    parser.add_argument(
        "--max-groups",
        type=int,
        default=20,
        help="評価するグループ上限(定義順)",
    )
    return parser.parse_args()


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
    run_meta = json.loads((run_dir / "run_meta.json").read_text(encoding="utf-8"))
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


def _run_with_drop_columns(
    *,
    config_path: Path,
    run_output_root: Path,
    run_name: str,
    drop_columns: list[str],
) -> RunMetrics:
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
    feature_set = set(all_feature_columns)

    valid_groups: list[tuple[str, list[str]]] = []
    for group_name, group_cols in GROUP_DEFINITIONS.items():
        existing = [c for c in group_cols if c in feature_set]
        if existing:
            valid_groups.append((group_name, existing))

    valid_groups = valid_groups[: max(0, args.max_groups)]
    if not valid_groups:
        msg = "有効な評価グループが存在しない"
        raise ValueError(msg)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_prefix = f"{cfg.run.name}_group_{timestamp}"

    logger.info(
        "特徴量グループ探索開始",
        config=str(config_path),
        total_features=len(all_feature_columns),
        group_count=len(valid_groups),
        groups=[g for g, _ in valid_groups],
    )

    baseline = _run_with_drop_columns(
        config_path=config_path,
        run_output_root=run_output_root,
        run_name=f"{run_prefix}_baseline",
        drop_columns=[],
    )

    rows: list[dict[str, object]] = []
    for idx, (group_name, group_cols) in enumerate(valid_groups, start=1):
        metrics = _run_with_drop_columns(
            config_path=config_path,
            run_output_root=run_output_root,
            run_name=f"{run_prefix}_{idx:03d}_{group_name}",
            drop_columns=group_cols,
        )
        rows.append(
            {
                "group_name": group_name,
                "dropped_columns": ",".join(group_cols),
                "dropped_count": len(group_cols),
                "delta_roi_proxy_corrected": metrics.roi_proxy_corrected - baseline.roi_proxy_corrected,
                "delta_roi": metrics.roi - baseline.roi,
                "delta_n_bets": metrics.n_bets - baseline.n_bets,
                "delta_max_drawdown": metrics.max_drawdown - baseline.max_drawdown,
                "delta_mean_mae": metrics.mean_mae - baseline.mean_mae,
                "delta_mean_pr_auc": metrics.mean_pr_auc - baseline.mean_pr_auc,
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
            "グループ評価完了",
            idx=idx,
            group_name=group_name,
            dropped_count=len(group_cols),
            delta_roi_proxy_corrected=rows[-1]["delta_roi_proxy_corrected"],
            delta_n_bets=rows[-1]["delta_n_bets"],
        )

    result_df = pd.DataFrame(rows).sort_values(
        ["delta_roi_proxy_corrected", "delta_n_bets"],
        ascending=[False, False],
    )
    result_csv = output_dir / f"group_screening_{timestamp}.csv"
    result_df.to_csv(result_csv, index=False)

    summary = {
        "timestamp": timestamp,
        "config_path": str(config_path),
        "baseline": {
            "run_dir": baseline.run_dir,
            "roi_proxy_corrected": baseline.roi_proxy_corrected,
            "roi": baseline.roi,
            "n_bets": baseline.n_bets,
            "max_drawdown": baseline.max_drawdown,
            "mean_mae": baseline.mean_mae,
            "mean_pr_auc": baseline.mean_pr_auc,
            "n_features": baseline.n_features,
        },
        "group_count": len(valid_groups),
        "result_csv_path": str(result_csv),
        "groups": [{"group_name": n, "columns": cols} for n, cols in valid_groups],
    }
    summary_json = output_dir / f"group_screening_{timestamp}.json"
    summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info(
        "特徴量グループ探索完了",
        result_csv_path=str(result_csv),
        summary_path=str(summary_json),
        group_count=len(valid_groups),
    )


if __name__ == "__main__":
    main()
