"""performance_dashboard_preset_backtest_milp のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.performance_dashboard_builder import build_performance_dashboard
from vanguard.analysis.performance_dashboard_labels import PRESET_BACKTEST_NOTE
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    portfolio_params_for_preset_milp,
    run_and_save_preset_backtest_milp,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import PredictionTicket


def test_portfolio_params_for_preset_milp_uses_per_tactic_selector() -> None:
    """v3: conservative/diversify/aggressive=greedy, gamble=milp, standard=U0 積極 (greedy)."""
    base = PortfolioParams(max_bet_per_race=2400, single_race_max_bet_per_race=2400)
    assert portfolio_params_for_preset_milp(base, "conservative").single_race_selector_mode == "greedy"
    assert portfolio_params_for_preset_milp(base, "diversified").single_race_selector_mode == "greedy"
    assert portfolio_params_for_preset_milp(base, "aggressive").single_race_selector_mode == "greedy"
    assert portfolio_params_for_preset_milp(base, "gamble").single_race_selector_mode == "milp"
    standard = portfolio_params_for_preset_milp(base, "standard")
    aggressive = portfolio_params_for_preset_milp(base, "aggressive")
    assert standard.single_race_selector_mode == "greedy"
    assert standard.single_race_objective_or_hit_weight == pytest.approx(0.15)
    assert standard.single_race_objective_ticket_count_weight == aggressive.single_race_objective_ticket_count_weight


def test_portfolio_params_for_preset_milp_standard_without_psych_v1() -> None:
    """standard_psych_profile=off では wide 除外のみ · v1 は U0 積極正本."""
    base = PortfolioParams(max_bet_per_race=2400, single_race_max_bet_per_race=2400)
    with_psych = portfolio_params_for_preset_milp(base, "standard", standard_psych_profile="v1")
    without_psych = portfolio_params_for_preset_milp(base, "standard", standard_psych_profile="off")
    assert with_psych.single_race_gate_min_ticket_count == 1
    assert with_psych.single_race_max_tickets_total == 9
    assert with_psych.w_wide == pytest.approx(0.18)
    assert without_psych.single_race_gate_min_ticket_count == 1
    assert without_psych.single_race_max_tickets_total == 6
    assert without_psych.single_race_objective_concentration_penalty_weight == pytest.approx(0.4)
    base = PortfolioParams(max_bet_per_race=2400, single_race_max_bet_per_race=2400)
    params = portfolio_params_for_preset_milp(base, "conservative", force_milp=True)
    assert params.single_race_selector_mode == "milp"


def test_portfolio_params_for_preset_milp_standard_psych_v2_participation() -> None:
    """psych v2 は gate=1 · ticket floor=10 · or_hit 低下で参戦を優先すること."""
    base = PortfolioParams(
        max_bet_per_race=2400,
        single_race_max_bet_per_race=2400,
        single_race_gate_min_ticket_count=1,
        single_race_max_tickets_total=6,
    )
    params = portfolio_params_for_preset_milp(base, "standard", standard_psych_profile="v2")
    assert params.single_race_gate_min_ticket_count == 1
    assert params.single_race_max_tickets_total == 10
    assert params.single_race_objective_or_hit_weight == pytest.approx(0.10)
    assert params.single_race_objective_ticket_count_weight == pytest.approx(0.22)


def test_portfolio_params_for_preset_milp_standard_applies_doctrine_exclusions() -> None:
    """legacy standard (psych off) BT のみ T-30 ドクトリンを適用すること."""
    base = PortfolioParams(
        max_bet_per_race=2400,
        single_race_max_bet_per_race=2400,
        ev_threshold_trifecta=1.03,
        ev_threshold_trio=1.05,
        ev_threshold_exacta=1.04,
    )
    params = portfolio_params_for_preset_milp(base, "standard", standard_psych_profile="off")
    assert params.ev_threshold_trifecta == pytest.approx(6.03)
    assert params.ev_threshold_trio == pytest.approx(6.05)
    assert params.ev_threshold_exacta == pytest.approx(1.24)
    assert params.w_show > params.w_wide
    assert params.single_race_objective_concentration_penalty_weight == pytest.approx(0.4)
    production = portfolio_params_for_preset_milp(base, "standard")
    assert production.single_race_objective_or_hit_weight == pytest.approx(0.15)
    assert production.w_wide == pytest.approx(0.18)


def test_run_and_save_preset_backtest_milp_uses_simulator(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    tickets = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "race_date": "2024-01-01",
                "bet_amount": 1000,
                "payout": 1500,
                "profit": 500,
                "is_hit": 1,
                "bet_type": "win",
            }
        ]
    )
    simulate_mock = mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp.simulate_preset_milp_on_dataframe",
        return_value=tickets,
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp.load_params_from_toml",
        return_value=PortfolioParams(max_bet_per_race=2400),
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp.load_payout_supplement_csv",
        return_value=[],
    )

    oof_2023 = tmp_path / "oof_2023.csv"
    oof_2024 = tmp_path / "oof_2024.csv"
    header = "race_id,horse_number,race_date,pred_proba,odds,win_payout,place_payout\n"
    oof_2023.write_text(header, encoding="utf-8")
    oof_2024.write_text(header, encoding="utf-8")
    toml_path = tmp_path / "params.toml"
    toml_path.write_text("[dummy]\n", encoding="utf-8")
    supplement_2023 = tmp_path / "supplement_2023.csv"
    supplement_2024 = tmp_path / "supplement_2024.csv"
    supplement_2023.write_text("race_id,payout_type,horse_numbers,payout_amount\n", encoding="utf-8")
    supplement_2024.write_text("race_id,payout_type,horse_numbers,payout_amount\n", encoding="utf-8")
    output_path = tmp_path / "preset_backtest_milp.json"

    artifact = run_and_save_preset_backtest_milp(
        params_toml=toml_path,
        window_to_path={"2023_2024": oof_2023, "2024_2025": oof_2024},
        settlement_supplements={
            "2023_2024": supplement_2023,
            "2024_2025": supplement_2024,
        },
        output_path=output_path,
    )

    assert simulate_mock.call_count == 10
    assert output_path.exists()
    assert artifact["approach"] == "single_race_milp"
    assert all(preset["available"] for preset in artifact["presets"])


def test_build_performance_dashboard_prefers_milp_artifact(tmp_path: Path) -> None:
    """MILP artifact があれば presets に載せ、OOF artifact は参照しない."""
    base = tmp_path / "mvp_weekly"
    base.mkdir()
    (base / "progress.json").write_text(json.dumps({"entries": []}), encoding="utf-8")

    oof_path = tmp_path / "preset_backtest_oof.json"
    oof_path.write_text(
        json.dumps(
            {
                "approach": "oof_replay",
                "presets": [
                    {
                        "key": "standard",
                        "label": "標準",
                        "available": True,
                        "roi": 1.01,
                        "hit_rate": 0.2,
                        "max_drawdown": -0.1,
                        "monthly_positive_rate": 0.5,
                        "n_bets": 100,
                        "n_races": 50,
                    },
                    {"key": "conservative", "label": "保守", "available": False, "reason": "no_bets_simulated"},
                    {"key": "diversified", "label": "分散", "available": False, "reason": "no_bets_simulated"},
                    {"key": "aggressive", "label": "積極", "available": False, "reason": "no_bets_simulated"},
                ],
            }
        ),
        encoding="utf-8",
    )
    milp_path = tmp_path / "preset_backtest_milp.json"
    milp_path.write_text(
        json.dumps(
            {
                "approach": "single_race_milp",
                "approach_version": "B",
                "note": "milp test",
                "presets": [
                    {
                        "key": "standard",
                        "label": "標準",
                        "available": True,
                        "roi": 1.08,
                        "hit_rate": 0.22,
                        "max_drawdown": -0.08,
                        "monthly_positive_rate": 0.55,
                        "n_bets": 120,
                        "n_races": 60,
                    },
                    {"key": "conservative", "label": "保守", "available": False, "reason": "no_bets_simulated"},
                    {"key": "diversified", "label": "分散", "available": False, "reason": "no_bets_simulated"},
                    {"key": "aggressive", "label": "積極", "available": False, "reason": "no_bets_simulated"},
                ],
            }
        ),
        encoding="utf-8",
    )

    document = build_performance_dashboard(
        mvp_weekly_base=base,
        output_path=tmp_path / "performance_dashboard.json",
        preset_backtest_milp_artifact_path=milp_path,
    )

    standard = next(row for row in document["presets"] if row["key"] == "standard")
    assert standard["roi"] == pytest.approx(1.08)
    backtest = document["backtest_conditions"]
    preset_meta = backtest.get("preset_backtest")
    assert isinstance(preset_meta, dict)
    assert preset_meta.get("approach") == "single_race_milp"
    assert "active_approach" not in backtest
    assert backtest.get("note") == PRESET_BACKTEST_NOTE


def test_build_performance_dashboard_ignores_oof_artifact_without_milp(tmp_path: Path) -> None:
    """MILP artifact が無い場合 OOF artifact だけでは presets を埋めない."""
    base = tmp_path / "mvp_weekly"
    base.mkdir()
    (base / "progress.json").write_text(json.dumps({"entries": []}), encoding="utf-8")
    oof_path = tmp_path / "preset_backtest_oof.json"
    oof_path.write_text(
        json.dumps(
            {
                "approach": "oof_replay",
                "presets": [
                    {
                        "key": "standard",
                        "label": "標準",
                        "available": True,
                        "roi": 1.01,
                        "n_bets": 100,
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
    assert "preset_backtest" not in document["backtest_conditions"]


def test_simulate_preset_milp_on_dataframe_settles_tickets(tmp_path: Path, mocker: MockerFixture) -> None:
    from vanguard.analysis.performance_dashboard_preset_backtest_milp import simulate_preset_milp_on_dataframe
    from vanguard.analysis.single_race_optimizer import SingleRaceOptimizationResult

    ticket = PredictionTicket(
        race_id="r1",
        horse_number=1,
        horse_name="1番",
        bet_type="win",
        confidence=0.5,
        expected_return_index=1.1,
        recommended_bet_unit=1000,
        reason="test",
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp._build_runners_for_race",
        return_value=[(1, "1番", 0.5, 5.0, 1.0)],
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp._build_ticket_candidates",
        return_value=[ticket],
    )
    selected = SingleRaceOptimizationResult(
        tickets=[ticket],
        provisional_tickets=[ticket],
        ticket_count=1,
        objective_score=100.0,
        expected_profit_sum=100.0,
        expected_profit_p10=50.0,
        expected_profit_median=80.0,
        concentration_share=1.0,
        gate_passed=True,
        gate_reasons=(),
        estimated_or_hit_probability=0.2,
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp._select_tickets_for_preset_backtest",
        return_value=selected,
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp._apply_stake_policy_for_preset_backtest",
        side_effect=lambda tickets, **_: tickets,
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp._apply_cover_pass_if_enabled",
        side_effect=lambda selected, **_: selected,
    )
    mocker.patch(
        "vanguard.analysis.performance_dashboard_preset_backtest_milp._ticket_rows_from_settled_race",
        return_value=[
            {
                "race_id": "r1",
                "race_date": "2024-01-01",
                "bet_amount": 1000,
                "payout": 2000,
                "profit": 1000,
                "is_hit": 1,
                "bet_type": "win",
            }
        ],
    )

    df = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "horse_number": 1,
                "race_date": "2024-01-01",
                "pred_proba": 0.5,
                "odds": 5.0,
                "win_payout": 2000,
                "place_payout": 0,
            }
        ]
    )
    params = PortfolioParams(single_race_selector_mode="milp")
    out = simulate_preset_milp_on_dataframe(df=df, params=params, pro_race_tactic="standard")
    assert len(out) == 1
    assert int(out.iloc[0]["bet_amount"]) == 1000
