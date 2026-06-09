"""DEV フォローアップ検証のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from vanguard.analysis.dev_lane_followup_verification import _zone_distribution_from_oof


def test_zone_distribution_from_oof(tmp_path: Path) -> None:
    """OOF CSV から zone 分布が集計できること."""
    oof_path = tmp_path / "oof.csv"
    frame = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2", "r2"],
            "popularity": [1, 5, 2, 8],
        }
    )
    frame.to_csv(oof_path, index=False)
    result = _zone_distribution_from_oof(oof_path)
    assert result["available"] is True
    zone_share = result["zone_share"]
    assert isinstance(zone_share, dict)
    assert sum(zone_share.values()) == pytest.approx(1.0)
