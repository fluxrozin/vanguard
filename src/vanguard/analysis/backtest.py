"""バックテストエンジン.

シグナル関数が抽出した賭け対象に対して Trading Metrics を算出する。
3 重の補正(オッズ係数 / 大穴キャップ / ゾーン別評価)を組み込んだ
「自分を騙さない」バックテストを実現する。
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import structlog
from scipy import stats

from vanguard.config import settings_analysis

logger = structlog.get_logger()

# ---------------------------------------------------------------------------
# データ型定義
# ---------------------------------------------------------------------------

ODDS_ZONES: dict[str, tuple[float, float]] = {
    "A_1_5": (1.0, 5.0),
    "B_5_20": (5.0, 20.0),
    "C_20_plus": (20.0, float("inf")),
}


@dataclass(frozen=True)
class TradingResult:
    """バックテスト結果を格納するデータクラス.

    Attributes:
        name: 戦略名.
        bet_type: 賭け種別 ("win" or "place").
        odds_zone: オッズゾーン ("ALL", "A_1_5", "B_5_20", "C_20_plus").
        n_bets: 賭け回数.
        n_hits: 的中回数.
        total_invested: 総投資額(円).
        total_returned: 総回収額(円).
        hit_rate: 的中率.
        roi: 回収率(補正なし).
        roi_alpha085: 回収率(alpha=0.85).
        roi_alpha090: 回収率(alpha=0.90).
        avg_odds: 平均オッズ(キャップ後).
        max_drawdown: 最大ドローダウン(%).
        sharpe_ratio: シャープレシオ(日次).
        p_value: 二項検定の p 値.
        edge_assessment: エッジ判定("EDGE", "MARGINAL", "NO_EDGE").
    """

    name: str
    bet_type: str
    odds_zone: str
    n_bets: int
    n_hits: int
    total_invested: int
    total_returned: int
    hit_rate: float
    roi: float
    roi_alpha085: float
    roi_alpha090: float
    avg_odds: float
    max_drawdown: float
    sharpe_ratio: float
    p_value: float
    edge_assessment: str


# ---------------------------------------------------------------------------
# 補正ユーティリティ
# ---------------------------------------------------------------------------


def cap_odds(odds: pd.Series, cap: float | None = None) -> pd.Series:
    """オッズにキャップを適用する.

    Args:
        odds: 元のオッズ Series.
        cap: キャップ値。None の場合は設定値を使用.

    Returns:
        キャップ適用後のオッズ Series.
    """
    if cap is None:
        cap = settings_analysis.odds_cap
    return odds.clip(upper=cap)


def apply_alpha(odds: pd.Series, alpha: float) -> pd.Series:
    """オッズに係数(ペナルティ)を適用する.

    Args:
        odds: オッズ Series.
        alpha: オッズ係数(0.85, 0.90 など).

    Returns:
        補正後のオッズ Series.
    """
    return odds * alpha


# ---------------------------------------------------------------------------
# 指標算出
# ---------------------------------------------------------------------------


def _calc_max_drawdown(cumulative_pnl: pd.Series, initial_capital: float = 0.0) -> float:
    """累積損益から最大ドローダウンを算出する.

    初期資金を加えた資金推移曲線のピークからの最大下落率を返す。

    Args:
        cumulative_pnl: 累積損益の Series.
        initial_capital: 初期資金。0 の場合は総投資額(n_bets * base_bet_amount)を使う.

    Returns:
        最大ドローダウン(0-1 の比率。0.15 なら 15% の意味).
    """
    if len(cumulative_pnl) == 0:
        return 0.0
    # 資金推移 = 初期資金 + 累積損益
    equity = cumulative_pnl + initial_capital
    peak = equity.cummax()
    # ピークが正の区間でのみドローダウンを計算
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown_pct = (peak[valid] - equity[valid]) / peak[valid]
    return float(drawdown_pct.max())


def _calc_sharpe_ratio(daily_returns: pd.Series) -> float:
    """日次リターンからシャープレシオを算出する.

    Args:
        daily_returns: 日次リターンの Series.

    Returns:
        年率換算しないシャープレシオ。データが不足する場合は 0.0.
    """
    if len(daily_returns) < 2:
        return 0.0
    std = daily_returns.std()
    if std == 0 or pd.isna(std):
        return 0.0
    return float(daily_returns.mean() / std)


def _calc_p_value(n_bets: int, n_hits: int, base_prob: float = 0.20) -> float:
    """二項検定の p 値を算出する.

    控除率(JRA 単勝約 20%)を帰無仮説としたとき、
    観測された的中率が有意に高いかを検定する。

    Args:
        n_bets: 賭け回数.
        n_hits: 的中回数.
        base_prob: 帰無仮説の的中率(ランダムで 1 番人気を引く確率相当).

    Returns:
        片側検定の p 値.
    """
    if n_bets == 0:
        return 1.0
    # 賭け対象が絞られているため、帰無仮説の的中率はシグナルの選択率に依存する
    # ここでは「その人気帯の平均的中率」を base_prob として受け取る設計
    result = stats.binomtest(n_hits, n_bets, base_prob, alternative="greater")
    return float(result.pvalue)


def _assess_edge(
    roi_alpha085: float,
    p_value: float,
    n_bets: int,
) -> str:
    """エッジ判定を行う.

    Args:
        roi_alpha085: alpha=0.85 での回収率.
        p_value: 二項検定の p 値.
        n_bets: 賭け回数.

    Returns:
        "EDGE", "MARGINAL", "NO_EDGE" のいずれか.
    """
    cfg = settings_analysis
    if roi_alpha085 > 1.0 and p_value < cfg.p_value_threshold and n_bets >= cfg.min_bets_for_edge:
        return "EDGE"
    if roi_alpha085 > 1.0 and n_bets >= cfg.min_bets_for_edge:
        return "MARGINAL"
    return "NO_EDGE"


# ---------------------------------------------------------------------------
# バックテスト本体
# ---------------------------------------------------------------------------


def evaluate_signal(
    df: pd.DataFrame,
    signal: pd.Series,
    name: str,
    bet_type: str = "win",
    odds_zone: str = "ALL",
    base_hit_prob: float = 0.10,
) -> TradingResult:
    """シグナルに対して Trading Metrics を算出する.

    Args:
        df: バックテスト用 DataFrame(build_backtest_dataframe で構築したもの).
        signal: 賭け対象を示す boolean Series(df と同じインデックス).
        name: 戦略名.
        bet_type: "win"(単勝) or "place"(複勝).
        odds_zone: オッズゾーン("ALL", "A_1_5", "B_5_20", "C_20_plus").
        base_hit_prob: 二項検定の帰無仮説における的中率.

    Returns:
        TradingResult.
    """
    cfg = settings_analysis
    bet_df = df[signal].copy()

    if len(bet_df) == 0:
        return TradingResult(
            name=name,
            bet_type=bet_type,
            odds_zone=odds_zone,
            n_bets=0,
            n_hits=0,
            total_invested=0,
            total_returned=0,
            hit_rate=0.0,
            roi=0.0,
            roi_alpha085=0.0,
            roi_alpha090=0.0,
            avg_odds=0.0,
            max_drawdown=0.0,
            sharpe_ratio=0.0,
            p_value=1.0,
            edge_assessment="NO_EDGE",
        )

    # キャップ後オッズ
    capped_odds = cap_odds(bet_df["odds"])
    n_bets = len(bet_df)

    # 的中判定
    if bet_type == "win":
        is_hit = bet_df["post_final_position"] == 1
        payout_col = "win_payout"
    else:
        is_hit = bet_df["post_final_position"] <= 3
        payout_col = "place_payout"

    n_hits = int(is_hit.sum())
    hit_rate = n_hits / n_bets if n_bets > 0 else 0.0

    # 投資額
    total_invested = n_bets * cfg.base_bet_amount

    # 回収額(補正なし): 実際の払戻を使用
    actual_payout = bet_df[payout_col].values.astype(float)
    # 払戻が 0 でない行 = 的中行。100 円あたりの払戻額なので base_bet_amount / 100 を掛ける
    total_returned_raw = int(np.sum(actual_payout) * cfg.base_bet_amount / 100)

    # 回収額(キャップ + alpha): 単勝の場合、キャップ後オッズ x alpha x 100 で再計算
    if bet_type == "win":
        returned_alpha085 = int(np.sum(is_hit.values * capped_odds.values * cfg.alpha_strict * cfg.base_bet_amount))
        returned_alpha090 = int(np.sum(is_hit.values * capped_odds.values * cfg.alpha_standard * cfg.base_bet_amount))
    else:
        # 複勝は実際の払戻額にキャップ比率を適用
        odds_ratio = (capped_odds.values / bet_df["odds"].values.clip(min=0.01)).astype(float)
        returned_alpha085 = int(np.sum(actual_payout * odds_ratio * cfg.alpha_strict) * cfg.base_bet_amount / 100)
        returned_alpha090 = int(np.sum(actual_payout * odds_ratio * cfg.alpha_standard) * cfg.base_bet_amount / 100)

    # ROI
    roi = total_returned_raw / total_invested if total_invested > 0 else 0.0
    roi_085 = returned_alpha085 / total_invested if total_invested > 0 else 0.0
    roi_090 = returned_alpha090 / total_invested if total_invested > 0 else 0.0

    # Drawdown (alpha=0.85 ベースで計算)
    if bet_type == "win":
        per_bet_pnl = (is_hit.values * capped_odds.values * cfg.alpha_strict - 1.0) * cfg.base_bet_amount
    else:
        per_bet_pnl_raw = actual_payout * odds_ratio * cfg.alpha_strict * cfg.base_bet_amount / 100
        per_bet_pnl = per_bet_pnl_raw - cfg.base_bet_amount
    cumulative_pnl = pd.Series(per_bet_pnl, index=bet_df.index).cumsum()
    # 初期資金 = 総投資額(全額を最初に用意しているとみなす)
    max_dd = _calc_max_drawdown(cumulative_pnl, initial_capital=float(total_invested))

    # Sharpe (日次集計)
    bet_df_with_pnl = bet_df[["race_date"]].copy()
    bet_df_with_pnl["pnl"] = per_bet_pnl
    daily_pnl = bet_df_with_pnl.groupby("race_date")["pnl"].sum()
    sharpe = _calc_sharpe_ratio(daily_pnl)

    # p-value
    p_val = _calc_p_value(n_bets, n_hits, base_hit_prob)

    # エッジ判定
    edge = _assess_edge(roi_085, p_val, n_bets)

    avg_odds = float(capped_odds.mean())

    return TradingResult(
        name=name,
        bet_type=bet_type,
        odds_zone=odds_zone,
        n_bets=n_bets,
        n_hits=n_hits,
        total_invested=total_invested,
        total_returned=total_returned_raw,
        hit_rate=hit_rate,
        roi=roi,
        roi_alpha085=roi_085,
        roi_alpha090=roi_090,
        avg_odds=avg_odds,
        max_drawdown=max_dd,
        sharpe_ratio=sharpe,
        p_value=p_val,
        edge_assessment=edge,
    )


def evaluate_signal_all_zones(
    df: pd.DataFrame,
    signal: pd.Series,
    name: str,
    bet_type: str = "win",
    base_hit_prob: float = 0.10,
) -> list[TradingResult]:
    """全ゾーン(ALL + A/B/C)でシグナルを評価する.

    Args:
        df: バックテスト用 DataFrame.
        signal: 賭け対象を示す boolean Series.
        name: 戦略名.
        bet_type: "win"(単勝) or "place"(複勝).
        base_hit_prob: 二項検定の帰無仮説における的中率.

    Returns:
        TradingResult のリスト(ALL + 3 ゾーン = 4 件).
    """
    results: list[TradingResult] = []

    # ALL
    results.append(evaluate_signal(df, signal, name, bet_type, "ALL", base_hit_prob))

    # ゾーン別
    for zone_name, (lo, hi) in ODDS_ZONES.items():
        zone_mask = (df["odds"] >= lo) & (df["odds"] < hi)
        zone_signal = signal & zone_mask
        zone_prob = base_hit_prob
        # ゾーンに応じて帰無仮説の的中率を調整
        if zone_name == "A_1_5":
            zone_prob = 0.30  # 人気馬帯: 的中率が高い
        elif zone_name == "B_5_20":
            zone_prob = 0.10
        elif zone_name == "C_20_plus":
            zone_prob = 0.03
        results.append(evaluate_signal(df, zone_signal, name, bet_type, zone_name, zone_prob))

    return results
