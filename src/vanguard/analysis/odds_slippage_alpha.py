"""券種別スリッページと分析用 effective alpha (1 - slippage) の共有定義.

``portfolio_simulator.PortfolioParams`` の既定スリッページ率と整合させ、
``ev_strategy`` の分析用 EV と本番 ``ev_adj`` の解釈差を縮める (M-S1)。
"""

from __future__ import annotations

from typing import Final

import pandas as pd

# PortfolioParams 既定: odds_slippage_rate=0.03, trio=0.05, trifecta=0.08
DEFAULT_SLIPPAGE_RATE_BY_BET_TYPE: Final[dict[str, float]] = {
    "win": 0.03,
    "show": 0.03,
    "wide": 0.03,
    "quinella": 0.03,
    "exacta": 0.03,
    "frame_quinella": 0.03,
    "trio": 0.05,
    "trifecta": 0.08,
}

DEFAULT_EFFECTIVE_ALPHA_BY_BET_TYPE: Final[dict[str, float]] = {
    bet_type: 1.0 - slip for bet_type, slip in DEFAULT_SLIPPAGE_RATE_BY_BET_TYPE.items()
}


def effective_alpha_for_bet_type(bet_type: str, *, fallback_alpha: float = 0.85) -> float:
    """券種に対応する effective alpha (= 1 - slippage) を返す."""
    return DEFAULT_EFFECTIVE_ALPHA_BY_BET_TYPE.get(str(bet_type), fallback_alpha)


def effective_alpha_series(
    df: pd.DataFrame,
    *,
    fallback_alpha: float = 0.85,
    bet_type_column: str = "bet_type",
) -> pd.Series:
    """行ごとの effective alpha 列を構築する."""
    if bet_type_column not in df.columns:
        return pd.Series(fallback_alpha, index=df.index, dtype=float)
    return df[bet_type_column].map(lambda bt: effective_alpha_for_bet_type(str(bt), fallback_alpha=fallback_alpha))
