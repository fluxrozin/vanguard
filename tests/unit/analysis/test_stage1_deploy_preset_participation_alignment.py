"""stage1_deploy_preset_participation_alignment の単体テスト."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd

from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FPA009_BASELINE_PURCHASE_RATE,
    FPA009_BASELINE_RECOVERY_PCT,
    PresetKey,
    PresetParticipationMetrics,
    assign_participation_tier,
    collect_steady_standard_purchased,
    compute_focus_throttle_score,
    compute_participation_score,
    compute_purchase_rate,
    focus_throttle_success,
    purchase_rate_floor_penalty,
    roi_penalty,
)


def _metrics(
    standard: float,
    focus: float,
    defensive: float,
    *,
    roi_standard: float = 105.0,
    roi_focus: float = 105.0,
    roi_defensive: float = 105.0,
) -> dict[PresetKey, PresetParticipationMetrics]:
    return {
        "standard": PresetParticipationMetrics("standard", standard, 0, 0, recovery_rate_pct=roi_standard),
        "focus": PresetParticipationMetrics("focus", focus, 0, 0, recovery_rate_pct=roi_focus),
        "defensive": PresetParticipationMetrics("defensive", defensive, 0, 0, recovery_rate_pct=roi_defensive),
    }


def test_compute_purchase_rate_unique_races() -> None:
    """購入率はユニーク race_id ベースであること."""
    import pandas as pd

    purchased = pd.DataFrame(
        {
            "race_id": ["a", "a", "b"],
            "profit": [-100, -100, 200],
        }
    )
    assert compute_purchase_rate(purchased, 10) == 0.2


def test_higher_purchase_rate_scores_higher_when_gpr_ok() -> None:
    """順位が正しいとき、購入率合計が高いほどスコアが高いこと."""
    low_pr = compute_participation_score(_metrics(0.15, 0.10, 0.05))
    high_pr = compute_participation_score(_metrics(0.25, 0.18, 0.10))
    assert high_pr > low_pr


def test_gpr_order_scores_higher() -> None:
    """標準 > 集中 > 守備の順位はスコアが高いこと."""
    good = compute_participation_score(_metrics(0.22, 0.18, 0.08))
    bad = compute_participation_score(_metrics(0.10, 0.40, 0.08))
    assert good > bad


def test_roi_penalty_reduces_score() -> None:
    """回収率が低いとスコアが下がること."""
    healthy = compute_participation_score(_metrics(0.20, 0.15, 0.08, roi_standard=110.0))
    weak = compute_participation_score(_metrics(0.20, 0.15, 0.08, roi_standard=85.0))
    assert healthy > weak


def test_assign_participation_tier_s_when_gpr_and_roi_100() -> None:
    """順位と回収率100%超で Tier S であること."""
    metrics = _metrics(0.22, 0.18, 0.08, roi_standard=101.0, roi_focus=101.0, roi_defensive=101.0)
    assert assign_participation_tier(metrics) == "S"


def test_assign_participation_tier_a_when_gpr_and_fpa009_roi() -> None:
    """順位達成かつ FPA009 比非劣化なら Tier A であること."""
    metrics = _metrics(
        0.22,
        0.18,
        0.08,
        roi_standard=FPA009_BASELINE_RECOVERY_PCT["standard"],
        roi_focus=FPA009_BASELINE_RECOVERY_PCT["focus"],
        roi_defensive=FPA009_BASELINE_RECOVERY_PCT["defensive"],
    )
    assert assign_participation_tier(metrics) == "A"


def test_purchase_rate_floor_penalty_only_below_floor() -> None:
    """極端低購入率のみペナルティが付くこと."""
    assert purchase_rate_floor_penalty(0.10) == 0.0
    assert purchase_rate_floor_penalty(0.02) > 0.0


def test_roi_penalty_zero_at_target() -> None:
    """回収率が目標以上なら ROI ペナルティ 0 であること."""
    assert roi_penalty(105.0) == 0.0
    assert roi_penalty(90.0) > 0.0


def test_participation_knobs_from_dict_roundtrip() -> None:
    """knobs dict の復元が trial_knobs_to_dict と整合すること."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        ParticipationTrialKnobs,
        participation_knobs_from_dict,
        trial_knobs_to_dict,
    )
    from vanguard.analysis.stage1_deploy_remediation import (
        DeployDefensiveParticipation,
        DeployPortfolioLevers,
        DeployRaceGateParams,
        DeployStandardParticipation,
    )

    knobs = ParticipationTrialKnobs(
        standard=DeployStandardParticipation(
            min_eri_delta=-0.05,
            max_tickets_total=12,
            ev_threshold_relief=0.04,
            gate_min_ticket_count=1,
        ),
        focus_min_eri_extra=0.2,
        focus_race_gates=DeployRaceGateParams(gate_max_concentration_share=0.55),
        focus_portfolio_levers=DeployPortfolioLevers(single_race_max_tickets_total=4),
        defensive=DeployDefensiveParticipation(
            min_expected_return_index=1.1,
            max_tickets_total=4,
            min_odds_wide=3.5,
        ),
    )
    restored = participation_knobs_from_dict(trial_knobs_to_dict(knobs))
    assert restored.standard.max_tickets_total == 12
    assert restored.focus_min_eri_extra == 0.2
    assert restored.defensive.min_odds_wide == 3.5


