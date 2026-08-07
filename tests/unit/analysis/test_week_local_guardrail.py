"""週ローカル・ガードレール評価の単体テスト."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from vanguard.analysis.week_local_guardrail import (
    build_guardrail_monitoring_for_week,
    infer_iso_week_date_range,
    simulate_daily_stop_guardrail,
)


def test_infer_iso_week_date_range() -> None:
    """ISO 週ラベルから月曜〜日曜を返すこと."""
    week_range = infer_iso_week_date_range("2026w30")
    assert week_range is not None
    start, end = week_range
    assert str(start) == "2026-07-20"
    assert str(end) == "2026-07-26"


def test_simulate_does_not_trigger_below_consecutive_threshold() -> None:
    """連敗が閾値未満なら発火しないこと."""
    bets = [
        {"race_date": "2026-07-25", "race_id": "1", "bet_amount": 1, "profit": -1, "pred_return": 0.1},
        {"race_date": "2026-07-25", "race_id": "2", "bet_amount": 1, "profit": -1, "pred_return": 0.1},
        {"race_date": "2026-07-26", "race_id": "3", "bet_amount": 1, "profit": -1, "pred_return": 0.1},
    ]
    result = simulate_daily_stop_guardrail(
        bets=bets,
        daily_stop_loss_rate=-1.01,
        daily_stop_consecutive_losses=6,
    )
    assert result.guardrail_triggered is False
    assert result.max_loss_streak == 3
    assert result.n_bets == 3


def test_simulate_triggers_on_six_consecutive_losses() -> None:
    """連敗 6 で daily_stop_consecutive_losses が発火すること."""
    bets = [
        {
            "race_date": "2026-07-25",
            "race_id": str(i),
            "bet_amount": 1,
            "profit": -1,
            "pred_return": 0.1,
        }
        for i in range(6)
    ]
    result = simulate_daily_stop_guardrail(
        bets=bets,
        daily_stop_loss_rate=-1.01,
        daily_stop_consecutive_losses=6,
    )
    assert result.guardrail_triggered is True
    assert "daily_stop_consecutive_losses" in result.guardrail_reasons
    assert result.max_loss_streak >= 6
    # 6 本目で halt → 追加レースがあれば block(本ケースはちょうど 6)
    assert result.guardrail_blocked_races == 0


def test_simulate_blocks_remaining_races_same_day_after_trigger() -> None:
    """発火後の同日レースが block されること."""
    bets = [
        {"race_date": "2026-07-25", "race_id": str(i), "bet_amount": 1, "profit": -1, "pred_return": 0.1}
        for i in range(8)
    ]
    result = simulate_daily_stop_guardrail(
        bets=bets,
        daily_stop_loss_rate=-1.01,
        daily_stop_consecutive_losses=6,
    )
    assert result.guardrail_triggered is True
    assert result.guardrail_blocked_races == 2
    assert result.n_bets == 6


def test_build_guardrail_monitoring_uses_week_local_not_full_period(tmp_path: Path) -> None:
    """全期間 scenario が True でも、当週連敗が足りなければ運用正本は False であること."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    run_meta = run_dir / "run_meta.json"
    run_meta.write_text(
        json.dumps(
            {
                "operations": {
                    "daily_stop_loss_rate": -1.01,
                    "daily_stop_consecutive_losses": 6,
                }
            }
        ),
        encoding="utf-8",
    )
    # 全期間 scenario は発火済み(汚染ケース)
    with (run_dir / "scenario_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "threshold",
                "guardrail_triggered",
                "guardrail_reasons",
                "guardrail_blocked_races",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "threshold": "0",
                "guardrail_triggered": "True",
                "guardrail_reasons": "daily_stop_consecutive_losses",
                "guardrail_blocked_races": "7",
            }
        )
    # 当週は連敗 2 のみ
    with (run_dir / "bets_detail.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["race_date", "race_id", "bet_amount", "profit", "pred_return"],
        )
        writer.writeheader()
        writer.writerow(
            {
                "race_date": "2026-05-30",
                "race_id": "old",
                "bet_amount": "1",
                "profit": "-1",
                "pred_return": "0.1",
            }
        )
        for i in range(6):
            writer.writerow(
                {
                    "race_date": "2026-05-30",
                    "race_id": f"old{i}",
                    "bet_amount": "1",
                    "profit": "-1",
                    "pred_return": "0.1",
                }
            )
        writer.writerow(
            {
                "race_date": "2026-07-25",
                "race_id": "w30a",
                "bet_amount": "1",
                "profit": "-1",
                "pred_return": "0.1",
            }
        )
        writer.writerow(
            {
                "race_date": "2026-07-26",
                "race_id": "w30b",
                "bet_amount": "1",
                "profit": "-1",
                "pred_return": "0.1",
            }
        )

    monitoring = build_guardrail_monitoring_for_week(run_meta_path=run_meta, week_label="2026w30")
    assert monitoring["scope"] == "iso_week"
    assert monitoring["guardrail_triggered"] is False
    assert monitoring["full_period"]["guardrail_triggered"] is True
    week_local = monitoring["week_local"]
    assert isinstance(week_local, dict)
    assert week_local["scope_status"] == "ok"
    assert int(week_local["max_loss_streak"]) == 2
    assert int(week_local["n_bets"]) == 2


def test_build_guardrail_monitoring_falls_back_without_bets_detail(tmp_path: Path) -> None:
    """bets_detail 欠落時は全期間 scenario へフォールバックすること."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    run_meta = run_dir / "run_meta.json"
    run_meta.write_text("{}", encoding="utf-8")
    with (run_dir / "scenario_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["guardrail_triggered", "guardrail_reasons", "guardrail_blocked_races"],
        )
        writer.writeheader()
        writer.writerow(
            {
                "guardrail_triggered": "True",
                "guardrail_reasons": "daily_stop_consecutive_losses",
                "guardrail_blocked_races": "3",
            }
        )

    monitoring = build_guardrail_monitoring_for_week(run_meta_path=run_meta, week_label="2026w19")
    assert str(monitoring["scope"]).startswith("full_period_fallback")
    assert monitoring["guardrail_triggered"] is True
    assert int(monitoring["guardrail_blocked_races"]) == 3
