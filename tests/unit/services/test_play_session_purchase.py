"""PLAY mode 分析・購入分離の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.conftest import TEST_USER_ID
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionStrategySummary,
    PredictionTicket,
)
from vanguard.services.play_session_service import (
    PlaySessionServiceError,
    commit_play_race_purchase,
    create_play_session,
    load_play_session,
    pass_play_race_purchase,
    register_play_prediction_outcome,
    write_play_prediction_snapshot,
)


def _strategy_summary(*, n_tickets: int, total: int) -> PredictionStrategySummary:
    return PredictionStrategySummary(
        strategy_name="portfolio_opt_realtime",
        strategy_mode="long_horizon",
        n_tickets=n_tickets,
        total_recommended_bet=total,
        budget_per_race=1000,
        budget_per_day=5000,
        caution_message="test",
    )


def _bet_latest(*, session_id: str, race_id: str, version: str, stake: int) -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=version,
        generated_at="2026-05-26T00:00:00+00:00",
        data_version="dv1",
        snapshot_at="2026-05-26T00:00:00+00:00",
        fallback_used=False,
        decision="BET",
        tickets=[
            PredictionTicket(
                race_id=race_id,
                horse_number=1,
                horse_name="テストホース",
                bet_type="win",
                confidence=0.35,
                expected_return_index=1.2,
                recommended_bet_unit=stake,
            ),
        ],
        strategy_summary=_strategy_summary(n_tickets=1, total=stake),
        session_mode="play",
        play_session_id=session_id,
    )


def _no_bet_latest(*, session_id: str, race_id: str, version: str) -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=version,
        generated_at="2026-05-26T00:00:00+00:00",
        data_version="dv1",
        snapshot_at="2026-05-26T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="NO_CANDIDATE",
        no_bet_reason_label="候補なし",
        tickets=[],
        strategy_summary=_strategy_summary(n_tickets=0, total=0),
        session_mode="play",
        play_session_id=session_id,
    )


def test_play_predict_does_not_deduct_until_purchase(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """BET 予測記録時点では残額を減算せず、購入確定時のみ控除すること."""
    from vanguard.config import settings_api

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)
    latest = _bet_latest(session_id=session.session_id, race_id="202605230412", version="pv1", stake=500)
    write_play_prediction_snapshot(session_id=session.session_id, latest=latest)
    updated = register_play_prediction_outcome(session_id=session.session_id, latest=latest)

    assert updated.remaining_budget_jpy == 5000
    assert updated.race_decisions["202605230412"].status == "pending"

    committed = commit_play_race_purchase(
        session_id=session.session_id,
        race_id="202605230412",
        prediction_version="pv1",
    )
    assert committed.remaining_budget_jpy == 4500
    assert committed.race_decisions["202605230412"].status == "committed"
    assert committed.race_decisions["202605230412"].spent_jpy == 500


def test_play_pass_after_bet_keeps_balance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """BET 後に見送り確定した場合、残額は変わらないこと."""
    from vanguard.config import settings_api

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=3000)
    latest = _bet_latest(session_id=session.session_id, race_id="R1", version="pv1", stake=300)
    write_play_prediction_snapshot(session_id=session.session_id, latest=latest)
    register_play_prediction_outcome(session_id=session.session_id, latest=latest)

    passed = pass_play_race_purchase(
        session_id=session.session_id,
        race_id="R1",
        prediction_version="pv1",
    )
    assert passed.remaining_budget_jpy == 3000
    assert passed.race_decisions["R1"].status == "passed"


def test_play_no_bet_does_not_lock_race(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """NO_BET 予測は race_decisions を確定せず、残額も動かさないこと."""
    from vanguard.config import settings_api

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=2000)
    latest = _no_bet_latest(session_id=session.session_id, race_id="R2", version="pv2")
    write_play_prediction_snapshot(session_id=session.session_id, latest=latest)
    updated = register_play_prediction_outcome(session_id=session.session_id, latest=latest)

    assert updated.remaining_budget_jpy == 2000
    assert "R2" not in updated.race_decisions


def test_play_re_predict_after_no_bet_updates_to_pending(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """NO_BET 後に BET 再予測すると pending になること."""
    from vanguard.config import settings_api
    from vanguard.services.play_session_service import is_play_race_resolved

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=2000)
    race_id = "R2"
    no_bet = _no_bet_latest(session_id=session.session_id, race_id=race_id, version="pv1")
    write_play_prediction_snapshot(session_id=session.session_id, latest=no_bet)
    register_play_prediction_outcome(session_id=session.session_id, latest=no_bet)

    bet = _bet_latest(session_id=session.session_id, race_id=race_id, version="pv2", stake=200)
    write_play_prediction_snapshot(session_id=session.session_id, latest=bet)
    updated = register_play_prediction_outcome(session_id=session.session_id, latest=bet)

    assert updated.race_decisions[race_id].status == "pending"
    assert updated.race_decisions[race_id].prediction_version == "pv2"
    assert not is_play_race_resolved(updated, race_id)


def test_play_no_bet_clears_pending_bet(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """BET pending 後の NO_BET 再予測で pending が解除されること."""
    from vanguard.config import settings_api

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=2000)
    race_id = "R5"
    bet = _bet_latest(session_id=session.session_id, race_id=race_id, version="pv1", stake=200)
    write_play_prediction_snapshot(session_id=session.session_id, latest=bet)
    register_play_prediction_outcome(session_id=session.session_id, latest=bet)

    no_bet = _no_bet_latest(session_id=session.session_id, race_id=race_id, version="pv2")
    write_play_prediction_snapshot(session_id=session.session_id, latest=no_bet)
    updated = register_play_prediction_outcome(session_id=session.session_id, latest=no_bet)

    assert race_id not in updated.race_decisions


def test_play_pass_locks_re_predict(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """見送り確定後は is_play_race_resolved が true になること."""
    from vanguard.config import settings_api
    from vanguard.services.play_session_service import is_play_race_resolved

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=3000)
    latest = _bet_latest(session_id=session.session_id, race_id="R1", version="pv1", stake=300)
    write_play_prediction_snapshot(session_id=session.session_id, latest=latest)
    register_play_prediction_outcome(session_id=session.session_id, latest=latest)
    passed = pass_play_race_purchase(
        session_id=session.session_id,
        race_id="R1",
        prediction_version="pv1",
    )

    assert is_play_race_resolved(passed, "R1")
    unchanged = register_play_prediction_outcome(
        session_id=session.session_id,
        latest=_bet_latest(session_id=session.session_id, race_id="R1", version="pv2", stake=300),
    )
    assert unchanged.race_decisions["R1"].status == "passed"
    assert unchanged.race_decisions["R1"].prediction_version == "pv1"


def test_play_double_purchase_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """確定済みレースへの再購入確定は拒否されること."""
    from vanguard.config import settings_api

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)
    latest = _bet_latest(session_id=session.session_id, race_id="R3", version="pv1", stake=100)
    write_play_prediction_snapshot(session_id=session.session_id, latest=latest)
    register_play_prediction_outcome(session_id=session.session_id, latest=latest)
    commit_play_race_purchase(
        session_id=session.session_id,
        race_id="R3",
        prediction_version="pv1",
    )

    with pytest.raises(PlaySessionServiceError) as exc_info:
        pass_play_race_purchase(
            session_id=session.session_id,
            race_id="R3",
            prediction_version="pv1",
        )
    assert exc_info.value.code == "PLAY_RACE_ALREADY_RESOLVED"


def test_play_purchase_rejects_insufficient_balance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """残額不足時は購入確定できないこと."""
    from vanguard.config import settings_api

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=200)
    latest = _bet_latest(session_id=session.session_id, race_id="R4", version="pv1", stake=500)
    write_play_prediction_snapshot(session_id=session.session_id, latest=latest)
    register_play_prediction_outcome(session_id=session.session_id, latest=latest)

    with pytest.raises(PlaySessionServiceError) as exc_info:
        commit_play_race_purchase(
            session_id=session.session_id,
            race_id="R4",
            prediction_version="pv1",
        )
    assert exc_info.value.code == "PLAY_INSUFFICIENT_BALANCE"
    reloaded = load_play_session(session.session_id)
    assert reloaded is not None
    assert reloaded.remaining_budget_jpy == 200
