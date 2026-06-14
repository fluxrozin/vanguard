"""stage1_deploy_defensive_decouple_full_window_eval の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    _defensive_g_band_met,
    _g_corr_met,
    _goal_summary,
    load_defensive_decouple_best_knobs,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DefensiveDecoupleMetrics,
    defensive_decouple_knobs_from_dict,
    defensive_decouple_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGatedMetrics
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey


def test_load_defensive_decouple_best_knobs_from_minimal_json(tmp_path: Path) -> None:
    """最小 Optuna JSON から trial #17 の knobs を読めること."""
    knobs_sample = defensive_decouple_knobs_to_dict(
        defensive_decouple_knobs_from_dict(
            {
                "milp_base": "gamble_sparse",
                "wide_policy": "orthogonal_profile",
                "min_expected_return_index": 1.04,
                "max_tickets_total": 3,
                "min_odds_wide": 4.5,
                "gamble_min_eri_extra": 0.08,
                "race_gates": {"gate_min_ticket_count": 3},
                "portfolio_levers": {
                    "normalize_budget_jpy": 3000,
                    "single_race_max_tickets_total": 3,
                    "bet_type_profile": "exacta_only",
                },
                "selector_mode": "milp",
                "or_hit_weight": 0.0,
            }
        )
    )
    payload = {
        "max_races_per_window": 500,
        "best_trial": {
            "number": 17,
            "score": 128.9,
            "decouple_success": True,
            "tier": "A",
            "knobs": knobs_sample,
            "metrics": {
                "purchase_rate": 0.098,
                "recovery_rate_pct": 99.95,
                "return_correlation_vs_standard": -0.015,
                "overlap_pct_of_defensive": 0.0068,
            },
        },
    }
    path = tmp_path / "optuna.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    knobs, meta = load_defensive_decouple_best_knobs(path, trial_number=17)
    assert knobs.milp_base == "gamble_sparse"
    assert int(meta["trial_number"]) == 17
    assert meta["optuna_window_metrics"]["purchase_rate"] == 0.098


def test_defensive_g_band_met_uses_preset_reference_band() -> None:
    """守備 G-BAND は PRESET 帯 (10-14%) で判定すること."""
    assert _defensive_g_band_met(0.12) is True
    assert _defensive_g_band_met(0.098) is False
    assert _defensive_g_band_met(0.15) is False


def test_g_corr_met_thresholds() -> None:
    """G-CORR は |corr|<0.4 かつ overlap<40% で充足すること."""
    assert _g_corr_met({"return_correlation": -0.015, "overlap_pct_of_defensive": 0.007}) is True
    assert _g_corr_met({"return_correlation": 0.96, "overlap_pct_of_defensive": 0.99}) is False


def test_goal_summary_g_corr_and_g_band() -> None:
    """goal summary が G-CORR / G-BAND / G-PR を返すこと."""
    decouple = DefensiveDecoupleMetrics(
        purchase_rate=0.12,
        n_bets=100,
        n_races=80,
        recovery_rate_pct=105.0,
        return_correlation_vs_standard=-0.02,
        overlap_pct_of_defensive=0.05,
        overlap_pct_of_standard=0.03,
    )
    slice_row = {"recovery_rate_pct": 102.0, "n_races": 100}
    preset_metrics: dict[PresetKey, PresetGatedMetrics] = {
        "standard": PresetGatedMetrics(
            preset_key="standard",
            slices={"overall": slice_row, "year_2025": slice_row, "year_2026_ytd": slice_row},
            purchase_rate=0.16,
            n_bets=200,
        ),
        "focus": PresetGatedMetrics(
            preset_key="focus",
            slices={"overall": slice_row, "year_2025": slice_row, "year_2026_ytd": slice_row},
            purchase_rate=0.24,
            n_bets=300,
        ),
        "defensive": PresetGatedMetrics(
            preset_key="defensive",
            slices={"overall": slice_row, "year_2025": slice_row, "year_2026_ytd": slice_row},
            purchase_rate=0.12,
            n_bets=100,
        ),
    }
    pairwise = cast(dict[str, object], {"return_correlation": -0.02, "overlap_pct_of_defensive": 0.05})
    goals = _goal_summary(decouple, pairwise, preset_metrics, [])
    assert goals["g_corr"] is True
    assert goals["g_band_defensive"] is True
    assert goals["g_pr_product_order"] is True
    assert goals["g_roi_defensive"] is True
