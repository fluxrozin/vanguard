"""予測スナップショット永続化のユニットテスト."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.config import settings_api
from vanguard.main import app
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionStrategySummary,
)
from vanguard.services.prediction_snapshot_store import (
    delete_all_prediction_snapshots,
    delete_prediction_snapshot,
    list_prediction_snapshots,
    load_latest_prediction_snapshot_from_disk,
    read_prediction_snapshot,
    write_prediction_snapshot,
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


def test_write_read_roundtrip(mocker: MockerFixture, tmp_path: Path) -> None:
    """保存したスナップショットを race_id / version で読み戻せること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    latest = _minimal_latest(
        race_id=race_id,
        prediction_version="pred_aaaabbbb",
        generated_at="2026-05-10T12:00:00+09:00",
    )
    write_prediction_snapshot(latest)
    loaded = read_prediction_snapshot(race_id=race_id, prediction_version="pred_aaaabbbb")
    assert loaded is not None
    assert loaded.prediction_version == "pred_aaaabbbb"
    assert loaded.race_id == race_id


def test_read_refreshes_stale_no_bet_labels(mocker: MockerFixture, tmp_path: Path) -> None:
    """保存済みの古い見送り理由ラベルを読込時に正本へ更新すること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    race_dir = tmp_path / race_id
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
        __import__("json").dumps(stale_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    loaded = read_prediction_snapshot(race_id=race_id, prediction_version="pred_stale001")
    assert loaded is not None
    assert loaded.no_bet_reason_label == "現時点では優位性が低いため"
    assert loaded.no_bet_reason_label_by_bet_type == {"win": "単勝は優位性が低いため"}


def test_list_sorted_newest_first(mocker: MockerFixture, tmp_path: Path) -> None:
    """一覧が generated_at 降順であること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_old1111",
            generated_at="2026-05-10T10:00:00+09:00",
        )
    )
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_new2222",
            generated_at="2026-05-10T14:00:00+09:00",
        )
    )
    rows = list_prediction_snapshots(race_id=race_id)
    assert [r.prediction_version for r in rows] == ["pred_new2222", "pred_old1111"]


def test_load_latest_picks_newest(mocker: MockerFixture, tmp_path: Path) -> None:
    """load_latest が最も新しいスナップショットを返すこと."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_old1111",
            generated_at="2026-05-10T10:00:00+09:00",
        )
    )
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_new2222",
            generated_at="2026-05-10T14:00:00+09:00",
        )
    )
    latest = load_latest_prediction_snapshot_from_disk(race_id=race_id)
    assert latest is not None
    assert latest.prediction_version == "pred_new2222"


def test_api_get_snapshots(mocker: MockerFixture, tmp_path: Path) -> None:
    """GET /prediction/snapshots が一覧を返すこと."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_api0001",
            generated_at="2026-05-10T11:00:00+09:00",
        )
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
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_delete001",
            generated_at="2026-05-10T11:00:00+09:00",
        )
    )
    assert delete_prediction_snapshot(race_id=race_id, prediction_version="pred_delete001") is True
    assert read_prediction_snapshot(race_id=race_id, prediction_version="pred_delete001") is None


def test_delete_all_prediction_snapshots(mocker: MockerFixture, tmp_path: Path) -> None:
    """一括削除ですべてのスナップショットが消えること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_old1111",
            generated_at="2026-05-10T10:00:00+09:00",
        )
    )
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_new2222",
            generated_at="2026-05-10T14:00:00+09:00",
        )
    )
    deleted = delete_all_prediction_snapshots(race_id=race_id)
    assert sorted(deleted) == ["pred_new2222", "pred_old1111"]
    assert list_prediction_snapshots(race_id=race_id) == []


def test_api_delete_prediction_snapshot(mocker: MockerFixture, tmp_path: Path) -> None:
    """POST /prediction/{version}/delete が 200 を返すこと."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_id = "202605010811"
    write_prediction_snapshot(
        _minimal_latest(
            race_id=race_id,
            prediction_version="pred_api_del01",
            generated_at="2026-05-10T11:00:00+09:00",
        )
    )
    client = TestClient(app)
    res = client.post(f"/api/races/{race_id}/prediction/pred_api_del01/delete")
    assert res.status_code == 200
    body = res.json()
    assert body["deleted_count"] == 1
    assert body["deleted_versions"] == ["pred_api_del01"]
