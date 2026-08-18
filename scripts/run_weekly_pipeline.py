"""週次運用パイプラインを一括実行する."""

from __future__ import annotations

import argparse
import json
import numbers
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import cast

import pandas as pd
import structlog

from vanguard.analysis.auto_halt import (
    build_auto_halt_history_from_bet_rows,
    build_auto_halt_precheck_audit,
    load_auto_halt_history_from_mvp_weekly,
)
from vanguard.analysis.performance_dashboard_builder import refresh_performance_dashboard_json
from vanguard.analysis.portfolio_simulator import (
    compute_metrics_by_bet_type,
    load_params_from_toml,
    simulate_window,
)

logger = structlog.get_logger()

_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY = "VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH"
_OPERATION_APPROVAL_TOKEN_ENV_KEY = "VANGUARD_OPERATION_APPROVAL_TOKEN"

_BET_TYPES: tuple[str, ...] = (
    "win",
    "show",
    "wide",
    "frame_quinella",
    "quinella",
    "exacta",
    "trio",
    "trifecta",
)
_BET_TYPE_METRIC_KEYS: tuple[str, ...] = (
    "n_bets",
    "n_hits",
    "hit_rate",
    "total_bet",
    "total_return",
    "total_profit",
    "roi",
)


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


def _load_json_dict(path: Path) -> dict[str, object]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        msg = f"JSON が object 形式ではない: {path}"
        raise ValueError(msg)
    return data


