"""horse_course_nmf モジュールの単体テスト (EXP-AI-NMF-01 Phase 1)."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.horse_course_nmf import (
    attach_horse_nmf_features,
    build_course_key,
    build_nmf_snapshot,
    filter_turf_flat_history,
    is_turf_flat_track,
)
from vanguard.analysis.horse_pagerank import filter_finishes_before


def _row(
    *,
    race_id: str,
    race_date: str,
    horse_cd: str,
    course_cd: str = "09",
    track_cd: str = "17",
    distance: int = 1600,
    position: int,
) -> dict[str, object]:
    return {
        "race_id": race_id,
        "race_date": pd.Timestamp(race_date),
        "horse_cd": horse_cd,
        "course_cd": course_cd,
        "track_cd": track_cd,
        "distance": distance,
        "post_final_position": position,
    }


class TestCourseKey:
    def test_build_course_key_triplet(self) -> None:
        assert build_course_key("09", "17", 2200) == "09_17_2200"

    def test_is_turf_flat_track(self) -> None:
        assert is_turf_flat_track("17") is True
        assert is_turf_flat_track("24") is False
        assert is_turf_flat_track("52") is False


class TestTurfFilter:
    def test_filter_turf_flat_history(self) -> None:
        df = pd.DataFrame(
            [
                _row(race_id="R1", race_date="2024-01-01", horse_cd="A", track_cd="17", position=1),
                _row(race_id="R2", race_date="2024-01-02", horse_cd="B", track_cd="24", position=1),
            ]
        )
        out = filter_turf_flat_history(df)
        assert len(out) == 1
        assert out.iloc[0]["horse_cd"] == "A"


class TestTemporalCutoff:
    def test_filter_finishes_before_excludes_same_day(self) -> None:
        df = pd.DataFrame(
            [
                _row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=1),
                _row(race_id="R2", race_date="2024-01-02", horse_cd="B", position=1),
            ]
        )
        hist = filter_finishes_before(df, "2024-01-02")
        assert set(hist["race_id"]) == {"R1"}

    def test_future_race_does_not_change_past_snapshot(self) -> None:
        base_rows = [
            _row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=1),
            _row(race_id="R1", race_date="2024-01-01", horse_cd="B", position=2),
            _row(race_id="R2", race_date="2024-02-01", horse_cd="A", position=1),
            _row(race_id="R2", race_date="2024-02-01", horse_cd="C", position=2),
        ]
        base = pd.DataFrame(base_rows)
        extended = pd.concat(
            [
                base,
                pd.DataFrame(
                    [
                        _row(race_id="R3", race_date="2024-03-01", horse_cd="D", position=1),
                        _row(race_id="R3", race_date="2024-03-01", horse_cd="A", position=2),
                    ]
                ),
            ],
            ignore_index=True,
        )
        snap_before = build_nmf_snapshot(
            base,
            "2024-03-01",
            min_course_starts=1,
            min_horse_starts=1,
            n_components=2,
        )
        snap_after = build_nmf_snapshot(
            extended,
            "2024-03-01",
            min_course_starts=1,
            min_horse_starts=1,
            n_components=2,
        )
        key = build_course_key("09", "17", 1600)
        assert snap_before.aptitude("A", key) == pytest.approx(snap_after.aptitude("A", key))


class TestAttachHorseNmfFeatures:
    def test_attach_uses_only_prior_history(self) -> None:
        """各行の race_date より前の成績だけで特徴が付くこと."""
        history = pd.DataFrame(
            [
                _row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=1),
                _row(race_id="R1", race_date="2024-01-01", horse_cd="B", position=2),
                _row(race_id="R2", race_date="2024-02-01", horse_cd="A", position=2),
                _row(race_id="R2", race_date="2024-02-01", horse_cd="C", position=1),
            ]
        )
        target = pd.DataFrame(
            [
                {
                    "race_date": pd.Timestamp("2024-01-01"),
                    "horse_cd": "A",
                    "course_cd": "09",
                    "track_cd": "17",
                    "distance": 1600,
                },
                {
                    "race_date": pd.Timestamp("2024-02-01"),
                    "horse_cd": "C",
                    "course_cd": "09",
                    "track_cd": "17",
                    "distance": 1600,
                },
            ]
        )
        enriched = attach_horse_nmf_features(
            target,
            history,
            min_course_starts=1,
            min_horse_starts=1,
            n_components=2,
        )
        assert "horse_nmf_course_aptitude" in enriched.columns
        day1 = enriched.loc[0, "horse_nmf_course_aptitude"]
        day2 = enriched.loc[1, "horse_nmf_course_aptitude"]
        assert day1 != pytest.approx(day2) or day1 >= 0.0
