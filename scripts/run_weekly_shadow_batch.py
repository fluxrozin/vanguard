"""複数 ISO 週の shadow 比較を、meta-model-run は variant ごとに1回だけで実行するバッチ."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pandas as pd
import structlog

logger = structlog.get_logger()

_SCRIPT_DIR = Path(__file__).resolve().parent
_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY = "VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH"


def _load_run_weekly_pipeline_module() -> ModuleType:
    """`run_weekly_pipeline.py` をパッケージ外から読み込み、内部ヘルパーを再利用する."""
    path = _SCRIPT_DIR / "run_weekly_pipeline.py"
    name = "vanguard_run_weekly_pipeline_batch_deps"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        msg = f"run_weekly_pipeline をロードできない: {path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def expand_iso_week_labels(*, iso_year: int, week_from: int, week_to: int) -> list[str]:
    """`2026w01` 形式の週ラベル一覧を生成する."""
    if week_from < 1 or week_to < 1 or week_from > 53 or week_to > 53:
        msg = f"週番号は 1〜53 の範囲とする: from={week_from} to={week_to}"
        raise ValueError(msg)
    if week_from > week_to:
        msg = f"week_from <= week_to とする: {week_from} > {week_to}"
        raise ValueError(msg)
    return [f"{iso_year}w{w:02d}" for w in range(week_from, week_to + 1)]


def _parse_week_labels(args: argparse.Namespace) -> list[str]:
    if args.week_labels:
        return [x.strip() for x in str(args.week_labels).split(",") if x.strip()]
    iso_year = int(args.iso_year)
    return expand_iso_week_labels(iso_year=iso_year, week_from=int(args.week_from), week_to=int(args.week_to))


def _ensure_meta_artifacts(
    *,
    run_config_path: Path,
    refresh: bool,
    pipeline: ModuleType,
) -> tuple[Path, Path]:
    """最新の `run_meta.json` と `predictions_meta.csv` のパスを返す."""
    weekly_cfg = pipeline._load_meta_runner_config(run_config_path)
    root = Path("artifacts/meta_model") / weekly_cfg.run_name
    if refresh:
        pipeline._run_command(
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
    run_dir = pipeline._latest_run_dir(root)
    run_meta_path = run_dir / "run_meta.json"
    predictions_meta_path = run_dir / "predictions_meta.csv"
    if not predictions_meta_path.exists():
        msg = f"predictions_meta.csv が存在しない: {predictions_meta_path}"
        raise FileNotFoundError(msg)
    return run_meta_path, predictions_meta_path


def _assert_batch_week_coverage(
    *,
    week_labels: list[str],
    run_config_path: Path,
    shadow_paths: list[Path],
    pipeline: ModuleType,
) -> None:
    """全 variant について、対象週が run config の期間・入力データに含まれることを事前検証する."""
    for week_label in week_labels:
        pipeline._assert_week_data_exists_for_config(
            week_label=week_label,
            run_config_path=run_config_path,
        )
        for shadow_path in shadow_paths:
            pipeline._assert_week_data_exists_for_config(
                week_label=week_label,
                run_config_path=shadow_path,
            )


_ZERO_BET_CORRECTION_MSG = "BETが0件であるため補正係数を推定できない"


def _write_zero_bet_correction_stub(*, week_label: str, variant_label: str) -> Path:
    """週内 BET が0件のとき、`metrics_t30` ベースで週次メトリクス抽出と整合するスタブを書く."""
    out_dir = Path("artifacts/monitoring/mvp_weekly/stubs") / "correction_summaries"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{week_label}_{variant_label}_summary.json"
    payload = {
        "metrics_t30": {
            "n_bets": 0,
            "n_hits": 0,
            "roi": 0.0,
            "max_drawdown": 0.0,
        },
        "stub_reason": "zero_bets_in_week",
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.warning(
        "週内 BET が0件のため補正係数推定をスキップしスタブを使用",
        week_label=week_label,
        variant_label=variant_label,
        path=str(out_path),
    )
    return out_path


def _run_estimate_correction_or_stub(
    *,
    week_label: str,
    variant_label: str,
    correction_run_name: str,
    cmd: list[str],
    pipeline: ModuleType,
) -> Path:
    """`estimate-correction` を実行する。週内 BET 0 件ならスタブ summary のパスを返す."""
    logger.info("コマンド実行", command=" ".join(cmd))
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode == 0:
        if result.stdout:
            logger.info("コマンド出力", stdout=result.stdout.strip())
        return pipeline._latest_run_dir(Path("artifacts/correction_factor") / correction_run_name) / "summary.json"
    combined = f"{result.stdout or ''}\n{result.stderr or ''}"
    if _ZERO_BET_CORRECTION_MSG in combined:
        return _write_zero_bet_correction_stub(week_label=week_label, variant_label=variant_label)
    logger.error("コマンド失敗", stdout=result.stdout, stderr=result.stderr, returncode=result.returncode)
    msg = f"コマンド失敗: {' '.join(cmd)}"
    raise RuntimeError(msg)


def _run_weekly_slice(
    *,
    week_label: str,
    run_config_path: Path,
    predictions_meta_path: Path,
    run_meta_path: Path,
    confirmed_odds_source: str | None,
    cf_ref: float,
    variant_label: str,
    pipeline: ModuleType,
) -> Any:
    """単一週・単一 variant のフィルタ → 確定オッズ → 補正係数まで実行し `WeeklyRunArtifacts` を返す."""
    weekly_cfg = pipeline._load_meta_runner_config(run_config_path)
    if variant_label == "primary":
        predictions_week_path = Path("artifacts/monitoring/mvp_weekly") / f"{week_label}_predictions_meta_week.csv"
    else:
        predictions_week_path = (
            Path("artifacts/monitoring/mvp_weekly") / f"{week_label}_predictions_meta_week_{variant_label}.csv"
        )
    pipeline._run_command(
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
    if variant_label == "primary":
        confirmed_week_path = Path("artifacts/correction_factor/weekly") / f"confirmed_source_{week_label}_auto.csv"
    else:
        confirmed_week_path = (
            Path("artifacts/correction_factor/weekly") / f"confirmed_source_{week_label}_auto_{variant_label}.csv"
        )
    pipeline._run_command(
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
    if variant_label == "primary":
        correction_run_name = f"correction_factor_{week_label}_week_only"
    else:
        correction_run_name = f"correction_factor_{week_label}_week_only_{variant_label}"
    est_cmd = [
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
    correction_summary_path = _run_estimate_correction_or_stub(
        week_label=week_label,
        variant_label=variant_label,
        correction_run_name=correction_run_name,
        cmd=est_cmd,
        pipeline=pipeline,
    )
    correction_summary = json.loads(correction_summary_path.read_text(encoding="utf-8"))
    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
    n_bets, roi_proxy_corrected, max_drawdown = pipeline._extract_weekly_metrics(
        run_meta=run_meta,
        correction_summary=correction_summary,
        cf_ref=float(cf_ref),
    )
    return pipeline.WeeklyRunArtifacts(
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


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "meta-model-run を variant ごとに1回だけ実行し(または既存成果物を再利用し)、"
            "複数 ISO 週について週次フィルタ・補正・shadow 比較レポートを生成する。"
        )
    )
    parser.add_argument("--run-config-path", required=True, type=Path, help="primary 用 meta_model_runner TOML")
    parser.add_argument(
        "--shadow-config-path",
        action="append",
        default=[],
        help="shadow 用 TOML。複数指定可",
    )
    parser.add_argument(
        "--confirmed-odds-source",
        default=None,
        help="確定オッズ CSV。未指定時は build-confirmed が DB 取得を試行する",
    )
    parser.add_argument("--cf-ref", type=float, default=1.0, help="補正係数の基準値")
    parser.add_argument(
        "--refresh-meta",
        action="store_true",
        help="各 variant で meta-model-run を必ず実行する(未指定時は既存の最新 run ディレクトリを再利用)",
    )
    parser.add_argument(
        "--week-labels",
        default=None,
        help="カンマ区切りの週ラベル(例: 2026w01,2026w02)。指定時は iso-year 範囲より優先",
    )
    parser.add_argument("--iso-year", type=int, default=2026, help="--week-labels 未指定時の ISO 年(既定 2026)")
    parser.add_argument(
        "--week-from",
        type=int,
        default=6,
        help=(
            "週範囲の開始(既定 6。長期メタの predictions_meta がカバーする先頭 ISO 週に合わせる。"
            "2026 年次の標準監査は 2026w06〜w14 とする"
        ),
    )
    parser.add_argument(
        "--week-to",
        type=int,
        default=14,
        help="週範囲の終了(既定 14。2026 年次の w04〜w14 監査に合わせる)",
    )
    parser.add_argument(
        "--comparison-output-dir",
        type=Path,
        default=None,
        help=(
            "週次 shadow 比較 CSV/MD と集約 summary の出力先ディレクトリ。"
            "未指定時は artifacts/monitoring/mvp_weekly/shadow_comparison (既存週と混在しうる)"
        ),
    )
    parser.add_argument(
        "--skip-aggregate-report",
        action="store_true",
        help="最後の build-shadow-weekly-comparison-report をスキップする",
    )
    parser.add_argument(
        "--runtime-correction-profile-path",
        default="",
        help=(
            "UI runtime 補正プロファイル TOML のパス。指定時は "
            f"{_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY} へ設定して実行する。"
        ),
    )
    parser.add_argument(
        "--run-weekly-summary",
        action="store_true",
        help="各週の primary 実行後に weekly summary を更新する",
    )
    parser.add_argument(
        "--warn-bet-size-scale",
        type=float,
        default=0.5,
        help="weekly summary 実行時の warn 縮小率",
    )
    parser.add_argument(
        "--count-for-cg1",
        action="store_true",
        help="weekly summary 実行時に CG-1 累積へ加算する",
    )
    parser.add_argument(
        "--assert-operation-not-stopped",
        action="store_true",
        help="weekly summary 実行時に operation_recommendation=stop をエラー扱いにする",
    )
    parser.add_argument(
        "--require-operation-approval",
        action="store_true",
        help="weekly summary 実行時に shrink/stop の承認トークンを必須化する",
    )
    parser.add_argument(
        "--approval-actions",
        default="shrink,stop",
        help="承認対象 action のカンマ区切り(既定: shrink,stop)",
    )
    parser.add_argument(
        "--approval-token",
        default="",
        help="承認トークン。環境変数 VANGUARD_OPERATION_APPROVAL_TOKEN と一致時のみ承認する",
    )
    parser.add_argument(
        "--run-operation-healthcheck",
        action="store_true",
        help="weekly summary 実行後に check-weekly-operation-status を実行する",
    )
    parser.add_argument(
        "--allow-healthcheck-failure",
        action="store_true",
        help="operation healthcheck の失敗を許容する",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    runtime_profile_raw = str(args.runtime_correction_profile_path).strip()
    if runtime_profile_raw:
        os.environ[_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY] = runtime_profile_raw
    shadow_paths = [Path(p) for p in args.shadow_config_path]
    if not shadow_paths:
        msg = "--shadow-config-path を1つ以上指定すること"
        raise SystemExit(msg)
    week_labels = _parse_week_labels(args)
    pipeline = _load_run_weekly_pipeline_module()
    comparison_dir = (
        args.comparison_output_dir.resolve()
        if args.comparison_output_dir is not None
        else Path("artifacts/monitoring/mvp_weekly/shadow_comparison")
    )

    logger.info(
        "週次 shadow バッチを開始",
        n_weeks=len(week_labels),
        weeks=week_labels,
        refresh_meta=bool(args.refresh_meta),
        primary=str(args.run_config_path),
        shadows=[str(p) for p in shadow_paths],
        comparison_dir=str(comparison_dir),
        runtime_correction_profile_path=runtime_profile_raw,
    )

    _assert_batch_week_coverage(
        week_labels=week_labels,
        run_config_path=args.run_config_path,
        shadow_paths=shadow_paths,
        pipeline=pipeline,
    )

    primary_run_meta, primary_predictions = _ensure_meta_artifacts(
        run_config_path=args.run_config_path,
        refresh=bool(args.refresh_meta),
        pipeline=pipeline,
    )
    shadow_meta: list[tuple[Path, Path, Path]] = []
    for shadow_cfg in shadow_paths:
        rm, pm = _ensure_meta_artifacts(
            run_config_path=shadow_cfg,
            refresh=bool(args.refresh_meta),
            pipeline=pipeline,
        )
        shadow_meta.append((shadow_cfg, rm, pm))

    for week_label in week_labels:
        primary_art = _run_weekly_slice(
            week_label=week_label,
            run_config_path=args.run_config_path,
            predictions_meta_path=primary_predictions,
            run_meta_path=primary_run_meta,
            confirmed_odds_source=args.confirmed_odds_source,
            cf_ref=float(args.cf_ref),
            variant_label="primary",
            pipeline=pipeline,
        )
        if bool(args.run_weekly_summary):
            weekly_summary_path = pipeline._run_weekly_summary(
                week_label=week_label,
                run_meta_path=primary_art.run_meta_path,
                correction_summary_path=primary_art.correction_summary_path,
                predictions_week_path=primary_art.predictions_week_path,
                cf_ref=float(args.cf_ref),
                warn_bet_size_scale=float(args.warn_bet_size_scale),
                count_for_cg1=bool(args.count_for_cg1),
            )
            if bool(args.assert_operation_not_stopped):
                pipeline._assert_operation_not_stopped(weekly_summary_path=weekly_summary_path)
            approval_actions = tuple(x.strip() for x in str(args.approval_actions).split(",") if x.strip())
            approval_result = pipeline._evaluate_operation_approval(
                weekly_summary_path=weekly_summary_path,
                approval_actions=approval_actions,
                approval_token=str(args.approval_token),
            )
            pipeline._write_operation_approval_audit(
                week_label=week_label,
                approval_result=approval_result,
            )
            if bool(args.require_operation_approval) and not bool(approval_result.get("approved", False)):
                msg = (
                    "operation_recommendation の承認に失敗したため停止: "
                    f"week={week_label} action={approval_result.get('action')} "
                    f"reason={approval_result.get('decision_reason')}"
                )
                raise RuntimeError(msg)
            if bool(args.run_operation_healthcheck):
                healthcheck_cmd = [
                    "uv",
                    "run",
                    "task",
                    "analysis:check-weekly-operation-status",
                    "--",
                    "--progress-path",
                    "artifacts/monitoring/mvp_weekly/progress.json",
                    "--week-label",
                    week_label,
                    "--output-json",
                    f"artifacts/monitoring/mvp_weekly/{week_label}_operation_healthcheck.json",
                ]
                if bool(args.allow_healthcheck_failure):
                    result = subprocess.run(healthcheck_cmd, check=False, text=True, capture_output=True)
                    if result.returncode != 0:
                        logger.warning(
                            "operation healthcheck に失敗したが許容設定のため継続",
                            week_label=week_label,
                            returncode=result.returncode,
                            stdout=(result.stdout or "").strip(),
                            stderr=(result.stderr or "").strip(),
                        )
                else:
                    pipeline._run_command(healthcheck_cmd)
        shadow_arts: list[Any] = []
        for shadow_cfg, run_meta_path, predictions_meta_path in shadow_meta:
            label = f"shadow_{pipeline._slugify_label(shadow_cfg.stem)}"
            shadow_arts.append(
                _run_weekly_slice(
                    week_label=week_label,
                    run_config_path=shadow_cfg,
                    predictions_meta_path=predictions_meta_path,
                    run_meta_path=run_meta_path,
                    confirmed_odds_source=args.confirmed_odds_source,
                    cf_ref=float(args.cf_ref),
                    variant_label=label,
                    pipeline=pipeline,
                )
            )
        pipeline._build_shadow_comparison_report(
            week_label=week_label,
            runs=[primary_art, *shadow_arts],
            output_dir=comparison_dir,
        )
        logger.info("週次 shadow 比較を出力", week_label=week_label, variants=1 + len(shadow_arts))

    if not args.skip_aggregate_report:
        summary_csv = comparison_dir / "summary.csv"
        summary_md = comparison_dir / "summary.md"
        detail_csv = comparison_dir / "detail_all_weeks.csv"
        pipeline._run_command(
            [
                "uv",
                "run",
                "task",
                "analysis:build-shadow-weekly-comparison-report",
                "--",
                "--input-dir",
                str(comparison_dir),
                "--output-summary-csv-path",
                str(summary_csv),
                "--output-summary-md-path",
                str(summary_md),
                "--output-detail-csv-path",
                str(detail_csv),
            ]
        )
    logger.info(
        "週次 shadow バッチが完了",
        n_weeks=len(week_labels),
        aggregate=not bool(args.skip_aggregate_report),
    )


if __name__ == "__main__":
    main()
