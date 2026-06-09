"""Phase T U1 保守プリセット ablation の単体テスト."""

from __future__ import annotations

from vanguard.analysis.phase_t_u1_conservative_preset_ablation import (
    build_ablation_variants,
    evaluate_adoption,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services import prediction_service as ps


def test_build_ablation_variants_priority_order() -> None:
    """A→B→C の variant が優先順で並ぶこと."""
    variants = build_ablation_variants(phases=("all",))
    ids = [v["variant_id"] for v in variants]
    assert ids[0] == "baseline"
    assert ids[1].startswith("a_min_odds_wide_")
    first_b = next(i for i, vid in enumerate(ids) if vid.startswith("b_favorite_penalty_"))
    first_c = next(i for i, vid in enumerate(ids) if vid.startswith("c_low_odds_penalty_"))
    assert first_b > 4
    assert first_c > first_b


def test_build_ablation_variants_phase_a_only() -> None:
    """phase=A のみ指定時は baseline + A variant になること."""
    variants = build_ablation_variants(phases=("A",))
    assert variants[0]["variant_id"] == "baseline"
    assert len([v for v in variants if v["phase"] == "A"]) == 4


def test_evaluate_adoption_minimum_pass() -> None:
    """最低条件を満たす variant が PASS になること."""
    baseline = {
        "roi": 0.92,
        "purchase_rate": 0.62,
        "max_drawdown": -0.48,
        "monthly_positive_rate": 0.35,
    }
    improved = {
        "roi": 1.02,
        "purchase_rate": 0.30,
        "max_drawdown": -0.40,
        "monthly_positive_rate": 0.40,
    }
    verdict = evaluate_adoption(variant=improved, baseline=baseline)
    assert verdict["meets_minimum"] is True


def test_wide_min_odds_exclude_skips_low_odds_pair() -> None:
    """wide_min_odds_exclude_enabled 時に低オッズワイドが生成されないこと."""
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


def test_favorite_wide_ev_penalty_reduces_eri() -> None:
    """1番人気含みワイドの EV がペナルティで下がること."""
    base_params = PortfolioParams(
        w_wide=1.0,
        wide_pair_topk=6,
        favorite_included_wide_ev_penalty=1.0,
    )
    penalized_params = base_params.model_copy(update={"favorite_included_wide_ev_penalty": 0.80})
    runners = [
        (1, "A", 0.30, 5.0, 1.0),
        (2, "B", 0.25, 6.0, 3.0),
    ]
    base_candidates = ps._build_ticket_candidates(
        race_id="202501010101",
        runners=runners,
        reason_suffix="test",
        params=base_params,
    )
    penalized_candidates = ps._build_ticket_candidates(
        race_id="202501010101",
        runners=runners,
        reason_suffix="test",
        params=penalized_params,
    )
    base_wide = next(c for c in base_candidates if c.bet_type == "wide")
    penalized_wide = next(c for c in penalized_candidates if c.bet_type == "wide")
    assert penalized_wide.expected_return_index < base_wide.expected_return_index
