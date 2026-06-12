#!/usr/bin/env python3
"""Layer1 純粋契約の CI 検査 (PR-P2-5 / guard CI)."""

from __future__ import annotations

from pathlib import Path

import structlog

from vanguard.analysis.features import get_feature_columns
from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
    load_layer1_banned_spec,
)
from vanguard.analysis.layer1_t6_market_features import T6_NATIVE_MARKET_FEATURE_NAMES
from vanguard.analysis.odds_trajectory_features import ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS
from vanguard.analysis.realtime_batch_feature_defaults import assert_realtime_batch_defaults_in_sync

logger = structlog.get_logger()

_REPO = Path(__file__).resolve().parents[2]
_BANNED = _REPO / "configs/layer1_pure/banned_feature_columns.json"


def _layer1_pure_training_columns() -> list[str]:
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


def _check_t6_suffix_guard() -> list[str]:
    """_t6 接尾辞列が guard で検出されることを合成列で確認する."""
    errors: list[str] = []
    _exact, _prefixes, allowed, suffixes = load_layer1_banned_spec(_BANNED)
    if "_t6" not in suffixes:
        errors.append("banned JSON に _t6 接尾辞が無い")
    probe = "synthetic_market_probe_t6"
    if probe in allowed:
        errors.append(f"合成 probe 列 {probe} が allowed_exact に含まれている")
    bad = collect_layer1_pure_violations([probe], banned_path=_BANNED)
    if not bad:
        errors.append("_t6 接尾辞 probe が violation として検出されない")
    market_cols = list(T6_NATIVE_MARKET_FEATURE_NAMES) + list(ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS)
    market_bad = collect_layer1_pure_violations(market_cols, banned_path=_BANNED)
    _exact2, _prefixes2, allowed2, _suffixes2 = load_layer1_banned_spec(_BANNED)
    expected = len(market_cols) - len(allowed2)
    if len(market_bad) != expected:
        errors.append(f"市場列 violation 件数不一致: expected={expected} actual={len(market_bad)}")
    return errors


def main() -> int:
    errors: list[str] = []
    if not _BANNED.is_file():
        errors.append(f"banned JSON 不在: {_BANNED}")
    else:
        try:
            cols = _layer1_pure_training_columns()
            assert_layer1_training_columns_pure(cols, banned_path=_BANNED)
        except (ValueError, FileNotFoundError) as exc:
            errors.append(str(exc))
        errors.extend(_check_t6_suffix_guard())
    try:
        assert_realtime_batch_defaults_in_sync()
    except ValueError as exc:
        errors.append(str(exc))
    if errors:
        for err in errors:
            logger.error("layer1 pure guard CI failed", detail=err)
        return 1
    logger.info("layer1 pure guard CI OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
