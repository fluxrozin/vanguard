"""live_portfolio_gates の単体テスト."""

from __future__ import annotations

import datetime

from vanguard.analysis.live_portfolio_gates import evaluate_live_race_portfolio_no_bet_gates
from vanguard.analysis.portfolio_simulator import NoBetConfig, PortfolioParams
from vanguard.models.prediction import PredictionTicket
from vanguard.models.race import RaceDetail, RaceEntry


def _race_detail_two_horses(*, odds_a: float = 2.0, odds_b: float = 5.0) -> RaceDetail:
    return RaceDetail(
        race_id="202601010101",
        race_name="テスト",
        race_number=1,
        race_date=datetime.date(2026, 1, 1),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=2,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="A",
                sex="牡",
                age=4,
                jockey_name="J",
                trainer_name="T",
                impost_weight=57.0,
                odds=odds_a,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="B",
                sex="牡",
                age=4,
                jockey_name="K",
                trainer_name="T",
                impost_weight=57.0,
                odds=odds_b,
                popularity=2,
            ),
        ],
    )


def test_staking_halt_blocks_before_other_gates() -> None:
    """staking_mode=halt のとき他ゲートより先に staking_halt を返すこと."""
    detail = _race_detail_two_horses()
    params = PortfolioParams(staking_mode="halt")
    ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.2,
        recommended_bet_unit=1000,
        reason="test",
    )
    reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=[ticket],
        win_probs_by_horse={1: 0.70, 2: 0.30},
        feature_missing_rate=0.0,
        params=params,
    )
    assert reasons == ["staking_halt"]


def test_min_confidence_gap_blocks_when_gap_is_small() -> None:
    detail = _race_detail_two_horses()
    params = PortfolioParams(no_bet=NoBetConfig(min_confidence_gap=0.03))
    ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.2,
        recommended_bet_unit=1000,
        reason="test",
    )
    reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=[ticket],
        win_probs_by_horse={1: 0.51, 2: 0.49},
        feature_missing_rate=None,
        params=params,
    )
    assert "min_confidence_gap" in reasons


def test_feature_missing_skip_blocks_when_rate_exceeds_threshold() -> None:
    detail = _race_detail_two_horses()
    params = PortfolioParams(no_bet=NoBetConfig(skip_if_feature_missing_rate_gt=0.30))
    ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.2,
        recommended_bet_unit=1000,
        reason="test",
    )
    reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=[ticket],
        win_probs_by_horse={1: 0.70, 2: 0.30},
        feature_missing_rate=0.50,
        params=params,
    )
    assert "skip_if_feature_missing_rate_gt" in reasons


def test_gates_pass_when_metrics_are_healthy() -> None:
    detail = _race_detail_two_horses()
    params = PortfolioParams(
        no_bet=NoBetConfig(min_confidence_gap=0.03, skip_if_feature_missing_rate_gt=0.30, min_race_ev=-1.0)
    )
    ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.2,
        recommended_bet_unit=1000,
        reason="test",
    )
    reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=[ticket],
        win_probs_by_horse={1: 0.70, 2: 0.20},
        feature_missing_rate=0.10,
        params=params,
    )
    assert reasons == []


def test_maiden_race_skip_when_enabled() -> None:
    detail = RaceDetail(
        race_id="202601010105",
        race_name="2歳新馬",
        race_number=5,
        race_date=datetime.date(2026, 1, 1),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=2,
        condition_line="サラ系2歳 新馬 馬齢",
        eligibility_codes=["701"],
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="A",
                sex="牡",
                age=2,
                jockey_name="J",
                trainer_name="T",
                impost_weight=55.0,
                odds=5.0,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="B",
                sex="牡",
                age=2,
                jockey_name="K",
                trainer_name="T",
                impost_weight=55.0,
                odds=8.0,
                popularity=2,
            ),
        ],
    )
    params = PortfolioParams(
        skip_maiden_races_enabled=True,
        no_bet=NoBetConfig(min_confidence_gap=0.03, min_race_ev=-1.0),
    )
    ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.2,
        recommended_bet_unit=1000,
        reason="test",
    )
    reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=[ticket],
        win_probs_by_horse={1: 0.70, 2: 0.20},
        feature_missing_rate=0.05,
        params=params,
    )
    assert "race_type_skip" in reasons


def test_maiden_race_skip_drops_feature_missing_reason() -> None:
    detail = RaceDetail(
        race_id="202601010105",
        race_name="2歳新馬",
        race_number=5,
        race_date=datetime.date(2026, 1, 1),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=2,
        condition_line="サラ系2歳 新馬 馬齢",
        eligibility_codes=["701"],
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="A",
                sex="牡",
                age=2,
                jockey_name="J",
                trainer_name="T",
                impost_weight=55.0,
                odds=5.0,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="B",
                sex="牡",
                age=2,
                jockey_name="K",
                trainer_name="T",
                impost_weight=55.0,
                odds=8.0,
                popularity=2,
            ),
        ],
    )
    params = PortfolioParams(
        skip_maiden_races_enabled=True,
        no_bet=NoBetConfig(min_confidence_gap=0.03, min_race_ev=-1.0, skip_if_feature_missing_rate_gt=0.10),
    )
    ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.2,
        recommended_bet_unit=1000,
        reason="test",
    )
    reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=[ticket],
        win_probs_by_horse={1: 0.70, 2: 0.20},
        feature_missing_rate=0.171,
        params=params,
    )
    assert reasons == ["race_type_skip"]


def test_maiden_race_skip_without_win_probs() -> None:
    detail = RaceDetail(
        race_id="202601010106",
        race_name="2歳新馬",
        race_number=6,
        race_date=datetime.date(2026, 1, 1),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=2,
        condition_line="サラ系2歳 新馬 馬齢",
        eligibility_codes=["701"],
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="A",
                sex="牡",
                age=2,
                jockey_name="J",
                trainer_name="T",
                impost_weight=55.0,
                odds=5.0,
                popularity=1,
            ),
        ],
    )
    params = PortfolioParams(skip_maiden_races_enabled=True)
    reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=[],
        win_probs_by_horse=None,
        feature_missing_rate=0.171,
        params=params,
    )
    assert reasons == ["race_type_skip"]
