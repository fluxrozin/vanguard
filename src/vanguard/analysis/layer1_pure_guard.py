"""Layer1 純粋レーン: 禁止特徴列の読込と学習行列に対する検証."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path


def load_layer1_banned_spec(
    path: Path,
) -> tuple[frozenset[str], tuple[str, ...], frozenset[str], tuple[str, ...]]:
    """JSON から禁止列 (完全一致・接頭辞・接尾辞) と例外許可列を読み込む.

    スキーマ::
        {
          "exact": ["odds", ...],
          "prefixes": ["implied_", ...],
          "suffixes": ["_t6", ...],
          "allowed_exact": ["implied_prob_delta_t2_t6", ...]
        }
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    exact_list = raw.get("exact", [])
    prefix_list = raw.get("prefixes", [])
    suffix_list = raw.get("suffixes", [])
    allowed_list = raw.get("allowed_exact", [])
    exact = frozenset(str(x).strip() for x in exact_list if str(x).strip())
    prefixes = tuple(str(p).strip() for p in prefix_list if str(p).strip())
    suffixes = tuple(str(s).strip() for s in suffix_list if str(s).strip())
    allowed = frozenset(str(x).strip() for x in allowed_list if str(x).strip())
    return exact, prefixes, allowed, suffixes


def collect_layer1_pure_violations(
    feature_cols: Sequence[str],
    *,
    banned_path: Path,
) -> list[str]:
    """学習に使う列名 ``feature_cols`` のうち禁止に該当するものを列挙する."""
    exact, prefixes, allowed, suffixes = load_layer1_banned_spec(banned_path)
    bad: list[str] = []
    for c in feature_cols:
        if c in allowed:
            continue
        if c in exact:
            bad.append(f"{c} (exact)")
            continue
        hit = next((p for p in prefixes if c.startswith(p)), None)
        if hit is not None:
            bad.append(f"{c} (prefix={hit})")
            continue
        suffix_hit = next((s for s in suffixes if c.endswith(s)), None)
        if suffix_hit is not None:
            bad.append(f"{c} (suffix={suffix_hit})")
    return bad


def assert_layer1_training_columns_pure(feature_cols: Sequence[str], *, banned_path: Path) -> None:
    """``layer1_pure`` 時、学習列に禁止名が含まれていれば例外を投げる."""
    if not banned_path.is_file():
        msg = f"layer1_banned_features_json が存在しない: {banned_path}"
        raise FileNotFoundError(msg)
    bad = collect_layer1_pure_violations(feature_cols, banned_path=banned_path)
    if bad:
        preview = ", ".join(bad[:30])
        more = f" …他 {len(bad) - 30} 件" if len(bad) > 30 else ""
        msg = f"layer1_pure: 学習特徴量に禁止列が含まれる。 banned_json={banned_path} count={len(bad)}: {preview}{more}"
        raise ValueError(msg)
