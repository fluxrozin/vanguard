"""予測履歴一覧への評価結果付与のユニットテスト."""

from __future__ import annotations

from pathlib import Path

from pytest_mock import MockerFixture

from tests.conftest import TEST_USER_ID
from tests.unit.test_prediction_snapshot_store import _bet_latest
from vanguard.config import settings_api
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.evaluation_snapshot_store import read_evaluation_snapshot
from vanguard.services.prediction_evaluation_service import enrich_pro_prediction_snapshot_list
from vanguard.services.prediction_service import list_user_prediction_snapshots
from vanguard.services.prediction_snapshot_store import write_prediction_snapshot


def _mock_payouts(mocker: MockerFixture, *, race_id: str) -> None:
    rows: list[PayoutRow] = [
        {"race_id": race_id, "payout_type": "win", "horse_numbers": [1], "payout_amount": 450},
    ]
    mocker.patch(
        "vanguard.services.prediction_evaluation_service.fetch_payouts_for_race",
        return_value=rows,
    )
    mocker.patch(
        "vanguard.services.prediction_evaluation_service.fetch_race_result_top_places",
        return_value=[
            {
                "finish_position": 1,
                "horse_number": 1,
                "horse_name": "勝ち馬",
            },
        ],
    )


def test_enrich_pro_snapshot_list_attaches_hit_for_bet(mocker: MockerFixture, tmp_path: Path) -> None:
    """購入推奨履歴に的中/外れが付与されること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    _mock_payouts(mocker, race_id=race_id)
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_list_hit",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    rows = list_user_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    enriched = enrich_pro_prediction_snapshot_list(
        user_id=TEST_USER_ID,
        race_id=race_id,
        rows=rows,
    )
    assert len(enriched) == 1
    assert enriched[0].evaluation_outcome == "hit"
    stored = read_evaluation_snapshot(
        user_id=TEST_USER_ID,
        race_id=race_id,
        prediction_version="pred_list_hit",
    )
    assert stored is not None


def test_enrich_pro_snapshot_list_no_outcome_without_payouts(
    mocker: MockerFixture,
    tmp_path: Path,
) -> None:
    """払戻未確定時は evaluation_outcome が null であること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010812"
    mocker.patch(
        "vanguard.services.prediction_evaluation_service.fetch_payouts_for_race",
        return_value=[],
    )
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_list_pending",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    rows = list_user_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    enriched = enrich_pro_prediction_snapshot_list(
        user_id=TEST_USER_ID,
        race_id=race_id,
        rows=rows,
    )
    assert enriched[0].evaluation_outcome is None
