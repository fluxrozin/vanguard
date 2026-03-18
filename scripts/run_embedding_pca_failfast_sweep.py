"""Embedding PCA の Fail-Fast スイープを実行する."""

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
class SweepCase:
    case_id: str
    target_columns: list[str]
    n_components: int
    drop_feature_prefixes: list[str]


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Embedding PCA Fail-Fast スイープ")
    parser.add_argument("--config", required=True, help="meta_model_runner のベース設定")
    parser.add_argument(
        "--baseline-run-meta",
        help="比較基準の run_meta.json(指定時は差分列を出力)",
    )
    parser.add_argument(
        "--n-components",
        default="4,8,16",
        help="PCA次元数(カンマ区切り)",
    )
    parser.add_argument(
        "--target-sets",
        nargs="*",
        default=[
            "kb_training_brief",
            "kb_stable_comment_extracted",
            "kb_training_brief+kb_stable_comment_extracted",
        ],
        help="Embedding対象セット(+ で複数結合)",
    )
    parser.add_argument(
        "--include-no-sc-variant",
        action="store_true",
        help="sc_ 特徴を除外したアブレーションを追加実行する",
    )
    parser.add_argument(
        "--output-path",
        default="artifacts/meta_model/embedding_pca_sweep/latest_summary.csv",
        help="スイープ結果CSVの出力先",
    )
    return parser.parse_args()


def _parse_int_list(raw: str) -> list[int]:
    values: list[int] = []
    for token in raw.split(","):
        s = token.strip()
        if not s:
            continue
        values.append(int(s))
    return values


def _latest_run_dir(root: Path) -> Path:
    candidates = [p for p in root.iterdir() if p.is_dir()]
    if not candidates:
        msg = f"実行ディレクトリが存在しない: {root}"
        raise FileNotFoundError(msg)
    return sorted(candidates)[-1]


def _run_case(base_config: str, case: SweepCase) -> dict[str, object]:
    run_name = f"meta_model_emb_pca_sweep_{case.case_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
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
        "--embedding-enabled",
        "true",
        "--embedding-target-columns",
        ",".join(case.target_columns),
        "--embedding-n-components",
        str(case.n_components),
    ]
    if case.drop_feature_prefixes:
        cmd.extend(
            [
                "--drop-feature-prefixes",
                ",".join(case.drop_feature_prefixes),
            ]
        )
    logger.info("ケース実行", case_id=case.case_id, command=" ".join(cmd))
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        logger.error(
            "ケース失敗",
            case_id=case.case_id,
            returncode=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
        )
        msg = f"ケース実行に失敗: {case.case_id}"
        raise RuntimeError(msg)
    run_dir = _latest_run_dir(Path("artifacts/meta_model") / run_name)
    run_meta = json.loads((run_dir / "run_meta.json").read_text(encoding="utf-8"))
    best = run_meta["best_scenario"]
    return {
        "case_id": case.case_id,
        "run_name": run_name,
        "run_dir": str(run_dir),
        "target_columns": "+".join(case.target_columns),
        "n_components": case.n_components,
        "drop_feature_prefixes": ",".join(case.drop_feature_prefixes),
        "mean_mae": run_meta["mean_mae"],
        "mean_pr_auc": run_meta["mean_pr_auc"],
        "n_features": run_meta["n_features"],
        "n_bets": best["n_bets"],
        "roi": best["roi"],
        "roi_proxy_corrected": run_meta["best_roi_proxy_corrected"],
        "max_drawdown": best["max_drawdown"],
    }


def main() -> None:
    args = _parse_args()
    n_components_list = _parse_int_list(args.n_components)
    if not n_components_list:
        msg = "--n-components が空である"
        raise ValueError(msg)

    cases: list[SweepCase] = []
    for target_set in args.target_sets:
        cols = [x.strip() for x in target_set.split("+") if x.strip()]
        if not cols:
            continue
        for n_components in n_components_list:
            base_case_id = f"{'_'.join(cols)}_pca{n_components}"
            cases.append(
                SweepCase(
                    case_id=base_case_id,
                    target_columns=cols,
                    n_components=n_components,
                    drop_feature_prefixes=[],
                )
            )
            if args.include_no_sc_variant:
                cases.append(
                    SweepCase(
                        case_id=f"{base_case_id}_no_sc",
                        target_columns=cols,
                        n_components=n_components,
                        drop_feature_prefixes=["sc_"],
                    )
                )

    rows = [_run_case(args.config, case) for case in cases]
    out_df = pd.DataFrame(rows)

    if args.baseline_run_meta:
        baseline = json.loads(Path(args.baseline_run_meta).read_text(encoding="utf-8"))
        base_best = baseline["best_scenario"]
        out_df["delta_mean_mae"] = out_df["mean_mae"] - float(baseline["mean_mae"])
        out_df["delta_mean_pr_auc"] = out_df["mean_pr_auc"] - float(baseline["mean_pr_auc"])
        out_df["delta_n_bets"] = out_df["n_bets"] - int(base_best["n_bets"])
        out_df["delta_roi"] = out_df["roi"] - float(base_best["roi"])
        out_df["delta_roi_proxy_corrected"] = out_df["roi_proxy_corrected"] - float(
            baseline["best_roi_proxy_corrected"]
        )

    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.sort_values(["roi_proxy_corrected", "roi", "n_bets"], ascending=[False, False, False]).to_csv(
        out_path, index=False
    )
    logger.info("スイープ完了", output_path=str(out_path), n_cases=len(out_df))


if __name__ == "__main__":
    main()
