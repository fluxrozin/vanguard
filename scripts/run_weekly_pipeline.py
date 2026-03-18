"""週次運用パイプラインを一括実行する."""

from __future__ import annotations

import argparse
import json
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()


@dataclass(frozen=True)
class WeeklyPipelineConfig:
    run_name: str
    threshold: float
    slippage_rate: float
    min_odds: float
    max_odds: float
    trigger_mode: str
    trigger_topk: int
    trigger_daily_top_ratio: float
    max_bets_per_race: int


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="週次運用パイプラインを一括実行する")
    parser.add_argument("--week-label", required=True, help="週識別子 (例: 2026w10)")
    parser.add_argument("--run-config-path", required=True, help="meta_model_runner 用設定 TOML")
    parser.add_argument(
        "--confirmed-odds-source",
        default=None,
        help="確定オッズ CSV (race_id, horse_number, odds)。未指定時は DB 取得を試行する",
    )
    parser.add_argument("--cf-ref", type=float, default=1.0, help="補正係数の基準値 (デフォルト 1.0)")
    parser.add_argument("--warn-bet-size-scale", type=float, default=0.5, help="warn 時の推奨縮小率")
    parser.add_argument("--count-for-cg1", action="store_true", help="指定時のみ CG-1 累積へ加算する")
    parser.add_argument("--skip-comparison-report", action="store_true", help="指定時は週次比較レポート更新を行わない")
    return parser.parse_args()