def test_apply_standard_participation_lowers_ev_thresholds() -> None:
    """標準参戦レバーは EV 閾値を下げること."""
    from vanguard.analysis.portfolio_simulator import PortfolioParams
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        apply_standard_participation_to_params,
    )
    from vanguard.analysis.stage1_deploy_remediation import DeployStandardParticipation

    base = PortfolioParams(ev_threshold_win=0.1)
    knobs = DeployStandardParticipation(ev_threshold_relief=0.04, max_tickets_total=12)
    updated = apply_standard_participation_to_params(base, knobs)
    assert updated.ev_threshold_win == 0.06
    assert updated.single_race_max_tickets_total == 12


def _focus_metrics(
    purchase_rate: float,
    *,
    recovery_rate_pct: float = 105.0,
) -> PresetParticipationMetrics:
    return PresetParticipationMetrics("focus", purchase_rate, 0, 0, recovery_rate_pct=recovery_rate_pct)


def test_focus_throttle_higher_pr_scores_higher_when_below_fpa009() -> None:
    """FPA009 未満では購入率が高いほどスコアが高いこと."""
    low = compute_focus_throttle_score(_focus_metrics(0.12))
    high = compute_focus_throttle_score(_focus_metrics(0.22))
    assert high > low


def test_focus_throttle_penalizes_above_fpa009_pr() -> None:
    """FPA009 購入率以上は大幅減点されること."""
    below = compute_focus_throttle_score(_focus_metrics(0.30))
    above = compute_focus_throttle_score(_focus_metrics(0.45))
    assert below > above


def test_focus_throttle_roi_below_fpa009_reduces_score() -> None:
    """FPA009 回収率未満はスコアが下がること."""
    ok = compute_focus_throttle_score(
        _focus_metrics(0.15, recovery_rate_pct=FPA009_BASELINE_RECOVERY_PCT["focus"] + 2.0)
    )
    weak = compute_focus_throttle_score(
        _focus_metrics(0.15, recovery_rate_pct=FPA009_BASELINE_RECOVERY_PCT["focus"] - 5.0)
    )
    assert ok > weak


def test_focus_throttle_success_requires_below_fpa009_and_recovery() -> None:
    """スロットル成功は FPA009 未満かつ回収率非劣化であること."""
    baseline_pr = FPA009_BASELINE_PURCHASE_RATE["focus"]
    baseline_roi = FPA009_BASELINE_RECOVERY_PCT["focus"]
    assert focus_throttle_success(_focus_metrics(baseline_pr - 0.05, recovery_rate_pct=baseline_roi))
    assert not focus_throttle_success(_focus_metrics(baseline_pr + 0.01, recovery_rate_pct=baseline_roi))
    assert not focus_throttle_success(_focus_metrics(baseline_pr - 0.05, recovery_rate_pct=baseline_roi - 1.0))


def test_standard_uplift_higher_standard_pr_scores_higher_when_margin_ok() -> None:
    """margin 成立時は標準購入率が高いほどスコアが高いこと."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        compute_standard_uplift_score,
    )

    low = compute_standard_uplift_score(_metrics(0.25, 0.15, 0.08))
    high = compute_standard_uplift_score(_metrics(0.35, 0.15, 0.08))
    assert high > low


def test_standard_uplift_penalizes_when_standard_below_focus_plus_margin() -> None:
    """標準が集中+margin 未満ならスコアが下がること."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        STANDARD_UPLIFT_PR_MARGIN,
        compute_standard_uplift_score,
    )

    ok = compute_standard_uplift_score(_metrics(0.20, 0.15, 0.08))
    bad = compute_standard_uplift_score(_metrics(0.15 + STANDARD_UPLIFT_PR_MARGIN, 0.15, 0.08))
    assert ok > bad


