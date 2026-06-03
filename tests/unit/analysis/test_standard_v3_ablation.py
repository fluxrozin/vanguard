"""standard_v3_ablation / selector_matrix のユニットテスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.experimental_preset_candidate import CandidateTuningParams
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.standard_v3_ablation import (
    V3_ABLATION_PROFILES,
    build_v3_ablation_spec,
    get_ablation_profile,
)
from vanguard.analysis.standard_v3_phase_d import PHASE_D_PROFILES, get_phase_d_profile
from vanguard.analysis.standard_v3_selector_matrix import (
    SELECTOR_MATRIX_CELLS,
    get_matrix_cell,
)
from vanguard.models.prediction import BetType, PredictionTicket


def _ticket(*, bet_type: BetType, eri: float, confidence: float) -> PredictionTicket:
    return PredictionTicket(
        race_id="202401010101",
        horse_number=1,
        horse_name="H1",
        bet_type=bet_type,
        horse_number_2=2 if bet_type != "win" else None,
        confidence=confidence,
        expected_return_index=eri,
        recommended_bet_unit=100,
    )


def test_ablation_profiles_cover_a0_to_a6() -> None:
    ids = {profile.ablation_id for profile in V3_ABLATION_PROFILES}
    assert ids == {"A0", "A1", "A2", "A3", "A4", "A5", "A6"}


def test_a1_filters_to_exacta_only() -> None:
    profile = get_ablation_profile("A1")
    tickets = [
        _ticket(bet_type="exacta", eri=1.2, confidence=0.1),
        _ticket(bet_type="wide", eri=1.2, confidence=0.1),
    ]
    filtered = profile.filter_tickets(tickets)
    assert len(filtered) == 1
    assert filtered[0].bet_type == "exacta"


def test_a4_excludes_wide() -> None:
    profile = get_ablation_profile("A4")
    tickets = [
        _ticket(bet_type="exacta", eri=1.2, confidence=0.1),
        _ticket(bet_type="wide", eri=1.2, confidence=0.1),
    ]
    filtered = profile.filter_tickets(tickets)
    assert len(filtered) == 1
    assert filtered[0].bet_type == "exacta"


def test_a5_excludes_low_odds_bands() -> None:
    profile = get_ablation_profile("A5")
    low = _ticket(bet_type="win", eri=1.05, confidence=0.5)  # implied odds ~2.1
    high = _ticket(bet_type="win", eri=1.5, confidence=0.05)  # implied odds ~30
    filtered = profile.filter_tickets([low, high])
    assert len(filtered) == 1
    assert filtered[0].expected_return_index == pytest.approx(1.5)


def test_a6_excludes_ev_band_110_125() -> None:
    profile = get_ablation_profile("A6")
    weak = _ticket(bet_type="exacta", eri=1.15, confidence=0.1)
    strong = _ticket(bet_type="exacta", eri=1.30, confidence=0.1)
    filtered = profile.filter_tickets([weak, strong])
    assert len(filtered) == 1
    assert filtered[0].expected_return_index == pytest.approx(1.30)


def test_build_v3_ablation_spec_uses_gates_for_a0() -> None:
    profile = get_ablation_profile("A0")
    spec = build_v3_ablation_spec(profile=profile)
    assert spec.enforce_tactic_gates is True
    assert spec.scale_stakes_to_budget is True
    assert spec.candidate_tuning == CandidateTuningParams.v3_defaults()


def test_selector_matrix_has_four_cells() -> None:
    assert {cell.cell_id for cell in SELECTOR_MATRIX_CELLS} == {
        "std_milp",
        "std_greedy",
        "v3_greedy",
        "v3_milp",
    }


def test_v3_milp_cell_disables_tactic_gates() -> None:
    cell = get_matrix_cell("v3_milp")
    spec = cell.build_spec()
    assert spec.enforce_tactic_gates is False
    resolved = spec.resolve_params(PortfolioParams())
    assert resolved.single_race_selector_mode == "milp"


def test_phase_d_profiles_cover_d0_to_d6() -> None:
    ids = {profile.ablation_id for profile in PHASE_D_PROFILES}
    assert ids == {"D0", "D1", "D2", "D3", "D4", "D5", "D6"}


def test_d3_combines_a5_and_a6_filters() -> None:
    profile = get_phase_d_profile("D3")
    low = _ticket(bet_type="win", eri=1.05, confidence=0.5)
    weak = _ticket(bet_type="exacta", eri=1.15, confidence=0.1)
    good = _ticket(bet_type="exacta", eri=1.30, confidence=0.05)
    filtered = profile.filter_tickets([low, weak, good])
    assert len(filtered) == 1
    assert filtered[0].expected_return_index == pytest.approx(1.30)


def test_d4_strengthens_wide_min_eri() -> None:
    profile = get_phase_d_profile("D4")
    weak_wide = _ticket(bet_type="wide", eri=1.20, confidence=0.08)
    strong_wide = _ticket(bet_type="wide", eri=1.30, confidence=0.08)
    filtered = profile.filter_tickets([weak_wide, strong_wide])
    assert len(filtered) == 1
    assert filtered[0].expected_return_index == pytest.approx(1.30)


def test_build_v3_ablation_spec_milp_disables_gates() -> None:
    profile = get_ablation_profile("A0")
    spec = build_v3_ablation_spec(profile=profile, selector_mode="milp", enforce_tactic_gates=False)
    assert spec.enforce_tactic_gates is False
    resolved = spec.resolve_params(PortfolioParams())
    assert resolved.single_race_selector_mode == "milp"
