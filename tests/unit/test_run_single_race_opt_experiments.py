"""run_single_race_opt_experiments のヘルパー検証."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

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
