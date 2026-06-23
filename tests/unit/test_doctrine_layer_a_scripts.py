"""Doctrine 層 A スクリプトのユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from scripts.build_doctrine_shadow_weekly_json import build_shadow_weekly_json, metrics_from_portfolio_bets
from scripts.check_doctrine_w1_preflight import run_preflight
from scripts.export_doctrine_gate1_forward_evidence import render_gate1_forward_evidence

from vanguard.analysis.doctrine_gate1_forward import (
    adoption_gate_pass,
    p1_shadow_pass,
    summarize_gate1_forward,
    summarize_p13_progress,
    zone_share_within_anchor,
)
from vanguard.analysis.doctrine_layer_a_config import DOCTRINE_FORWARD_WEEKS


def test_metrics_from_portfolio_bets_computes_roi_and_drawdown(tmp_path: Path) -> None:
    bets_path = tmp_path / "bets.csv"
    pd.DataFrame(
        [
            {
                "race_date": "2026-06-01",
                "bet_amount": 1000,
                "payout_slip_3pct": 1200,
                "profit_slip_3pct": 200,
            },
            {
                "race_date": "2026-06-02",
                "bet_amount": 1000,
                "payout_slip_3pct": 800,
                "profit_slip_3pct": -200,
            },
        ]
    ).to_csv(bets_path, index=False)

    metrics = metrics_from_portfolio_bets(bets_path=bets_path)
    assert metrics["n_bets"] == 2
    assert abs(float(metrics["roi_proxy_corrected"]) - 1.0) < 1e-9
    assert float(metrics["max_drawdown"]) <= 0.0


def test_build_shadow_weekly_json_without_bets_file(tmp_path: Path) -> None:
    prod_path = tmp_path / "2026w25.json"
    prod_path.write_text(
        json.dumps({"week_label": "2026w25", "run_meta_path": "artifacts/meta/run_meta.json"}),
        encoding="utf-8",
    )
    bets_path = tmp_path / "2026w25_shadow_kelly_full_portfolio_bets.csv"

    payload = build_shadow_weekly_json(
        week_label="2026w25",
        prod_weekly_path=prod_path,
        bets_path=bets_path,
    )
    assert payload["n_bets"] == 0
    assert float(payload["roi_proxy_corrected"]) == 0.0


def test_build_shadow_weekly_json(tmp_path: Path) -> None:
    prod_path = tmp_path / "2026w23.json"
    prod_path.write_text(
        json.dumps({"week_label": "2026w23", "run_meta_path": "artifacts/meta/run_meta.json"}),
        encoding="utf-8",
    )
    bets_path = tmp_path / "2026w23_shadow_kelly_full_portfolio_bets.csv"
    pd.DataFrame(
        [{"race_date": "2026-06-01", "bet_amount": 100, "payout_slip_3pct": 110, "profit_slip_3pct": 10}]
    ).to_csv(bets_path, index=False)

    payload = build_shadow_weekly_json(
        week_label="2026w23",
        prod_weekly_path=prod_path,
        bets_path=bets_path,
    )
    assert payload["week_label"] == "2026w23"
    assert payload["n_bets"] == 1
    assert float(payload["roi_proxy_corrected"]) == 1.1


def test_adoption_gate_pass_and_p1_shadow_pass() -> None:
    assert adoption_gate_pass({"roi_proxy_corrected": 1.05, "max_drawdown": -0.01, "n_bets": 200})
    assert adoption_gate_pass({"roi_proxy_corrected": 1.05, "max_drawdown": -0.25, "n_bets": 200})
    assert not adoption_gate_pass({"roi_proxy_corrected": 1.05, "max_drawdown": -0.35, "n_bets": 200})
    assert not adoption_gate_pass({"roi_proxy_corrected": 0.95, "max_drawdown": -0.01, "n_bets": 200})
    assert not adoption_gate_pass(
        {"roi_proxy_corrected": 1.05, "max_drawdown": -0.01, "n_bets": 200, "p20_weekly_bets": 1.0}
    )
    # §G-4 · B-2 合議 fail-open: p20 欠損は週次 forward と同様に通過
    assert adoption_gate_pass({"roi_proxy_corrected": 1.05, "max_drawdown": -0.01, "n_bets": 200})
    assert adoption_gate_pass(
        {"roi_proxy_corrected": 1.05, "max_drawdown": -0.25, "n_bets": 200},
        composite_portfolio=True,
    )
    assert p1_shadow_pass({"roi_proxy_diff_pct": 3.0, "n_bets_diff_pct": 5.0, "max_drawdown_diff": -0.01})
    assert not p1_shadow_pass({"roi_proxy_diff_pct": 8.0, "n_bets_diff_pct": 5.0, "max_drawdown_diff": 0.0})


def test_summarize_gate1_forward_empty_dir(tmp_path: Path) -> None:
    payload = summarize_gate1_forward(mvp_dir=tmp_path)
    assert payload["summary"]["prod_forward_weeks_completed"] == 0
    assert payload["summary"]["p13_gate_ready"] is False
    assert set(payload["doctrine_forward_weeks"].keys()) == {"W1", "W2", "W3", "W4"}


def test_preflight_includes_forward_week_map() -> None:
    payload = run_preflight(output_json=None)
    assert payload["w1_first_forward_week"] == DOCTRINE_FORWARD_WEEKS["W1"]


def test_zone_share_within_anchor() -> None:
    assert zone_share_within_anchor({"A": 0.20, "B": 0.50, "C": 0.10})
    assert not zone_share_within_anchor({"A": 0.05, "B": 0.50, "C": 0.10})


def test_summarize_gate1_forward_includes_zone_share(tmp_path: Path) -> None:
    week_label = DOCTRINE_FORWARD_WEEKS["W1"]
    (tmp_path / f"{week_label}.json").write_text(
        json.dumps(
            {
                "week_label": week_label,
                "roi_proxy_corrected": 1.05,
                "max_drawdown": -0.05,
                "n_bets": 200,
                "doctrine_alignment": {"zone_share": {"A": 0.2, "B": 0.6, "C": 0.2}},
                "zone_share": {"A": 0.2, "B": 0.6, "C": 0.2},
            }
        ),
        encoding="utf-8",
    )
    payload = summarize_gate1_forward(mvp_dir=tmp_path)
    assert payload["summary"]["zone_share_forward_weeks"] == 1
    assert payload["zone_share_forward"]["summary"]["within_anchor_weeks"] == 1


def test_backfill_doctrine_alignment_weekly(tmp_path: Path) -> None:
    import pandas as pd
    from scripts.backfill_doctrine_alignment_weekly import backfill_doctrine_alignment_for_week

    bets = tmp_path / "2026w99_portfolio_bets.csv"
    pd.DataFrame(
        [
            {
                "bet_amount": 1000,
                "profit": 500,
                "is_hit": 1,
                "zone": "A",
                "popularity": 1,
            }
        ]
    ).to_csv(bets, index=False)
    weekly = tmp_path / "2026w99.json"
    weekly.write_text(
        json.dumps({"week_label": "2026w99", "roi_proxy_corrected": 1.05}),
        encoding="utf-8",
    )
    block = backfill_doctrine_alignment_for_week(
        week_label="2026w99",
        mvp_dir=tmp_path,
        portfolio_config_path=Path("configs/portfolio/budget_profile_5000_180000.toml"),
    )
    payload = json.loads(weekly.read_text(encoding="utf-8"))
    assert payload["doctrine_alignment"]["available"] is True
    assert "hit_rate_context" in block


def test_summarize_p13_progress_accelerated_path(tmp_path: Path) -> None:
    for week_label in ("2026w19", "2026w20"):
        (tmp_path / f"{week_label}.json").write_text(
            json.dumps({"week_label": week_label, "doctrine_alignment": {"available": True}}),
            encoding="utf-8",
        )
    payload = summarize_p13_progress(mvp_dir=tmp_path)
    assert payload["layer_b_streak"] == 2
    assert payload["accelerated_ready"] is False
    assert payload["layer_a_completed_weeks"] == 0

    w1 = DOCTRINE_FORWARD_WEEKS["W1"]
    (tmp_path / f"{w1}.json").write_text(
        json.dumps({"week_label": w1, "doctrine_alignment": {"available": True}}),
        encoding="utf-8",
    )
    payload = summarize_p13_progress(mvp_dir=tmp_path)
    assert payload["accelerated_ready"] is True
    assert payload["gate_ready"] is True


def test_render_gate1_forward_evidence_contains_week_map() -> None:
    weeks = [{"week_label": label, "prod_weekly_exists": False} for label in DOCTRINE_FORWARD_WEEKS.values()]
    markdown = render_gate1_forward_evidence(
        payload={
            "doctrine_forward_weeks": DOCTRINE_FORWARD_WEEKS,
            "weeks": weeks,
            "zone_share_forward": {"summary": {}},
            "summary": {"gate1_layer_a_started": False},
        },
        generated_at="2026-05-25T00:00:00+00:00",
    )
    assert DOCTRINE_FORWARD_WEEKS["W1"] in markdown
    assert "層 A forward" in markdown
