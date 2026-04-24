"""ドローダウン・シャープレシオ等の共通メトリクス計算."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_drawdown(daily_profit: pd.Series, *, initial_capital: float) -> float:
    """日次損益系列から最大ドローダウン率を計算する.

    Returns:
        負値の比率。例: -0.23 は -23% のドローダウンを意味する。
    """
    if daily_profit.empty:
        return 0.0
    equity = initial_capital + daily_profit.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown_ratio = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown_ratio.min())


def compute_sharpe_ratio(daily_profit: pd.Series, *, initial_capital: float) -> float:
    """日次損益系列から簡易シャープレシオを算出する."""
    if daily_profit.empty:
        return 0.0
    denom = float(max(initial_capital, 1.0))
    daily_return = daily_profit.astype(float) / denom
    mean_ret = float(daily_return.mean())
    std_ret = float(daily_return.std(ddof=0))
    if std_ret <= 1e-12:
        return 0.0
    annualize = float(np.sqrt(365.0))
    return mean_ret / std_ret * annualize
