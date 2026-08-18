"""予測スナップショット永続化のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from tests.conftest import TEST_USER_ID
from vanguard.config import settings_api
from vanguard.main import app
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionStrategySummary,
    PredictionTicket,
)
from vanguard.services import prediction_service
from vanguard.services.prediction_service import list_user_prediction_snapshots
from vanguard.services.prediction_snapshot_store import (
    delete_all_prediction_snapshots,
    delete_prediction_snapshot,
    list_prediction_snapshots,
    load_latest_prediction_snapshot_from_disk,
    load_legacy_adopted_prediction_snapshot_from_disk,
    read_prediction_snapshot,
    read_pro_adopted_prediction,
    resolve_default_pro_prediction_version,
    snapshot_list_item_from_latest,
    write_prediction_snapshot,
    write_pro_adopted_prediction,
)


def _minimal_latest(
    *,
    race_id: str,
    prediction_version: str,
    generated_at: str,
) -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=prediction_version,
        generated_at=generated_at,
        data_version="dv_test",
        snapshot_at=generated_at,
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        strategy_summary=PredictionStrategySummary(
            strategy_name="unit_test",
            strategy_mode="long_horizon",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=2000,
            budget_per_day=30000,
            caution_message="",
        ),
        bet_recommendation_score=0,
        bet_recommendation_stars=0,
    )


def test_snapshot_list_item_no_bet_ignores_reference_tickets() -> None:
    """見送り run の履歴行は reference_tickets を点数・金額に含めないこと."""
    latest = _minimal_latest(
        race_id="202605010811",
        prediction_version="pred_ref001",
        generated_at="2026-05-10T12:00:00+09:00",
    ).model_copy(
        update={
            "reference_tickets": [
                PredictionTicket(
                    race_id="202605010811",
                    horse_number=1,
                    horse_name="テスト",
                    bet_type="win",
                    confidence=0.3,
                    expected_return_index=1.1,
                    recommended_bet_unit=500,
                ),
            ],
            "strategy_summary": PredictionStrategySummary(
                strategy_name="unit_test",
                strategy_mode="long_horizon",
                n_tickets=1,
                total_recommended_bet=500,
                budget_per_race=2000,
                budget_per_day=30000,
                caution_message="",
            ),
        },
    )
    row = snapshot_list_item_from_latest(latest)
    assert row.ticket_count == 0
    assert row.total_recommended_bet == 0
    assert row.bet_recommendation_stars == 0
    assert row.prediction_confidence_stars == 0
    assert row.data_version == "dv_test"
    assert row.snapshot_at == "2026-05-10T12:00:00+09:00"


def test_write_read_roundtrip(mocker: MockerFixture, tmp_path: Path) -> None:
    """保存したスナップショットを race_id / version で読み戻せること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    latest = _minimal_latest(
        race_id=race_id,
        prediction_version="pred_aaaabbbb",
        generated_at="2026-05-10T12:00:00+09:00",
    )
    write_prediction_snapshot(user_id=TEST_USER_ID, latest=latest)
    loaded = read_prediction_snapshot(
        user_id=TEST_USER_ID,
        race_id=race_id,
        prediction_version="pred_aaaabbbb",
    )
    assert loaded is not None
    assert loaded.prediction_version == "pred_aaaabbbb"
    assert loaded.race_id == race_id


def test_read_refreshes_stale_no_bet_labels(mocker: MockerFixture, tmp_path: Path) -> None:
    """保存済みの古い見送り理由ラベルを読込時に正本へ更新すること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    race_dir = tmp_path / TEST_USER_ID / race_id
    race_dir.mkdir(parents=True)
    stale_payload = {
        **_minimal_latest(
            race_id=race_id,
            prediction_version="pred_stale001",
            generated_at="2026-05-10T12:00:00+09:00",
        ).model_dump(),
        "no_bet_reason_code": "EV_BELOW_THRESHOLD",
        "no_bet_reason_label": "現時点では優位性が弱いため",
        "no_bet_reason_code_by_bet_type": {"win": "WIN_EV_BELOW_THRESHOLD"},
        "no_bet_reason_label_by_bet_type": {"win": "単勝は優位性が弱いため"},
    }
    (race_dir / "pred_stale001.json").write_text(
        json.dumps(stale_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    loaded = read_prediction_snapshot(
        user_id=TEST_USER_ID,
        race_id=race_id,
        prediction_version="pred_stale001",
    )
    assert loaded is not None
    assert loaded.no_bet_reason_label == "現時点では優位性が低いため"
    assert loaded.no_bet_reason_label_by_bet_type == {"win": "優位性が低いため"}


def test_list_sorted_newest_first(mocker: MockerFixture, tmp_path: Path) -> None:
    """一覧が generated_at 降順であること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_old1111",
            generated_at="2026-05-10T10:00:00+09:00",
        ),
    )
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_new2222",
            generated_at="2026-05-10T14:00:00+09:00",
        ),
    )
    rows = list_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    assert [r.prediction_version for r in rows] == ["pred_new2222", "pred_old1111"]


