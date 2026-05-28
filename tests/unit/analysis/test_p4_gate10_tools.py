"""P4 gate10 ツール (P4-OPT-2 / OPT-4) のユニットテスト."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.p4_gate10_tools import (
    Gate10CandidateResult,
    _pick_best_gate10_candidate,
    evaluate_gate10,
    load_trial_rows_by_numbers,
    select_gate10_best_from_top_k,
    select_top_k_trials,
    write_trial_row_to_portfolio_toml,
)


def _minimal_trial_row(*, trial: int, score: float) -> dict[str, object]:
    return {
        "trial": trial,
        "score": score,
        "doctrine_alpha": 0.2,
        "w_win": 0.5,
        "w_show": 0.3,
        "w_wide": 0.2,
        "ev_threshold_win": 0.0,
        "ev_threshold_show": 0.0,
        "ev_threshold_wide": 0.0,
        "min_odds_win": 1.5,
        "max_odds_win": 10.0,
        "min_odds_show": 1.2,
        "max_odds_show": 5.0,
        "min_odds_wide": 1.2,
        "max_odds_wide": 10.0,
        "fixed_bet_amount": 100,
        "max_bet_per_race": 2000,
        "max_bet_per_day": 30000,
        "max_tickets_per_race_per_type": 2,
        "high_odds_threshold": 15.0,
        "high_odds_decay": 0.5,
        "wide_pair_topk": 6,
        "wide_odds_multiplier": 0.6,
        "skip_if_odds_drop_gt": 0.1,
        "skip_if_volatility_gt": 0.1,
        "skip_if_feature_missing_rate_gt": 0.2,
        "min_race_ev": 0.0,
        "min_confidence_gap": 0.0,
    }


def test_evaluate_gate10_passes_on_roi_improvement() -> None:
    """ROI 改善のみでも gate10 PASS となること."""
    gate = evaluate_gate10(
        soft={"mean_roi_proxy_corrected": 1.0, "worst_max_drawdown": -100.0},
        firm={"mean_roi_proxy_corrected": 1.2, "worst_max_drawdown": -200.0},
    )
    assert gate["gate10_pass"] is True
    assert gate["roi_improved"] is True
    assert gate["dd_improved"] is False


def test_evaluate_gate10_passes_on_dd_improvement() -> None:
    """DD 改善のみでも gate10 PASS となること."""
    gate = evaluate_gate10(
        soft={"mean_roi_proxy_corrected": 1.5, "worst_max_drawdown": -500.0},
        firm={"mean_roi_proxy_corrected": 1.0, "worst_max_drawdown": -100.0},
    )
    assert gate["gate10_pass"] is True
    assert gate["roi_improved"] is False
    assert gate["dd_improved"] is True


def test_select_top_k_trials(tmp_path: Path) -> None:
    """score 降順で top-K を返すこと."""
    csv_path = tmp_path / "portfolio_trials.csv"
    pd.DataFrame(
        [
            _minimal_trial_row(trial=1, score=0.3),
            _minimal_trial_row(trial=36, score=1.0),
            _minimal_trial_row(trial=2, score=0.5),
        ]
    ).to_csv(csv_path, index=False)
    top2 = select_top_k_trials(trials_csv=csv_path, top_k=2)
    assert list(top2["trial"].astype(int)) == [36, 2]


def test_load_trial_rows_by_numbers(tmp_path: Path) -> None:
    """指定 trial 番号のみ読み込めること."""
    csv_path = tmp_path / "portfolio_trials.csv"
    pd.DataFrame(
        [
            _minimal_trial_row(trial=1, score=0.3),
            _minimal_trial_row(trial=36, score=1.0),
        ]
    ).to_csv(csv_path, index=False)
    subset = load_trial_rows_by_numbers(trials_csv=csv_path, trial_numbers=[1])
    assert len(subset) == 1
    assert int(subset.iloc[0]["trial"]) == 1


def test_write_trial_row_to_portfolio_toml(tmp_path: Path) -> None:
    """trial 行から TOML を書き出せること."""
    row = _minimal_trial_row(trial=7, score=0.9)
    out = tmp_path / "trial_7.toml"
    write_trial_row_to_portfolio_toml(row=row, output_path=out)
    text = out.read_text(encoding="utf-8")
    assert "w_win = 0.5" in text
    assert "doctrine_alpha = 0.2" in text


def test_pick_best_gate10_candidate_prefers_higher_roi() -> None:
    """gate10 PASS 候補のうち mean ROI 最大を選ぶこと."""

    def replay(*, gate10_pass: bool, firm_roi: float, firm_dd: float) -> dict[str, Any]:
        return {
            "status": "PASS",
            "gate10_evaluation": {
                "gate10_pass": gate10_pass,
                "firm_mean_roi": firm_roi,
            },
            "firm": {
                "mean_roi_proxy_corrected": firm_roi,
                "worst_max_drawdown": firm_dd,
                "n_bets_total": 100,
            },
        }

    candidates = [
        Gate10CandidateResult("trial_36", 36, 1.0, "/a.toml", replay(gate10_pass=False, firm_roi=0.5, firm_dd=-100)),
        Gate10CandidateResult("trial_1", 1, 0.4, "/b.toml", replay(gate10_pass=True, firm_roi=1.7, firm_dd=-50)),
        Gate10CandidateResult("trial_2", 2, 0.6, "/c.toml", replay(gate10_pass=True, firm_roi=1.2, firm_dd=-80)),
    ]
    best = _pick_best_gate10_candidate(candidates)
    assert best is not None
    assert best.trial_number == 1


def test_select_gate10_best_from_top_k_marks_divergence(mocker: MockerFixture, tmp_path: Path) -> None:
    """OOF best と gate10 best が異なる場合に divergence を記録すること."""
    csv_path = tmp_path / "portfolio_trials.csv"
    pd.DataFrame(
        [
            _minimal_trial_row(trial=36, score=1.0),
            _minimal_trial_row(trial=1, score=0.4),
        ]
    ).to_csv(csv_path, index=False)

    def fake_replay(*, replay_id: str, **kwargs: object) -> dict[str, Any]:
        firm_roi = 1.7 if "trial_1" in replay_id else 0.5
        gate10_pass = "trial_1" in replay_id
        return {
            "status": "PASS",
            "gate10_evaluation": {
                "gate10_pass": gate10_pass,
                "firm_mean_roi": firm_roi,
                "roi_delta": firm_roi - 1.0,
                "dd_delta": 0.0,
            },
            "firm": {
                "mean_roi_proxy_corrected": firm_roi,
                "worst_max_drawdown": -100.0,
                "n_bets_total": 50,
            },
            "soft": {"mean_roi_proxy_corrected": 1.0, "worst_max_drawdown": -200.0, "n_bets_total": 100},
        }

    mocker.patch("vanguard.analysis.p4_gate10_tools.run_firm_shadow_replay", side_effect=fake_replay)
    soft = tmp_path / "soft.toml"
    soft.write_text("w_win = 0.5\n", encoding="utf-8")

    summary = select_gate10_best_from_top_k(
        trials_csv=csv_path,
        top_k=2,
        output_root=tmp_path / "out",
        replay_id="test",
        soft_config=soft,
        week_labels=["2026w10"],
        meta_fallback=soft,
    )
    assert summary["study_best_trial"] == 36
    assert summary["gate10_best_trial"] == 1
    assert summary["study_vs_gate10_divergence"] is True
    assert summary["status"] == "PASS"
