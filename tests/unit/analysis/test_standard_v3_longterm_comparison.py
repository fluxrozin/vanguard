"""standard_v3_longterm_comparison のユニットテスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.preset_experiment_pipeline import (
    build_experiment_preset_specs,
)
from vanguard.analysis.standard_v3_longterm_comparison import (
    _comparison_block,
    _monthly_metrics,
    build_extended_preset_metrics,
    build_standard_v3_longterm_artifact,
)


def test_monthly_metrics_groups_by_month() -> None:
    tickets = pd.DataFrame(
        {
            "race_date": ["2024-01-01", "2024-01-15", "2024-02-01"],
            "profit": [100.0, -50.0, 200.0],
            "bet_amount": [1000, 1000, 1000],
            "hit": [1, 0, 1],
            "race_id": ["r1", "r2", "r3"],
        }
    )
    rows = _monthly_metrics(tickets)
    assert len(rows) == 2
    assert rows[0]["month"] == "2024-01"


def test_comparison_block_delta() -> None:
    std = {"key": "standard", "roi": 0.9, "max_drawdown": -1.0, "n_bet_races": 100}
    v3 = {"key": "candidate_standard_v3", "roi": 1.03, "max_drawdown": -0.7, "n_bet_races": 50}
    comp = _comparison_block(std, v3)
    delta = comp["delta_v3_minus_standard"]
    assert isinstance(delta, dict)
    assert delta["roi"] == pytest.approx(0.13)
    assert comp["winner_by_roi"] == "v3"


@pytest.mark.integration
def test_build_standard_v3_longterm_artifact_smoke() -> None:
    """OOF が存在する環境でのスモーク (窓あたり少数レース)."""
    from vanguard.analysis.performance_dashboard_preset_backtest import resolve_oof_window_paths
    from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

    resolved = resolve_oof_window_paths()
    if resolved is None:
        pytest.skip("OOF CSV なし")
    artifact = build_standard_v3_longterm_artifact(
        window_to_path=resolved,
        config=LongtermRunConfig(max_races_per_window=3, normalize_budget_jpy=3000),
    )
    presets = artifact["presets"]
    assert len(presets) == 2
    assert artifact["comparison"]["winner_by_roi"] in ("v3", "standard")
    keys = {p["key"] for p in presets if isinstance(p, dict)}
    assert "standard" in keys
    assert "candidate_standard_v3" in keys


def test_build_extended_preset_metrics_empty_spec() -> None:
    specs = build_experiment_preset_specs(include_candidate=False)
    standard = next(s for s in specs if s.key == "standard")
    metrics = build_extended_preset_metrics(
        spec=standard,
        tickets=pd.DataFrame(),
        race_budget_jpy=3000,
        target_tickets_min=6,
        target_tickets_max=10,
        oof_race_count_total=100,
        oof_race_counts={},
        selector_mode="greedy",
    )
    assert metrics["available"] is False
