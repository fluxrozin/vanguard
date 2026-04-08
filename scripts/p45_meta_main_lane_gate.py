#!/usr/bin/env python3
"""P4-5: メタ `p45_chain` 出力の件数ゲートと、主レーン TOML との feature_control 一致を記録する.

- `p45_run_step3_meta_chain.py` は既定で `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` を
  `[run]` / `[data]` のみパッチするため、`[feature_control]` は主レーンと同一である。
- メタ best シナリオの `n_bets` が極小のとき、主レーン比較・ROI 同定に**不適格**とマークする。
  閾値既定は主レーン TOML `[operations].phase2_unlock_min_bets` (無ければ 150)。
"""

from __future__ import annotations

import argparse
import csv
import json
import tomllib
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()


def _feature_control_block(path: Path) -> dict[str, object]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    fc = data.get("feature_control")
    if not isinstance(fc, dict):
        return {}
    return {str(k): v for k, v in fc.items()}


def _default_min_meta_bets(reference_toml: Path) -> int:
    data = tomllib.loads(reference_toml.read_text(encoding="utf-8"))
    ops = data.get("operations")
    if isinstance(ops, dict):
        raw = ops.get("phase2_unlock_min_bets")
        if isinstance(raw, int):
            return raw
        if isinstance(raw, float):
            return int(raw)
    return 150


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument(
        "--stage1-summary-csv",
        type=Path,
        default=Path("artifacts/p45_runs/t5_stage1_confirmed_roi_summary.csv"),
    )
    parser.add_argument(
        "--meta-summary-csv",
        type=Path,
        default=Path("artifacts/p45_runs/t5_meta_roi_summary.csv"),
    )
    parser.add_argument(
        "--reference-meta-toml",
        type=Path,
        default=Path("configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml"),
    )
    parser.add_argument(
        "--step3-base-meta-toml",
        type=Path,
        default=Path("configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml"),
        help="Step 3 の `--base-meta-toml` 既定と比較するパス",
    )
    parser.add_argument(
        "--min-meta-n-bets",
        type=int,
        default=None,
        help="未指定時は reference-meta-toml の phase2_unlock_min_bets または 150",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("artifacts/p45_runs/p45_meta_main_lane_gate.csv"),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/p45_runs/p45_meta_main_lane_gate.json"),
    )
    args = parser.parse_args()
    root = args.repo_root.resolve()
    ref = root / args.reference_meta_toml
    step3_base = root / args.step3_base_meta_toml
    min_bets = args.min_meta_n_bets if args.min_meta_n_bets is not None else _default_min_meta_bets(ref)

    fc_ref = _feature_control_block(ref)
    fc_step3 = _feature_control_block(step3_base)
    fc_match = fc_ref == fc_step3
    same_file = ref.resolve() == step3_base.resolve()

    s1 = pd.read_csv(root / args.stage1_summary_csv)
    meta = pd.read_csv(root / args.meta_summary_csv)
    s1_n = s1.set_index("run_name")["n_bets"].to_dict()

    rows: list[dict[str, object]] = []
    for _, r in meta.iterrows():
        name = str(r["run_name"])
        mnb = r.get("meta_n_bets")
        meta_nb = int(mnb) if pd.notna(mnb) else None
        s1_nb = int(s1_n[name]) if name in s1_n else None
        eligible = meta_nb is not None and meta_nb >= min_bets
        meta_err = r.get("meta_error", "")
        meta_err_s = "" if pd.isna(meta_err) else str(meta_err)
        rows.append(
            {
                "run_name": name,
                "stage1_n_bets_best_scenario": s1_nb,
                "meta_n_bets_best_scenario": meta_nb,
                "min_meta_n_bets_gate": min_bets,
                "eligible_main_lane_roi_compare": eligible,
                "meta_error": meta_err_s,
            }
        )

    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    summary = {
        "min_meta_n_bets_gate": min_bets,
        "reference_meta_toml": str(args.reference_meta_toml),
        "step3_base_meta_toml": str(args.step3_base_meta_toml),
        "feature_control_same_as_reference": fc_match,
        "step3_base_is_same_file_as_reference": same_file,
        "feature_control_reference": fc_ref,
        "n_eligible": sum(1 for x in rows if x["eligible_main_lane_roi_compare"]),
        "n_rows": len(rows),
    }
    args.output_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info(
        "メタ主レーンゲート記録完了",
        csv=str(args.output_csv),
        json=str(args.output_json),
        min_bets=min_bets,
        eligible=summary["n_eligible"],
        feature_control_match=fc_match,
    )


if __name__ == "__main__":
    main()
