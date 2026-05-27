"""P5 Phase 5.B: 全 OOF decision dataset バッチ (v0.2 + race-meta).

``artifacts/baseline/oof_predictions_*.csv`` から v0.1 / v0.2 / v0.2+race-meta を学習し、
metrics JSON を出力する。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import pandas as pd
import structlog

logger = structlog.get_logger()

DEFAULT_OUT = Path("artifacts/decision_dataset/v0_2_p5_oof_full_20260527")
OOF_PATHS: dict[str, Path] = {
    "2023_2024": Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
    "2024_2025": Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
}


def _build_parquet(*, predictions_path: Path, output_path: Path, include_pre_off: bool = False) -> None:
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/build_decision_dataset.py",
        "--predictions-path",
        str(predictions_path),
        "--output-path",
        str(output_path),
        "--include-v0-2-extras",
        "--include-race-meta",
    ]
    if include_pre_off:
        cmd.append("--include-pre-off-extras")
    logger.info("decision dataset ビルド", cmd=" ".join(cmd))
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)


def _train(*, dataset_path: Path, feature_set: str, metrics_path: Path) -> dict[str, object]:
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/train_decision_lgbm.py",
        "--dataset-path",
        str(dataset_path),
        "--feature-set",
        feature_set,
        "--metrics-path",
        str(metrics_path),
    ]
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    return json.loads(metrics_path.read_text(encoding="utf-8"))


def run_batch(*, output_root: Path) -> dict[str, object]:
    output_root.mkdir(parents=True, exist_ok=True)
    period_parquets: dict[str, str] = {}
    for label, pred_path in OOF_PATHS.items():
        if not pred_path.is_file():
            msg = f"OOF CSV が存在しない: {pred_path}"
            raise FileNotFoundError(msg)
        out_parquet = output_root / f"decision_{label}.parquet"
        _build_parquet(predictions_path=pred_path, output_path=out_parquet)
        period_parquets[label] = str(out_parquet)

    combined_pred = output_root / "oof_predictions_combined.csv"
    frames = [pd.read_csv(OOF_PATHS[k]) for k in ("2023_2024", "2024_2025")]
    pd.concat(frames, ignore_index=True).to_csv(combined_pred, index=False)
    combined_parquet = output_root / "decision_combined.parquet"
    _build_parquet(predictions_path=combined_pred, output_path=combined_parquet)
    combined_pre_off_parquet = output_root / "decision_combined_pre_off.parquet"
    _build_parquet(predictions_path=combined_pred, output_path=combined_pre_off_parquet, include_pre_off=True)

    metrics: dict[str, object] = {}
    for feature_set in ("v0_1", "v0_2", "v0_2_race_meta", "v0_2_pre_off", "v0_2_race_meta_pre_off"):
        dataset_path = combined_pre_off_parquet if "pre_off" in feature_set else combined_parquet
        metrics_path = output_root / f"metrics_{feature_set}_combined.json"
        metrics[feature_set] = _train(
            dataset_path=dataset_path,
            feature_set=feature_set,
            metrics_path=metrics_path,
        )

    v01 = _metric_dict(metrics.get("v0_1"))
    v02 = _metric_dict(metrics.get("v0_2"))
    v02rm = _metric_dict(metrics.get("v0_2_race_meta"))
    v02po = _metric_dict(metrics.get("v0_2_pre_off"))
    v02rmpo = _metric_dict(metrics.get("v0_2_race_meta_pre_off"))
    summary = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "output_root": str(output_root),
        "period_parquets": period_parquets,
        "combined_parquet": str(combined_parquet),
        "combined_pre_off_parquet": str(combined_pre_off_parquet),
        "combined_rows": int(pd.read_parquet(combined_parquet).shape[0]),
        "metrics": metrics,
        "comparison": {
            "v0_2_vs_v0_1_log_loss_delta": _delta(v02, v01, "log_loss"),
            "v0_2_vs_v0_1_brier_delta": _delta(v02, v01, "brier_score"),
            "v0_2_race_meta_vs_v0_1_log_loss_delta": _delta(v02rm, v01, "log_loss"),
            "v0_2_race_meta_vs_v0_1_brier_delta": _delta(v02rm, v01, "brier_score"),
            "v0_2_race_meta_vs_v0_2_brier_delta": _delta(v02rm, v02, "brier_score"),
            "v0_2_pre_off_vs_v0_2_brier_delta": _delta(v02po, v02, "brier_score"),
            "v0_2_race_meta_pre_off_vs_v0_2_race_meta_brier_delta": _delta(v02rmpo, v02rm, "brier_score"),
        },
    }
    summary_path = output_root / "p5_oof_full_batch_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("バッチ完了", path=str(summary_path))
    return cast("dict[str, object]", summary)


def _metric_dict(raw: object) -> dict[str, object]:
    if isinstance(raw, dict):
        return cast("dict[str, object]", raw)
    return {}


def _delta(a: dict[str, object], b: dict[str, object], key: str) -> float | None:
    if a.get("status") != "ok" or b.get("status") != "ok":
        return None
    av = a.get(key)
    bv = b.get(key)
    if not isinstance(av, (int, float)) or not isinstance(bv, (int, float)):
        return None
    return float(av) - float(bv)


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="P5 全 OOF decision dataset バッチ")
    p.add_argument("--output-root", type=Path, default=DEFAULT_OUT)
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    summary = run_batch(output_root=args.output_root)
    print(json.dumps({"status": "ok", "comparison": summary["comparison"]}, ensure_ascii=False))  # noqa: T201


if __name__ == "__main__":
    main()
