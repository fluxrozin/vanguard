"""standard_v3_longterm_comparison のユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest

from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.preset_experiment_pipeline import (
    build_experiment_preset_specs,
)
from vanguard.analysis.standard_v3_backtest_review import (
    GUIDE_PATH,
    BacktestReviewArtifact,
    render_work_review_markdown,
)
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    _comparison_block,
    _monthly_metrics,
    build_extended_preset_metrics,
    build_standard_v3_longterm_artifact,
    comparison_by_bet_type,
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


def test_comparison_by_bet_type_delta() -> None:
    win_std = {
        "bet_type": "win",
        "roi": 0.9,
        "n_bets": 10,
        "total_profit": -100,
        "hit_rate": 0.1,
        "recovery_rate_pct": 90.0,
        "profit_contribution_pct": 100.0,
    }
    win_v3 = {**win_std, "roi": 1.1, "n_bets": 5, "total_profit": 200, "recovery_rate_pct": 110.0}
    std = {"by_bet_type": [win_std]}
    v3 = {"by_bet_type": [win_v3]}
    rows = comparison_by_bet_type(std, v3)
    assert len(rows) == 1
    assert as_float(as_dict(rows[0].get("delta_v3_minus_standard")).get("roi")) == pytest.approx(0.2)


def test_render_work_review_markdown_minimal() -> None:
    preset_std = {
        "key": "standard",
        "available": True,
        "roi": 0.9,
        "total_profit": -100,
        "total_bet": 1000,
        "total_return": 900,
        "hit_rate": 0.05,
        "max_drawdown": -1.0,
        "n_bet_races": 50,
        "purchase_rate": 0.5,
        "sharpe_ratio": -1.0,
        "by_bet_type": [],
    }
    preset_v3 = {**preset_std, "key": "candidate_standard_v3", "roi": 1.0, "total_profit": 100}
    artifact = {
        "generated_at": "2026-06-02",
        "approach_version": "test",
        "guide_reference": GUIDE_PATH,
        "longterm": {
            "oof_race_count_total": 100,
            "normalize_budget_jpy": 3000,
            "predictions": {},
            "presets": [preset_std, preset_v3],
            "comparison": {"winner_by_roi": "v3", "winner_by_drawdown": "v3", "delta_v3_minus_standard": {"roi": 0.1}},
            "by_window": {},
        },
        "model_metrics": {
            "horse_level": {"aggregate": {"win_auc": 0.62}},
            "race_wise_auc": {"race_wise_auc_mean": 0.61, "n_races_scored": 100},
        },
        "skip_metrics": {
            "standard": {"skip_rate": 0.5, "skipped_races": 50, "note": ""},
            "candidate_standard_v3": {"skip_rate": 0.9, "skipped_races": 90, "note": ""},
        },
        "payout_concentration": {
            "standard": {"top5_payout_share_pct": 30.0},
            "candidate_standard_v3": {"top5_payout_share_pct": 25.0},
        },
        "guide_coverage": {"bet_type_breakdown": True},
    }
    md = render_work_review_markdown(cast(BacktestReviewArtifact, artifact))
    assert "5.1.6 券種別比較" in md
    assert "AUC-ROC" in md
    assert "3. バックテストの前提定義" in md
    assert "9. 合格判定" in md
    assert "10. 最終チェックリスト" in md
    assert "11. 推奨結論フォーマット" in md


def test_comparison_block_delta() -> None:
    std = {"key": "standard", "roi": 0.9, "max_drawdown": -1.0, "n_bet_races": 100}
    v3 = {"key": "candidate_standard_v3", "roi": 1.03, "max_drawdown": -0.7, "n_bet_races": 50}
    comp = _comparison_block(std, v3)
    delta = as_dict(comp.get("delta_v3_minus_standard"))
    assert as_float(delta.get("roi")) == pytest.approx(0.13)
    assert comp["winner_by_roi"] == "v3"


@pytest.mark.integration
def test_build_standard_v3_longterm_artifact_smoke() -> None:
    """OOF が存在する環境でのスモーク (窓あたり少数レース)."""
    from vanguard.analysis.performance_dashboard_preset_backtest import resolve_oof_window_paths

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
