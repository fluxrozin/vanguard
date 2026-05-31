"""出馬表 entry_snapshot 捕捉の単体テスト."""

import datetime

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import RealtimeMlDiagnostics
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.services import prediction_service


def _sample_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202605291201",
        race_name="テスト",
        race_number=1,
        race_date=datetime.date(2026, 5, 29),
        course_name="中山",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=1,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="サンプル",
                sex="牡",
                age=4,
                jockey_name="騎手",
                trainer_name="調教師",
                impost_weight=57.0,
                odds=3.5,
                popularity=1,
            ),
        ],
    )


def test_capture_entry_snapshot_deep_copies_entries() -> None:
    """capture_entry_snapshot は参照共有せずオッズ等を保持すること."""
    detail = _sample_detail()
    snapshot = prediction_service.capture_entry_snapshot(detail)
    detail.entries[0].odds = 99.0
    assert snapshot[0].odds == 3.5
    assert snapshot[0].horse_name == "サンプル"


def test_derive_popularity_from_win_odds_handles_ties() -> None:
    """同オッズの馬は同一人気になること."""
    entries = [
        RaceEntry(
            bracket_number=1,
            horse_number=1,
            horse_name="A",
            sex="牡",
            age=4,
            jockey_name="騎手",
            trainer_name="調教師",
            impost_weight=57.0,
            odds=4.0,
            popularity=None,
        ),
        RaceEntry(
            bracket_number=2,
            horse_number=2,
            horse_name="B",
            sex="牡",
            age=4,
            jockey_name="騎手",
            trainer_name="調教師",
            impost_weight=57.0,
            odds=4.0,
            popularity=None,
        ),
        RaceEntry(
            bracket_number=3,
            horse_number=3,
            horse_name="C",
            sex="牡",
            age=4,
            jockey_name="騎手",
            trainer_name="調教師",
            impost_weight=57.0,
            odds=8.0,
            popularity=None,
        ),
    ]
    derived = prediction_service._derive_popularity_from_win_odds(entries)
    assert derived[0].popularity == 1
    assert derived[1].popularity == 1
    assert derived[2].popularity == 3


def test_build_prediction_payload_includes_entry_snapshot(monkeypatch) -> None:
    """新規予測ペイロードに entry_snapshot が含まれること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setattr(prediction_service, "_load_portfolio_params", lambda: PortfolioParams())
    detail = _sample_detail()
    monkeypatch.setattr(
        prediction_service,
        "_apply_runtime_snapshot_odds",
        lambda d: (d, 30, 30, []),
    )
    monkeypatch.setattr(
        prediction_service,
        "_resolve_primary_candidate_tickets_for_payload",
        lambda **_kwargs: ([], None, None, False, RealtimeMlDiagnostics()),
    )
    monkeypatch.setattr(prediction_service, "_register_fallback_event", lambda **_kwargs: (False, {}))

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-05-29T12:00:00+00:00",
        allow_fallback=False,
    )
    assert payload.entry_snapshot is not None
    assert len(payload.entry_snapshot) == 1
    assert payload.entry_snapshot[0].odds == 3.5