def test_load_latest_picks_newest(mocker: MockerFixture, tmp_path: Path) -> None:
    """load_latest が最も新しいスナップショットを返すこと."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_old1111",
            generated_at="2026-05-10T10:00:00+09:00",
        ),
    )
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_new2222",
            generated_at="2026-05-10T14:00:00+09:00",
        ),
    )
    latest = load_latest_prediction_snapshot_from_disk(user_id=TEST_USER_ID, race_id=race_id)
    assert latest is not None
    assert latest.prediction_version == "pred_new2222"


def test_legacy_global_snapshots_not_visible_to_user(mocker: MockerFixture, tmp_path: Path) -> None:
    """マルチユーザー化前のグローバル履歴は認証ユーザー向け API から見えないこと."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    legacy_dir = tmp_path / race_id
    legacy_dir.mkdir(parents=True)
    legacy_latest = _minimal_latest(
        race_id=race_id,
        prediction_version="pred_legacy01",
        generated_at="2026-05-10T12:00:00+09:00",
    )
    (legacy_dir / "pred_legacy01.json").write_text(
        legacy_latest.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )

    assert list_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id) == []
    assert load_latest_prediction_snapshot_from_disk(user_id=TEST_USER_ID, race_id=race_id) is None

    legacy_loaded = load_legacy_adopted_prediction_snapshot_from_disk(race_id=race_id)
    assert legacy_loaded is not None
    assert legacy_loaded.prediction_version == "pred_legacy01"


def test_api_get_snapshots(mocker: MockerFixture, tmp_path: Path) -> None:
    """GET /prediction/snapshots が一覧を返すこと."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_api0001",
            generated_at="2026-05-10T11:00:00+09:00",
        ),
    )
    client = TestClient(app)
    res = client.get(f"/api/races/{race_id}/prediction/snapshots")
    assert res.status_code == 200
    body = res.json()
    assert len(body) == 1
    assert body[0]["prediction_version"] == "pred_api0001"
    assert body[0]["decision"] == "NO_BET"


def test_delete_prediction_snapshot_removes_file(mocker: MockerFixture, tmp_path: Path) -> None:
    """単一スナップショット削除で JSON が消えること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_delete001",
            generated_at="2026-05-10T11:00:00+09:00",
        ),
    )
    assert (
        delete_prediction_snapshot(
            user_id=TEST_USER_ID,
            race_id=race_id,
            prediction_version="pred_delete001",
        )
        is True
    )
    assert (
        read_prediction_snapshot(
            user_id=TEST_USER_ID,
            race_id=race_id,
            prediction_version="pred_delete001",
        )
        is None
    )


def test_delete_all_prediction_snapshots(mocker: MockerFixture, tmp_path: Path) -> None:
    """一括削除ですべてのスナップショットが消えること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_old1111",
            generated_at="2026-05-10T10:00:00+09:00",
        ),
    )
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_new2222",
            generated_at="2026-05-10T14:00:00+09:00",
        ),
    )
    deleted = delete_all_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    assert sorted(deleted) == ["pred_new2222", "pred_old1111"]
    assert list_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id) == []


def test_api_delete_prediction_snapshot(mocker: MockerFixture, tmp_path: Path) -> None:
    """POST /prediction/{version}/delete が 200 を返すこと."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_api_del01",
            generated_at="2026-05-10T11:00:00+09:00",
        ),
    )
    client = TestClient(app)
    res = client.post(f"/api/races/{race_id}/prediction/pred_api_del01/delete")
    assert res.status_code == 200
    body = res.json()
    assert body["deleted_count"] == 1
    assert body["deleted_versions"] == ["pred_api_del01"]


def _bet_latest(
    *,
    race_id: str,
    prediction_version: str,
    generated_at: str,
) -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=prediction_version,
        generated_at=generated_at,
        data_version="dv_test",
        snapshot_at=generated_at,
        fallback_used=False,
        decision="BET",
        tickets=[
            PredictionTicket(
                race_id=race_id,
                horse_number=1,
                horse_name="テスト",
                bet_type="win",
                confidence=0.3,
                expected_return_index=1.1,
                recommended_bet_unit=500,
            ),
        ],
        strategy_summary=PredictionStrategySummary(
            strategy_name="unit_test",
            strategy_mode="long_horizon",
            n_tickets=1,
            total_recommended_bet=500,
            budget_per_race=2000,
            budget_per_day=30000,
            caution_message="",
        ),
        bet_recommendation_score=50,
        bet_recommendation_stars=3,
    )