def _run_command(command: list[str]) -> None:
    logger.info("コマンド実行", command=" ".join(command))
    result = subprocess.run(command, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        logger.error("コマンド失敗", stdout=result.stdout, stderr=result.stderr, returncode=result.returncode)
        msg = f"コマンド失敗: {' '.join(command)}"
        raise RuntimeError(msg)
    if result.stdout:
        logger.info("コマンド出力", stdout=result.stdout.strip())


def _load_meta_runner_config(path: Path) -> WeeklyPipelineConfig:
    cfg_dict = tomllib.loads(path.read_text(encoding="utf-8"))
    run_name = str(cfg_dict["run"]["name"])
    strategy = cfg_dict["strategy"]
    thresholds = strategy["thresholds"]
    slippages = strategy["odds_slippage_rates"]
    if len(thresholds) != 1 or len(slippages) != 1:
        msg = "週次パイプラインでは thresholds / odds_slippage_rates は単一値のみ対応"
        raise ValueError(msg)
    return WeeklyPipelineConfig(
        run_name=run_name,
        threshold=float(thresholds[0]),
        slippage_rate=float(slippages[0]),
        min_odds=float(strategy["min_odds"]),
        max_odds=float(strategy["max_odds"]),
        trigger_mode=str(strategy.get("trigger_mode", "absolute")),
        trigger_topk=int(strategy.get("trigger_topk", 1)),
        trigger_daily_top_ratio=float(strategy.get("trigger_daily_top_ratio", 0.05)),
        max_bets_per_race=int(strategy.get("max_bets_per_race", 1)),
    )


def _latest_run_dir(root: Path) -> Path:
    candidates = [p for p in root.iterdir() if p.is_dir()]
    if not candidates:
        msg = f"実行ディレクトリが見つからない: {root}"
        raise FileNotFoundError(msg)
    return sorted(candidates)[-1]


def main() -> None:
    args = _parse_args()
    run_config_path = Path(args.run_config_path)
    weekly_cfg = _load_meta_runner_config(run_config_path)

    # 1) meta-model-run
    _run_command(
        [
            "uv",
            "run",
            "task",
            "analysis:meta-model-run",
            "--",
            "--config",
            str(run_config_path),
        ]
    )
    run_dir = _latest_run_dir(Path("artifacts/meta_model") / weekly_cfg.run_name)
    run_meta_path = run_dir / "run_meta.json"
    predictions_meta_path = run_dir / "predictions_meta.csv"
    if not predictions_meta_path.exists():
        msg = f"predictions_meta.csv が存在しない: {predictions_meta_path}"
        raise FileNotFoundError(msg)

    # 2) 週限定抽出
    predictions_week_path = Path("artifacts/monitoring/mvp_weekly") / f"{args.week_label}_predictions_meta_week.csv"
    _run_command(
        [
            "uv",
            "run",
            "task",
            "analysis:filter-weekly-predictions",
            "--",
            "--week-label",
            args.week_label,
            "--input-path",
            str(predictions_meta_path),
            "--output-path",
            str(predictions_week_path),
        ]
    )
    predictions_week_df = pd.read_csv(predictions_week_path)
    if predictions_week_df.empty:
        msg = f"対象週データが0件のため停止: {predictions_week_path}"
        raise ValueError(msg)

    # 3) 週次確定オッズソース生成
    confirmed_week_path = Path("artifacts/correction_factor/weekly") / f"confirmed_source_{args.week_label}_auto.csv"
    _run_command(
        [
            "uv",
            "run",
            "task",
            "analysis:build-confirmed-odds-source",
            "--",
            "--predictions-path",
            str(predictions_week_path),
            "--output-path",
            str(confirmed_week_path),
        ]
        + (
            ["--base-confirmed-odds-source", args.confirmed_odds_source]
            if args.confirmed_odds_source
            else ["--fetch-from-db"]
        )
    )

    # 4) correction factor
    correction_run_name = f"correction_factor_{args.week_label}_week_only"
    _run_command(
        [
            "uv",
            "run",
            "task",
            "analysis:estimate-correction",
            "--",
            "--predictions-path",
            str(predictions_week_path),
            "--confirmed-odds-source",
            str(confirmed_week_path),
            "--threshold",
            str(weekly_cfg.threshold),
            "--trigger-mode",
            weekly_cfg.trigger_mode,
            "--trigger-topk",
            str(weekly_cfg.trigger_topk),
            "--trigger-daily-top-ratio",
            str(weekly_cfg.trigger_daily_top_ratio),
            "--max-bets-per-race",
            str(weekly_cfg.max_bets_per_race),
            "--slippage-rate",
            str(weekly_cfg.slippage_rate),
            "--min-odds",
            str(weekly_cfg.min_odds),
            "--max-odds",
            str(weekly_cfg.max_odds),
            "--run-name",
            correction_run_name,
        ]
    )
    correction_run_dir = _latest_run_dir(Path("artifacts/correction_factor") / correction_run_name)
    correction_summary_path = correction_run_dir / "summary.json"

    # 5) weekly summary
    cmd = [
        "uv",
        "run",
        "task",
        "analysis:mvp-weekly-summary",
        "--",
        "--week-label",
        args.week_label,
        "--run-meta-path",
        str(run_meta_path),
        "--correction-summary-path",
        str(correction_summary_path),
        "--predictions-path",
        str(predictions_week_path),
        "--cf-ref",
        str(float(args.cf_ref)),
        "--warn-bet-size-scale",
        str(float(args.warn_bet_size_scale)),
    ]
    if args.count_for_cg1:
        cmd.append("--count-for-cg1")
    _run_command(cmd)

    # 6) weekly comparison report
    if not args.skip_comparison_report:
        _run_command(
            [
                "uv",
                "run",
                "task",
                "analysis:build-weekly-comparison-report",
            ]
        )

    # 7) calibrate-band-slippage
    correction_summary = json.loads(correction_summary_path.read_text(encoding="utf-8"))
    slippage_audit_path_str = correction_summary.get("slippage_band_audit_path")
    if slippage_audit_path_str and Path(slippage_audit_path_str).exists():
        calibration_output = (
            Path("artifacts/correction_factor/weekly") / f"band_slippage_calibration_{args.week_label}.json"
        )
        _run_command(
            [
                "uv",
                "run",
                "task",
                "analysis:calibrate-band-slippage",
                "--",
                "--audit-path",
                slippage_audit_path_str,
                "--run-name-regex",
                ".*",
                "--output-path",
                str(calibration_output),
            ]
        )
        logger.info("帯域別スリッページキャリブレーション完了", output_path=str(calibration_output))
    else:
        logger.warning(
            "slippage_band_audit_path が見つからないためキャリブレーションをスキップ",
            audit_path=slippage_audit_path_str,
        )

    logger.info(
        "週次パイプラインが完了",
        week_label=args.week_label,
        run_meta_path=str(run_meta_path),
        predictions_week_path=str(predictions_week_path),
        confirmed_week_path=str(confirmed_week_path),
        correction_summary_path=str(correction_summary_path),
        count_for_cg1=bool(args.count_for_cg1),
    )


if __name__ == "__main__":
    main()