def test_standard_uplift_success_requires_margin_and_order() -> None:
    """標準 uplift 成功は margin 超過と順位成立であること."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        STANDARD_UPLIFT_PR_MARGIN,
        standard_uplift_success,
    )

    assert standard_uplift_success(_metrics(0.25, 0.15, 0.08))
    assert not standard_uplift_success(_metrics(0.15 + STANDARD_UPLIFT_PR_MARGIN, 0.15, 0.08))
    assert not standard_uplift_success(_metrics(0.25, 0.08, 0.10))


def test_standard_uplift_knobs_from_reeval_row_best_trial_shape() -> None:
    """standard_uplift 成果 JSON の best_trial 形状から knobs を復元できること."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        standard_uplift_knobs_from_reeval_row,
    )

    row = {
        "knobs": {
            "standard": {
                "min_eri_delta": -0.12,
                "max_tickets_total": 18,
                "ev_threshold_relief": 0.1,
                "gate_min_ticket_count": 1,
            },
            "fixed_focus": {
                "focus_min_eri_extra": 0.16,
                "focus_race_gates": {},
                "focus_portfolio_levers": {},
            },
        }
    }
    standard, fixed_focus = standard_uplift_knobs_from_reeval_row(row)
    assert standard.min_eri_delta == -0.12
    assert standard.max_tickets_total == 18
    assert fixed_focus.focus_min_eri_extra == 0.16


def test_standard_uplift_knobs_from_reeval_row_trial_summary_shape() -> None:
    """trial_summaries 行 + fixed_focus_knobs フォールバックから復元できること."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        standard_uplift_knobs_from_reeval_row,
    )

    row = {
        "params": {
            "min_eri_delta": -0.2,
            "max_tickets_total": 24,
            "ev_threshold_relief": 0.14,
            "gate_min_ticket_count": 2,
        }
    }
    fallback = {
        "focus_min_eri_extra": 0.15,
        "focus_race_gates": {},
        "focus_portfolio_levers": {},
    }
    standard, fixed_focus = standard_uplift_knobs_from_reeval_row(row, fixed_focus_fallback=fallback)
    assert standard.max_tickets_total == 24
    assert fixed_focus.focus_min_eri_extra == 0.15


def test_focus_throttle_knobs_from_dict_roundtrip() -> None:
    """focus_throttle knobs dict の復元が整合すること."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        FocusThrottleKnobs,
        focus_throttle_knobs_from_dict,
        focus_throttle_knobs_to_dict,
    )
    from vanguard.analysis.stage1_deploy_remediation import (
        DeployPortfolioLevers,
        DeployRaceGateParams,
    )

    knobs = FocusThrottleKnobs(
        focus_min_eri_extra=0.18,
        focus_race_gates=DeployRaceGateParams(gate_max_concentration_share=0.6),
        focus_portfolio_levers=DeployPortfolioLevers(single_race_max_tickets_total=3),
    )
    restored = focus_throttle_knobs_from_dict(focus_throttle_knobs_to_dict(knobs))
    assert restored.focus_min_eri_extra == 0.18
    assert restored.focus_portfolio_levers.single_race_max_tickets_total == 3


def test_collect_steady_standard_purchased_uses_manifest_remediation(tmp_path: Path) -> None:
    """堅実標準収集は manifest の remediation.standard 経路を使うこと."""
    from vanguard.analysis.stage1_deploy_remediation import DeployStandardParticipation

    expected = pd.DataFrame({"race_id": ["r1"], "profit": [100]})
    steady_standard = DeployStandardParticipation(
        min_eri_delta=0.02,
        max_tickets_total=2,
    )
    remediation = MagicMock()
    remediation.standard = steady_standard

    with (
        patch(
            "vanguard.services.preset_trial_runtime.load_trial_manifest",
            return_value={
                "trial_presets": {
                    "steady": {
                        "milp_remediation_path": str(tmp_path / "remediation.json"),
                        "psych_profile": "v1",
                    }
                }
            },
        ),
        patch(
            "vanguard.analysis.stage1_deploy_preset_participation_alignment.load_deploy_remediation_config",
            return_value=remediation,
        ),
        patch(
            "vanguard.analysis.stage1_preset_trial_observation.steady_trial_bt_psych_profile",
            return_value="off",
        ) as psych_mock,
        patch(
            "vanguard.analysis.stage1_deploy_preset_participation_alignment.collect_standard_purchased_with_participation",
            return_value=expected,
        ) as collect_mock,
    ):
        result = collect_steady_standard_purchased(
            eval_paths={"w": tmp_path / "oof.csv"},
            supplements={"w": tmp_path / "settle.csv"},
        )

    assert result.equals(expected)
    psych_mock.assert_called_once()
    collect_mock.assert_called_once()
    kwargs = collect_mock.call_args.kwargs
    assert kwargs["standard_psych_profile"] == "off"
    assert kwargs["force_milp"] is False
    assert collect_mock.call_args.args[0] is steady_standard
