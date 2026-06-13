#!/usr/bin/env python3
"""predictions_meta.csv にデプロイ済み Stage1 列 pred_proba_deploy を付与する (DL-C1 Phase 1)."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.pipeline_deploy_rescore import (
    DEPLOY_PROBA_COLUMN,
    failures_to_jsonable,
    rescore_predictions_meta_dataframe,
)

logger = structlog.get_logger()

_MODELS_DIR_ENV_KEY = "VANGUARD_MODELS_DIR"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="predictions_meta.csv に inference_engine と同一の Stage1 再スコア列を付与する",
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="入力 predictions_meta.csv パス",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="出力 CSV パス. 未指定時は <input_dir>/predictions_meta_deploy.csv",
    )
    parser.add_argument(
        "--failures-path",
        type=Path,
        default=None,
        help="失敗 race_id 記録 JSON. 未指定時は <output_dir>/rescore_failures.json",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=None,
        help=f"{_MODELS_DIR_ENV_KEY} を上書き. 任意.",
    )
    parser.add_argument(
        "--max-races",
        type=int,
        default=None,
        help="再スコアする最大レース数. 先頭順, スパイク用",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="出力 CSV に deploy 列が全馬埋まっているレースはスキップする",
    )
    return parser.parse_args()


def _default_output_path(input_path: Path) -> Path:
    return input_path.parent / "predictions_meta_deploy.csv"


def _default_failures_path(output_path: Path) -> Path:
    return output_path.parent / "rescore_failures.json"


def run_rescore(
    *,
    input_path: Path,
    output_path: Path | None = None,
    failures_path: Path | None = None,
    models_dir: Path | None = None,
    max_races: int | None = None,
    resume: bool = False,
) -> dict[str, object]:
    """再スコアを実行しサマリ dict を返す."""
    if not input_path.is_file():
        msg = f"入力 CSV が存在しない: {input_path}"
        raise FileNotFoundError(msg)

    resolved_output = output_path or _default_output_path(input_path)
    resolved_failures = failures_path or _default_failures_path(resolved_output)

    if models_dir is not None:
        os.environ[_MODELS_DIR_ENV_KEY] = str(models_dir.resolve())

    input_df = pd.read_csv(input_path)
    existing_deploy: pd.Series | None = None
    if resume and resolved_output.is_file():
        existing_df = pd.read_csv(resolved_output)
        if DEPLOY_PROBA_COLUMN in existing_df.columns and len(existing_df) == len(input_df):
            existing_deploy = existing_df[DEPLOY_PROBA_COLUMN]

    output_df, summary = rescore_predictions_meta_dataframe(
        input_df,
        max_races=max_races,
        resume=resume,
        existing_deploy=existing_deploy,
    )

    resolved_output.parent.mkdir(parents=True, exist_ok=True)
    output_df.to_csv(resolved_output, index=False)

    failure_payload = {
        "input_path": str(input_path.resolve()),
        "output_path": str(resolved_output.resolve()),
        "summary": asdict(summary),
        "failures": failures_to_jsonable(summary.failures),
    }
    resolved_failures.parent.mkdir(parents=True, exist_ok=True)
    resolved_failures.write_text(json.dumps(failure_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    result: dict[str, object] = {
        "input_path": str(input_path.resolve()),
        "output_path": str(resolved_output.resolve()),
        "failures_path": str(resolved_failures.resolve()),
        **asdict(summary),
    }
    return result


def main() -> None:
    args = _parse_args()
    result = run_rescore(
        input_path=args.input,
        output_path=args.output,
        failures_path=args.failures_path,
        models_dir=args.models_dir,
        max_races=args.max_races,
        resume=args.resume,
    )
    logger.info(
        "再スコア CLI 完了",
        output_path=result["output_path"],
        n_races_scored=result["n_races_scored"],
        n_races_failed=result["n_races_failed"],
        n_rows_with_deploy=result["n_rows_with_deploy"],
    )


if __name__ == "__main__":
    main()
