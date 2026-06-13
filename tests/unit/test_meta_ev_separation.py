"""M-10 案 A: Meta/EV 分離のユニットテスト."""

from __future__ import annotations

from datetime import date

from vanguard.analysis.single_race_optimizer import _ticket_selection_rank_weight
from vanguard.models.prediction import PredictionTicket
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.services.meta_inference_engine import resolve_meta_ev_separation


def test_resolve_meta_ev_separation_returns_none_without_model() -> None:
    detail = RaceDetail(
        race_id="202605010101",
        race_name="テスト",
        race_number=1,
        race_date=date(2026, 5, 1),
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
                jockey_name="J1",
                trainer_name="T1",
                impost_weight=57.0,
                odds=3.0,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="B",
                sex="牝",
                age=4,
                jockey_name="J2",
                trainer_name="T2",
                impost_weight=57.0,
                odds=5.0,
                popularity=2,
            ),
        ],
    )
    stage1 = [(1, 0.6), (2, 0.4)]
    assert resolve_meta_ev_separation(detail, stage1) is None


def test_ticket_selection_rank_weight_prefers_meta_weight() -> None:
    ticket = PredictionTicket(
        race_id="r1",
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.1,
        recommended_bet_unit=100,
        selection_weight=0.9,
    )
    assert _ticket_selection_rank_weight(ticket) == 0.9


def test_ticket_selection_rank_weight_falls_back_to_confidence() -> None:
    ticket = PredictionTicket(
        race_id="r1",
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.35,
        expected_return_index=1.1,
        recommended_bet_unit=100,
    )
    assert _ticket_selection_rank_weight(ticket) == 0.35