def _write_json_dict(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _as_str_object_dict(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    return {str(k): v for k, v in value.items()}


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, numbers.Real):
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
    if isinstance(value, numbers.Integral):
        return int(value)
    if isinstance(value, numbers.Real):
        return int(float(value))
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default
    return default


def _normalize_prediction_keys(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "race_id" in out.columns:
        out["race_id"] = out["race_id"].astype(str)
    if "horse_number" in out.columns:
        out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    return out


def _prepare_predictions_for_bet_type_processing(predictions_week_path: Path) -> pd.DataFrame:
    pred_df = pd.read_csv(predictions_week_path)
    if pred_df.empty:
        return pred_df

    out = pred_df.copy()
    if "odds" not in out.columns:
        if "odds_confirmed" in out.columns:
            out["odds"] = pd.to_numeric(out["odds_confirmed"], errors="coerce")
        elif "odds_t30" in out.columns:
            out["odds"] = pd.to_numeric(out["odds_t30"], errors="coerce")

    needs_post_position = "post_final_position" not in out.columns or out["post_final_position"].isna().any()
    needs_odds = "odds" not in out.columns or pd.to_numeric(out["odds"], errors="coerce").isna().any()
    should_enrich_from_db = needs_post_position or needs_odds
    if should_enrich_from_db:
        if "race_date" not in out.columns:
            logger.warning("race_date 列がないため DB 補完をスキップ")
        else:
            race_day = pd.to_datetime(out["race_date"], errors="coerce").dt.date
            valid_days = race_day.dropna()
            if len(valid_days) > 0:
                from vanguard.analysis.data_loader import load_race_entries

                start_date = valid_days.min().isoformat()
                end_date = valid_days.max().isoformat()
                db_df = load_race_entries(start_date=start_date, end_date=end_date, statement_timeout_ms=120000)
                if not db_df.empty:
                    supplement = db_df[
                        [
                            "race_id",
                            "horse_number",
                            "odds",
                            "post_final_position",
                            "popularity",
                            "grade_cd",
                            "bracket_number",
                        ]
                    ].rename(
                        columns={
                            "odds": "odds_actual",
                            "post_final_position": "post_final_position_actual",
                            "popularity": "popularity_actual",
                            "grade_cd": "grade_cd_actual",
                            "bracket_number": "bracket_number_actual",
                        }
                    )
                    out = _normalize_prediction_keys(out)
                    supplement = _normalize_prediction_keys(supplement)
                    out = out.merge(supplement, on=["race_id", "horse_number"], how="left")

                    odds_actual = pd.to_numeric(out.get("odds_actual"), errors="coerce")
                    if "odds" in out.columns:
                        out["odds"] = pd.to_numeric(out["odds"], errors="coerce").fillna(odds_actual)
                    else:
                        out["odds"] = odds_actual

                    pos_actual = pd.to_numeric(out.get("post_final_position_actual"), errors="coerce")
                    if "post_final_position" in out.columns:
                        out["post_final_position"] = pd.to_numeric(out["post_final_position"], errors="coerce").fillna(
                            pos_actual
                        )
                    else:
                        out["post_final_position"] = pos_actual

                    if "popularity" not in out.columns:
                        out["popularity"] = pd.to_numeric(out.get("popularity_actual"), errors="coerce")
                    if "grade_cd" not in out.columns:
                        out["grade_cd"] = out.get("grade_cd_actual")

                    bn_actual = pd.to_numeric(out.get("bracket_number_actual"), errors="coerce")
                    if "bracket_number" in out.columns:
                        out["bracket_number"] = pd.to_numeric(out["bracket_number"], errors="coerce").fillna(bn_actual)
                    else:
                        out["bracket_number"] = bn_actual

    # 最後の保険として、target_win があれば 1着 / 非1着の疑似順位を補完する
    if "post_final_position" not in out.columns:
        out["post_final_position"] = pd.Series(pd.NA, index=out.index, dtype="float64")
    if "target_win" in out.columns:
        target_win = pd.to_numeric(out["target_win"], errors="coerce").fillna(0.0)
        fallback_pos = pd.Series(99.0, index=out.index)
        fallback_pos[target_win >= 1.0] = 1.0
        out["post_final_position"] = pd.to_numeric(out["post_final_position"], errors="coerce").fillna(fallback_pos)

    if "odds" in out.columns:
        out["odds"] = pd.to_numeric(out["odds"], errors="coerce")
    if "post_final_position" in out.columns:
        out["post_final_position"] = pd.to_numeric(out["post_final_position"], errors="coerce")

    logger.info(
        "券種別処理向け予測データ補完を完了",
        predictions_path=str(predictions_week_path),
        rows=len(out),
        odds_missing=int(out["odds"].isna().sum()) if "odds" in out.columns else len(out),
        post_final_position_missing=(
            int(out["post_final_position"].isna().sum()) if "post_final_position" in out.columns else len(out)
        ),
    )
    return out


def _normalize_metrics_by_bet_type(raw_metrics: dict[str, object]) -> dict[str, dict[str, float | int]]:
    normalized: dict[str, dict[str, float | int]] = {}
    for bet_type in _BET_TYPES:
        value = raw_metrics.get(bet_type, {})
        metric = _as_str_object_dict(value)
        metric_out: dict[str, float | int] = {}
        for key in _BET_TYPE_METRIC_KEYS:
            raw = metric.get(key, 0)
            if key in {"n_bets", "n_hits", "total_bet", "total_return", "total_profit"}:
                metric_out[key] = _to_int(raw)
            else:
                metric_out[key] = _to_float(raw)
        normalized[bet_type] = metric_out
    return normalized


def _sync_metrics_by_bet_type_into_run_meta(*, run_meta_path: Path, metrics_by_bet_type_path: Path) -> None:
    """run_meta.json へ券種別共通指標を同期する."""
    if not run_meta_path.exists() or not metrics_by_bet_type_path.exists():
        logger.warning(
            "run_meta への券種別指標同期をスキップ",
            run_meta_path=str(run_meta_path),
            metrics_by_bet_type_path=str(metrics_by_bet_type_path),
        )
        return
    run_meta = _load_json_dict(run_meta_path)
    metrics_raw = _load_json_dict(metrics_by_bet_type_path)
    metrics_normalized = _normalize_metrics_by_bet_type(metrics_raw)
    run_meta["metrics_by_bet_type"] = metrics_normalized
    run_meta["metrics_by_bet_type_source_path"] = str(metrics_by_bet_type_path)
    run_meta["metrics_by_bet_type_updated_at"] = datetime.now(UTC).isoformat()
    _write_json_dict(run_meta_path, run_meta)
    logger.info("run_meta へ券種別共通指標を同期", run_meta_path=str(run_meta_path))


def _infer_stage2_ab_target(*, variant_label: str, config_path: Path) -> str | None:
    haystack = f"{variant_label} {config_path.stem} {config_path.name}".lower()
    if "domain_guard" in haystack:
        return "domain_guard"
    if "burden_ratio" in haystack or "burden" in haystack:
        return "burden_ratio"
    return None


def _classify_weekly_ab_status(*, delta_roi: float, delta_n_bets: int, delta_max_drawdown: float) -> str:
    if delta_roi >= 0.0 and delta_n_bets >= 0 and delta_max_drawdown >= 0.0:
        return "adopt_candidate"
    if delta_roi < 0.0 and delta_n_bets < 0:
        return "reject_candidate"
    return "revalidate"


def _build_stage2_feature_ab_decision(
    *,
    week_label: str,
    runs: list[WeeklyRunArtifacts],
    summary_csv_path: Path | None = None,
) -> Path | None:
    """Stage2 特徴量 A/B 判定を週次アーティファクトとして出力する."""
    if len(runs) < 2:
        return None
    primary = runs[0]
    targets: dict[str, dict[str, object]] = {}
    for run in runs[1:]:
        target = _infer_stage2_ab_target(variant_label=run.variant_label, config_path=run.config_path)
        if target is None:
            continue
        delta_roi = float(run.roi_proxy_corrected - primary.roi_proxy_corrected)
        delta_n_bets = int(run.n_bets - primary.n_bets)
        delta_max_dd = float(run.max_drawdown - primary.max_drawdown)
        weekly_status = _classify_weekly_ab_status(
            delta_roi=delta_roi,
            delta_n_bets=delta_n_bets,
            delta_max_drawdown=delta_max_dd,
        )
        existing = targets.get(target)
        existing_delta = _to_float(existing.get("weekly_delta_roi_proxy_corrected_vs_primary")) if existing else None
        if existing_delta is None or delta_roi > existing_delta:
            targets[target] = {
                "target_feature": target,
                "variant_label": run.variant_label,
                "config_path": str(run.config_path),
                "weekly_status": weekly_status,
                "weekly_delta_roi_proxy_corrected_vs_primary": delta_roi,
                "weekly_delta_n_bets_vs_primary": delta_n_bets,
                "weekly_delta_max_drawdown_vs_primary": delta_max_dd,
                "cumulative_status": "pending",
                "cumulative_weeks_observed": 0,
            }

    if not targets:
        return None

    if summary_csv_path is not None and summary_csv_path.exists():
        summary_df = pd.read_csv(summary_csv_path)
        for _target, payload in targets.items():
            if "variant_label" not in summary_df.columns or "decision" not in summary_df.columns:
                continue
            variant_mask = summary_df["variant_label"].astype(str) == str(payload["variant_label"])
            if not bool(variant_mask.any()):
                continue
            row = summary_df.loc[variant_mask].sort_values("weeks_observed", ascending=False).iloc[0]
            decision = str(row.get("decision", "保留(週数不足)"))
            weeks_observed = _to_int(row.get("weeks_observed", 0))
            if decision == "候補(維持可)":
                cumulative_status = "adopt_candidate"
            elif decision == "候補(不利)":
                cumulative_status = "reject_candidate"
            else:
                cumulative_status = "pending"
            payload["cumulative_status"] = cumulative_status
            payload["cumulative_weeks_observed"] = weeks_observed

    for payload in targets.values():
        cumulative_status = str(payload["cumulative_status"])
        weekly_status = str(payload["weekly_status"])
        payload["final_status"] = cumulative_status if cumulative_status != "pending" else weekly_status

    decision = {
        "week_label": week_label,
        "generated_at": datetime.now(UTC).isoformat(),
        "targets": targets,
    }
    output_dir = Path("artifacts/monitoring/mvp_weekly")
    output_dir.mkdir(parents=True, exist_ok=True)
    latest_path = output_dir / "stage2_feature_ab_decision.json"
    weekly_path = output_dir / f"{week_label}_stage2_feature_ab_decision.json"
    _write_json_dict(latest_path, cast(dict[str, object], decision))
    _write_json_dict(weekly_path, cast(dict[str, object], decision))
    logger.info(
        "Stage2特徴量A/B判定を出力",
        latest_path=str(latest_path),
        weekly_path=str(weekly_path),
        targets=list(targets.keys()),
    )
    return latest_path


def _append_stage2_feature_ab_decision_to_weekly_outputs(
    *,
    week_label: str,
    decision_path: Path,
    weekly_summary_path: Path,
    progress_path: Path,
) -> None:
    if not decision_path.exists():
        return
    decision = _load_json_dict(decision_path)
    decision_targets = _as_str_object_dict(decision.get("targets", {}))
    if weekly_summary_path.exists():
        weekly = _load_json_dict(weekly_summary_path)
        weekly["stage2_feature_ab_decision"] = decision_targets
        weekly["stage2_feature_ab_decision_path"] = str(decision_path)
        _write_json_dict(weekly_summary_path, weekly)
    if progress_path.exists():
        progress = _load_json_dict(progress_path)
        entries_raw = progress.get("entries", [])
        entries: list[dict[str, object]] = []
        if isinstance(entries_raw, list):
            for entry in entries_raw:
                normalized = _as_str_object_dict(entry)
                if not normalized:
                    continue
                if str(normalized.get("week_label", "")) == week_label:
                    normalized["stage2_feature_ab_decision"] = decision_targets
                    normalized["stage2_feature_ab_decision_path"] = str(decision_path)
                entries.append(normalized)
            progress["entries"] = entries
        progress["latest_stage2_feature_ab_decision"] = decision_targets
        progress["latest_stage2_feature_ab_decision_path"] = str(decision_path)
        _write_json_dict(progress_path, progress)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="週次運用パイプラインを一括実行する")
    parser.add_argument("--week-label", required=True, help="週識別子 (例: 2026w10)")
    parser.add_argument(
        "--run-config-path",
        default="",
        help="meta_model_runner 用設定 TOML(週次パイプライン全体で必須。--portfolio-audit-only 時は不要)",
    )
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
    parser.add_argument(
        "--portfolio-audit-only",
        action="store_true",
        help=(
            "メタ学習・補正・週次サマリ・shadow をスキップし、"
            "券種別ポートフォリオ監査(simulate_window + metrics_by_bet_type)のみ実行する"
        ),
    )
    parser.add_argument(
        "--refresh-weekly-stage1-only",
        action="store_true",
        help=(
            "既存 primary meta Run に deploy 再スコアを適用し、"
            "filter 以降の週次成果物(補正・監査・mvp_weekly)を再生成する"
        ),
    )
    parser.add_argument(
        "--run-meta-path",
        default="",
        help=(
            "--portfolio-audit-only / --refresh-weekly-stage1-only 時は必須。"
            "race_decision 出力先 run_meta.json (metrics 同期の対象)"
        ),
    )
    parser.add_argument(
        "--predictions-week-path",
        default="",
        help=(
            "--portfolio-audit-only 時の週次予測 CSV。"
            "省略時は artifacts/monitoring/mvp_weekly/<week-label>_predictions_meta_week.csv"
        ),
    )
    parser.add_argument(
        "--no-sync-run-meta",
        action="store_true",
        help="--portfolio-audit-only 時に run_meta.json への metrics_by_bet_type 同期を行わない",
    )
    parser.add_argument(
        "--variant-label",
        default="primary",
        help=(
            "--portfolio-audit-only 時の出力サフィックス。"
            "primary 以外では <week>_<variant>_metrics_by_bet_type.json を出力"
        ),
    )
    parser.add_argument(
        "--continue-on-primary-stop",
        action="store_true",
        help=(
            "primary の operation_recommendation が stop のときでも中断せず、"
            "週次比較レポート(未スキップ時)と shadow 実行を続行する(A/B 監査用)"
        ),
    )
    parser.add_argument(
        "--single-race-selector-mode",
        default="",
        choices=["", "greedy", "milp"],
        help="single_race_opt 段階導入時に週次サマリへ記録する selector mode。",
    )
    parser.add_argument(
        "--dynamic-blend-selection-path",
        default="",
        help="P3-6 可変重み選定 JSON パス。指定時はその内容を週次サマリへ記録する。",
    )
    parser.add_argument(
        "--dynamic-blend-report-path",
        default="",
        help="P3-6 可変重みレポート JSON。指定時は selector script を実行して選定 JSON を生成する。",
    )
    parser.add_argument(
        "--dynamic-blend-selector-script",
        default="scripts/select_p3_6_dynamic_blend_weight.py",
        help="P3-6 可変重み選定スクリプトのパス。",
    )
    parser.add_argument("--dynamic-blend-roi-delta-min", type=float, default=-0.02, help="可変重み選定の ROI 差分下限")
    parser.add_argument(
        "--dynamic-blend-n-bets-ratio-min",
        type=float,
        default=0.9,
        help="可変重み選定の件数比下限",
    )
    parser.add_argument("--dynamic-blend-p10-delta-min", type=float, default=-0.02, help="可変重み選定の p10 差分下限")
    parser.add_argument(
        "--dynamic-blend-max-drawdown-delta-min",
        type=float,
        default=-0.03,
        help="可変重み選定の DD 差分下限",
    )
    parser.add_argument(
        "--runtime-correction-profile-path",
        default="",
        help=(
            "UI runtime 補正プロファイル TOML のパス。指定時は "
            f"{_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY} へ設定し、週次監査へ記録する。"
        ),
    )
    parser.add_argument(
        "--require-operation-approval",
        action="store_true",
        help="指定時は operation_recommendation が対象 action の場合に承認トークンを必須化する",
    )
    parser.add_argument(
        "--approval-actions",
        default="shrink,stop",
        help="承認対象 action のカンマ区切り(既定: shrink,stop)",
    )
    parser.add_argument(
        "--approval-token",
        default="",
        help=(f"承認トークン。環境変数 {_OPERATION_APPROVAL_TOKEN_ENV_KEY} と一致した場合のみ承認成立とする。"),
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
) -> Path:
    """`estimate-correction` を実行する。週内 BET 0 件ならスタブ summary のパスを返す."""
    logger.info("コマンド実行", command=" ".join(cmd))
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode == 0:
        if result.stdout:
            logger.info("コマンド出力", stdout=result.stdout.strip())
        return _latest_run_dir(Path("artifacts/correction_factor") / correction_run_name) / "summary.json"
    combined = f"{result.stdout or ''}\n{result.stderr or ''}"
    if _ZERO_BET_CORRECTION_MSG in combined:
        return _write_zero_bet_correction_stub(week_label=week_label, variant_label=variant_label)
    logger.error("コマンド失敗", stdout=result.stdout, stderr=result.stderr, returncode=result.returncode)
    msg = f"コマンド失敗: {' '.join(cmd)}"
    raise RuntimeError(msg)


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


def _resolve_operation_action(*, weekly_summary_path: Path) -> str:
    """週次サマリから operation action を返す."""
    if not weekly_summary_path.exists():
        msg = f"週次サマリが見つからない: {weekly_summary_path}"
        raise FileNotFoundError(msg)
    weekly_summary = _load_json_dict(weekly_summary_path)
    operation = _as_str_object_dict(weekly_summary.get("operation_recommendation", {}))
    return str(operation.get("action", "continue")).strip().lower()


def _evaluate_operation_approval(
    *,
    weekly_summary_path: Path,
    approval_actions: tuple[str, ...],
    approval_token: str,
) -> dict[str, object]:
    """operation action に応じた承認要否と承認成否を判定する."""
    action = _resolve_operation_action(weekly_summary_path=weekly_summary_path)
    normalized_actions = tuple(x.strip().lower() for x in approval_actions if x.strip())
    requires_approval = action in normalized_actions
    env_token = os.getenv(_OPERATION_APPROVAL_TOKEN_ENV_KEY, "")
    approved = False
    decision_reason = "approval_not_required"
    if requires_approval:
        approved = bool(approval_token) and bool(env_token) and approval_token == env_token
        decision_reason = "approved" if approved else "approval_required_but_token_mismatch"

    return {
        "weekly_summary_path": str(weekly_summary_path),
        "action": action,
        "requires_approval": requires_approval,
        "approved": approved if requires_approval else True,
        "decision_reason": decision_reason,
        "approval_actions": list(normalized_actions),
        "approval_token_provided": bool(approval_token),
        "approval_token_env_present": bool(env_token),
        "approval_token_env_key": _OPERATION_APPROVAL_TOKEN_ENV_KEY,
    }


def _write_operation_approval_audit(
    *,
    week_label: str,
    approval_result: dict[str, object],
) -> Path:
    """承認判定の監査ログを週次JSONとして保存する."""
    output_dir = Path("artifacts/monitoring/mvp_weekly/operation_approval")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{week_label}.json"
    payload = {
        "week_label": week_label,
        "generated_at": datetime.now(UTC).isoformat(),
        **approval_result,
    }
    _write_json_dict(output_path, payload)
    return output_path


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
    single_race_selector_mode: str = "",
    dynamic_blend_selection_path: Path | None = None,
    runtime_correction_profile_path: Path | None = None,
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
    if single_race_selector_mode.strip():
        cmd.extend(["--single-race-selector-mode", single_race_selector_mode.strip()])
    if dynamic_blend_selection_path is not None:
        cmd.extend(["--dynamic-blend-selection-path", str(dynamic_blend_selection_path)])
    if runtime_correction_profile_path is not None:
        cmd.extend(["--runtime-correction-profile-path", str(runtime_correction_profile_path)])
    _run_command(cmd)
    return Path("artifacts/monitoring/mvp_weekly") / f"{week_label}.json"


def _resolve_dynamic_blend_selection_path(
    *,
    args: argparse.Namespace,
    week_label: str,
) -> Path | None:
    selection_raw = str(args.dynamic_blend_selection_path).strip()
    if selection_raw:
        selection_path = Path(selection_raw)
        if not selection_path.exists():
            msg = f"dynamic blend selection が存在しない: {selection_path}"
            raise FileNotFoundError(msg)
        return selection_path

    report_raw = str(args.dynamic_blend_report_path).strip()
    if not report_raw:
        return None
    report_path = Path(report_raw)
    if not report_path.exists():
        msg = f"dynamic blend report が存在しない: {report_path}"
        raise FileNotFoundError(msg)

    selector_script = Path(str(args.dynamic_blend_selector_script))
    if not selector_script.exists():
        msg = f"dynamic blend selector script が存在しない: {selector_script}"
        raise FileNotFoundError(msg)

    output_path = Path("artifacts/monitoring/mvp_weekly") / f"{week_label}_dynamic_weight_selection.json"
    cmd = [
        "uv",
        "run",
        "python",
        str(selector_script),
        "--report-json",
        str(report_path),
        "--roi-delta-min",
        str(float(args.dynamic_blend_roi_delta_min)),
        "--n-bets-ratio-min",
        str(float(args.dynamic_blend_n_bets_ratio_min)),
        "--p10-delta-min",
        str(float(args.dynamic_blend_p10_delta_min)),
        "--max-drawdown-delta-min",
        str(float(args.dynamic_blend_max_drawdown_delta_min)),
        "--output-json",
        str(output_path),
    ]
    _run_command(cmd)
    return output_path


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


def _infer_target_week_range(week_label: str) -> tuple[date, date]:
    match = re.search(r"(?P<year>\d{4})[wW](?P<week>\d{2})", week_label)
    if match is None:
        msg = f"week_label から ISO 週を解釈できない: {week_label}"
        raise ValueError(msg)
    iso_year = int(match.group("year"))
    iso_week = int(match.group("week"))
    return date.fromisocalendar(iso_year, iso_week, 1), date.fromisocalendar(iso_year, iso_week, 7)


def _resolve_input_data_path(run_config_path: Path) -> Path | None:
    cfg_dict = tomllib.loads(run_config_path.read_text(encoding="utf-8"))
    data_obj = cfg_dict.get("data")
    if not isinstance(data_obj, dict):
        return None
    input_path = data_obj.get("input_path")
    if not isinstance(input_path, str) or not input_path:
        return None
    candidate = Path(input_path)
    return candidate


def _resolve_period_test_end(run_config_path: Path) -> date | None:
    cfg_dict = tomllib.loads(run_config_path.read_text(encoding="utf-8"))
    period_obj = cfg_dict.get("period")
    if not isinstance(period_obj, dict):
        return None
    test_end_raw = period_obj.get("test_end")
    if not isinstance(test_end_raw, str) or not test_end_raw.strip():
        return None
    try:
        return date.fromisoformat(test_end_raw.strip())
    except ValueError:
        return None


def _assert_week_data_exists_for_config(*, week_label: str, run_config_path: Path) -> None:
    input_path = _resolve_input_data_path(run_config_path)
    if input_path is None:
        logger.warning("run config から data.input_path を解決できないため週次事前チェックをスキップ")
        return
    if not input_path.exists():
        logger.warning("data.input_path が存在しないため週次事前チェックをスキップ", input_path=str(input_path))
        return

    week_start, week_end = _infer_target_week_range(week_label)
    test_end = _resolve_period_test_end(run_config_path)
    if test_end is not None and test_end < week_end:
        msg = (
            "run config の period.test_end が対象週を包含していないため実行を中断: "
            f"week_label={week_label} week_end={week_end.isoformat()} "
            f"config_test_end={test_end.isoformat()} run_config_path={run_config_path}"
        )
        raise ValueError(msg)

    race_dates = pd.read_csv(input_path, usecols=["race_date"])["race_date"]
    race_days = pd.to_datetime(race_dates, errors="coerce").dt.date
    mask = (race_days >= week_start) & (race_days <= week_end)
    matched = int(mask.fillna(False).sum())
    if matched <= 0:
        msg = f"対象週データが input_path に存在しないため実行を中断: week_label={week_label} input_path={input_path}"
        raise ValueError(msg)
    logger.info(
        "週次事前チェックを通過",
        week_label=week_label,
        input_path=str(input_path),
        matched_rows=matched,
    )


def _extract_weekly_metrics(
    *, run_meta: dict[str, object], correction_summary: dict[str, object], cf_ref: float
) -> tuple[int, float, float]:
    best = run_meta.get("best_scenario", {})
    if not isinstance(best, dict):
        best = {}
    best_obj = _as_str_object_dict(best)
    n_bets = _to_int(best_obj.get("n_bets", 0))
    max_drawdown = _to_float(best_obj.get("max_drawdown", 0.0))
    roi_proxy_corrected = _to_float(run_meta.get("best_roi_proxy_corrected", 0.0))

    metrics_t30 = correction_summary.get("metrics_t30")
    metrics_t30_obj = _as_str_object_dict(metrics_t30)
    if metrics_t30_obj:
        if "n_bets" in metrics_t30_obj:
            n_bets = _to_int(metrics_t30_obj["n_bets"])
        if "max_drawdown" in metrics_t30_obj:
            max_drawdown = _to_float(metrics_t30_obj["max_drawdown"])
        if "roi" in metrics_t30_obj:
            roi_proxy_corrected = _to_float(metrics_t30_obj["roi"]) * float(cf_ref)
            return n_bets, roi_proxy_corrected, max_drawdown

    if "roi_t30_overlap" in correction_summary:
        roi_proxy_corrected = _to_float(correction_summary["roi_t30_overlap"]) * float(cf_ref)

    return n_bets, roi_proxy_corrected, max_drawdown


def _run_deploy_rescore_if_enabled(
    predictions_meta_path: Path,
    *,
    week_label: str,
    variant_label: str,
) -> None:
    """primary meta Run 直後に deploy 再スコアを実行する (DL-C1)."""
    if variant_label != "primary":
        return
    if os.getenv("SKIP_DLC1", "0") == "1":
        logger.info("SKIP_DLC1=1 — deploy 再スコアをスキップ", week_label=week_label)
        return

    deploy_out = predictions_meta_path.parent / "predictions_meta_deploy.csv"
    cmd = [
        "uv",
        "run",
        "task",
        "analysis:rescore-predictions-meta-deploy",
        "--",
        "--input",
        str(predictions_meta_path),
        "--output",
        str(deploy_out),
    ]
    if deploy_out.is_file():
        cmd.append("--resume")
    max_races = os.getenv("DLC1_RESCORE_MAX_RACES", "").strip()
    if max_races:
        cmd.extend(["--max-races", max_races])

    _run_command(cmd)
    logger.info(
        "deploy 再スコア完了",
        week_label=week_label,
        predictions_meta_path=str(predictions_meta_path),
        deploy_out=str(deploy_out),
    )


def _run_weekly_variant(
    *,
    week_label: str,
    run_config_path: Path,
    confirmed_odds_source: str | None,
    cf_ref: float,
    variant_label: str,
    existing_run_dir: Path | None = None,
) -> WeeklyRunArtifacts:
    weekly_cfg = _load_meta_runner_config(run_config_path)

    if existing_run_dir is not None:
        run_dir = existing_run_dir
        run_meta_path = run_dir / "run_meta.json"
        predictions_meta_path = run_dir / "predictions_meta.csv"
        if not run_meta_path.is_file():
            msg = f"run_meta.json が存在しない: {run_meta_path}"
            raise FileNotFoundError(msg)
        if not predictions_meta_path.is_file():
            msg = f"predictions_meta.csv が存在しない: {predictions_meta_path}"
            raise FileNotFoundError(msg)
        logger.info(
            "既存 meta Run を再利用",
            week_label=week_label,
            variant_label=variant_label,
            run_dir=str(run_dir),
        )
    else:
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

    _run_deploy_rescore_if_enabled(
        predictions_meta_path,
        week_label=week_label,
        variant_label=variant_label,
    )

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
    correction_summary_path = _run_estimate_correction_or_stub(
        week_label=week_label,
        variant_label=variant_label,
        correction_run_name=correction_run_name,
        cmd=[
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
        ],
    )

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


def _retrain_bet_type_calibrators(pred_df: pd.DataFrame | Path) -> None:
    """最新 OOF データで券種別校正モデルを再学習する."""
    try:
        pred_df_obj = pd.read_csv(pred_df) if isinstance(pred_df, Path) else pred_df
        pred_df = pred_df_obj
        if pred_df.empty:
            logger.warning("予測データが空のため校正モデル再学習をスキップ")
            return

        required = {"pred_proba", "post_final_position", "odds"}
        missing = required - set(pred_df.columns)
        if missing:
            logger.warning("校正モデル再学習に必要な列が不足", missing=list(missing))
            return

        from vanguard.analysis.bet_type_calibrator import (
            build_m3_calibration_dataset,
            save_calibrators,
            train_all,
        )
        from vanguard.analysis.data_loader import (
            load_exacta_payouts,
            load_quinella_payouts,
            load_trifecta_payouts,
            load_trio_payouts,
            load_wide_payouts,
        )

        if "place_payout" not in pred_df.columns:
            pred_df["place_payout"] = 0

        try:
            wide_payouts = load_wide_payouts()
        except Exception:
            logger.warning("ワイド払戻データのロードに失敗、デフォルト共起係数を使用", exc_info=True)
            wide_payouts = None

        try:
            quinella_payouts = load_quinella_payouts()
        except Exception:
            logger.warning("馬連払戻データのロードに失敗、近似式を使用", exc_info=True)
            quinella_payouts = None

        try:
            exacta_payouts = load_exacta_payouts()
        except Exception:
            logger.warning("馬単払戻データのロードに失敗、近似式を使用", exc_info=True)
            exacta_payouts = None

        try:
            trio_payouts = load_trio_payouts()
        except Exception:
            logger.warning("三連複払戻データのロードに失敗、近似式を使用", exc_info=True)
            trio_payouts = None

        try:
            trifecta_payouts = load_trifecta_payouts()
        except Exception:
            logger.warning("三連単払戻データのロードに失敗、近似式を使用", exc_info=True)
            trifecta_payouts = None

        m3_dataset = build_m3_calibration_dataset(
            pred_df,
            quinella_payouts=quinella_payouts,
            exacta_payouts=exacta_payouts,
        )
        if not m3_dataset.empty:
            m3_dataset_path = Path("artifacts/models/m3_calibration_dataset_latest.csv")
            m3_dataset_path.parent.mkdir(parents=True, exist_ok=True)
            m3_dataset.to_csv(m3_dataset_path, index=False)
            logger.info("M3校正データセットを保存", path=str(m3_dataset_path), rows=len(m3_dataset))

        calibrators = train_all(
            pred_df,
            wide_payouts=wide_payouts,
            quinella_payouts=quinella_payouts,
            exacta_payouts=exacta_payouts,
            trio_payouts=trio_payouts,
            trifecta_payouts=trifecta_payouts,
        )
        output_dir = Path("artifacts/models")
        save_calibrators(calibrators, output_dir)
        logger.info("券種別校正モデル再学習を完了", output_dir=str(output_dir))
    except Exception:
        logger.warning("校正モデル再学習で予期しないエラーが発生", exc_info=True)


def _run_portfolio_audit(
    *,
    week_label: str,
    pred_df: pd.DataFrame,
    run_meta_path: Path,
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

    if pred_df.empty:
        logger.warning("週次予測データが空のため券種別監査をスキップ")
        return None

    required_cols = {"race_id", "horse_number", "race_date", "pred_proba", "odds", "post_final_position"}
    missing = required_cols - set(pred_df.columns)
    if missing:
        logger.warning("予測CSVに必須列が不足しているため券種別監査をスキップ", missing=list(missing))
        return None

    monitoring_dir = Path("artifacts/monitoring/mvp_weekly")
    progress_path = monitoring_dir / "progress.json"
    halt_history = load_auto_halt_history_from_mvp_weekly(
        monitoring_dir=monitoring_dir,
        progress_path=progress_path,
        before_week_label=week_label,
    )
    halt_precheck = build_auto_halt_precheck_audit(
        week_label=week_label,
        variant_label=variant_label,
        history=halt_history,
        staking_mode_for_simulation=params.staking_mode,
    )
    from vanguard.analysis.guardrail_multiplier import (
        build_weekly_portfolio_health_audit_context,
        load_prior_operation_recommendation,
    )
    from vanguard.analysis.portfolio_toml import load_effective_budget_dict, resolve_runtime_path
    from vanguard.config import settings_api

    prior_op_rec = load_prior_operation_recommendation(
        monitoring_dir=monitoring_dir,
        before_week_label=week_label,
    )
    override_path = resolve_runtime_path(settings_api.portfolio_runtime_override_path)
    runtime_effective = load_effective_budget_dict(override_path=override_path)
    # 見送り率・race_decision は TOML 戦略の健康度を測る。前週 stop 乗数は載せない (自己ラッチ防止)。
    params, health_audit_meta = build_weekly_portfolio_health_audit_context(
        params,
        operation_recommendation=prior_op_rec,
        auto_halt_status=str(halt_precheck.get("status", "active")),
        runtime_effective=runtime_effective,
    )
    halt_precheck = {
        **halt_precheck,
        "portfolio_health_audit": health_audit_meta,
        "staking_mode_for_simulation": params.staking_mode,
    }
    if halt_precheck["status"] != "active":
        logger.info(
            "auto_halt_monitoring",
            week_label=week_label,
            status=halt_precheck["status"],
            triggered=halt_precheck["triggered"],
            should_halt=halt_precheck["should_halt"],
            staking_mode_for_simulation=params.staking_mode,
            prior_bet_count=halt_precheck["prior_bet_count"],
            monitoring_would_apply_multiplier=health_audit_meta.get("monitoring_would_apply_multiplier"),
        )

    from vanguard.analysis.bet_type_calibrator import load_calibrators

    calibrators = load_calibrators(Path("models"))
    if calibrators is None:
        calibrators = load_calibrators(Path("artifacts/models"))

    decision_scores: pd.DataFrame | None = None
    if params.decision_score_threshold > 0.0:
        from vanguard.analysis.decision_fnr import (
            DEFAULT_DECISION_SHADOW_MODEL_PATH,
            load_race_decision_scores_for_portfolio,
        )

        model_path = (
            Path(params.decision_model_path) if params.decision_model_path else DEFAULT_DECISION_SHADOW_MODEL_PATH
        )
        if model_path.is_file():
            try:
                decision_scores = load_race_decision_scores_for_portfolio(pred_df, model_path=model_path)
            except Exception:
                logger.warning(
                    "Decision Shadow スコアリングに失敗したため閾値フィルタをスキップ",
                    model_path=str(model_path),
                    exc_info=True,
                )
        else:
            logger.warning(
                "Decision Shadow モデルが見つからないため閾値フィルタをスキップ",
                model_path=str(model_path),
                threshold=params.decision_score_threshold,
            )

    qb_odds_df: pd.DataFrame | None = None
    try:
        from vanguard.analysis.data_loader import load_quinella_bracket_odds_for_prediction_dataframe

        qb_odds_df = load_quinella_bracket_odds_for_prediction_dataframe(
            pred_df,
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズ(odds)のロードに失敗したため近似オッズで継続", exc_info=True)

    result = simulate_window(
        f"{week_label}_portfolio_audit",
        pred_df,
        params,
        calibrators=calibrators,
        quinella_bracket_odds=qb_odds_df,
        decision_scores=decision_scores,
        decision_score_threshold=params.decision_score_threshold,
    )
    metrics_by_bet_type = compute_metrics_by_bet_type(result.tickets)

    output_dir = Path("artifacts/monitoring/mvp_weekly")
    output_dir.mkdir(parents=True, exist_ok=True)

    suffix = "" if variant_label == "primary" else f"_{variant_label}"
    halt_audit_path = output_dir / f"{week_label}{suffix}_auto_halt_precheck.json"
    halt_audit_path.write_text(
        json.dumps(halt_precheck, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    metrics_path = output_dir / f"{week_label}{suffix}_metrics_by_bet_type.json"
    metrics_path.write_text(json.dumps(metrics_by_bet_type, ensure_ascii=False, indent=2), encoding="utf-8")

    if not result.tickets.empty:
        bets_path = output_dir / f"{week_label}{suffix}_portfolio_bets.csv"
        result.tickets.to_csv(bets_path, index=False)
        logger.info("券種別ベット明細を出力", path=str(bets_path), n_tickets=len(result.tickets))
        from vanguard.analysis.ruin_probability import ruin_probability_from_bet_rows

        week_rows = [
            {col: str(result.tickets.iloc[i][col]) for col in result.tickets.columns}
            for i in range(len(result.tickets))
        ]
        ruin_p = ruin_probability_from_bet_rows(
            week_rows,
            initial_bankroll_jpy=float(params.kelly_bankroll),
        )
        refreshed_history = build_auto_halt_history_from_bet_rows(
            week_rows,
            weekly_roi=halt_history.weekly_roi,
            base=halt_history,
            reference_bankroll_jpy=float(params.kelly_bankroll),
            ruin_probability_mc=ruin_p,
        )
        halt_precheck = {
            **build_auto_halt_precheck_audit(
                week_label=week_label,
                variant_label=variant_label,
                history=refreshed_history,
                staking_mode_for_simulation=params.staking_mode,
            ),
            "portfolio_health_audit": health_audit_meta,
        }
        halt_audit_path.write_text(
            json.dumps(halt_precheck, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    race_decision_path = run_meta_path.parent / "race_decision.csv"
    result.race_decision.to_csv(race_decision_path, index=False)
    logger.info("券種別レース判定を出力", path=str(race_decision_path), n_rows=len(result.race_decision))

    logger.info(
        "券種別メトリクスを出力",
        path=str(metrics_path),
        metrics_by_bet_type=metrics_by_bet_type,
        n_bets_total=result.metrics.n_bets,
        skip_rate=result.metrics.skip_rate,
    )
    return metrics_path


def _build_shadow_comparison_report(
    *,
    week_label: str,
    runs: list[WeeklyRunArtifacts],
    output_dir: Path | None = None,
) -> tuple[Path, Path]:
    base_dir = output_dir if output_dir is not None else Path("artifacts/monitoring/mvp_weekly/shadow_comparison")
    base_dir.mkdir(parents=True, exist_ok=True)
    out_csv = base_dir / f"{week_label}_shadow_comparison.csv"
    out_md = base_dir / f"{week_label}_shadow_comparison.md"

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


def _resolve_run_config_path_for_refresh(*, args: argparse.Namespace, run_meta_path: Path) -> Path:
    run_config_raw = str(args.run_config_path).strip()
    if run_config_raw:
        run_config_path = Path(run_config_raw)
        if not run_config_path.is_file():
            msg = f"run-config-path が見つかりません: {run_config_path}"
            raise SystemExit(msg)
        return run_config_path

    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
    config_from_meta = str(run_meta.get("config_path", "")).strip()
    if config_from_meta:
        candidates = [Path(config_from_meta)]
        if config_from_meta.endswith(".run"):
            candidates.append(Path(config_from_meta.removesuffix(".run") + ".toml"))
        for candidate in candidates:
            if candidate.is_file():
                return candidate

    msg = "--refresh-weekly-stage1-only では --run-config-path が必須 (run_meta の config_path が欠損または削除済み)"
    raise SystemExit(msg)


def _run_primary_weekly_tail(
    *,
    args: argparse.Namespace,
    primary: WeeklyRunArtifacts,
    runtime_correction_profile_path: Path | None,
    dynamic_blend_selection_path: Path | None,
) -> tuple[Path, Path]:
    """primary 週次の portfolio 監査・サマリ・承認監査まで実行する."""
    pred_df_for_bet_type = _prepare_predictions_for_bet_type_processing(primary.predictions_week_path)

    metrics_by_bet_type_path: Path | None = None
    if not args.skip_portfolio_audit:
        metrics_by_bet_type_path = _run_portfolio_audit(
            week_label=args.week_label,
            pred_df=pred_df_for_bet_type,
            run_meta_path=primary.run_meta_path,
            portfolio_config_path=Path(args.portfolio_config_path),
        )
    if metrics_by_bet_type_path is not None:
        _sync_metrics_by_bet_type_into_run_meta(
            run_meta_path=primary.run_meta_path,
            metrics_by_bet_type_path=metrics_by_bet_type_path,
        )

    _retrain_bet_type_calibrators(pred_df_for_bet_type)

    weekly_summary_path = _run_weekly_summary(
        week_label=args.week_label,
        run_meta_path=primary.run_meta_path,
        correction_summary_path=primary.correction_summary_path,
        predictions_week_path=primary.predictions_week_path,
        cf_ref=float(args.cf_ref),
        warn_bet_size_scale=float(args.warn_bet_size_scale),
        count_for_cg1=bool(args.count_for_cg1),
        metrics_by_bet_type_path=metrics_by_bet_type_path,
        single_race_selector_mode=str(args.single_race_selector_mode),
        dynamic_blend_selection_path=dynamic_blend_selection_path,
        runtime_correction_profile_path=runtime_correction_profile_path,
    )
    approval_actions = tuple(x.strip() for x in str(args.approval_actions).split(",") if x.strip())
    approval_result = _evaluate_operation_approval(
        weekly_summary_path=weekly_summary_path,
        approval_actions=approval_actions,
        approval_token=str(args.approval_token),
    )
    approval_audit_path = _write_operation_approval_audit(
        week_label=args.week_label,
        approval_result=approval_result,
    )
    if bool(args.require_operation_approval) and not bool(approval_result.get("approved", False)):
        msg = (
            "operation_recommendation の承認に失敗したため停止: "
            f"action={approval_result.get('action')} reason={approval_result.get('decision_reason')}"
        )
        raise RuntimeError(msg)
    return weekly_summary_path, approval_audit_path


def _run_refresh_weekly_stage1_only_cli(args: argparse.Namespace) -> None:
    """既存週を deploy Stage1 正本で再生成する (DL-C1 バックフィル)."""
    week_label = str(args.week_label).strip()
    if not week_label:
        raise SystemExit("--week-label が空です")

    run_meta_raw = str(args.run_meta_path).strip()
    if not run_meta_raw:
        raise SystemExit("--refresh-weekly-stage1-only では --run-meta-path が必須です")

    run_meta_path = Path(run_meta_raw)
    if not run_meta_path.is_file():
        msg = f"run_meta が見つかりません: {run_meta_path}"
        raise SystemExit(msg)

    run_config_path = _resolve_run_config_path_for_refresh(args=args, run_meta_path=run_meta_path)
    runtime_correction_profile_path: Path | None = None
    runtime_profile_raw = str(args.runtime_correction_profile_path).strip()
    if runtime_profile_raw:
        runtime_correction_profile_path = Path(runtime_profile_raw)

    logger.info(
        "週次 Stage1 deploy バックフィル開始",
        week_label=week_label,
        run_meta_path=str(run_meta_path.resolve()),
        run_config_path=str(run_config_path.resolve()),
    )

    primary = _run_weekly_variant(
        week_label=week_label,
        run_config_path=run_config_path,
        confirmed_odds_source=args.confirmed_odds_source,
        cf_ref=float(args.cf_ref),
        variant_label="primary",
        existing_run_dir=run_meta_path.parent,
    )
    dynamic_blend_selection_path = _resolve_dynamic_blend_selection_path(args=args, week_label=week_label)
    weekly_summary_path, _approval_audit_path = _run_primary_weekly_tail(
        args=args,
        primary=primary,
        runtime_correction_profile_path=runtime_correction_profile_path,
        dynamic_blend_selection_path=dynamic_blend_selection_path,
    )
    _assert_operation_not_stopped(weekly_summary_path=weekly_summary_path)
    refresh_performance_dashboard_json()
    logger.info(
        "週次 Stage1 deploy バックフィル完了",
        week_label=week_label,
        weekly_summary_path=str(weekly_summary_path),
        predictions_week_path=str(primary.predictions_week_path),
    )


def _run_portfolio_audit_only_cli(args: argparse.Namespace) -> None:
    """週次パイプライン全体を経ずに券種別ポートフォリオ監査だけを再実行する."""
    week_label = str(args.week_label).strip()
    if not week_label:
        raise SystemExit("--week-label が空です")

    run_meta_raw = str(getattr(args, "run_meta_path", "") or "").strip()
    if not run_meta_raw:
        msg = (
            "--portfolio-audit-only では --run-meta-path が必須です "
            "(race_decision の出力先 run_meta.json、および metrics 同期対象)"
        )
        logger.error(msg)
        raise SystemExit(msg)

    run_meta_path = Path(run_meta_raw)
    if not run_meta_path.is_file():
        msg = f"run_meta が見つかりません: {run_meta_path}"
        logger.error(msg)
        raise SystemExit(msg)

    pred_raw = str(getattr(args, "predictions_week_path", "") or "").strip()
    predictions_week_path = (
        Path(pred_raw)
        if pred_raw
        else Path("artifacts/monitoring/mvp_weekly") / f"{week_label}_predictions_meta_week.csv"
    )
    if not predictions_week_path.is_file():
        msg = f"週次予測 CSV が見つかりません: {predictions_week_path}"
        logger.error(msg)
        raise SystemExit(msg)

    portfolio_config_path = Path(
        str(args.portfolio_config_path).strip() or "artifacts/portfolio_opt/best_portfolio_config.toml"
    )
    variant_label = str(getattr(args, "variant_label", "primary") or "primary").strip() or "primary"

    logger.info(
        "券種別ポートフォリオ監査のみ実行",
        week_label=week_label,
        predictions_week_path=str(predictions_week_path.resolve()),
        run_meta_path=str(run_meta_path.resolve()),
        portfolio_config_path=str(portfolio_config_path.resolve()),
        variant_label=variant_label,
    )

    pred_df = _prepare_predictions_for_bet_type_processing(predictions_week_path)
    metrics_path = _run_portfolio_audit(
        week_label=week_label,
        pred_df=pred_df,
        run_meta_path=run_meta_path,
        portfolio_config_path=portfolio_config_path,
        variant_label=variant_label,
    )
    if metrics_path is None:
        raise SystemExit("券種別ポートフォリオ監査を完了できませんでした(ログまたは上記の警告を参照)")

    if not bool(getattr(args, "no_sync_run_meta", False)):
        _sync_metrics_by_bet_type_into_run_meta(
            run_meta_path=run_meta_path,
            metrics_by_bet_type_path=metrics_path,
        )

    logger.info(
        "券種別ポートフォリオ監査のみ完了",
        week_label=week_label,
        metrics_path=str(metrics_path),
        sync_run_meta=not bool(getattr(args, "no_sync_run_meta", False)),
    )
    refresh_performance_dashboard_json()


def main() -> None:
    args = _parse_args()
    if bool(args.portfolio_audit_only):
        _run_portfolio_audit_only_cli(args)
        return
    if bool(getattr(args, "refresh_weekly_stage1_only", False)):
        _run_refresh_weekly_stage1_only_cli(args)
        return

    if not str(args.run_config_path).strip():
        raise SystemExit(
            "--run-config-path が必須です(週次パイプライン全体)。"
            "券種別監査のみは --portfolio-audit-only を指定してください。"
        )

    runtime_correction_profile_path: Path | None = None
    runtime_profile_raw = str(args.runtime_correction_profile_path).strip()
    if runtime_profile_raw:
        runtime_correction_profile_path = Path(runtime_profile_raw)
        os.environ[_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY] = str(runtime_correction_profile_path)
        logger.info(
            "runtime 補正プロファイルパスを環境変数へ設定",
            env_key=_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY,
            path=str(runtime_correction_profile_path),
        )

    run_config_path = Path(args.run_config_path)
    cos = args.confirmed_odds_source
    logger.info(
        "再学習段 R4 週次パイプライン開始 (T3-3)",
        phase="R4",
        week_label=args.week_label,
        run_config_path=str(run_config_path.resolve()),
        shadow_config_paths=[str(Path(p).resolve()) for p in args.shadow_config_path],
        confirmed_odds_source=str(Path(cos).resolve()) if cos else "db_fetch",
        portfolio_config_path=str(Path(args.portfolio_config_path).resolve()),
    )
    _assert_week_data_exists_for_config(
        week_label=args.week_label,
        run_config_path=run_config_path,
    )
    dynamic_blend_selection_path = _resolve_dynamic_blend_selection_path(args=args, week_label=args.week_label)
    primary = _run_weekly_variant(
        week_label=args.week_label,
        run_config_path=run_config_path,
        confirmed_odds_source=args.confirmed_odds_source,
        cf_ref=float(args.cf_ref),
        variant_label="primary",
    )

    weekly_summary_path, approval_audit_path = _run_primary_weekly_tail(
        args=args,
        primary=primary,
        runtime_correction_profile_path=runtime_correction_profile_path,
        dynamic_blend_selection_path=dynamic_blend_selection_path,
    )
    try:
        _assert_operation_not_stopped(weekly_summary_path=weekly_summary_path)
    except RuntimeError:
        rollback_config_path_str = args.auto_rollback_config_path
        if rollback_config_path_str:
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
                single_race_selector_mode=str(args.single_race_selector_mode),
                dynamic_blend_selection_path=dynamic_blend_selection_path,
            )
            _assert_operation_not_stopped(weekly_summary_path=rollback_weekly_summary_path)
            logger.info(
                "自動ロールバック実行を完了",
                rollback_week_label=rollback_week_label,
                rollback_run_meta_path=str(rollback.run_meta_path),
                rollback_correction_summary_path=str(rollback.correction_summary_path),
            )
        elif bool(args.continue_on_primary_stop):
            logger.warning(
                "primary の週次推奨が stop であるが --continue-on-primary-stop により以降を続行する",
                weekly_summary_path=str(weekly_summary_path),
            )
        else:
            raise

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
    stage2_ab_decision_path: Path | None = None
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
        stage2_ab_decision_path = _build_stage2_feature_ab_decision(
            week_label=args.week_label,
            runs=[primary, *shadow_runs],
            summary_csv_path=Path("artifacts/monitoring/mvp_weekly/shadow_comparison/summary.csv"),
        )
        if stage2_ab_decision_path is not None:
            _append_stage2_feature_ab_decision_to_weekly_outputs(
                week_label=args.week_label,
                decision_path=stage2_ab_decision_path,
                weekly_summary_path=weekly_summary_path,
                progress_path=Path("artifacts/monitoring/mvp_weekly/progress.json"),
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
        stage2_feature_ab_decision_path=str(stage2_ab_decision_path) if stage2_ab_decision_path else "",
        operation_approval_audit_path=str(approval_audit_path),
    )
    refresh_performance_dashboard_json()


if __name__ == "__main__":
    main()