def test_bet_snapshot_auto_adopts(mocker: MockerFixture, tmp_path: Path) -> None:
    """BET 保存時に自動採用されること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_bet001",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    adopted = read_pro_adopted_prediction(user_id=TEST_USER_ID, race_id=race_id)
    assert adopted is not None
    assert adopted.prediction_version == "pred_bet001"
    assert adopted.source == "auto"
    rows = list_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    assert rows[0].is_adopted is True


def test_manual_adopt_and_default_version(mocker: MockerFixture, tmp_path: Path) -> None:
    """手動採用が一覧と既定版解決に反映されること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_old1111",
            generated_at="2026-05-10T10:00:00+09:00",
        ),
    )
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_new2222",
            generated_at="2026-05-10T14:00:00+09:00",
        ),
    )
    write_pro_adopted_prediction(
        user_id=TEST_USER_ID,
        race_id=race_id,
        prediction_version="pred_old1111",
        source="manual",
    )
    assert resolve_default_pro_prediction_version(user_id=TEST_USER_ID, race_id=race_id) == "pred_old1111"
    rows = list_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    adopted_rows = [row for row in rows if row.is_adopted]
    assert len(adopted_rows) == 1
    assert adopted_rows[0].prediction_version == "pred_old1111"


def test_resolve_default_prefers_latest_auto_without_adopted(mocker: MockerFixture, tmp_path: Path) -> None:
    """未採用時は手動 run より自動予測 run を既定版とする."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010812"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_manual001",
            generated_at="2026-05-10T14:00:00+09:00",
        ).model_copy(update={"prediction_source": "manual"}),
    )
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_auto001",
            generated_at="2026-05-10T13:00:00+09:00",
        ).model_copy(update={"prediction_source": "auto"}),
    )
    assert resolve_default_pro_prediction_version(user_id=TEST_USER_ID, race_id=race_id) == "pred_auto001"


def test_delete_adopted_snapshot_clears_adopted(mocker: MockerFixture, tmp_path: Path) -> None:
    """採用版削除時に adopted.json も消えること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_bet002",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    assert (
        delete_prediction_snapshot(
            user_id=TEST_USER_ID,
            race_id=race_id,
            prediction_version="pred_bet002",
        )
        is True
    )
    assert read_pro_adopted_prediction(user_id=TEST_USER_ID, race_id=race_id) is None


def test_api_adopted_prediction_endpoints(mocker: MockerFixture, tmp_path: Path) -> None:
    """採用予測 GET/PUT API が動作すること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_adopt01",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    client = TestClient(app)
    get_res = client.get(f"/api/races/{race_id}/prediction/adopted")
    assert get_res.status_code == 200
    assert get_res.json()["prediction_version"] == "pred_adopt01"

    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_adopt02",
            generated_at="2026-05-10T13:00:00+09:00",
        ),
    )
    put_res = client.put(
        f"/api/races/{race_id}/prediction/adopted",
        json={"prediction_version": "pred_adopt01"},
    )
    assert put_res.status_code == 200
    assert put_res.json()["source"] == "manual"
    snapshots = client.get(f"/api/races/{race_id}/prediction/snapshots")
    adopted_rows = [row for row in snapshots.json() if row["is_adopted"]]
    assert len(adopted_rows) == 1
    assert adopted_rows[0]["prediction_version"] == "pred_adopt01"

    delete_res = client.delete(f"/api/races/{race_id}/prediction/adopted")
    assert delete_res.status_code == 200
    assert delete_res.json()["cleared"] is True
    assert client.get(f"/api/races/{race_id}/prediction/adopted").status_code == 404
    snapshots_after_clear = client.get(f"/api/races/{race_id}/prediction/snapshots")
    assert all(not row["is_adopted"] for row in snapshots_after_clear.json())


def test_list_user_prediction_snapshots_includes_memory_when_disk_empty(
    mocker: MockerFixture,
    tmp_path: Path,
) -> None:
    """ディスクが空でもメモリキャッシュの予測を履歴一覧に含めること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    latest = _minimal_latest(
        race_id=race_id,
        prediction_version="pred_memory01",
        generated_at="2026-05-10T12:00:00+09:00",
    )
    cache_key = f"{TEST_USER_ID}:pro:{race_id}"
    prediction_service._predictions_by_race[cache_key] = {
        latest.prediction_version: latest,
    }
    prediction_service._latest_predictions[cache_key] = latest

    assert list_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id) == []
    rows = list_user_prediction_snapshots(user_id=TEST_USER_ID, race_id=race_id)
    assert len(rows) == 1
    assert rows[0].prediction_version == "pred_memory01"
