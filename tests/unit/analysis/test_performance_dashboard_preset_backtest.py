"""performance_dashboard_preset_backtest のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.performance_dashboard_builder import build_performance_dashboard
from vanguard.analysis.performance_dashboard_preset_backtest import (
    _compute_streak_metrics,
    portfolio_params_for_preset_oof_replay,
    run_and_save_preset_backtest_oof,
)
from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    SimulationMetrics,
    WindowSimulationResult,
)


def test_portfolio_params_for_preset_differ_by_budget() -> None:
    """プリセットごとに portfolio 予算上限が異なること."""
    base = PortfolioParams(max_bet_per_race=2400, single_race_max_bet_per_race=2400)
    conservative = portfolio_params_for_preset_oof_replay(base, "conservative")
    aggressive = portfolio_params_for_preset_oof_replay(base, "aggressive")
    assert conservative.max_bet_per_race < base.max_bet_per_race
    assert aggressive.max_bet_per_race >= conservative.max_bet_per_race


def test_compute_streak_metrics_counts_misses_and_slump() -> None:
    tickets = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "race_date": "2024-01-01",
                "is_hit": 0,
                "profit": -100,
            },
            {
                "race_id": "r1",
                "race_date": "2024-01-01",
                "is_hit": 0,
                "profit": -100,
            },
            {
                "race_id": "r2",
                "race_date": "2024-01-02",
                "is_hit": 1,
                "profit": 500,
            },
            {
                "race_id": "r3",
                "race_date": "2024-01-03",
                "is_hit": 0,
                "profit": -200,
            },
        ]
    )
    metrics = _compute_streak_metrics(tickets)
    assert metrics["max_losing_streak_bets"] == 2
    assert metrics["max_losing_streak_races"] == 1
    assert metrics["longest_slump_days"] >= 1


def test_run_and_save_preset_backtest_oof_uses_simulator(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """simulate_windows を 4 回呼び、artifact を保存する."""
    tickets = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "race_date": "2024-01-01",
                "bet_amount": 1000,
                "payout": 1500,
                "profit": 500,
                "is_hit": 1,
            }
        ]
    )
    fake_metrics = SimulationMetrics(
        roi_slippage_3pct=1.0,
        max_drawdown=0.0,
        sharpe_ratio=0.0,
        n_bets=1,
        total_bet=1000,
        total_return=1500,
        total_profit=500,
        skip_rate=0.0,
        skipped_race_count=0,
        n_races=1,
        turnover=1000.0,
    )
    fake_result = WindowSimulationResult(
        window="2023_2024",
        metrics=fake_metrics,
        race_decision=pd.DataFrame(),
        tickets=tickets,
        daily_summary=pd.DataFrame(),
    )
    simulate_mock = mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest.simulate_windows",
        return_value=[fake_result],
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest.load_params_from_toml",
        return_value=PortfolioParams(max_bet_per_race=2400),
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest.load_calibrators",
        return_value=None,
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest.load_quinella_bracket_odds_for_prediction_csvs",
        return_value=None,
    )

    oof_2023 = tmp_path / "oof_2023.csv"
    oof_2024 = tmp_path / "oof_2024.csv"
    oof_2023.write_text("race_id,horse_number,race_date,pred_proba,odds,target_win,target_show\n", encoding="utf-8")
    oof_2024.write_text("race_id,horse_number,race_date,pred_proba,odds,target_win,target_show\n", encoding="utf-8")
    toml_path = tmp_path / "params.toml"
    toml_path.write_text("[dummy]\n", encoding="utf-8")
    output_path = tmp_path / "preset_backtest_oof.json"

    artifact = run_and_save_preset_backtest_oof(
        params_toml=toml_path,
        window_to_path={"2023_2024": oof_2023, "2024_2025": oof_2024},
        models_dir=tmp_path / "models",
        output_path=output_path,
    )

    assert simulate_mock.call_count == 5
    assert output_path.exists()
    assert artifact["approach"] == "oof_replay"
    assert all(preset["available"] for preset in artifact["presets"])


def test_build_performance_dashboard_loads_preset_artifact(tmp_path: Path) -> None:
    """preset_backtest_oof.json のみでは pending のまま. MILP artifact が必須."""
    base = tmp_path / "mvp_weekly"
    base.mkdir()
    (base / "progress.json").write_text(json.dumps({"entries": []}), encoding="utf-8")

    artifact_path = tmp_path / "preset_backtest_oof.json"
    artifact_path.write_text(
        json.dumps(
            {
                "approach": "oof_replay",
                "approach_version": "A",
                "note": "test",
                "presets": [
                    {
                        "key": "standard",
                        "label": "標準",
                        "available": True,
                        "roi": 1.05,
                        "hit_rate": 0.2,
                        "max_drawdown": -0.1,
                        "monthly_positive_rate": 0.5,
                        "n_bets": 100,
                        "n_races": 50,
                    },
                    {
                        "key": "conservative",
                        "label": "保守",
                        "available": True,
                        "roi": 0.95,
                        "hit_rate": 0.25,
                        "max_drawdown": -0.05,
                        "monthly_positive_rate": 0.6,
                        "n_bets": 80,
                        "n_races": 40,
                    },
                    {
                        "key": "diversified",
                        "label": "分散",
                        "available": False,
                        "reason": "no_bets_simulated",
                    },
                    {
                        "key": "aggressive",
                        "label": "積極",
                        "available": True,
                        "roi": 1.1,
                        "hit_rate": 0.1,
                        "max_drawdown": -0.2,
                        "monthly_positive_rate": 0.4,
                        "n_bets": 60,
                        "n_races": 30,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    document = build_performance_dashboard(
        mvp_weekly_base=base,
        output_path=tmp_path / "performance_dashboard.json",
        preset_backtest_milp_artifact_path=tmp_path / "missing_milp.json",
    )

    standard = next(row for row in document["presets"] if row["key"] == "standard")
    assert standard["available"] is False
    assert standard.get("reason") == "backtest_artifact_pending"
