"""prediction_evaluation_service のユニットテスト."""

import pytest

from tests.conftest import TEST_USER_ID
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionEvaluationResponse,
    PredictionStrategySummary,
    PredictionTicket,
)
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_evaluation_service import (
    build_evaluation_response,
    evaluate_prediction_tickets_only,
    evaluate_stored_prediction,
)


def _ticket_win(*, hn: int, stake: int = 100, race_id: str = "R1") -> PredictionTicket:
    return PredictionTicket(
        race_id=race_id,
        horse_number=hn,
        horse_name="馬",
        bet_type="win",
        confidence=0.5,
        expected_return_index=1.2,
        recommended_bet_unit=stake,
        reason="t",
    )


def _ticket_wide(*, a: int, b: int, stake: int = 100, race_id: str = "R1") -> PredictionTicket:
    return PredictionTicket(
        race_id=race_id,
        horse_number=a,
        horse_name="馬A",
        horse_number_2=b,
        horse_name_2="馬B",
        bet_type="wide",
        confidence=0.3,
        expected_return_index=1.1,
        recommended_bet_unit=stake,
        reason="t",
    )


def _ticket_exacta(*, first: int, second: int, stake: int = 100, race_id: str = "R1") -> PredictionTicket:
    return PredictionTicket(
        race_id=race_id,
        horse_number=first,
        horse_name="馬1",
        horse_number_2=second,
        horse_name_2="馬2",
        bet_type="exacta",
        confidence=0.1,
        expected_return_index=2.0,
        recommended_bet_unit=stake,
        reason="t",
    )


def test_evaluate_win_hit_and_miss() -> None:
    rows: list[PayoutRow] = [
        {
            "race_id": "R1",
            "payout_type": "win",
            "horse_numbers": [3],
            "payout_amount": 450,
            "popularity": 3,
        },
    ]
    tickets = [_ticket_win(hn=3, stake=200), _ticket_win(hn=5, stake=100)]
    ev = evaluate_prediction_tickets_only(tickets, rows)
    assert ev[0].is_hit is True
    assert ev[0].payout_amount_per_100 == 450
    assert ev[0].payout_popularity == 3
    assert ev[0].return_jpy == (200 * 450) // 100
    assert ev[0].profit_jpy == ev[0].return_jpy - 200
    assert ev[1].is_hit is False
    assert ev[1].return_jpy == 0
    assert ev[1].profit_jpy == -100
    assert ev[1].payout_popularity is None


def test_evaluate_wide_unordered_match() -> None:
    rows: list[PayoutRow] = [
        {
            "race_id": "R1",
            "payout_type": "wide",
            "horse_numbers": "5-2",
            "payout_amount": 1200,
            "popularity": 5,
        },
    ]
    tickets = [_ticket_wide(a=2, b=5, stake=100)]
    ev = evaluate_prediction_tickets_only(tickets, rows)
    assert ev[0].is_hit is True
    assert ev[0].return_jpy == 1200
    assert ev[0].payout_popularity == 5


def test_evaluate_exacta_order_sensitive() -> None:
    rows: list[PayoutRow] = [
        {"race_id": "R1", "payout_type": "umatan", "horse_numbers": "3-8", "payout_amount": 5000},
    ]
    hit = evaluate_prediction_tickets_only([_ticket_exacta(first=3, second=8)], rows)
    miss = evaluate_prediction_tickets_only([_ticket_exacta(first=8, second=3)], rows)
    assert hit[0].is_hit is True
    assert miss[0].is_hit is False


def test_evaluate_frame_quinella_matches_quinella_bracket_rows() -> None:
    """枠連チケットは DB の quinella_bracket 払戻と突合せし、馬連インデックスと分離する."""
    rows: list[PayoutRow] = [
        {"race_id": "R1", "payout_type": "quinella_bracket", "horse_numbers": [2, 8], "payout_amount": 900},
        {"race_id": "R1", "payout_type": "quinella", "horse_numbers": [2, 8], "payout_amount": 700},
    ]
    fq = PredictionTicket(
        race_id="R1",
        horse_number=8,
        horse_name="枠8",
        horse_number_2=2,
        horse_name_2="枠2",
        bet_type="frame_quinella",
        confidence=0.2,
        expected_return_index=1.1,
        recommended_bet_unit=100,
        reason="t",
    )
    ev = evaluate_prediction_tickets_only([fq], rows)
    assert ev[0].is_hit is True
    assert ev[0].payout_amount_per_100 == 900


