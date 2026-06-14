"""stage1_deploy_fpa014_pg9_standard_redesign_audit の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_deploy_fpa014_pg9_standard_redesign_audit import (
    FPA014_REVIEW_ID,
    assess_pg9_goals,
    assign_pg9_standard_tier,
    format_fpa014_audit_command,
    load_pg9_trial_bundle,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGatedMetrics
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey


def _minimal_gate_dict() -> dict[str, object]:
    return {
        "exclude_odds_under_3": False,
        "exclude_odds_3_5": True,
        "exclude_odds_5_10": False,
        "exclude_odds_10_20": False,
        "exclude_odds_20_plus": False,
        "halt_month_07": True,
        "halt_month_08": False,
        "halt_month_09": False,
        "halt_month_10": False,
        "stake_scale_month_07": 0.0,
        "stake_scale_month_08": 0.5,
        "stake_scale_month_09": 0.5,
        "stake_scale_month_10": 0.5,
        "apply_mode": "global",
    }


def test_format_fpa014_audit_command_includes_review_id() -> None:
    """再現コマンドに review_id が含まれること."""
    cmd = format_fpa014_audit_command(review_id=FPA014_REVIEW_ID)
    assert FPA014_REVIEW_ID in cmd
    assert "fpa014-deploy-pg9-standard-redesign-audit" in cmd


def test_load_pg9_trial_bundle_from_best_trial(tmp_path: Path) -> None:
    """best_trial から PG-9 ノブとゲートを読み込めること."""
    payload = {
        "best_trial": {
            "number": 7,
            "volume_v2_knobs": {
                "doctrine_mode": "doctrine_volume_override",
                "objective_mode": "min_drawdown",
                "wide_post_policy": "exclude_wide",
                "selector_mode": "milp",
                "min_eri_delta": -0.1,
                "max_tickets_total": 32,
                "ev_threshold_relief": 0.2,
                "or_hit_weight": 0.0,
                "ticket_count_weight": 0.1,
                "race_gates": {
                    "min_total_expected_profit_jpy": 0,
                    "gate_min_profit_p10_jpy": -10000.0,
                    "gate_max_concentration_share": 0.5,
                    "gate_min_ticket_count": 1,
                    "min_distinct_horses": 2,
                },
                "portfolio_levers": {
                    "normalize_budget_jpy": 2500,
                    "single_race_max_tickets_total": 32,
                    "ev_threshold_bump": 0.06,
                    "bet_type_profile": "exacta_only",
                },
                "search_space_version": "standard_u4_volume_v2_v1",
            },
            "standard_gate_config": _minimal_gate_dict(),
        },
        "trial_summaries": [],
    }
    json_path = tmp_path / "pg9.json"
    json_path.write_text(json.dumps(payload), encoding="utf-8")
    knobs, gate, meta = load_pg9_trial_bundle(json_path, trial_number=7)
    assert knobs["objective_mode"] == "min_drawdown"
    assert gate.halt_month_07 is True
    assert meta["trial_number"] == 7


def test_assign_pg9_standard_tier_band_met() -> None:
    """ROI 帯と参戦帯を満たすとき PG-9 Tier が B/C になること."""
    goals = {
        "pg9_roi_band_met": True,
        "pg9_pr_target_band_met": True,
        "g_year_standard": True,
        "g_roi_standard_ge_100": True,
    }
    metrics: dict[PresetKey, PresetGatedMetrics] = {
        "standard": PresetGatedMetrics(
            preset_key="standard",
            purchase_rate=0.129,
            n_bets=100,
            slices={},
        ),
        "focus": PresetGatedMetrics(preset_key="focus", purchase_rate=0.38, n_bets=100, slices={}),
        "defensive": PresetGatedMetrics(preset_key="defensive", purchase_rate=0.11, n_bets=100, slices={}),
    }
    tier = assign_pg9_standard_tier(metrics, goals, system_tier="C")
    assert tier == "B"


def test_assess_pg9_goals_flags_roi_band() -> None:
    """assess_pg9_goals が PG-9 ROI 帯を判定すること."""
    metrics: dict[PresetKey, PresetGatedMetrics] = {
        "standard": PresetGatedMetrics(
            preset_key="standard",
            purchase_rate=0.129,
            n_bets=658,
            slices={
                "overall": {
                    "slice_id": "overall",
                    "recovery_rate_pct": 101.85,
                    "n_bets": 658,
                },
                "year_2025": {
                    "slice_id": "year_2025",
                    "recovery_rate_pct": 104.0,
                    "n_bets": 432,
                },
                "year_2026_ytd": {
                    "slice_id": "year_2026_ytd",
                    "recovery_rate_pct": 98.2,
                    "n_bets": 226,
                },
            },
        ),
        "focus": PresetGatedMetrics(preset_key="focus", purchase_rate=0.38, n_bets=100, slices={}),
        "defensive": PresetGatedMetrics(preset_key="defensive", purchase_rate=0.11, n_bets=100, slices={}),
    }
    goals = assess_pg9_goals(metrics, pairwise=[])
    assert goals["pg9_roi_band_met"]
    assert goals["pg9_pr_target_band_met"]
    assert not goals["g_year_standard"]
