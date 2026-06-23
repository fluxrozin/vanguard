"""COMP-P2 採用提案の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_comp_p2_def03_adoption_proposal import (
    cluster_survivors,
    run_comp_p2_def03_adoption_proposal,
    select_defensive_representative,
)


def test_cluster_and_adoption_zero_survivors(tmp_path: Path) -> None:
    survival = tmp_path / "survival.json"
    survival.write_text(
        json.dumps({"lane_id": "COMP-P2", "survivors": []}, ensure_ascii=False),
        encoding="utf-8",
    )
    out = tmp_path / "adoption.json"
    payload = run_comp_p2_def03_adoption_proposal(survival_path=survival, output_path=out)
    assert payload["adoption_proposal"]["n_adopt"] == 0
    assert payload["adoption_proposal"]["proposal"] == "defensive_replacement_none"
    assert out.is_file()


def test_cluster_two_independent_survivors() -> None:
    survivors = [
        {
            "variant_id": "DEF-03-F",
            "utility_pr_x_excess_roi": 5.0,
            "ticket_keys": ["a|win:1", "b|win:2"],
        },
        {
            "variant_id": "DEF-03-G",
            "utility_pr_x_excess_roi": 8.0,
            "ticket_keys": ["c|wide:1-2", "d|wide:2-3"],
        },
    ]
    clusters = cluster_survivors(survivors)
    assert clusters["n_clusters"] == 2
    adoption = select_defensive_representative(clusters, survivors)
    assert adoption["n_adopt"] == 1
    assert adoption["proposal"] == "defensive_replacement_one"
    rep = adoption["selected_clusters"][0]["representative"]
    assert rep["variant_id"] == "DEF-03-G"
