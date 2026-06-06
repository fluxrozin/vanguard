"""ライブ予測への portfolio ゲート接続テスト."""

from __future__ import annotations

import datetime
from pathlib import Path

from pytest_mock import MockerFixture

from vanguard.analysis.portfolio_simulator import NoBetConfig, PortfolioParams
from vanguard.models.prediction import PredictionTicket, RealtimeMlDiagnostics
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.services import prediction_service as ps


def _detail_two_horses() -> RaceDetail:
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
                odds=2.0,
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
                odds=5.0,
                popularity=2,
            ),
        ],
    )


def test_live_portfolio_gate_returns_no_bet(mocker: MockerFixture) -> None:
    detail = _detail_two_horses()
    params = PortfolioParams(
        kelly_bankroll=100_000,
        max_bet_per_race=5000,
        max_bet_per_day=180_000,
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
    mocker.patch(
        "vanguard.services.prediction_service._select_tickets_by_strategy_mode",
        return_value=([ticket], 1.0, [], [ticket]),
    )

    payload = ps._build_prediction_payload_from_resolved_candidates(
        detail=detail,
        data_version="dv1",
        snapshot_at="2026-01-01T00:00:00Z",
        fallback_used=False,
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        computed_minutes_before=30,
        applied_minutes_before=30,
        candidate_tickets=[ticket],
        source_path=None,
        bet_rating_win_probs={1: 0.51, 2: 0.49},
        params=params,
        strategy_mode="long_horizon",
        single_race_preset_for_response=None,
        single_race_applied_options=None,
        objective_name="expected_profit",
        show_wide_enabled=False,
        grade_special_target=False,
        ev_thresholds={"win": 1.0},
        budget_per_race=5000,
        budget_per_day=180_000,
        budget_override=None,
        max_tickets_override=None,
        feature_missing_rate=0.05,
    )

    assert payload.decision == "NO_BET"
    assert payload.no_bet_reason_code == "MIN_CONFIDENCE_GAP"
    assert payload.tickets == []
    assert payload.strategy_summary.strategy_name == "portfolio_opt_realtime"
    assert payload.reference_tickets is not None
    assert len(payload.reference_tickets) >= 1
    assert payload.entry_marks is not None
    assert payload.prediction_confidence_stars >= 1


def test_portfolio_gates_skip_when_only_odds_implied_probs_available(mocker: MockerFixture) -> None:
    """ML 勝率が無い経路ではオッズ暗黙確率で min_confidence_gap を誤発火しない。"""
    detail = _detail_two_horses()
    params = PortfolioParams(
        kelly_bankroll=100_000,
        max_bet_per_race=5000,
        max_bet_per_day=180_000,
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
    mocker.patch(
        "vanguard.services.prediction_service._pipeline_win_probabilities_by_horse",
        return_value=None,
    )
    mocker.patch(
        "vanguard.services.prediction_service._select_tickets_by_strategy_mode",
        return_value=([ticket], 1.0, [], [ticket]),
    )

    payload = ps._build_prediction_payload_from_resolved_candidates(
        detail=detail,
        data_version="dv1",
        snapshot_at="2026-01-01T00:00:00Z",
        fallback_used=True,
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=False),
        computed_minutes_before=30,
        applied_minutes_before=30,
        candidate_tickets=[ticket],
        source_path=Path("/tmp/pipeline.csv"),
        bet_rating_win_probs=None,
        params=params,
        strategy_mode="long_horizon",
        single_race_preset_for_response=None,
        single_race_applied_options=None,
        objective_name="expected_profit",
        show_wide_enabled=False,
        grade_special_target=False,
        ev_thresholds={"win": 1.0},
        budget_per_race=5000,
        budget_per_day=180_000,
        budget_override=None,
        max_tickets_override=None,
        feature_missing_rate=None,
    )

    assert payload.decision == "BET"
    assert payload.no_bet_reason_code is None
