"""build_features の layer1_pure 検証ログ整合 (m-D3)."""

from __future__ import annotations

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.features import _bf_stage_flags_targets_validate


def test_validate_passes_layer1_pure_to_get_feature_columns(mocker: MockerFixture) -> None:
    """``layer1_pure=True`` 時は ``get_feature_columns(layer1_pure=True)`` で欠損検証する."""
    spy = mocker.patch(
        "vanguard.analysis.features.get_feature_columns",
        return_value=["horse_win_rate"],
    )
    out = pd.DataFrame(
        {
            "post_final_position": [1],
            "horse_win_rate": [0.1],
            "market_consensus": [0.2],
            "odds_deviation": [0.0],
        }
    )
    _bf_stage_flags_targets_validate(out, layer1_pure=True)
    spy.assert_called_once()
    assert spy.call_args.kwargs["layer1_pure"] is True
