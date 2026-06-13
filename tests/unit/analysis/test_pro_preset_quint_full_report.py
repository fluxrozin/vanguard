"""pro_preset_quint_full_report の Markdown 生成テスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.pro_preset_quint_full_report import render_pro_quint_full_work_review_markdown
from vanguard.analysis.standard_v3_backtest_review import BacktestReviewArtifact


def _minimal_artifact(*, lineup_mode: str, preset_keys: list[str]) -> BacktestReviewArtifact:
    presets = [
        {
            "key": key,
            "label": key,
            "selector_mode": "milp" if key in {"standard", "focus", "defensive", "gamble"} else "greedy",
            "roi": 1.1,
            "n_bets": 100,
            "n_races": 50,
            "purchase_rate": 0.2,
            "max_drawdown": -0.1,
        }
        for key in preset_keys
    ]
    column_order = [[key, key] for key in preset_keys]
    return cast(
        BacktestReviewArtifact,
        {
            "lineup_mode": lineup_mode,
            "column_order": column_order,
            "comparison_design": "F" if lineup_mode == "u4_production" else "D",
            "comparison_purpose": "test",
            "longterm": {
                "oof_race_count_total": 100,
                "normalize_budget_jpy": 3000,
                "target_tickets_min": 6,
                "target_tickets_max": 10,
                "presets": presets,
                "comparison": {"baseline_key": "standard", "by_bet_type": []},
            },
            "presets": presets,
            "skip_metrics": {},
            "preset_extended": {},
            "payout_concentration": {},
            "preset_guide_analysis": {},
            "guide_comparison_stats": {},
            "model_metrics": {"horse_level": {"aggregate": {}}},
        },
    )


def test_strategy_rules_section_uses_u4_production_lineup() -> None:
    """U4 本番監査では §3.3 が標準・集中・守備のみであること."""
    artifact = _minimal_artifact(
        lineup_mode="u4_production",
        preset_keys=["standard", "focus", "defensive"],
    )

    md = render_pro_quint_full_work_review_markdown(artifact)

    assert "| 集中 | focus | focus | milp | gamble_v1 · EV最大化 (MILP) |" in md
    assert "| 守備 | defensive | defensive | milp | def_s2_wide_exclude · 低オッズワイド除外 |" in md
    section = md.split("### 3.3 戦略別ルール", 1)[1].split("> 中間ログ", 1)[0]
    assert "conservative" not in section
    assert "K=3" in md


def test_strategy_rules_section_uses_legacy_five_presets() -> None:
    """旧5系監査では §3.3 に保守・分散・積極・勝負が含まれること."""
    artifact = _minimal_artifact(
        lineup_mode="legacy_five",
        preset_keys=["standard", "conservative", "diversified", "aggressive", "gamble"],
    )

    md = render_pro_quint_full_work_review_markdown(artifact)

    section = md.split("### 3.3 戦略別ルール", 1)[1].split("> 中間ログ", 1)[0]
    assert "conservative" in section
    assert "diversified" in section
    assert "aggressive" in section
    assert "gamble" in section
    assert "focus" not in section
    assert "K=5" in md
