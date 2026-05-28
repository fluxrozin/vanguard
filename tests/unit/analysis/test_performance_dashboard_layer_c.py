"""performance_dashboard_layer_c のユニットテスト."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from vanguard.analysis.performance_dashboard_layer_c import (
    C2_MIN_NBETS,
    C3_MIN_NBETS_PER_TACTIC,
    build_layer_c_artifact,
    resolve_pro_race_tactic_by_race_id,
)


def _write_progress_and_bets(
    *,
    mvp_dir: Path,
    week_label: str,
    race_date: str,
    n_rows: int,
) -> None:
    mvp_dir.mkdir(parents=True, exist_ok=True)
    bets_path = mvp_dir / f"{week_label}_portfolio_bets.csv"
    rows = [
        {
            "race_id": f"r{i}",
            "race_date": race_date,
            "horse_number": "1",
            "bet_type": "win",
            "bet_amount": "100",
            "payout": "0",
            "profit": "-100",
            "is_hit": "0",
            "popularity": "1",
        }
        for i in range(n_rows)
    ]
    import csv

    with bets_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    progress = {
        "entries": [
            {
                "week_label": week_label,
                "count_for_cg1": True,
                "pnl": {"portfolio_bets_path": str(bets_path)},
            }
        ]
    }
    (mvp_dir / "progress.json").write_text(json.dumps(progress), encoding="utf-8")


def test_resolve_pro_race_tactic_defaults_unmapped(monkeypatch) -> None:
    monkeypatch.setattr(
        "vanguard.analysis.performance_dashboard_layer_c.load_legacy_adopted_prediction_snapshot_from_disk",
        lambda *, race_id: None,
    )
    assert resolve_pro_race_tactic_by_race_id(["r1"]) == {"r1": "unmapped"}


def test_build_layer_c_empty_after_t_preset(tmp_path: Path) -> None:
    _write_progress_and_bets(
        mvp_dir=tmp_path,
        week_label="2026w21",
        race_date="2026-05-24",
        n_rows=3,
    )
    milp = tmp_path / "preset_backtest_milp.json"
    milp.write_text("{}", encoding="utf-8")

    artifact = build_layer_c_artifact(
        mvp_weekly_base=tmp_path,
        t_preset=date(2026, 5, 28),
        layer_o_artifact_path=milp,
    )
    assert artifact["reason"] == "no_bets_after_t_preset"
    assert artifact["n_bets_total"] == 0
    assert artifact["closure_gates"]["v1_numeric_freeze_ready"] is False


def test_build_layer_c_closure_gates_met(tmp_path: Path, monkeypatch) -> None:
    n_per_tactic = C3_MIN_NBETS_PER_TACTIC
    rows: list[dict[str, str]] = []
    tactics = ("conservative", "diversify", "aggressive")
    for tactic_idx, _tactic in enumerate(tactics):
        for offset in range(n_per_tactic):
            rows.append(
                {
                    "race_id": f"r{tactic_idx * n_per_tactic + offset}",
                    "race_date": "2026-05-28",
                    "horse_number": "1",
                    "bet_type": "win",
                    "bet_amount": "100",
                    "payout": "150",
                    "profit": "50",
                    "is_hit": "1",
                    "popularity": "1",
                },
            )
    idx = len(rows)
    while len(rows) < C2_MIN_NBETS:
        rows.append(
            {
                "race_id": f"r{idx}",
                "race_date": "2026-05-29",
                "horse_number": "1",
                "bet_type": "show",
                "bet_amount": "100",
                "payout": "0",
                "profit": "-100",
                "is_hit": "0",
                "popularity": "2",
            },
        )
        idx += 1

    mvp_dir = tmp_path / "mvp"
    mvp_dir.mkdir(parents=True)
    bets_path = mvp_dir / "2026w22_portfolio_bets.csv"
    frame = pd.DataFrame(rows)
    frame.to_csv(bets_path, index=False)
    progress = {
        "entries": [
            {
                "week_label": "2026w22",
                "count_for_cg1": True,
                "pnl": {"portfolio_bets_path": str(bets_path)},
            }
        ]
    }
    (mvp_dir / "progress.json").write_text(json.dumps(progress), encoding="utf-8")
    milp = tmp_path / "milp.json"
    milp.write_text("{}", encoding="utf-8")

    def _fake_tactics(race_ids: list[str]) -> dict[str, str]:
        tactic_cycle = ["conservative", "diversify", "aggressive"]
        return {rid: tactic_cycle[int(rid.removeprefix("r")) % 3] for rid in race_ids}

    monkeypatch.setattr(
        "vanguard.analysis.performance_dashboard_layer_c.resolve_pro_race_tactic_by_race_id",
        _fake_tactics,
    )

    artifact = build_layer_c_artifact(
        mvp_weekly_base=mvp_dir,
        t_preset=date(2026, 5, 28),
        layer_o_artifact_path=milp,
    )
    assert artifact["n_bets_total"] >= C2_MIN_NBETS
    assert artifact["closure_gates"]["c2_met"] is True
    assert artifact["closure_gates"]["c3_met"] is True
    assert artifact["closure_gates"]["v1_numeric_freeze_ready"] is True
