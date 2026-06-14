"""stage1_deploy_standard_volume_v2_optuna の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PresetKey,
    PresetParticipationMetrics,
    compute_standard_uplift_score,
    standard_uplift_success,
)
from vanguard.analysis.stage1_deploy_remediation import DeployPortfolioLevers, DeployRaceGateParams
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DeployStandardVolumeV2Knobs,
    apply_wide_post_policy,
    describe_volume_v2_search_space,
    remediation_standard_block_extended,
    volume_v2_knobs_from_dict,
    volume_v2_knobs_to_dict,
    volume_v2_to_standard_participation,
)


def _sample_knobs(**overrides: object) -> DeployStandardVolumeV2Knobs:
    base = DeployStandardVolumeV2Knobs(
        doctrine_mode="doctrine_volume_override",
        objective_mode="max_expected_profit",
        wide_post_policy="keep_all",
        selector_mode="milp",
        min_eri_delta=-0.15,
        max_tickets_total=24,
        ev_threshold_relief=0.12,
        or_hit_weight=0.25,
        ticket_count_weight=0.2,
        race_gates=DeployRaceGateParams(gate_min_ticket_count=1),
        portfolio_levers=DeployPortfolioLevers(
            normalize_budget_jpy=3000,
            single_race_max_tickets_total=24,
            ev_threshold_bump=0.06,
            bet_type_profile="win_heavy",
        ),
    )
    data = volume_v2_knobs_to_dict(base)
    data.update(overrides)
    return volume_v2_knobs_from_dict(data)


def test_volume_v2_knobs_roundtrip() -> None:
    """volume_v2 knobs の dict 往復ができること."""
    knobs = _sample_knobs()
    restored = volume_v2_knobs_from_dict(volume_v2_knobs_to_dict(knobs))
    assert restored.doctrine_mode == knobs.doctrine_mode
    assert restored.objective_mode == knobs.objective_mode
    assert restored.max_tickets_total == knobs.max_tickets_total


def test_apply_wide_post_policy_exclude() -> None:
    """ワイド除外後処理が機能すること."""
    purchased = pd.DataFrame(
        {
            "bet_type": ["wide", "exacta", "wide"],
            "race_id": ["a", "a", "b"],
        }
    )
    filtered = apply_wide_post_policy(purchased, "exclude_wide")
    assert len(filtered) == 1
    assert filtered.iloc[0]["bet_type"] == "exacta"


def test_volume_v2_to_standard_participation_maps_core_fields() -> None:
    """remediation 互換の標準ブロックに主要フィールドが載ること."""
    knobs = _sample_knobs()
    standard = volume_v2_to_standard_participation(knobs)
    assert standard.min_eri_delta == knobs.min_eri_delta
    assert standard.max_tickets_total == knobs.max_tickets_total
    assert standard.ev_threshold_relief == knobs.ev_threshold_relief


def test_extended_block_contains_search_version() -> None:
    """拡張ブロックに探索空間バージョンが含まれること."""
    block = remediation_standard_block_extended(_sample_knobs())
    assert block.get("search_space_version") == "standard_u4_volume_v2_v1"
    assert block.get("doctrine_mode") == "doctrine_volume_override"


def test_describe_search_space_candidate_name() -> None:
    """探索空間メタに standard_u4_volume_v2 が記載されること."""
    meta = describe_volume_v2_search_space()
    assert meta.get("candidate") == "standard_u4_volume_v2"


def _metrics(pr_std: float, pr_foc: float, pr_def: float) -> dict[PresetKey, PresetParticipationMetrics]:
    return {
        "standard": PresetParticipationMetrics("standard", pr_std, 100, 90, 100.0),
        "focus": PresetParticipationMetrics("focus", pr_foc, 80, 70, 95.0),
        "defensive": PresetParticipationMetrics("defensive", pr_def, 40, 35, 105.0),
    }


def test_volume_v2_g_pr_success_when_standard_above_focus() -> None:
    """標準購入率が集中+margin を超えたとき G-PR success が true になること."""
    metrics = _metrics(0.40, 0.20, 0.10)
    assert standard_uplift_success(metrics)
    assert compute_standard_uplift_score(metrics) > compute_standard_uplift_score(_metrics(0.15, 0.36, 0.08))
