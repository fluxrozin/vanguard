"""全出走馬 entry_metrics のユニットテスト."""

from __future__ import annotations

from datetime import date

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.services.prediction_service import _build_entry_metrics_by_horse


def _sample_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202601010101",
        race_name="テストステークス",
        race_number=1,
        race_date=date(2026, 1, 1),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        grade="G3",
        starter_count=3,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="馬A",
                sex="牡",
                age=4,
                jockey_name="騎手A",
                trainer_name="調教師A",
                impost_weight=57.0,
                odds=3.0,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="馬B",
                sex="牝",
                age=5,
                jockey_name="騎手B",
                trainer_name="調教師B",
                impost_weight=55.0,
                odds=8.0,
                popularity=2,
            ),
            RaceEntry(
                bracket_number=3,
                horse_number=3,
                horse_name="馬C",
                sex="牡",
                age=3,
                jockey_name="騎手C",
                trainer_name="調教師C",
                impost_weight=56.0,
                odds=20.0,
                popularity=3,
            ),
        ],
    )


def test_build_entry_metrics_covers_all_entries() -> None:
    """全出走馬分のメトリクスが生成されること."""
    detail = _sample_detail()
    win_probs = {1: 0.5, 2: 0.3, 3: 0.2}
    params = PortfolioParams(ev_threshold_win=0.02, odds_slippage_rate=0.03)
    metrics = _build_entry_metrics_by_horse(
        detail=detail,
        win_probabilities_by_horse=win_probs,
        probability_source="ml",
        params=params,
        ev_threshold_win_eri=1.02,
        executable_candidates=[],
        reference_candidates=[],
    )
    assert set(metrics) == {1, 2, 3}
    assert metrics[1].probability_source == "ml"
    assert metrics[1].win_probability == pytest.approx(0.5)
    assert metrics[1].implied_probability == pytest.approx(1.0 / 3.0)
    assert metrics[1].model_edge == pytest.approx(0.5 - 1.0 / 3.0, abs=1e-5)
    assert metrics[1].win_eri is not None
    assert metrics[1].ev == pytest.approx(metrics[1].win_eri - 1.0, abs=1e-4)
    assert metrics[1].win_probability_rank == 1
    assert metrics[3].win_eri_rank == 1


def test_build_entry_metrics_assigns_probability_ranks() -> None:
    """P(勝) 降順ランクが付与されること."""
    detail = _sample_detail()
    metrics = _build_entry_metrics_by_horse(
        detail=detail,
        win_probabilities_by_horse={1: 0.2, 2: 0.5, 3: 0.3},
        probability_source="odds_implied",
        params=PortfolioParams(),
        ev_threshold_win_eri=1.0,
        executable_candidates=[],
        reference_candidates=[],
    )
    assert metrics[2].win_probability_rank == 1
    assert metrics[3].win_probability_rank == 2
    assert metrics[1].win_probability_rank == 3
