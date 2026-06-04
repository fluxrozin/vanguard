"""逆順馬単サテライト R0 バックテスト単体テスト."""

from __future__ import annotations

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.reverse_exacta_satellite_backtest import (
    R1_GATE_CONFIG,
    build_reverse_exacta_ticket,
    estimate_reverse_exacta_ev,
    evaluate_purchase,
    evaluate_r0_purchase,
    select_main_line_exacta,
    summarize_r0_metrics,
)
from vanguard.models.prediction import PredictionTicket


def _exacta(race_id: str, head: int, tail: int, eri: float) -> PredictionTicket:
    return PredictionTicket(
        race_id=race_id,
        horse_number=head,
        horse_name=f"H{head}",
        horse_number_2=tail,
        horse_name_2=f"H{tail}",
        bet_type="exacta",
        confidence=0.1,
        expected_return_index=eri,
        recommended_bet_unit=500,
        reason="test",
    )


def test_select_main_line_exacta_picks_max_eri() -> None:
    candidates = [
        _exacta("r1", 1, 2, 1.05),
        _exacta("r1", 3, 4, 1.20),
        PredictionTicket(
            race_id="r1",
            horse_number=5,
            horse_name="H5",
            bet_type="win",
            confidence=0.2,
            expected_return_index=2.0,
            recommended_bet_unit=100,
            reason="win",
        ),
    ]
    main = select_main_line_exacta(candidates)
    assert main is not None
    assert main.horse_number == 3
    assert main.horse_number_2 == 4


def test_evaluate_r0_purchase_gates() -> None:
    main = _exacta("r1", 5, 8, 1.1)
    no_main = evaluate_r0_purchase(main=None, e_reverse=None)
    assert no_main.purchased is False
    assert no_main.reject_reason == "g1_no_main_exacta"

    below = evaluate_r0_purchase(main=main, e_reverse=0.95)
    assert below.purchased is False
    assert below.reject_reason == "g2_ev_below_threshold"

    ok = evaluate_r0_purchase(main=main, e_reverse=1.05)
    assert ok.purchased is True
    assert ok.main_line is not None
    assert ok.main_line.head == 5
    assert ok.main_line.tail == 8


def test_estimate_reverse_exacta_ev_swaps_direction() -> None:
    params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    main = _exacta("r1", 1, 2, 1.0)
    runners = [
        (1, "H1", 0.25, 4.0, 2.0),
        (2, "H2", 0.15, 8.0, 4.0),
        (3, "H3", 0.10, 12.0, 6.0),
    ]
    result = estimate_reverse_exacta_ev(main=main, runners=runners, params=params)
    assert result is not None
    p_hit, odds_adj, e_reverse = result
    assert p_hit > 0.0
    assert odds_adj >= params.min_odds_exacta
    assert e_reverse == p_hit * odds_adj


def test_build_reverse_exacta_ticket_is_b_to_a() -> None:
    main = _exacta("r1", 1, 2, 1.1)
    ticket = build_reverse_exacta_ticket(
        race_id="r1",
        main=main,
        e_reverse=1.2,
        p_hit=0.1,
        odds_adj=12.0,
        stake_jpy=100,
    )
    assert ticket.horse_number == 2
    assert ticket.horse_number_2 == 1
    assert ticket.recommended_bet_unit == 100
    assert ticket.bet_type == "exacta"


def test_summarize_r0_metrics_purchase_rate() -> None:
    import pandas as pd

    purchased = pd.DataFrame(
        [
            {"race_id": "a", "bet_amount": 100, "payout": 0, "profit": -100, "is_hit": 0},
            {"race_id": "b", "bet_amount": 100, "payout": 500, "profit": 400, "is_hit": 1},
        ]
    )
    summary = summarize_r0_metrics(purchased=purchased, n_races_evaluated=10)
    assert summary["n_races_evaluated"] == 10
    assert summary["n_races_purchased"] == 2
    assert summary["purchase_rate"] == 0.2
    assert summary["ticket_roi"] == 2.5


def test_evaluate_r1_g3_rejects_favorite_axis() -> None:
    main = _exacta("r1", 5, 8, 1.1)
    decision = evaluate_purchase(
        main=main,
        e_reverse=1.2,
        axis_popularity=2.0,
        running_style_type=1,
        config=R1_GATE_CONFIG,
    )
    assert decision.g12_pass is True
    assert decision.purchased is False
    assert decision.gate_results["g3"] is False
    assert decision.reject_reason == "g3_axis_popularity_reject"


def test_evaluate_r1_g4_rejects_closer_style() -> None:
    main = _exacta("r1", 5, 8, 1.1)
    decision = evaluate_purchase(
        main=main,
        e_reverse=1.2,
        axis_popularity=5.0,
        running_style_type=3,
        config=R1_GATE_CONFIG,
    )
    assert decision.g12_pass is True
    assert decision.purchased is False
    assert decision.gate_results["g4"] is False


def test_evaluate_r1_passes_front_runner_mid_popularity() -> None:
    main = _exacta("r1", 5, 8, 1.1)
    decision = evaluate_purchase(
        main=main,
        e_reverse=1.2,
        axis_popularity=5.0,
        running_style_type=2,
        config=R1_GATE_CONFIG,
    )
    assert decision.purchased is True
    assert decision.gate_results["g3"] is True
    assert decision.gate_results["g4"] is True


def test_summarize_r2_overlay_metrics_combines_main_and_satellite() -> None:
    import pandas as pd
    import pytest

    from vanguard.analysis.reverse_exacta_satellite_backtest import summarize_r2_overlay_metrics

    main = pd.DataFrame(
        [
            {"race_id": "a", "bet_amount": 1000, "payout": 800, "profit": -200, "is_hit": 0},
            {"race_id": "b", "bet_amount": 1000, "payout": 1200, "profit": 200, "is_hit": 1},
        ]
    )
    satellite = pd.DataFrame(
        [{"race_id": "a", "bet_amount": 100, "payout": 0, "profit": -100, "is_hit": 0}],
    )
    summary = summarize_r2_overlay_metrics(
        preset_key="standard",
        preset_label="標準",
        main_tickets=main,
        satellite_purchased=satellite,
        n_races_evaluated=5,
    )
    assert summary["main_roi"] == 1.0
    assert summary["satellite_roi"] == 0.0
    assert summary["overlay_roi"] == pytest.approx(2000 / 2100)
    assert summary["satellite_purchase_rate"] == 0.2
    assert summary["gr1_main_stake_unchanged"] is True
