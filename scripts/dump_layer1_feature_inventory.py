"""Layer1 棚卸し: `get_feature_columns` 相当の列名 (+ 任意で TE 列) を CSV に書き出す.

`docs/spec/layer1-decision-layer-spec.md` §4.3 参照。禁止 JSON を作る際の入力に使う。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from vanguard.analysis.features import get_feature_columns, get_target_encoding_columns


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Layer1 特徴名インベントリを CSV 出力")
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="出力 CSV (省略時は標準出力)",
    )
    p.add_argument("--include-odds", action="store_true", help="get_feature_columns(include_odds=True)")
    p.add_argument("--expanded", action="store_true", help="条件マッチ拡張列を含む")
    p.add_argument("--tier2", action="store_true", help="Tier2 列を含む")
    p.add_argument("--include-structured-comment", action="store_true")
    p.add_argument("--include-structured-comment-split", action="store_true")
    p.add_argument("--include-mining", action="store_true")
    p.add_argument(
        "--no-include-burden",
        action="store_true",
        help="物理負荷比率列を除く (既定は含める)",
    )
    p.add_argument("--include-cross", action="store_true")
    p.add_argument("--include-sire-stats", action="store_true")
    p.add_argument("--include-synthetic", action="store_true")
    p.add_argument("--include-prev-k-pilot", action="store_true")
    p.add_argument(
        "--include-target-encoding",
        action="store_true",
        help="Walk-Forward と同様の TE 列名も行として付与する",
    )
    p.add_argument(
        "--target-encoding-expanded",
        action="store_true",
        help="TE キー拡張版 (get_target_encoding_columns(expanded=True))",
    )
    p.add_argument(
        "--layer1-pure",
        action="store_true",
        help="get_feature_columns(layer1_pure=True); aligns with run_walk_forward training cols",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    static = get_feature_columns(
        include_odds=args.include_odds,
        expanded=args.expanded,
        tier2=args.tier2,
        include_structured_comment=args.include_structured_comment,
        include_structured_comment_split=args.include_structured_comment_split,
        include_mining=args.include_mining,
        include_burden=not args.no_include_burden,
        include_cross=args.include_cross,
        include_sire_stats=args.include_sire_stats,
        include_synthetic=args.include_synthetic,
        include_prev_k_pilot=args.include_prev_k_pilot,
        layer1_pure=args.layer1_pure,
    )
    rows: list[dict[str, str]] = [{"kind": "static", "feature_name": c} for c in static]
    if args.include_target_encoding:
        te = get_target_encoding_columns(expanded=args.target_encoding_expanded)
        rows.extend({"kind": "target_encoding", "feature_name": c} for c in te)
    out_df = pd.DataFrame(rows)
    if args.output is not None:
        out_df.to_csv(args.output, index=False)
    else:
        out_df.to_csv(sys.stdout, index=False)


if __name__ == "__main__":
    main()
