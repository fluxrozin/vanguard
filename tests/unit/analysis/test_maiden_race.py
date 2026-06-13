"""新馬戦判定の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.maiden_race import (
    MAIDEN_ELIGIBILITY_CODE,
    append_race_exclusion_reasons,
    clear_maiden_flag_cache,
    is_maiden_race,
    is_maiden_race_from_df,
    normalize_eligibility_codes,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams


def test_normalize_eligibility_codes_filters_empty() -> None:
    assert normalize_eligibility_codes(["701", "000", ""]) == ["701", "000"]


def test_is_maiden_race_by_eligibility_code() -> None:
    assert is_maiden_race(eligibility_codes=["701", "000"]) is True


def test_is_maiden_race_by_condition_line_token() -> None:
    assert is_maiden_race(condition_line="サラ系2歳 新馬 馬齢") is True


def test_is_maiden_race_unraced_is_not_maiden() -> None:
    assert is_maiden_race(eligibility_codes=["703"]) is False


def test_is_maiden_race_from_df() -> None:
    df = pd.DataFrame(
        [
            {
                "race_id": "202601010101",
                "eligibility_codes": ["701", "000"],
                "race_name": "",
                "condition_line": "",
            }
        ]
    )
    assert is_maiden_race_from_df(df) is True


def test_append_race_exclusion_reasons_adds_maiden_skip() -> None:
    clear_maiden_flag_cache()
    params = PortfolioParams(skip_maiden_races_enabled=True)
    reasons: list[str] = []
    append_race_exclusion_reasons(
        reasons,
        params=params,
        race_id="dummy",
        eligibility_codes=[MAIDEN_ELIGIBILITY_CODE],
    )
    assert reasons == ["race_type_skip"]


def test_append_race_exclusion_reasons_disabled() -> None:
    params = PortfolioParams(skip_maiden_races_enabled=False)
    reasons: list[str] = []
    append_race_exclusion_reasons(
        reasons,
        params=params,
        race_id="dummy",
        eligibility_codes=[MAIDEN_ELIGIBILITY_CODE],
    )
    assert reasons == []


def test_append_race_exclusion_reasons_drops_feature_missing_for_maiden() -> None:
    clear_maiden_flag_cache()
    params = PortfolioParams(skip_maiden_races_enabled=True)
    reasons = ["skip_if_feature_missing_rate_gt", "min_confidence_gap"]
    append_race_exclusion_reasons(
        reasons,
        params=params,
        race_id="dummy",
        eligibility_codes=[MAIDEN_ELIGIBILITY_CODE],
    )
    assert reasons == ["min_confidence_gap", "race_type_skip"]
