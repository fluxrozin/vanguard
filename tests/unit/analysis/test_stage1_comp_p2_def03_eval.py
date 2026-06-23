"""COMP-P2 DEF-03 eval / optuna の単体テスト."""

from __future__ import annotations

from vanguard.analysis.stage1_comp_p2_def03_eval import (
    defensive_candidate_by_key,
    zerobase_spec_with_light_participation,
)
from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import def03_definition
from vanguard.analysis.stage1_comp_p2_def03_optuna import _pg7_seed_knobs
from vanguard.analysis.stage1_deploy_remediation import DeployDefensiveParticipation


def test_def03_a_is_pg8_participation() -> None:
    definition = def03_definition("DEF-03-A")
    assert definition.eval_mode == "defensive_participation_pg8"
    assert definition.seed["defensive_candidate_key"] == "def_s2_wide_exclude"


def test_def03_b_pg7_seed_fixed() -> None:
    definition = def03_definition("DEF-03-B")
    wide, milp = _pg7_seed_knobs(definition)
    assert wide == "orthogonal_profile"
    assert milp == "gamble_sparse"


def test_zerobase_candidate_lookup() -> None:
    candidate = defensive_candidate_by_key("def_s3_ultra_sparse")
    assert candidate.key == "def_s3_ultra_sparse"
    knobs = DeployDefensiveParticipation(
        min_expected_return_index=1.08,
        max_tickets_total=3,
        min_odds_wide=4.0,
    )
    spec = zerobase_spec_with_light_participation(candidate, knobs)
    assert spec.key == "def_s3_ultra_sparse"
