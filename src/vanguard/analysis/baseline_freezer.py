"""フェーズ0: 基準線固定(OOF保存 + 再現確認)を実行する."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

import pandas as pd
import structlog

from vanguard.analysis.profitability_runner import run as run_profitability

logger = structlog.get_logger()


@dataclass(frozen=True)
class WindowSpec:
    """評価窓の定義."""

    label: str
    config_path: Path


@dataclass(frozen=True)
class BaselineMetric:
    """単一窓の基準線メトリクス."""

    run_dir: str
    best_roi: float
    roi_slippage_3pct: float
    best_max_drawdown: float
    best_sharpe_ratio: float
    best_n_bets: int


def _load_run_name(config_path: Path) -> str:
    import tomllib

    raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    run_section = raw.get("run", {})
    run_name = str(run_section.get("name", "")).strip()
    if not run_name:
        msg = f"run.name が空である: {config_path}"
        raise ValueError(msg)
    return run_name


def _latest_run_dir(source_root: Path, run_name: str) -> Path | None:
    parent = source_root / run_name
    if not parent.exists():
        return None
    candidates = [p for p in parent.iterdir() if p.is_dir()]
    if not candidates:
        return None
    return sorted(candidates)[-1]


def _load_baseline_metric(run_dir: Path) -> BaselineMetric:
    scenario_path = run_dir / "scenario_summary.csv"
    if not scenario_path.exists():
        msg = f"scenario_summary.csv が存在しない: {scenario_path}"
        raise FileNotFoundError(msg)
    scenario_df = pd.read_csv(scenario_path)
    if scenario_df.empty:
        msg = f"scenario_summary.csv が空である: {scenario_path}"
        raise ValueError(msg)

    best = scenario_df.sort_values(["selection_score", "roi", "n_bets"], ascending=[False, False, False]).iloc[0]
    row_3pct = scenario_df[scenario_df["slippage_rate"] == 0.03]
    roi_3pct = float(row_3pct.sort_values("roi", ascending=False).iloc[0]["roi"]) if not row_3pct.empty else 0.0

    return BaselineMetric(
        run_dir=str(run_dir),
        best_roi=float(best["roi"]),
        roi_slippage_3pct=roi_3pct,
        best_max_drawdown=float(best["max_drawdown"]),
        best_sharpe_ratio=float(best.get("sharpe_ratio", 0.0)),
        best_n_bets=int(best["n_bets"]),
    )


def _prepare_oof(predictions: pd.DataFrame) -> pd.DataFrame:
    out = predictions.copy()
    if "target_show" not in out.columns:
        out["target_show"] = (pd.to_numeric(out["post_final_position"], errors="coerce").fillna(999) <= 3).astype(int)

    required = [
        "race_id",
        "horse_number",
        "race_date",
        "pred_proba",
        "target_win",
        "target_show",
        "odds",
        "popularity",
        "post_final_position",
        "win_payout",
        "place_payout",
    ]
    missing = [col for col in required if col not in out.columns]
    if missing:
        msg = f"predictions.csv の必須列が不足: {missing}"
        raise ValueError(msg)
    return out[required].copy()


def _copy_oof(run_dir: Path, output_path: Path) -> int:
    predictions_path = run_dir / "predictions.csv"
    if not predictions_path.exists():
        msg = f"predictions.csv が存在しない: {predictions_path}"
        raise FileNotFoundError(msg)
    predictions = pd.read_csv(predictions_path)
    oof = _prepare_oof(predictions)
    oof.to_csv(output_path, index=False)
    return len(oof)


def _artifact_consistency(run_dir: Path, frozen_oof_path: Path) -> dict[str, float | bool]:
    predictions = pd.read_csv(run_dir / "predictions.csv")
    source_oof = _prepare_oof(predictions).reset_index(drop=True)
    frozen_oof = pd.read_csv(frozen_oof_path).reset_index(drop=True)
    if len(source_oof) != len(frozen_oof):
        return {"pass": False, "row_count_match": False, "max_numeric_diff": float("inf")}

    numeric_cols = [
        col
        for col in source_oof.columns
        if pd.api.types.is_numeric_dtype(source_oof[col]) and pd.api.types.is_numeric_dtype(frozen_oof[col])
    ]
    max_numeric_diff = 0.0
    if numeric_cols:
        for col in numeric_cols:
            src = pd.to_numeric(source_oof[col], errors="coerce").fillna(0.0)
            dst = pd.to_numeric(frozen_oof[col], errors="coerce").fillna(0.0)
            max_numeric_diff = max(max_numeric_diff, float((src - dst).abs().max()))
    row_count_match = len(source_oof) == len(frozen_oof)
    return {
        "pass": row_count_match and max_numeric_diff <= 1e-12,
        "row_count_match": row_count_match,
        "max_numeric_diff": max_numeric_diff,
    }


def _metric_diff(base: BaselineMetric, other: BaselineMetric) -> dict[str, float]:
    return {
        "best_roi": abs(base.best_roi - other.best_roi),
        "roi_slippage_3pct": abs(base.roi_slippage_3pct - other.roi_slippage_3pct),
        "best_max_drawdown": abs(base.best_max_drawdown - other.best_max_drawdown),
        "best_sharpe_ratio": abs(base.best_sharpe_ratio - other.best_sharpe_ratio),
        "best_n_bets": float(abs(base.best_n_bets - other.best_n_bets)),
    }


def _run_once_with_template(config_path: Path, output_root: Path) -> Path:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    with tempfile.TemporaryDirectory(prefix="baseline_freezer_") as tmp:
        cfg_tmp = Path(tmp) / config_path.name
        cfg_tmp.write_text(config_path.read_text(encoding="utf-8"), encoding="utf-8")
        return run_profitability(cfg_tmp, output_root)


def _write_baseline_report(
    output_md: Path,
    metrics_by_window: dict[str, BaselineMetric],
    reproducibility: dict[str, dict[str, object]],
    tolerance: float,
) -> None:
    output_md.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# フェーズ0基準線固定レポート(2026-03-07)",
        "",
        "## 固定した基準線",
        "",
        "| window | best_roi | roi_slippage_3pct | best_max_drawdown | best_sharpe_ratio | best_n_bets | run_dir |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for label, metric in metrics_by_window.items():
        lines.append(
            f"| {label} | {metric.best_roi:.3f} | {metric.roi_slippage_3pct:.3f} | "
            f"{metric.best_max_drawdown:.3f} | {metric.best_sharpe_ratio:.3f} | "
            f"{metric.best_n_bets} | `{metric.run_dir}` |"
        )

    lines.extend(
        [
            "",
            "## 再現確認",
            "",
            f"- 許容差分: `{tolerance:.1e}`",
        ]
    )
    for label, detail in reproducibility.items():
        consistency_raw = detail.get("artifact_consistency")
        consistency_pass = False
        if isinstance(consistency_raw, dict):
            consistency_dict = cast(dict[str, object], consistency_raw)
            consistency_pass = bool(consistency_dict.get("pass", False))
        lines.append(
            f"- {label}: `pass={detail['pass']}` / checked_runs={detail['checked_runs']} / "
            f"artifact_consistency_pass={consistency_pass}"
        )
    lines.append("")
    output_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(
    *,
    spec_2024: WindowSpec,
    spec_2023: WindowSpec,
    source_root: Path,
    output_root: Path,
    reproduce_runs: int,
    tolerance: float,
    report_path: Path,
) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    backtest_output_root = source_root
    windows = [spec_2024, spec_2023]

    metrics_by_window: dict[str, BaselineMetric] = {}
    reproducibility: dict[str, dict[str, object]] = {}

    for spec in windows:
        run_name = _load_run_name(spec.config_path)
        latest = _latest_run_dir(source_root, run_name)
        if latest is None:
            logger.info("既存runが見つからないため新規実行", window=spec.label, run_name=run_name)
            latest = _run_once_with_template(spec.config_path, backtest_output_root)
        base_metric = _load_baseline_metric(latest)
        metrics_by_window[spec.label] = base_metric

        oof_name = f"oof_predictions_{spec.label}.csv"
        oof_rows = _copy_oof(latest, output_root / oof_name)
        logger.info("OOF基準線を保存", window=spec.label, rows=oof_rows, output=str(output_root / oof_name))
        consistency = _artifact_consistency(latest, output_root / oof_name)

        run_checks: list[dict[str, object]] = []
        for _ in range(reproduce_runs):
            rerun_dir = _run_once_with_template(spec.config_path, backtest_output_root)
            rerun_metric = _load_baseline_metric(rerun_dir)
            diff = _metric_diff(base_metric, rerun_metric)
            run_checks.append({"run_dir": str(rerun_dir), "diff": diff})

        max_diff: dict[str, float] = {}
        for key in ["best_roi", "roi_slippage_3pct", "best_max_drawdown", "best_sharpe_ratio", "best_n_bets"]:
            values: list[float] = []
            for check in run_checks:
                diff_obj = check.get("diff")
                if isinstance(diff_obj, dict):
                    diff_dict = cast(dict[str, object], diff_obj)
                    value = diff_dict.get(key)
                    if isinstance(value, (int, float)):
                        values.append(float(value))
            max_diff[key] = max(values, default=0.0)
        is_pass = all(v <= tolerance for v in max_diff.values())
        reproducibility[spec.label] = {
            "pass": is_pass and bool(consistency["pass"]),
            "checked_runs": reproduce_runs,
            "artifact_consistency": consistency,
            "max_diff": max_diff,
            "runs": run_checks,
        }

    baseline_metrics = {
        "generated_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "tolerance": tolerance,
        "windows": {label: asdict(metric) for label, metric in metrics_by_window.items()},
        "reproducibility": reproducibility,
    }
    (output_root / "baseline_metrics.json").write_text(
        json.dumps(baseline_metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    _write_baseline_report(
        report_path,
        metrics_by_window=metrics_by_window,
        reproducibility=reproducibility,
        tolerance=tolerance,
    )
    logger.info("フェーズ0基準線固定が完了", output=str(output_root))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="フェーズ0: 基準線固定(OOF保存 + 再現確認)")
    parser.add_argument(
        "--config-2024",
        type=Path,
        default=Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025.toml"),
        help="2024-2025窓の設定",
    )
    parser.add_argument(
        "--config-2023",
        type=Path,
        default=Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024.toml"),
        help="2023-2024窓の設定",
    )
    parser.add_argument("--source-root", type=Path, default=Path("artifacts/backtest"), help="run成果物ルート")
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/baseline"), help="出力ルート")
    parser.add_argument(
        "--report-path",
        type=Path,
        default=Path("docs/analysis/edge-baseline-20260307.md"),
        help="基準線レポート出力先",
    )
    parser.add_argument("--reproduce-runs", type=int, default=0, help="窓ごとの再実行回数")
    parser.add_argument("--tolerance", type=float, default=1e-6, help="再現差分の許容値")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(
        spec_2024=WindowSpec(label="2024_2025", config_path=args.config_2024),
        spec_2023=WindowSpec(label="2023_2024", config_path=args.config_2023),
        source_root=args.source_root,
        output_root=args.output_root,
        reproduce_runs=args.reproduce_runs,
        tolerance=args.tolerance,
        report_path=args.report_path,
    )


if __name__ == "__main__":
    main()
