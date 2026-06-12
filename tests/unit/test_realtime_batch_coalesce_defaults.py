"""DL-m4: realtime 補完デフォルトとバッチ COALESCE 既定の対照表テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.realtime_batch_feature_defaults import (
    BATCH_SQL_COALESCE_DEFAULTS,
    REALTIME_BATCH_KNOWN_DIVERGENCES,
    REALTIME_SUPPLEMENT_DEFAULTS,
    assert_realtime_batch_defaults_in_sync,
    collect_unexpected_realtime_batch_mismatches,
)
from vanguard.services.realtime_features import _supplement_missing_columns


def test_realtime_batch_defaults_in_sync() -> None:
    """共有列のデフォルトが対照表どおりであること."""
    assert_realtime_batch_defaults_in_sync()
    assert collect_unexpected_realtime_batch_mismatches() == []


def test_known_divergence_horse_race_count_documented() -> None:
    """horse_race_count の意図的ズレが対照表に固定されていること."""
    assert "horse_race_count" in REALTIME_BATCH_KNOWN_DIVERGENCES
    rt, batch, reason = REALTIME_BATCH_KNOWN_DIVERGENCES["horse_race_count"]
    assert rt == REALTIME_SUPPLEMENT_DEFAULTS["horse_race_count"]
    assert batch == BATCH_SQL_COALESCE_DEFAULTS["horse_race_count"]
    assert reason


def test_supplement_missing_columns_uses_canonical_defaults() -> None:
    """realtime 補完が正本辞書と一致すること."""
    df = pd.DataFrame({"race_id": ["r1"], "horse_number": [1]})
    out = _supplement_missing_columns(df)
    for col, expected in REALTIME_SUPPLEMENT_DEFAULTS.items():
        assert col in out.columns
        assert out[col].iloc[0] == expected
