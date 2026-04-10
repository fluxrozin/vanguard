"""portfolio_simulator の見送り理由フォーマットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.portfolio_simulator import (
    GradeSpecialConfig,
    PortfolioParams,
    _apply_grade_special_bet_sizing,
    _apply_grade_special_no_bet_relaxation,
    _format_no_bet_reason,
)


def test_format_no_bet_reason_prefixes_all_bet_types_by_default() -> None:
    """券種未指定時は全券種へ理由が付与されること."""
    out = _format_no_bet_reason(reason_codes=["min_race_ev"])
    expected = (
        "win:min_race_ev|show:min_race_ev|wide:min_race_ev"
        "|frame_quinella:min_race_ev|quinella:min_race_ev|exacta:min_race_ev"
        "|trio:min_race_ev|trifecta:min_race_ev"
    )
    assert out == expected


def test_format_no_bet_reason_uses_provided_bet_types() -> None:
    """券種指定時は対象券種のみへ理由が付与されること."""
    out = _format_no_bet_reason(
        reason_codes=["allocation_zero", "min_confidence_gap"],
        bet_types=["show", "wide"],
    )
    assert out == ("show:allocation_zero|show:min_confidence_gap|wide:allocation_zero|wide:min_confidence_gap")


def test_grade_special_no_bet_relaxation_removes_configured_reasons() -> None:
    """重賞特例が指定理由のみ見送り理由から除外すること."""
    params = PortfolioParams(
        grade_special=GradeSpecialConfig(
            enabled=True,
            relaxable_no_bet_reasons=["min_race_ev", "min_confidence_gap"],
        )
    )
    reasons = ["min_race_ev", "min_confidence_gap", "skip_if_odds_drop_gt"]
    out = _apply_grade_special_no_bet_relaxation(reasons, params)
    assert out == ["skip_if_odds_drop_gt"]


def test_grade_special_bet_sizing_applies_multiplier_and_caps() -> None:
    """重賞特例の増額後に券単位/レース単位 cap が適用されること."""
    params = PortfolioParams(
        grade_special=GradeSpecialConfig(
            enabled=True,
            bet_amount_multiplier=1.5,
            max_bet_per_ticket_grade=140,
            max_bet_per_race_grade=260,
        )
    )
    selected = pd.DataFrame(
        [
            {"bet_amount": 120},
            {"bet_amount": 100},
        ]
    )
    out = _apply_grade_special_bet_sizing(selected, params=params)
    assert "bet_amount_before_grade_special" in out.columns
    assert out["bet_amount_before_grade_special"].tolist() == [120, 100]
    # 重賞特例後も100円単位を維持するため [100, 100] になる。
    assert out["bet_amount"].tolist() == [100, 100]
