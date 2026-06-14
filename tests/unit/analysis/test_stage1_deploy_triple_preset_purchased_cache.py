"""stage1_deploy_triple_preset_purchased_cache の単体テスト."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    FPA009_EXPECTED_ROW_COUNTS,
    PRESET_CACHE_FILENAMES,
    PresetKey,
    verify_fpa009_row_counts,
    write_triple_preset_purchased_cache,
)


def _fake_purchased(n_rows: int, preset: str) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": [f"r_{preset}_{i}" for i in range(n_rows)],
            "bet_amount": [100] * n_rows,
            "profit": [0] * n_rows,
            "is_hit": [0] * n_rows,
        }
    )


class TestTriplePresetPurchasedCache:
    """行数照合とキャッシュ書き出しのテスト."""

    def test_verify_fpa009_row_counts_match(self) -> None:
        """期待行数と一致するとき all match になること."""
        counts = dict(FPA009_EXPECTED_ROW_COUNTS)
        results = verify_fpa009_row_counts(counts)
        assert all(r.match for r in results)

    def test_verify_fpa009_row_counts_mismatch(self) -> None:
        """不一致が検出されること."""
        counts = cast(
            dict[PresetKey, int],
            {"standard": 1, "focus": 2, "defensive": 3},
        )
        results = verify_fpa009_row_counts(counts)
        assert not all(r.match for r in results)

    def test_write_cache_manifest_and_csvs(self, mocker: MockerFixture, tmp_path: Path) -> None:
        """モック収集で CSV · manifest が書き出されること."""
        collected = {
            "standard": (_fake_purchased(692, "standard"), pd.DataFrame()),
            "focus": (_fake_purchased(2713, "focus"), pd.DataFrame()),
            "defensive": (_fake_purchased(408, "defensive"), pd.DataFrame()),
        }
        mocker.patch(
            "vanguard.analysis.stage1_deploy_triple_preset_purchased_cache.collect_triple_preset_purchased_v3",
            return_value=collected,
        )
        manifest = write_triple_preset_purchased_cache(output_root=tmp_path)
        assert manifest["all_match"] is True
        for preset_key, filename in PRESET_CACHE_FILENAMES.items():
            cache_path = tmp_path / filename
            assert cache_path.is_file()
            df = pd.read_csv(cache_path)
            assert len(df) == FPA009_EXPECTED_ROW_COUNTS[preset_key]
        manifest_path = tmp_path / "triple_preset_purchased_v3_cache_manifest.json"
        assert manifest_path.is_file()
