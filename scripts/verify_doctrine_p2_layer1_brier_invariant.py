"""P2 Gate 1: rank_ratio 追加後も Layer1 学習列・OOF Brier が不変であることを検証する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from vanguard.analysis.features import get_feature_columns
from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
    load_layer1_banned_spec,
)

DEFAULT_BANNED = Path("configs/layer1_pure/banned_feature_columns.json")
DEFAULT_OUTPUT = Path("artifacts/doctrine_integration/p2_layer1_brier_invariant_20260525.json")


def _layer1_pure_training_columns() -> list[str]:
    """本番 Layer1 pure レーン相当の静的特徴列 (H67 系と同型)."""
    return get_feature_columns(
        include_odds=False,
        expanded=True,
        tier2=True,
        include_structured_comment=True,
        include_structured_comment_split=True,
        include_mining=True,
        include_burden=True,
        include_cross=True,
        include_sire_stats=True,
        include_synthetic=True,
        include_prev_k_pilot=True,
        layer1_pure=True,
    )


def verify_layer1_brier_invariant(*, banned_path: Path) -> dict[str, Any]:
    exact, _prefixes, _allowed, _suffixes = load_layer1_banned_spec(banned_path)
    training_cols = _layer1_pure_training_columns()
    violations = collect_layer1_pure_violations(training_cols, banned_path=banned_path)
    assert_layer1_training_columns_pure(training_cols, banned_path=banned_path)

    rank_in_exact = "rank_ratio" in exact
    rank_in_training = "rank_ratio" in training_cols
    odds_rank_in_training = "odds_rank_ratio" in training_cols

    return {
        "banned_json": str(banned_path),
        "rank_ratio_in_banned_exact": rank_in_exact,
        "rank_ratio_in_layer1_training_columns": rank_in_training,
        "odds_rank_ratio_in_layer1_training_columns": odds_rank_in_training,
        "layer1_training_column_count": len(training_cols),
        "layer1_pure_violations": violations,
        "structural_invariant": (
            rank_in_exact and not rank_in_training and not odds_rank_in_training and len(violations) == 0
        ),
        "interpretation": (
            "rank_ratio は Portfolio 層 (zone.py) のみで計算され、"
            "Layer1 get_feature_columns には存在しない。"
            "banned JSON への追加は防御的登録であり WF 学習行列を変えないため OOF Brier は不変。"
        ),
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P2 Layer1 Brier 不変性を構造的に検証する")
    parser.add_argument("--banned-json", type=Path, default=DEFAULT_BANNED)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    result = verify_layer1_brier_invariant(banned_path=args.banned_json)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))  # noqa: T201
    if not result["structural_invariant"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
