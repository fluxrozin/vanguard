"""live_ticket_from_probs の単体テスト."""

from __future__ import annotations

import datetime as dt

from vanguard.analysis.live_ticket_from_probs import build_runners_from_detail_and_probs, build_tickets_for_probs
from vanguard.analysis.portfolio_simulator import NoBetConfig, PortfolioParams
from vanguard.models.race import RaceDetail, RaceEntry


def _entry(n: int, odds: float) -> RaceEntry:
    return RaceEntry(
        horse_number=n,
        horse_name=f"H{n}",
        bracket_number=n,
        odds=odds,
        popularity=n,
        sex="牡",
        age=4,
        jockey_name="J",
        trainer_name="T",
        impost_weight=55.0,
    )


def _detail() -> RaceDetail:
    return RaceDetail(
        race_id="202607180201",
        race_name="t",
        race_number=1,
        race_date=dt.date(2026, 7, 18),
        course_name="福島",
        track_type="芝",
        distance=1200,
        track_condition="良",
        weather="晴",
        starter_count=3,
        entries=[_entry(1, 3.0), _entry(2, 5.0), _entry(3, 8.0)],
    )


def test_build_tickets_for_probs_returns_candidates() -> None:
    params = PortfolioParams(no_bet=NoBetConfig(min_race_ev=0.0, min_confidence_gap=0.01))
    tickets = build_tickets_for_probs(
        detail=_detail(),
        win_probs_by_horse={1: 0.5, 2: 0.3, 3: 0.2},
        params=params,
        reason_suffix="unit",
    )
    assert tickets
    assert all(t.expected_return_index > 0 for t in tickets)


def test_build_runners_top_order() -> None:
    runners = build_runners_from_detail_and_probs(
        detail=_detail(),
        win_probs_by_horse={1: 0.1, 2: 0.6, 3: 0.3},
    )
    assert [r[0] for r in runners] == [2, 3, 1]
