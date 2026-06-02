"""run_single_race_opt_experiments のヘルパー検証."""

from __future__ import annotations

import importlib.util
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams


def _load_script_module() -> Any:
    path = Path("scripts/run_single_race_opt_experiments.py")
    name = "run_single_race_opt_experiments_test"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        pytest.fail(f"spec を構築できない: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_apply_single_race_cover_override_none_unchanged() -> None:
    """override が None のとき params を変えないこと."""
    mod = _load_script_module()
    p = PortfolioParams(single_race_cover_pass_enabled=False)
    out = mod._apply_single_race_cover_override(p, None)
    assert out is p


def test_apply_single_race_cover_override_true_false() -> None:
    """文字列 true/false が反映されること."""
    mod = _load_script_module()
    base = PortfolioParams(single_race_cover_pass_enabled=False)
    on = mod._apply_single_race_cover_override(base, "true")
    off = mod._apply_single_race_cover_override(base, "false")
    assert on.single_race_cover_pass_enabled is True
    assert off.single_race_cover_pass_enabled is False


def test_summarize_includes_stage1_when_present() -> None:
    """stage1_ticket_count があれば集計に含めること."""
    mod = _load_script_module()
    race_result_cls = mod.RaceResult
    rows = [
        race_result_cls(
            race_id="a",
            ticket_count=3,
            objective_score=1.0,
            expected_profit_sum=1.0,
            expected_profit_p10=0.0,
            concentration_share=0.5,
            gate_passed=True,
            stage1_ticket_count=2,
        ),
        race_result_cls(
            race_id="b",
            ticket_count=2,
            objective_score=1.0,
            expected_profit_sum=1.0,
            expected_profit_p10=0.0,
            concentration_share=0.5,
            gate_passed=True,
            stage1_ticket_count=2,
        ),
    ]
    s = mod._summarize(rows)
    assert s["mean_ticket_count_stage1"] == 2.0
    assert s["n_races_final_gt_stage1"] == 1
    assert s["n_races_stage2_cohort"] == 2
    assert s["mean_objective_score_stage2_cohort"] == 1.0
    assert s["mean_expected_profit_p10_stage2_cohort"] == 0.0
    assert s["mean_ticket_count_stage2_cohort"] == 2.5


def test_parse_optional_objective_or_hit_weights() -> None:
    mod = _load_script_module()
    assert mod._parse_optional_objective_or_hit_weights(None, max_bound=5000.0) is None
    assert mod._parse_optional_objective_or_hit_weights("", max_bound=5000.0) is None
    assert mod._parse_optional_objective_or_hit_weights("0,1000", max_bound=5000.0) == [0.0, 1000.0]
    with pytest.raises(ValueError, match="以下"):
        mod._parse_optional_objective_or_hit_weights("6000", max_bound=5000.0)


def test_parse_optional_iso_date() -> None:
    mod = _load_script_module()
    assert mod._parse_optional_iso_date(None) is None
    assert mod._parse_optional_iso_date("") is None
    assert mod._parse_optional_iso_date("  2026-01-31  ") == date(2026, 1, 31)
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        mod._parse_optional_iso_date("31-01-2026")


def test_filter_predictions_by_race_date_lte_gte() -> None:
    mod = _load_script_module()
    df = pd.DataFrame(
        {
            "race_id": ["a", "a", "b", "b"],
            "horse_number": [1, 2, 1, 2],
            "race_date": ["2026-01-15", "2026-01-15", "2026-02-10", "2026-02-10"],
            "pred_proba": [0.5, 0.5, 0.5, 0.5],
            "odds": [2.0, 3.0, 2.0, 3.0],
        }
    )
    out_lte = mod._filter_predictions_by_race_date(df, lte=date(2026, 1, 31), gte=None)
    assert set(out_lte["race_id"].unique()) == {"a"}
    out_gte = mod._filter_predictions_by_race_date(df, lte=None, gte=date(2026, 2, 1))
    assert set(out_gte["race_id"].unique()) == {"b"}
    out_band = mod._filter_predictions_by_race_date(df, lte=date(2026, 2, 28), gte=date(2026, 2, 1))
    assert len(out_band) == 2


def test_filter_predictions_by_race_date_rejects_bad_interval() -> None:
    mod = _load_script_module()
    df = pd.DataFrame({"race_id": ["a"], "race_date": ["2026-02-15"]})
    with pytest.raises(ValueError, match="race-date-lte"):
        mod._filter_predictions_by_race_date(df, lte=date(2026, 1, 31), gte=date(2026, 2, 1))


def test_optuna_scalar_score_modes() -> None:
    mod = _load_script_module()
    s_exp = {"mean_expected_profit_sum": 100.0, "gate_pass_rate": 0.5}
    assert mod._optuna_scalar_score(
        s_exp,
        score_mode="expected_profit",
        with_settlement=False,
        hit_bonus=5000.0,
    ) == pytest.approx(50.0)
    s_real = {"n_races_settlement_ok": 2, "mean_realized_profit_jpy": -50.0}
    assert mod._optuna_scalar_score(
        s_real,
        score_mode="realized_profit",
        with_settlement=True,
        hit_bonus=5000.0,
    ) == pytest.approx(-50.0)
    s_comp = {
        "n_races_settlement_ok": 2,
        "mean_realized_profit_jpy": 100.0,
        "ticket_hit_rate_settlement_cohort": 0.2,
    }
    assert mod._optuna_scalar_score(
        s_comp,
        score_mode="composite_settlement",
        with_settlement=True,
        hit_bonus=5000.0,
    ) == pytest.approx(100.0 + 5000.0 * 0.2)
    s_blend = {
        "mean_expected_profit_sum": 100.0,
        "gate_pass_rate": 0.5,
        "n_races_settlement_ok": 2,
        "mean_realized_profit_jpy": 10.0,
        "ticket_hit_rate_settlement_cohort": 0.1,
    }
    assert mod._optuna_scalar_score(
        s_blend,
        score_mode="composite",
        with_settlement=True,
        hit_bonus=5000.0,
        composite_w_expected=1.0,
        composite_w_realized=1.0,
        composite_w_hit=5000.0,
    ) == pytest.approx(50.0 + 10.0 + 5000.0 * 0.1)
    assert mod._optuna_scalar_score(
        {
            "mean_expected_profit_sum": 80.0,
            "gate_pass_rate": 0.25,
            "n_races_settlement_ok": 0,
        },
        score_mode="composite",
        with_settlement=True,
        hit_bonus=5000.0,
    ) == pytest.approx(20.0)


def test_parse_optional_int_grid() -> None:
    mod = _load_script_module()
    assert mod._parse_optional_int_grid(None) is None
    assert mod._parse_optional_int_grid("3,4,10") == [3, 4, 10]
    with pytest.raises(ValueError, match="1 以上"):
        mod._parse_optional_int_grid("0,3")


def test_build_params_for_run_max_tickets() -> None:
    mod = _load_script_module()
    base = PortfolioParams(single_race_max_tickets_total=6, single_race_max_tickets_per_bet_type=4)
    out = mod._build_params_for_run(base, max_tickets_total=10, ticket_count_weight=0.35, objective_or_hit_weight=None)
    assert out.single_race_max_tickets_total == 10
    assert out.single_race_max_tickets_per_bet_type == 4
    assert out.single_race_objective_ticket_count_weight == 0.35


def test_summarize_settlement_cohort_metrics() -> None:
    """決済列が揃うコホートで期待対実現の集計が付くこと."""
    mod = _load_script_module()
    rr = mod.RaceResult
    rows = [
        rr(
            race_id="r1",
            ticket_count=1,
            objective_score=1.0,
            expected_profit_sum=50.0,
            expected_profit_p10=50.0,
            concentration_share=1.0,
            gate_passed=True,
            realized_total_stake_jpy=100,
            realized_total_return_jpy=0,
            realized_profit_jpy=-100,
            realized_n_hits=0,
            realized_n_tickets=1,
        ),
        rr(
            race_id="r2",
            ticket_count=1,
            objective_score=1.0,
            expected_profit_sum=30.0,
            expected_profit_p10=30.0,
            concentration_share=1.0,
            gate_passed=True,
            realized_total_stake_jpy=100,
            realized_total_return_jpy=500,
            realized_profit_jpy=400,
            realized_n_hits=1,
            realized_n_tickets=1,
        ),
    ]
    s = mod._summarize(rows)
    assert s["n_races_settlement_ok"] == 2
    assert s["mean_realized_profit_jpy"] == 150.0
    assert s["mean_expected_minus_realized_profit_jpy"] == pytest.approx(-110.0)
    assert s["ticket_hit_rate_settlement_cohort"] == 0.5
