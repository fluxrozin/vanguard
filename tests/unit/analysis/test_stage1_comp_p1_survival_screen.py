"""COMP-P1 生存ゲート · クラスタ提案の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from vanguard.analysis.stage1_comp_p1_cluster_proposal import (
    cluster_survivors,
    run_comp_p1_cluster_proposal,
    select_production_representatives,
)
from vanguard.analysis.stage1_comp_p1_survival_screen import (
    evaluate_survival_gates,
    reference_band_decimal,
)


def test_reference_band_decimal_gamble() -> None:
    low, high = reference_band_decimal("AT-01")
    assert low == 0.07
    assert high == 0.12


def test_evaluate_survival_gates_pass() -> None:
    tickets = pd.DataFrame(
        {
            "race_id": ["r1", "r2", "r3"],
            "race_date": ["2025-02-01", "2025-03-01", "2025-04-01"],
            "bet_amount": [100, 100, 100],
            "profit": [50, 60, 70],
            "bet_type": ["win", "win", "win"],
            "horse_number": [1, 2, 3],
        }
    )
    std = tickets.copy()
    std["race_id"] = ["r9", "r10", "r11"]
    result = evaluate_survival_gates(
        archetype_id="AT-01",
        trial_row={"trial": 0, "params": {}},
        full_metrics={
            "purchase_rate": 0.10,
            "roi_pct": 150.0,
            "total_profit_jpy": 1000,
            "n_bets": 120,
            "utility_pr_x_excess_roi": 5.0,
        },
        holdout_metrics={"roi_pct": 140.0, "purchase_rate": 0.09, "total_profit_jpy": 500, "n_bets": 40},
        full_purchased=tickets,
        standard_purchased=std,
    )
    gate_ids = {g["id"]: g["passed"] for g in result["gates"]["full_audit"]}
    assert gate_ids["G-SURV-1"] is True
    assert gate_ids["G-SURV-5"] is True
    assert gate_ids["G-SURV-6"] is False
    assert result["survived"] is False


def test_cluster_and_k_prime_proposal(tmp_path: Path) -> None:
    survivors = [
        {
            "archetype_id": "AT-01",
            "utility_pr_x_excess_roi": 10.0,
            "ticket_keys": ["a|win:1", "b|win:2"],
        },
        {
            "archetype_id": "AT-03",
            "utility_pr_x_excess_roi": 8.0,
            "ticket_keys": ["c|wide:1-2", "d|wide:2-3"],
        },
    ]
    clusters = cluster_survivors(survivors)
    assert clusters["n_clusters"] == 2
    proposal = select_production_representatives(clusters, survivors)
    assert proposal["k_prime"] == 2
    assert proposal["production_ui_slots_including_standard"] == 3

    survival = tmp_path / "survival.json"
    survival.write_text(
        json.dumps({"lane_id": "COMP-P1", "survivors": survivors}, ensure_ascii=False),
        encoding="utf-8",
    )
    out = tmp_path / "cluster.json"
    payload = run_comp_p1_cluster_proposal(survival_path=survival, output_path=out)
    assert payload["k_prime_proposal"]["k_prime"] == 2
    assert out.is_file()
