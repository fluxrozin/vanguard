"""P4-2 T2-4b: ポートフォリオ最適化の 8 券種対称 (枠連探索・CSV 復元)."""

from __future__ import annotations

import optuna

from vanguard.analysis.portfolio_optimizer import (
    _params_from_dict,
    _params_from_trial,
    portfolio_trials_csv_row_to_params_dict,
)


def _minimal_optimizer_params_dict(**overrides: float | int | bool) -> dict[str, int | float | bool]:
    """`_params_from_dict` に必須の平面キーのみを埋めた最小辞書."""
    base: dict[str, int | float | bool] = {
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
    base.update(overrides)
    return base


def test_params_from_dict_accepts_frame_quinella_keys() -> None:
    d = _minimal_optimizer_params_dict(
        w_frame_quinella=0.12,
        ev_threshold_frame_quinella=0.05,
        min_odds_frame_quinella=2.0,
        max_odds_frame_quinella=40.0,
        frame_quinella_pair_topk=8,
        tau_frame_quinella=0.01,
    )
    p = _params_from_dict(d)
    assert p.w_frame_quinella == 0.12
    assert p.ev_threshold_frame_quinella == 0.05
    assert p.min_odds_frame_quinella == 2.0
    assert p.max_odds_frame_quinella == 40.0
    assert p.frame_quinella_pair_topk == 8
    assert p.tau_frame_quinella == 0.01


def test_portfolio_trials_csv_row_to_params_dict_filters_audit_columns() -> None:
    row = {
        "trial": 0,
        "score": 1.23,
        "w_win": 0.5,
        "w_frame_quinella": 0.1,
        "2024_2025_roi3": 0.07,
        "2024_2025_n_bets_frame_quinella": 42,
    }
    d = portfolio_trials_csv_row_to_params_dict(row)
    assert d["w_win"] == 0.5
    assert d["w_frame_quinella"] == 0.1
    assert "trial" not in d
    assert "score" not in d
    assert "2024_2025_roi3" not in d
    assert "2024_2025_n_bets_frame_quinella" not in d


def test_params_from_trial_suggests_frame_quinella() -> None:
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.RandomSampler(seed=0))

    def objective(trial: optuna.Trial) -> float:
        p = _params_from_trial(trial, has_calibrators=False)
        assert 0.0 <= p.w_frame_quinella <= 0.5
        assert -0.03 <= p.ev_threshold_frame_quinella <= 0.12
        assert 3 <= p.frame_quinella_pair_topk <= 8
        assert 1.1 <= p.min_odds_frame_quinella <= 3.0
        assert 6.0 <= p.max_odds_frame_quinella <= 60.0
        return 0.0

    study.optimize(objective, n_trials=1)
    assert "w_frame_quinella" in study.best_trial.params