def test_build_evaluation_response_empty_payouts_raises() -> None:
    pred = LatestPredictionResponse(
        race_id="R1",
        prediction_version="pv1",
        generated_at="t",
        data_version="d",
        snapshot_at="s",
        fallback_used=False,
        decision="BET",
        tickets=[_ticket_win(hn=1)],
        strategy_summary=PredictionStrategySummary(
            strategy_name="x",
            n_tickets=1,
            total_recommended_bet=100,
            budget_per_race=10000,
            budget_per_day=50000,
            caution_message="",
        ),
    )
    with pytest.raises(ValueError, match="PAYOUTS_NOT_FOUND"):
        build_evaluation_response(prediction=pred, payout_rows=[])


def test_build_evaluation_response_recovery_rate(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "vanguard.services.prediction_evaluation_service.fetch_race_result_top_places",
        lambda race_id: [],
    )
    pred = LatestPredictionResponse(
        race_id="R1",
        prediction_version="pv1",
        generated_at="t",
        data_version="d",
        snapshot_at="s",
        fallback_used=False,
        decision="BET",
        tickets=[_ticket_win(hn=1, stake=100), _ticket_win(hn=2, stake=100)],
        strategy_summary=PredictionStrategySummary(
            strategy_name="x",
            n_tickets=2,
            total_recommended_bet=200,
            budget_per_race=10000,
            budget_per_day=50000,
            caution_message="",
        ),
    )
    rows: list[PayoutRow] = [
        {"race_id": "R1", "payout_type": "win", "horse_numbers": [1], "payout_amount": 300},
    ]
    out = build_evaluation_response(prediction=pred, payout_rows=rows)
    assert isinstance(out, PredictionEvaluationResponse)
    assert out.total_stake_jpy == 200
    assert out.total_return_jpy == 300
    assert out.recovery_rate == 1.5
    assert out.result_places == []


def test_build_evaluation_response_includes_result_places(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """確定着順 1〜3 がレスポンスに載ること."""
    monkeypatch.setattr(
        "vanguard.services.prediction_evaluation_service.fetch_race_result_top_places",
        lambda race_id: [
            {"finish_position": 1, "horse_number": 3, "horse_name": "テスト馬"},
            {"finish_position": 2, "horse_number": 8, "horse_name": ""},
        ],
    )
    pred = LatestPredictionResponse(
        race_id="R1",
        prediction_version="pv1",
        generated_at="t",
        data_version="d",
        snapshot_at="s",
        fallback_used=False,
        decision="BET",
        tickets=[_ticket_win(hn=1, stake=100)],
        strategy_summary=PredictionStrategySummary(
            strategy_name="x",
            n_tickets=1,
            total_recommended_bet=100,
            budget_per_race=10000,
            budget_per_day=50000,
            caution_message="",
        ),
    )
    rows: list[PayoutRow] = [
        {"race_id": "R1", "payout_type": "win", "horse_numbers": [1], "payout_amount": 300},
    ]
    out = build_evaluation_response(prediction=pred, payout_rows=rows)
    assert len(out.result_places) == 2
    assert out.result_places[0].finish_position == 1
    assert out.result_places[0].horse_number == 3
    assert out.result_places[0].horse_name == "テスト馬"
    assert out.result_places[1].horse_number == 8


def test_evaluate_stored_prediction_monkeypatch(monkeypatch) -> None:
    from vanguard.services import prediction_evaluation_service as mod

    pred = LatestPredictionResponse(
        race_id="rid",
        prediction_version="pv9",
        generated_at="t",
        data_version="d",
        snapshot_at="s",
        fallback_used=False,
        decision="BET",
        tickets=[_ticket_win(hn=7, race_id="rid")],
        strategy_summary=PredictionStrategySummary(
            strategy_name="x",
            n_tickets=1,
            total_recommended_bet=100,
            budget_per_race=10000,
            budget_per_day=50000,
            caution_message="",
        ),
    )
    monkeypatch.setattr(
        mod,
        "get_latest_prediction",
        lambda *, user_id, race_id: pred if race_id == "rid" else None,
    )
    monkeypatch.setattr(
        mod,
        "fetch_payouts_for_race",
        lambda race_id: [
            {"race_id": "rid", "payout_type": "win", "horse_numbers": [7], "payout_amount": 800},
        ],
    )
    monkeypatch.setattr(
        mod,
        "fetch_race_result_top_places",
        lambda race_id: [],
    )
    res = evaluate_stored_prediction(user_id=TEST_USER_ID, race_id="rid", prediction_version=None)
    assert res.total_return_jpy == 800
    assert res.tickets[0].is_hit is True
