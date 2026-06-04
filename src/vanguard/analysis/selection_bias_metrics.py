"""選択バイアス指標: DSR · CSCV PBO (指南書 §6.4)."""

from __future__ import annotations

from itertools import combinations
from math import e, sqrt
from typing import TypedDict

import numpy as np
import pandas as pd
from scipy.stats import norm

from vanguard.analysis.metrics_utils import compute_sharpe_ratio


class SelectionBiasResult(TypedDict):
    available: bool
    n_trials: int
    n_observations: int
    sharpe_by_preset: dict[str, float]
    best_preset_key: str | None
    best_sharpe: float
    deflated_sharpe_ratio: float
    pbo_cscv: float
    pbo_warning: bool
    notes: list[str]


def compute_deflated_sharpe_ratio(
    sharpe: float,
    *,
    n_observations: int,
    n_trials: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
) -> float:
    """Deflated Sharpe Ratio (Bailey & López de Prado 2014 近似)."""
    if n_observations <= 1 or n_trials <= 0:
        return 0.0
    sr_var = (1.0 - skew * sharpe + ((kurtosis - 1.0) / 4.0) * sharpe**2) / max(n_observations - 1, 1)
    sr_std = sqrt(max(sr_var, 1e-12))
    euler_gamma = 0.5772156649
    z1 = norm.ppf(1.0 - 1.0 / n_trials)
    z2 = norm.ppf(1.0 - 1.0 / (n_trials * e))
    sr_star = (1.0 - euler_gamma) * z1 + euler_gamma * z2
    sr_star *= sr_std
    z_score = (sharpe - sr_star) / sr_std if sr_std > 0.0 else 0.0
    return float(norm.cdf(z_score))


def compute_cscv_pbo(
    preset_daily_profits: dict[str, pd.Series],
    *,
    n_blocks: int = 6,
) -> float:
    """CSCV による Probability of Backtest Overfitting (簡易版)."""
    if n_blocks < 2 or n_blocks % 2 != 0:
        msg = "n_blocks は 2 以上の偶数である必要がある"
        raise ValueError(msg)
    frame = pd.DataFrame({k: v.astype(float) for k, v in preset_daily_profits.items()}).fillna(0.0)
    if frame.empty or len(frame) < n_blocks:
        return 1.0
    indices = np.array_split(np.arange(len(frame)), n_blocks)
    half = n_blocks // 2
    combos = list(combinations(range(n_blocks), half))
    if not combos:
        return 1.0
    below_median = 0
    for combo in combos:
        is_idx = np.concatenate([indices[i] for i in combo])
        oos_idx = np.concatenate([indices[i] for i in range(n_blocks) if i not in combo])
        is_perf = frame.iloc[is_idx].mean()
        best_preset = str(is_perf.idxmax())
        oos_perf = frame.iloc[oos_idx].mean()
        median_oos = float(oos_perf.median())
        if float(oos_perf.get(best_preset, 0.0)) < median_oos:
            below_median += 1
    return below_median / len(combos)


def compute_selection_bias_metrics(
    preset_daily_profits: dict[str, pd.Series],
    *,
    n_trials: int | None = None,
    initial_capital: float = 100_000.0,
    n_blocks: int = 6,
) -> SelectionBiasResult:
    """プリセット別日次損益から DSR · PBO を算出する."""
    empty: SelectionBiasResult = {
        "available": False,
        "n_trials": 0,
        "n_observations": 0,
        "sharpe_by_preset": {},
        "best_preset_key": None,
        "best_sharpe": 0.0,
        "deflated_sharpe_ratio": 0.0,
        "pbo_cscv": 1.0,
        "pbo_warning": True,
        "notes": ["日次損益系列が空"],
    }
    if not preset_daily_profits:
        return empty

    sharpes: dict[str, float] = {}
    aligned: dict[str, pd.Series] = {}
    for key, series in preset_daily_profits.items():
        clean = pd.to_numeric(series, errors="coerce").fillna(0.0)
        if clean.empty:
            continue
        aligned[key] = clean
        sharpes[key] = compute_sharpe_ratio(clean, initial_capital=initial_capital)

    if not sharpes:
        return empty

    trials = n_trials if n_trials is not None else len(sharpes)
    best_key = max(sharpes, key=lambda k: sharpes[k])
    best_sr = sharpes[best_key]
    n_obs = min(len(s) for s in aligned.values())
    dsr = compute_deflated_sharpe_ratio(best_sr, n_observations=n_obs, n_trials=trials)
    pbo = compute_cscv_pbo(aligned, n_blocks=n_blocks)

    return {
        "available": True,
        "n_trials": trials,
        "n_observations": n_obs,
        "sharpe_by_preset": sharpes,
        "best_preset_key": best_key,
        "best_sharpe": best_sr,
        "deflated_sharpe_ratio": dsr,
        "pbo_cscv": pbo,
        "pbo_warning": pbo >= 0.50,
        "notes": [
            "DSR: eval 窓日次損益 · 最良 Sharpe プリセットに対する Bailey 近似",
            "PBO: CSCV 簡易版 · 50% 以上は過学習警告 (指南書 §6.4 B02)",
        ],
    }
