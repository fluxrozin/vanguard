"""evaluation_snapshot_store のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.conftest import TEST_USER_ID
from vanguard.config import settings_api
from vanguard.models.prediction import (
    EvaluatedTicketResult,
    LatestPredictionResponse,
    PredictionEvaluationResponse,
    PredictionStrategySummary,
    PredictionTicket,
)
from vanguard.services.evaluation_snapshot_store import (
    read_evaluation_snapshot,
    write_evaluation_snapshot,
)
from vanguard.services.prediction_snapshot_store import (
    list_prediction_snapshots,
    race_snapshot_dir_for_race,
    write_prediction_snapshot,
)


def _minimal_latest(*, race_id: str, prediction_version: str) -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=prediction_version,
        generated_at="2026-01-01T00:00:00+09:00",
        data_version="dv",
        snapshot_at="2026-01-01T00:00:00+09:00",
        fallback_used=False,
        decision="BET",
        tickets=[
            PredictionTicket(
                race_id=race_id,
                horse_number=1,
                horse_name="A",
                bet_type="win",
                confidence=0.5,
                expected_return_index=1.1,
                recommended_bet_unit=100,
            )
        ],
        strategy_summary=PredictionStrategySummary(
            strategy_name="unit",
            n_tickets=1,
            total_recommended_bet=100,
            budget_per_race=2000,
            budget_per_day=30000,
            caution_message="",
        ),
    )


def _minimal_evaluation(*, race_id: str, prediction_version: str) -> PredictionEvaluationResponse:
    return PredictionEvaluationResponse(
        race_id=race_id,
        prediction_version=prediction_version,
        total_stake_jpy=100,
        total_return_jpy=0,
        total_profit_jpy=-100,
        recovery_rate=0.0,
        result_places=[],
        tickets=[
            EvaluatedTicketResult(
                ticket_index=0,
                bet_type="win",
                horse_number=1,
                recommended_bet_unit=100,
                is_hit=False,
                payout_amount_per_100=0,
                return_jpy=0,
                profit_jpy=-100,
            )
        ],
    )


def test_write_read_evaluation_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """評価 JSON の書き込みと読み戻しが一致すること."""
    monkeypatch.setattr(settings_api, "prediction_snapshots_dir", tmp_path)
    ev = _minimal_evaluation(race_id="rid_ev1", prediction_version="pred_ev1")
    write_evaluation_snapshot(user_id=TEST_USER_ID, evaluation=ev)
    got = read_evaluation_snapshot(
        user_id=TEST_USER_ID,
        race_id="rid_ev1",
        prediction_version="pred_ev1",
    )
    assert got == ev
    path = race_snapshot_dir_for_race(user_id=TEST_USER_ID, race_id="rid_ev1") / "pred_ev1.evaluation.json"
    assert path.is_file()


def test_list_prediction_snapshots_ignores_evaluation_sidecar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """スナップショット一覧が .evaluation.json を含まないこと."""
    monkeypatch.setattr(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "rid_list_ev"
    pv = "pred_pair1"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(race_id=race_id, prediction_version=pv),
    )
    write_evaluation_snapshot(
        user_id=TEST_USER_ID,
        evaluation=_minimal_evaluation(race_id=race_id, prediction_version=pv),
    )
    rows = list_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    assert len(rows) == 1
    assert rows[0].prediction_version == pv


def test_read_evaluation_rejects_race_id_mismatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ファイル内容の race_id が要求と異なる場合は None を返すこと."""
    monkeypatch.setattr(settings_api, "prediction_snapshots_dir", tmp_path)
    ev = _minimal_evaluation(race_id="rid_ok", prediction_version="pred_x")
    write_evaluation_snapshot(user_id=TEST_USER_ID, evaluation=ev)
    race_dir = race_snapshot_dir_for_race(user_id=TEST_USER_ID, race_id="rid_ok")
    path = race_dir / "pred_x.evaluation.json"
    text = path.read_text(encoding="utf-8").replace('"rid_ok"', '"rid_other"', 1)
    path.write_text(text, encoding="utf-8")
    assert (
        read_evaluation_snapshot(
            user_id=TEST_USER_ID,
            race_id="rid_ok",
            prediction_version="pred_x",
        )
        is None
    )
