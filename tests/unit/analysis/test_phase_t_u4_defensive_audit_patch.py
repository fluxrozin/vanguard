"""Phase T U4 守備監査パッチのユニットテスト."""

from __future__ import annotations

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import (
    evaluate_shrinkage_guard_detailed,
    resolve_final_verdict,
)


def test_shrinkage_guard_detailed_includes_audit_fields() -> None:
    """縮退ガード詳細に threshold / actual / fail_reasons が含まれる."""
    holdout = {
        "total_profit_jpy": 8080,
        "roi_pct": 105.4,
        "n_bet_races": 114,
        "monthly": [{"n_bet_races": 19}, {"n_bet_races": 23}],
    }
    standard = {"roi_pct": 68.1, "n_bet_races": 286}
    out = evaluate_shrinkage_guard_detailed(
        holdout_metrics=holdout,
        standard_holdout=standard,
        ticket_jaccard=0.399,
    )
    assert out["passes"] is True
    assert out["fail_reasons"] == []
    profit_check = as_dict(out["checks_detail"].get("holdout_total_profit_jpy_min"))
    jaccard_check = as_dict(out["checks_detail"].get("jaccard_ticket_max_for_adoption"))
    assert profit_check.get("actual") == 8080
    assert jaccard_check.get("pass") is True


def test_resolve_final_verdict_c1_deep_fallback() -> None:
    """c1 は常用 reject だが深退避候補として defer する."""
    holdout = {
        "total_profit_jpy": 42200,
        "roi_pct": 240.0,
        "n_bet_races": 50,
        "monthly": [{"n_bet_races": 8}],
    }
    shrink = evaluate_shrinkage_guard_detailed(
        holdout_metrics=holdout,
        standard_holdout={"roi_pct": 68.0, "n_bet_races": 286},
    )
    overlap = {"degradation_copy_suspect": False}
    prod_m = {"max_drawdown": -0.073}
    std_ref = {"max_drawdown": -1.18}
    verdict, reason = resolve_final_verdict(
        candidate_key="def_c1_half_budget",
        window_kind="holdout",
        shrink=shrink,
        overlap=overlap,
        prod_m=prod_m,
        std_holdout_ref=std_ref,
        x2_is_duplicate=False,
    )
    assert verdict == "defer_to_circuit_breaker_deep_fallback"
    assert "深退避" in reason


def test_resolve_final_verdict_x2_duplicate() -> None:
    """x2 が s2 重複のとき drop_as_duplicate になる."""
    holdout = {
        "total_profit_jpy": 8080,
        "roi_pct": 105.0,
        "n_bet_races": 114,
        "monthly": [{"n_bet_races": 19}],
    }
    shrink = evaluate_shrinkage_guard_detailed(
        holdout_metrics=holdout,
        standard_holdout={"roi_pct": 68.0, "n_bet_races": 286},
    )
    verdict, _ = resolve_final_verdict(
        candidate_key="def_x2_s2_c2",
        window_kind="holdout",
        shrink=shrink,
        overlap={"degradation_copy_suspect": False},
        prod_m={"max_drawdown": -0.35},
        std_holdout_ref={"max_drawdown": -1.18},
        x2_is_duplicate=True,
    )
    assert verdict == "drop_as_duplicate"
