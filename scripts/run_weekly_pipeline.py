"""週次運用パイプラインを一括実行する."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.portfolio_simulator import (
    compute_metrics_by_bet_type,
    load_params_from_toml,
    simulate_window,
)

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


@dataclass(frozen=True)
class WeeklyRunArtifacts:
    variant_label: str
    config_path: Path
    run_name: str
    run_meta_path: Path
    predictions_week_path: Path
    confirmed_week_path: Path
    correction_summary_path: Path
    n_bets: int
    roi_proxy_corrected: float
    max_drawdown: float


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="週次運用パイプラインを一括実行する")
    parser.add_argument("--week-label", required=True, help="週識別子 (例: 2026w10)")
    parser.add_argument("--run-config-path", required=True, help="meta_model_runner 用設定 TOML")
    parser.add_argument(
        "--shadow-config-path",
        action="append",
        default=[],
        help=("A/B 比較用の shadow TOML。複数指定可。例: --shadow-config-path configs/backtest/meta_model_x.toml"),
    )
    parser.add_argument(
        "--confirmed-odds-source",
        default=None,
        help="確定オッズ CSV (race_id, horse_number, odds)。未指定時は DB 取得を試行する",
    )
    parser.add_argument("--cf-ref", type=float, default=1.0, help="補正係数の基準値 (デフォルト 1.0)")
    parser.add_argument("--warn-bet-size-scale", type=float, default=0.5, help="warn 時の推奨縮小率")
    parser.add_argument(
        "--auto-rollback-config-path",
        default=None,
        help="operation_recommendation=stop 時に自動切替するロールバック用 TOML",
    )
    parser.add_argument("--count-for-cg1", action="store_true", help="指定時のみ CG-1 累積へ加算する")
    parser.add_argument("--skip-comparison-report", action="store_true", help="指定時は週次比較レポート更新を行わない")
    parser.add_argument(
        "--portfolio-config-path",
        default="artifacts/portfolio_opt/best_portfolio_config.toml",
        help="券種別メトリクス算出に使用する PortfolioParams 設定 TOML",
    )
    parser.add_argument(
        "--skip-portfolio-audit",
        action="store_true",
        help="指定時は券種別ポートフォリオ監査をスキップする",
    )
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


def _assert_operation_not_stopped(*, weekly_summary_path: Path) -> None:
    """週次推奨アクションが stop の場合は例外を送出する."""
    if not weekly_summary_path.exists():
        msg = f"週次サマリが見つからない: {weekly_summary_path}"
        raise FileNotFoundError(msg)

    weekly_summary = json.loads(weekly_summary_path.read_text(encoding="utf-8"))
    operation = weekly_summary.get("operation_recommendation", {})
    if not isinstance(operation, dict):
        operation = {}

    action = str(operation.get("action", "continue"))
    reason = str(operation.get("reason", ""))
    rollback_status = str(weekly_summary.get("rollback_status", "unknown"))
    rollback_reason = str(weekly_summary.get("rollback_reason", ""))
    if action == "stop":
        logger.error(
            "運用推奨が stop のため週次パイプラインを停止",
            weekly_summary_path=str(weekly_summary_path),
            reason=reason,
            rollback_status=rollback_status,
            rollback_reason=rollback_reason,
        )
        msg = f"運用推奨が stop のため停止: reason={reason} rollback={rollback_status}:{rollback_reason}"
        raise RuntimeError(msg)


def _run_weekly_summary(
    *,
    week_label: str,
    run_meta_path: Path,
    correction_summary_path: Path,
    predictions_week_path: Path,
    cf_ref: float,
    warn_bet_size_scale: float,
    count_for_cg1: bool,
    metrics_by_bet_type_path: Path | None = None,
) -> Path:
    cmd = [
        "uv",
        "run",
        "task",
        "analysis:mvp-weekly-summary",
        "--",
        "--week-label",
        week_label,
        "--run-meta-path",
        str(run_meta_path),
        "--correction-summary-path",
        str(correction_summary_path),
        "--predictions-path",
        str(predictions_week_path),
        "--cf-ref",
        str(float(cf_ref)),
        "--warn-bet-size-scale",
        str(float(warn_bet_size_scale)),
    ]
    if count_for_cg1:
        cmd.append("--count-for-cg1")
    if metrics_by_bet_type_path is not None:
        cmd.extend(["--metrics-by-bet-type-path", str(metrics_by_bet_type_path)])
    _run_command(cmd)
    return Path("artifacts/monitoring/mvp_weekly") / f"{week_label}.json"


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


def _slugify_label(raw: str) -> str:
    normalized = re.sub(r"[^0-9A-Za-z]+", "_", raw).strip("_")
    return normalized.lower() or "variant"


def _extract_weekly_metrics(
    *, run_meta: dict[str, object], correction_summary: dict[str, object], cf_ref: float
) -> tuple[int, float, float]:
    best = run_meta.get("best_scenario", {})
    if not isinstance(best, dict):
        best = {}
    n_bets = int(best.get("n_bets", 0))
    max_drawdown = float(best.get("max_drawdown", 0.0))
    roi_proxy_corrected = float(run_meta.get("best_roi_proxy_corrected", 0.0))

    metrics_t30 = correction_summary.get("metrics_t30")
    if isinstance(metrics_t30, dict):
        if "n_bets" in metrics_t30:
            n_bets = int(metrics_t30["n_bets"])
        if "max_drawdown" in metrics_t30:
            max_drawdown = float(metrics_t30["max_drawdown"])
        if "roi" in metrics_t30:
            roi_proxy_corrected = float(metrics_t30["roi"]) * float(cf_ref)
            return n_bets, roi_proxy_corrected, max_drawdown

    if "roi_t30_overlap" in correction_summary:
        roi_proxy_corrected = float(correction_summary["roi_t30_overlap"]) * float(cf_ref)

    return n_bets, roi_proxy_corrected, max_drawdown


def _run_weekly_variant(
    *,
    week_label: str,
    run_config_path: Path,
    confirmed_odds_source: str | None,
    cf_ref: float,
    variant_label: str,
) -> WeeklyRunArtifacts:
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
    if variant_label == "primary":
        predictions_week_path = Path("artifacts/monitoring/mvp_weekly") / f"{week_label}_predictions_meta_week.csv"
    else:
        predictions_week_path = (
            Path("artifacts/monitoring/mvp_weekly") / f"{week_label}_predictions_meta_week_{variant_label}.csv"
        )
    _run_command(
        [
            "uv",
            "run",
            "task",
            "analysis:filter-weekly-predictions",
            "--",
            "--week-label",
            week_label,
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
    if variant_label == "primary":
        confirmed_week_path = Path("artifacts/correction_factor/weekly") / f"confirmed_source_{week_label}_auto.csv"
    else:
        confirmed_week_path = (
            Path("artifacts/correction_factor/weekly") / f"confirmed_source_{week_label}_auto_{variant_label}.csv"
        )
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
        + (["--base-confirmed-odds-source", confirmed_odds_source] if confirmed_odds_source else ["--fetch-from-db"])
    )

    # 4) correction factor
    if variant_label == "primary":
        correction_run_name = f"correction_factor_{week_label}_week_only"
    else:
        correction_run_name = f"correction_factor_{week_label}_week_only_{variant_label}"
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

    correction_summary = json.loads(correction_summary_path.read_text(encoding="utf-8"))
    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
    n_bets, roi_proxy_corrected, max_drawdown = _extract_weekly_metrics(
        run_meta=run_meta,
        correction_summary=correction_summary,
        cf_ref=cf_ref,
    )

    # 5) calibrate-band-slippage
    slippage_audit_path_str = correction_summary.get("slippage_band_audit_path")
    if slippage_audit_path_str and Path(slippage_audit_path_str).exists():
        suffix = "" if variant_label == "primary" else f"_{variant_label}"
        calibration_output = (
            Path("artifacts/correction_factor/weekly") / f"band_slippage_calibration_{week_label}{suffix}.json"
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
        logger.info(
            "帯域別スリッページキャリブレーション完了", output_path=str(calibration_output), variant=variant_label
        )
    else:
        logger.warning(
            "slippage_band_audit_path が見つからないためキャリブレーションをスキップ",
            audit_path=slippage_audit_path_str,
            variant=variant_label,
        )

    return WeeklyRunArtifacts(
        variant_label=variant_label,
        config_path=run_config_path,
        run_name=weekly_cfg.run_name,
        run_meta_path=run_meta_path,
        predictions_week_path=predictions_week_path,
        confirmed_week_path=confirmed_week_path,
        correction_summary_path=correction_summary_path,
        n_bets=n_bets,
        roi_proxy_corrected=roi_proxy_corrected,
        max_drawdown=max_drawdown,
    )


def _run_portfolio_audit(
    *,
    week_label: str,
    predictions_week_path: Path,
    portfolio_config_path: Path,
    variant_label: str = "primary",
) -> Path | None:
    """週次予測に対してポートフォリオシミュレーションを実行し、券種別メトリクスを生成する."""
    if not portfolio_config_path.exists():
        logger.warning("ポートフォリオ設定が見つからないため券種別監査をスキップ", path=str(portfolio_config_path))
        return None

    try:
        params = load_params_from_toml(portfolio_config_path)
    except Exception:
        logger.warning(
            "ポートフォリオ設定の読み込みに失敗したため券種別監査をスキップ",
            path=str(portfolio_config_path),
        )
        return None

    pred_df = pd.read_csv(predictions_week_path)
    if pred_df.empty:
        logger.warning("週次予測データが空のため券種別監査をスキップ")
        return None

    required_cols = {"race_id", "horse_number", "race_date", "pred_proba", "odds", "post_final_position"}
    missing = required_cols - set(pred_df.columns)
    if missing:
        logger.warning("予測CSVに必須列が不足しているため券種別監査をスキップ", missing=list(missing))
        return None

    result = simulate_window(f"{week_label}_portfolio_audit", pred_df, params)
    metrics_by_bet_type = compute_metrics_by_bet_type(result.tickets)

    output_dir = Path("artifacts/monitoring/mvp_weekly")
    output_dir.mkdir(parents=True, exist_ok=True)

    suffix = "" if variant_label == "primary" else f"_{variant_label}"
    metrics_path = output_dir / f"{week_label}{suffix}_metrics_by_bet_type.json"
    metrics_path.write_text(json.dumps(metrics_by_bet_type, ensure_ascii=False, indent=2), encoding="utf-8")

    if not result.tickets.empty:
        bets_path = output_dir / f"{week_label}{suffix}_portfolio_bets.csv"
        result.tickets.to_csv(bets_path, index=False)
        logger.info("券種別ベット明細を出力", path=str(bets_path), n_tickets=len(result.tickets))

    logger.info(
        "券種別メトリクスを出力",
        path=str(metrics_path),
        metrics_by_bet_type=metrics_by_bet_type,
        n_bets_total=result.metrics.n_bets,
        skip_rate=result.metrics.skip_rate,
    )
    return metrics_path


def _build_shadow_comparison_report(*, week_label: str, runs: list[WeeklyRunArtifacts]) -> tuple[Path, Path]:
    output_dir = Path("artifacts/monitoring/mvp_weekly/shadow_comparison")
    output_dir.mkdir(parents=True, exist_ok=True)
    out_csv = output_dir / f"{week_label}_shadow_comparison.csv"
    out_md = output_dir / f"{week_label}_shadow_comparison.md"

    base = runs[0]
    rows: list[dict[str, object]] = []
    for run in runs:
        rows.append(
            {
                "week_label": week_label,
                "variant_label": run.variant_label,
                "is_primary": run.variant_label == "primary",
                "run_name": run.run_name,
                "config_path": str(run.config_path),
                "n_bets": run.n_bets,
                "roi_proxy_corrected": run.roi_proxy_corrected,
                "max_drawdown": run.max_drawdown,
                "delta_n_bets_vs_primary": run.n_bets - base.n_bets,
                "delta_roi_proxy_corrected_vs_primary": run.roi_proxy_corrected - base.roi_proxy_corrected,
                "delta_max_drawdown_vs_primary": run.max_drawdown - base.max_drawdown,
                "run_meta_path": str(run.run_meta_path),
                "correction_summary_path": str(run.correction_summary_path),
            }
        )
    df = pd.DataFrame(rows).sort_values(["is_primary", "variant_label"], ascending=[False, True]).reset_index(drop=True)
    df.to_csv(out_csv, index=False)

    header = "| " + " | ".join(df.columns) + " |"
    sep = "| " + " | ".join(["---"] * len(df.columns)) + " |"
    body = ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    out_md.write_text("# Weekly Shadow Comparison\n\n" + "\n".join([header, sep, *body]) + "\n", encoding="utf-8")
    return out_csv, out_md


def main() -> None:
    args = _parse_args()
    run_config_path = Path(args.run_config_path)
    primary = _run_weekly_variant(
        week_label=args.week_label,
        run_config_path=run_config_path,
        confirmed_odds_source=args.confirmed_odds_source,
        cf_ref=float(args.cf_ref),
        variant_label="primary",
    )

    # 4.5) portfolio audit (券種別メトリクス)
    metrics_by_bet_type_path: Path | None = None
    if not args.skip_portfolio_audit:
        metrics_by_bet_type_path = _run_portfolio_audit(
            week_label=args.week_label,
            predictions_week_path=primary.predictions_week_path,
            portfolio_config_path=Path(args.portfolio_config_path),
        )

    # 5) weekly summary
    weekly_summary_path = _run_weekly_summary(
        week_label=args.week_label,
        run_meta_path=primary.run_meta_path,
        correction_summary_path=primary.correction_summary_path,
        predictions_week_path=primary.predictions_week_path,
        cf_ref=float(args.cf_ref),
        warn_bet_size_scale=float(args.warn_bet_size_scale),
        count_for_cg1=bool(args.count_for_cg1),
        metrics_by_bet_type_path=metrics_by_bet_type_path,
    )
    try:
        _assert_operation_not_stopped(weekly_summary_path=weekly_summary_path)
    except RuntimeError:
        rollback_config_path_str = args.auto_rollback_config_path
        if not rollback_config_path_str:
            raise
        rollback_config_path = Path(rollback_config_path_str)
        logger.warning("自動ロールバックを開始", config_path=str(rollback_config_path), week_label=args.week_label)
        rollback = _run_weekly_variant(
            week_label=args.week_label,
            run_config_path=rollback_config_path,
            confirmed_odds_source=args.confirmed_odds_source,
            cf_ref=float(args.cf_ref),
            variant_label="rollback_auto",
        )
        rollback_week_label = f"{args.week_label}-rollback-auto"
        rollback_weekly_summary_path = _run_weekly_summary(
            week_label=rollback_week_label,
            run_meta_path=rollback.run_meta_path,
            correction_summary_path=rollback.correction_summary_path,
            predictions_week_path=rollback.predictions_week_path,
            cf_ref=float(args.cf_ref),
            warn_bet_size_scale=float(args.warn_bet_size_scale),
            count_for_cg1=False,
        )
        _assert_operation_not_stopped(weekly_summary_path=rollback_weekly_summary_path)
        logger.info(
            "自動ロールバック実行を完了",
            rollback_week_label=rollback_week_label,
            rollback_run_meta_path=str(rollback.run_meta_path),
            rollback_correction_summary_path=str(rollback.correction_summary_path),
        )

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

    shadow_runs: list[WeeklyRunArtifacts] = []
    for shadow_path in [Path(x) for x in args.shadow_config_path]:
        label = f"shadow_{_slugify_label(shadow_path.stem)}"
        logger.info("shadow実行を開始", config_path=str(shadow_path), variant_label=label)
        shadow_runs.append(
            _run_weekly_variant(
                week_label=args.week_label,
                run_config_path=shadow_path,
                confirmed_odds_source=args.confirmed_odds_source,
                cf_ref=float(args.cf_ref),
                variant_label=label,
            )
        )

    shadow_report_csv: Path | None = None
    shadow_report_md: Path | None = None
    if shadow_runs:
        shadow_report_csv, shadow_report_md = _build_shadow_comparison_report(
            week_label=args.week_label,
            runs=[primary, *shadow_runs],
        )
        _run_command(
            [
                "uv",
                "run",
                "task",
                "analysis:build-shadow-weekly-comparison-report",
            ]
        )
        logger.info(
            "shadow比較レポートを出力",
            csv_path=str(shadow_report_csv),
            md_path=str(shadow_report_md),
            variants=len(shadow_runs) + 1,
        )

    logger.info(
        "週次パイプラインが完了",
        week_label=args.week_label,
        run_meta_path=str(primary.run_meta_path),
        predictions_week_path=str(primary.predictions_week_path),
        confirmed_week_path=str(primary.confirmed_week_path),
        correction_summary_path=str(primary.correction_summary_path),
        count_for_cg1=bool(args.count_for_cg1),
        shadow_report_csv=str(shadow_report_csv) if shadow_report_csv else "",
        shadow_report_md=str(shadow_report_md) if shadow_report_md else "",
    )


if __name__ == "__main__":
    main()
