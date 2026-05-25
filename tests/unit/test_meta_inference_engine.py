"""meta_inference_engine のユニットテスト."""

from __future__ import annotations

from datetime import date

from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.services.meta_inference_engine import apply_meta_to_stage1_predictions


def test_apply_meta_returns_none_when_model_missing() -> None:
    """Meta 成果物未配置時は None を返し Stage1 を維持すること."""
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
    result = apply_meta_to_stage1_predictions(detail, stage1)
    assert result is None
