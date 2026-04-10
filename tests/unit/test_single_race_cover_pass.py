"""単体レース最適化のカバー通過(第2段)のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.single_race_optimizer import (
    append_single_race_cover_pass,
    build_single_race_result_from_tickets,
)
from vanguard.models.prediction import BetType, PredictionTicket

_EV_ALL_ONE: dict[BetType, float] = {
    "win": 1.0,
    "show": 1.0,
    "wide": 1.0,
    "frame_quinella": 1.0,
    "quinella": 1.0,
    "exacta": 1.0,
    "trio": 1.0,
    "trifecta": 1.0,
}


def _ticket(
    *,
    bet_type: BetType,
    hn1: int,
    hn2: int | None,
    eri: float,
    confidence: float,
    unit: int = 100,
    name1: str = "馬A",
    name2: str | None = None,
) -> PredictionTicket:
    return PredictionTicket(
        race_id="r1",
        horse_number=hn1,
        horse_name=name1,
        horse_number_2=hn2,
        horse_name_2=name2,
        bet_type=bet_type,
        confidence=confidence,
        expected_return_index=eri,
        recommended_bet_unit=unit,
        reason="test",
    )


def _cover_params(**overrides: int | float | bool) -> PortfolioParams:
    base: dict[str, int | float | bool] = {
        "single_race_max_bet_per_race": 500,
        "single_race_max_tickets_total": 5,
        "single_race_max_tickets_per_bet_type": 5,
        "single_race_min_expected_return_index": 1.05,
        "single_race_max_share_per_bet_type": 1.0,
        "single_race_max_share_per_horse": 1.0,
        "single_race_min_total_expected_profit_jpy": 0,
        "single_race_gate_min_ticket_count": 1,
        "single_race_gate_max_concentration_share": 1.0,
        "single_race_cover_pass_enabled": True,
        "single_race_cover_eri_discount": 0.05,
    }
    merged = {**base, **overrides}
    return PortfolioParams.model_validate(merged)


def test_append_cover_extra_budget_allows_add_when_base_budget_full() -> None:
    """第1段が本体予算を使い切っていても、上乗せ枠があれば第2段で券を足し得る."""
    params = _cover_params(
        single_race_max_bet_per_race=500,
        single_race_cover_pass_extra_budget_jpy=300,
    )
    primary = [
        _ticket(bet_type="win", hn1=1, hn2=None, eri=1.2, confidence=0.2, unit=500),
    ]
    pool = [
        *primary,
        _ticket(bet_type="show", hn1=2, hn2=None, eri=1.03, confidence=0.35, unit=100),
    ]
    merged = append_single_race_cover_pass(
        primary=primary,
        candidate_pool=pool,
        ev_thresholds=_EV_ALL_ONE,
        params=params,
    )
    assert len(merged) == 2
    assert any(t.bet_type == "show" for t in merged)


def test_append_cover_adds_show_when_budget_remains() -> None:
    params = _cover_params()
    primary = [
        _ticket(bet_type="win", hn1=1, hn2=None, eri=1.2, confidence=0.2),
    ]
    pool = [
        *primary,
        _ticket(bet_type="show", hn1=2, hn2=None, eri=1.03, confidence=0.35),
        _ticket(bet_type="wide", hn1=1, hn2=3, eri=1.02, confidence=0.15, name2="馬B"),
    ]
    merged = append_single_race_cover_pass(
        primary=primary,
        candidate_pool=pool,
        ev_thresholds=_EV_ALL_ONE,
        params=params,
    )
    assert len(merged) >= 2
    assert any(t.bet_type == "show" for t in merged)


def test_append_cover_skips_low_eri_exacta_same_second_as_primary() -> None:
    """第1段と同一2着の馬単は、ERI が緩和閾値未満なら第2段で足さない."""
    params = _cover_params(
        single_race_max_bet_per_race=1000,
        single_race_min_expected_return_index=1.0,
        single_race_cover_eri_discount=0.0,
        single_race_cover_exacta_same_second_min_eri=1.12,
    )
    primary = [
        _ticket(bet_type="exacta", hn1=7, hn2=5, eri=1.1, confidence=0.05, name2="馬E"),
    ]
    extra = _ticket(bet_type="exacta", hn1=2, hn2=5, eri=1.08, confidence=0.05, name2="馬E")
    merged = append_single_race_cover_pass(
        primary=primary,
        candidate_pool=[*primary, extra],
        ev_thresholds=_EV_ALL_ONE,
        params=params,
    )
    assert len(merged) == 1


def test_append_cover_allows_high_eri_exacta_same_second_as_primary() -> None:
    """同一2着でも ERI が緩和閾値以上なら第2段で1枚まで足し得る."""
    params = _cover_params(
        single_race_max_bet_per_race=1000,
        single_race_min_expected_return_index=1.0,
        single_race_cover_eri_discount=0.0,
        single_race_cover_exacta_same_second_min_eri=1.08,
        single_race_max_tickets_total=6,
    )
    primary = [
        _ticket(bet_type="exacta", hn1=7, hn2=5, eri=1.1, confidence=0.05, name2="馬E"),
    ]
    extra = _ticket(bet_type="exacta", hn1=2, hn2=5, eri=1.15, confidence=0.06, name2="馬E")
    merged = append_single_race_cover_pass(
        primary=primary,
        candidate_pool=[*primary, extra],
        ev_thresholds=_EV_ALL_ONE,
        params=params,
    )
    assert len(merged) == 2
    seconds = [t.horse_number_2 for t in merged if t.bet_type == "exacta"]
    assert seconds.count(5) == 2


def test_append_cover_respects_max_extra_per_same_second() -> None:
    """同一2着の追加馬単は max_extra_per_second を超えない."""
    params = _cover_params(
        single_race_max_bet_per_race=3000,
        single_race_min_expected_return_index=1.0,
        single_race_cover_eri_discount=0.0,
        single_race_cover_exacta_same_second_min_eri=1.05,
        single_race_cover_exacta_same_second_max_extra_per_second=1,
        single_race_max_tickets_total=10,
    )
    primary = [
        _ticket(bet_type="exacta", hn1=7, hn2=5, eri=1.1, confidence=0.05, name2="馬E"),
    ]
    extra_a = _ticket(bet_type="exacta", hn1=2, hn2=5, eri=1.2, confidence=0.06, name2="馬E")
    extra_b = _ticket(bet_type="exacta", hn1=3, hn2=5, eri=1.2, confidence=0.06, name2="馬E")
    merged = append_single_race_cover_pass(
        primary=primary,
        candidate_pool=[*primary, extra_a, extra_b],
        ev_thresholds=_EV_ALL_ONE,
        params=params,
    )
    assert len(merged) == 2
    n_second_5 = sum(1 for t in merged if t.bet_type == "exacta" and t.horse_number_2 == 5)
    assert n_second_5 == 2


def test_append_cover_disabled_returns_primary() -> None:
    params = _cover_params(single_race_cover_pass_enabled=False)
    primary = [_ticket(bet_type="win", hn1=1, hn2=None, eri=1.2, confidence=0.2)]
    pool = [
        *primary,
        _ticket(bet_type="show", hn1=2, hn2=None, eri=1.5, confidence=0.4),
    ]
    merged = append_single_race_cover_pass(
        primary=primary,
        candidate_pool=pool,
        ev_thresholds=_EV_ALL_ONE,
        params=params,
    )
    assert merged == primary


def test_build_single_race_result_from_tickets_round_trip() -> None:
    """最終チケット列から監査指標を再計算できること."""
    params = _cover_params(single_race_cover_pass_enabled=False)
    tickets = [
        _ticket(bet_type="win", hn1=1, hn2=None, eri=1.2, confidence=0.2),
    ]
    result = build_single_race_result_from_tickets(selected=tickets, params=params)
    assert result.gate_passed
    assert result.ticket_count == 1
    assert len(result.tickets) == 1
