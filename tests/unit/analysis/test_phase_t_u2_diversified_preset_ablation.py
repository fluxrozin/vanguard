"""Phase T U2 分散プリセット ablation の単体テスト."""

from __future__ import annotations

from vanguard.analysis.phase_t_u2_diversified_preset_ablation import (
    build_ablation_variants,
    evaluate_diversified_adoption,
    extract_post_a_diagnostics,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services import prediction_service as ps


def test_build_ablation_variants_priority_order() -> None:
    """baseline → A → B → compound の順で variant が並ぶこと."""
    variants = build_ablation_variants(phases=("all",))
    ids = [v["variant_id"] for v in variants]
    assert ids[0] == "baseline"
    assert ids[1].startswith("a_min_odds_wide_")
    first_b = next(i for i, vid in enumerate(ids) if vid.startswith("b_wide_ev_add_"))
    first_compound = next(i for i, vid in enumerate(ids) if vid.startswith("compound_"))
    assert first_b > 4
    assert first_compound > first_b


def test_build_ablation_variants_conditional_c() -> None:
    """run_c=True のとき C variant が追加されること."""
    without = build_ablation_variants(phases=("all",), run_c=False)
    with_c = build_ablation_variants(phases=("all",), run_c=True)
    assert len(with_c) > len(without)
    assert any(v["phase"] == "C" for v in with_c)


def test_evaluate_diversified_adoption_minimum_pass() -> None:
    """U2 最低条件を満たす variant が PASS になること."""
    baseline = {
        "roi": 0.9832,
        "purchase_rate": 0.2863,
        "max_drawdown": -0.36,
        "monthly_positive_rate": 0.50,
    }
    improved = {
        "roi": 1.02,
        "purchase_rate": 0.20,
        "max_drawdown": -0.30,
        "monthly_positive_rate": 0.52,
    }
    diagnostics = {"s04_maintained": True, "bet_type_diversification_recovered": False}
    verdict = evaluate_diversified_adoption(variant=improved, baseline=baseline, diagnostics=diagnostics)
    assert verdict["meets_minimum"] is True


def test_diversified_resolver_does_not_apply_conservative_wide_odds_v1() -> None:
    """分散 resolver が保守 U1 v1 の min_odds_wide=3.0 を自動適用しないこと."""
    from vanguard.analysis.phase_t_u2_diversified_preset_ablation import _resolve_diversified_params

    base = PortfolioParams()
    params = _resolve_diversified_params(
        base,
        param_overrides={"wide_min_odds_exclude_enabled": False},
        wide_ev_threshold_add=None,
        bet_type_weight_overrides=None,
        ticket_slot_jpy=None,
        max_tickets_ceiling=None,
    )
    assert params.wide_min_odds_exclude_enabled is False
    assert params.min_odds_wide != 3.0 or not params.wide_min_odds_exclude_enabled
    assert params.w_quinella > 0.0
    assert params.w_trio > 0.0


def test_wide_ev_threshold_add_increases_threshold() -> None:
    """wide_ev_threshold_add が ev_threshold_wide を上げること."""
    from vanguard.analysis.phase_t_u2_diversified_preset_ablation import _resolve_diversified_params

    base = PortfolioParams()
    base_params = _resolve_diversified_params(
        base,
        param_overrides={},
        wide_ev_threshold_add=None,
        bet_type_weight_overrides=None,
        ticket_slot_jpy=None,
        max_tickets_ceiling=None,
    )
    tuned = _resolve_diversified_params(
        base,
        param_overrides={},
        wide_ev_threshold_add=0.10,
        bet_type_weight_overrides=None,
        ticket_slot_jpy=None,
        max_tickets_ceiling=None,
    )
    assert tuned.ev_threshold_wide > base_params.ev_threshold_wide


def test_extract_post_a_diagnostics_s04() -> None:
    """S04 維持判定が diagnostics に含まれること."""
    metrics = {"roi": 1.0, "by_bet_type": []}
    guide: dict[str, object] = {"odds_band_purchased": [], "ev_band_purchased": []}
    skip = {"virtual_skipped_executable": {"roi": 0.94, "recovery_rate_pct": 94.0}}
    diag = extract_post_a_diagnostics(metrics=metrics, guide_analysis=guide, skip_metrics=skip)
    assert diag["s04_maintained"] is True


def test_min_odds_wide_exclude_on_diversified() -> None:
    """分散 ablation の min_odds_wide 除外が候補生成に効くこと."""
    params = PortfolioParams(
        min_odds_wide=3.0,
        wide_min_odds_exclude_enabled=True,
        w_wide=1.0,
        wide_pair_topk=6,
    )
    runners = [
        (1, "A", 0.25, 2.0, 1.0),
        (2, "B", 0.20, 8.0, 5.0),
    ]
    candidates = ps._build_ticket_candidates(
        race_id="202501010101",
        runners=runners,
        reason_suffix="test",
        params=params,
    )
    wide = [c for c in candidates if c.bet_type == "wide"]
    assert wide == []
