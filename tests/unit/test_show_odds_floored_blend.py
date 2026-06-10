"""複勝推定オッズが 1.1 フロア付近のときの一次式差し替え (8 券種 L1 整合)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _build_single_candidates,
    load_params_from_toml,
)


def test_build_show_candidates_replaces_floored_odds_with_linear(mocker: MockerFixture) -> None:
    """use_linear_show_odds_when_floored 時、校正 1.1 張り付き相当を一次式に差し替える."""
    mocker.patch(
        "vanguard.analysis.bet_type_calibrator.predict_show_odds",
        return_value=np.array([1.1, 1.1]),
    )
    mocker.patch(
        "vanguard.analysis.bet_type_calibrator.predict_show_probability",
        return_value=np.array([0.15, 0.12]),
    )
    race_df = pd.DataFrame(
        {
            "race_id": ["r1", "r1"],
            "race_date": [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-01-01")],
            "horse_number": [1, 2],
            "pred_proba": [0.2, 0.15],
            "odds": [5.0, 8.0],
            "popularity": [3, 5],
            "post_final_position": [1, 2],
        }
    )
    params = PortfolioParams(
        use_linear_show_odds_when_floored=True,
        min_odds_show=1.1,
        max_odds_show=20.0,
        ev_threshold_show=-0.99,
    )
    out = _build_single_candidates(race_df, params, bet_type="show", calibrators=None)
    assert len(out) == 2
    # 5*0.42+0.7, 8*0.42+0.7
    assert float(out["odds_raw"].iloc[0]) > 2.0
    assert float(out["odds_raw"].iloc[1]) > 3.0


def test_best_toml_use_linear_show_odds_when_floored_matches_reopt() -> None:
    """Phase T U v2c 再最適化後の best TOML が複勝一次式差し替え設定を読めること."""
    path = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not path.is_file():
        pytest.skip("best_portfolio_config.toml が無い")
    p = load_params_from_toml(path)
    assert p.use_linear_show_odds_when_floored is False


def test_legacy_toml_had_use_linear_show_odds_when_floored_enabled() -> None:
    """昇格前 TOML (.bak) は複勝一次式差し替えを有効にしていた."""
    path = Path("artifacts/portfolio_opt/best_portfolio_config.toml.pre_phase_t_u_promotion.bak")
    if not path.is_file():
        pytest.skip("pre_phase_t_u_promotion.bak が無い")
    p = load_params_from_toml(path)
    assert p.use_linear_show_odds_when_floored is True


def test_load_bracket_numbers_for_race_ids_empty() -> None:
    """race_id 空のとき枠番ローダーは空 DataFrame を返す."""
    from vanguard.analysis.data_loader import load_bracket_numbers_for_race_ids

    df = load_bracket_numbers_for_race_ids([])
    assert list(df.columns) == ["race_id", "horse_number", "bracket_number"]
    assert len(df) == 0


def test_merge_bracket_numbers_noop_without_keys() -> None:
    """必須列が無い DataFrame は merge でそのまま返す."""
    import pandas as pd

    from vanguard.analysis.data_loader import merge_bracket_numbers_into_predictions_dataframe

    raw = pd.DataFrame({"a": [1, 2]})
    out = merge_bracket_numbers_into_predictions_dataframe(raw)
    assert out.equals(raw)
