"""F3 / A4-3 EV レーンの単体テスト."""

from __future__ import annotations

import datetime as dt

from vanguard.analysis.f3_a4_ev_lane_shadow import (
    _build_recommendation,
    _stage_from_rows,
    build_runners_from_detail_and_probs,
)
from vanguard.models.race import RaceDetail, RaceEntry


def _entry(horse_number: int, name: str, odds: float, popularity: int) -> RaceEntry:
    return RaceEntry(
        horse_number=horse_number,
        horse_name=name,
        bracket_number=horse_number,
        odds=odds,
        popularity=popularity,
        sex="牡",
        age=4,
        jockey_name="J",
        trainer_name="T",
        impost_weight=55.0,
    )


def _detail() -> RaceDetail:
    return RaceDetail(
        race_id="202607180201",
        race_name="テスト",
        race_number=1,
        race_date=dt.date(2026, 7, 18),
        course_name="福島",
        track_type="芝",
        distance=1200,
        track_condition="良",
        weather="晴",
        starter_count=3,
        entries=[
            _entry(1, "A", 3.0, 1),
            _entry(2, "B", 5.0, 2),
            _entry(3, "C", 10.0, 3),
        ],
    )


def test_build_runners_from_detail_and_probs_orders_by_prob() -> None:
    runners = build_runners_from_detail_and_probs(
        detail=_detail(),
        win_probs_by_horse={1: 0.2, 2: 0.5, 3: 0.3},
    )
    assert [r[0] for r in runners] == [2, 3, 1]
    assert abs(sum(r[2] for r in runners) - 1.0) < 1e-9


def test_stage_from_rows_counts_funnel() -> None:
    rows = [
        {
            "status": "ok",
            "production_min_race_ev": 0.1,
            "variants": {
                "eval_lomo_platt": {
                    "gap_pass": True,
                    "gate_reasons": ["min_race_ev"],
                    "would_bet": False,
                    "max_expected_return_index": 0.05,
                }
            },
        },
        {
            "status": "ok",
            "production_min_race_ev": 0.1,
            "variants": {
                "eval_lomo_platt": {
                    "gap_pass": True,
                    "gate_reasons": [],
                    "would_bet": True,
                    "max_expected_return_index": 0.2,
                }
            },
        },
    ]
    stage = _stage_from_rows(rows, variant="eval_lomo_platt")
    assert stage["gap_pass_count"] == 2
    assert stage["gap_and_ev_ok_count"] == 1
    assert stage["final_bet_count"] == 1


def test_build_recommendation_defers_when_threshold_sensitive() -> None:
    stages = {
        "wf_default": {"final_bet_rate": 0.0},
        "eval_lomo_platt": {"final_bet_rate": 0.02},
    }
    sens = {"0": {"bet_rate": 0.30}}
    rec = _build_recommendation(stages=stages, eval_sens=sens)
    assert rec["production_toml_changed"] is False
    assert rec["recommended_action"] == "defer_eval_lomo_open_ev_threshold_council"
