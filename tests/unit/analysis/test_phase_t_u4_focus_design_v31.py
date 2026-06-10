"""集中 (focus) 設計 v3.1 のユニットテスト."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.phase_t_u4_focus_design_v31 import (
    FocusConcentrationSpec,
    _apply_flat_stake_rows,
    _ticket_count_distribution,
    _verify_focus_toml_parse,
    apply_focus_concentration,
    assign_equal_race_budget_stakes,
    compute_focus_objective_score,
    focus_spec_from_params,
    resolve_anchor_horse,
    write_focus_candidates_toml,
)
from vanguard.models.prediction import BetType, PredictionTicket


def _ticket(
    *,
    bet_type: str = "win",
    hn: int = 1,
    hn2: int | None = None,
    eri: float = 1.2,
    conf: float = 0.1,
    stake: int = 500,
) -> PredictionTicket:
    return PredictionTicket(
        race_id="202601010101",
        horse_number=hn,
        horse_name=f"{hn}番",
        horse_number_2=hn2,
        bet_type=cast(BetType, bet_type),
        confidence=conf,
        expected_return_index=eri,
        recommended_bet_unit=stake,
        reason="test",
    )


def test_assign_equal_race_budget_stakes() -> None:
    tickets = [_ticket(hn=1), _ticket(hn=2), _ticket(hn=3)]
    staked = assign_equal_race_budget_stakes(tickets, budget_jpy=3000)
    assert sum(t.recommended_bet_unit for t in staked) <= 3000
    assert all(t.recommended_bet_unit == staked[0].recommended_bet_unit for t in staked)


def test_apply_focus_concentration_reduces_count() -> None:
    spec = FocusConcentrationSpec(
        key="test",
        label="test",
        max_tickets_per_race=2,
        max_per_bet_type=None,
        min_ev_pctile_keep=0.0,
        min_proxy_rank_pctile_keep=0.0,
        wide_policy="keep",
        max_tickets_per_anchor_group=2,
        cut_correlated_in_anchor=False,
    )
    tickets = [_ticket(hn=i, eri=1.0 + i * 0.1, stake=100 * i) for i in range(1, 6)]
    win_prob = {i: 0.2 - i * 0.02 for i in range(1, 6)}
    kept, removed, _ = apply_focus_concentration(tickets, spec, win_prob=win_prob)
    assert len(kept) == 2
    assert len(removed) == 3


def test_resolve_anchor_horse() -> None:
    win_prob = {5: 0.3, 3: 0.1}
    ticket = _ticket(hn=5, hn2=3)
    assert resolve_anchor_horse(ticket, win_prob) == 5


def test_focus_spec_unifies_ev_and_proxy_pctile() -> None:
    spec = focus_spec_from_params(
        key="t",
        label="t",
        min_quality_pctile_keep=0.2,
        max_tickets_per_race=5,
        max_tickets_per_anchor_group=2,
        wide_policy="keep",
        wide_max=1,
        exacta_max=3,
        cut_correlated_in_anchor=True,
    )
    assert spec.min_ev_pctile_keep == spec.min_proxy_rank_pctile_keep == 0.2


def test_compute_focus_objective_score_bounded() -> None:
    gamble = {"roi_pct": 100.0, "total_profit": 1000, "max_drawdown": -0.5, "mean_tickets_per_bet_race": 2.0}
    port = {"roi_pct": 90.0, "total_profit": 900, "max_drawdown": -0.4}
    flat = {"removed_roi_pct_flat100": 80.0, "kept_roi_pct_flat100": 100.0}
    conc = {"mean_tickets_per_bet_race": 1.5}
    out = compute_focus_objective_score(gamble, port, flat, conc)
    assert 0.0 <= as_float(out["composite_score"]) <= 1.0


def test_ticket_count_distribution() -> None:
    frame = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2", "r3", "r3", "r3"],
        }
    )
    dist = _ticket_count_distribution(frame)
    assert dist["races_with_1_ticket"] == 1
    assert dist["races_with_2_tickets"] == 1
    assert dist["races_with_3plus_tickets"] == 1


def test_write_focus_candidates_toml_parseable(tmp_path: Path) -> None:
    path = tmp_path / "focus.toml"
    write_focus_candidates_toml(path)
    assert _verify_focus_toml_parse(path)


def test_apply_flat_stake_rows_scales_payout() -> None:
    rows = _apply_flat_stake_rows([{"bet_amount": 500, "payout": 2500, "is_hit": 1}])
    assert rows[0]["bet_amount"] == 100
    assert rows[0]["payout"] == 500
    assert rows[0]["profit"] == 400
