"""Phase 2: 期待値(EV)ベースの賭け戦略モジュール.

モデルの予測確率とオッズから期待値を算出し、
EV > 0 の馬にのみ賭ける戦略を構築・評価する。

``compute_ev`` の ``analysis_alpha`` / ``ev_085`` は ``odds_slippage_alpha`` により
券種別 effective alpha (= 1 - スリッページ率) を用いる (``PortfolioParams`` 既定と整合)。
``bet_type`` 列が無い場合のみ ``settings_analysis.alpha_strict`` にフォールバックする。
本番 ``ev_adj`` は ``portfolio_simulator`` の ``odds_adj`` 経路であり、定義は一致するが
オッズキャップ・合成確率など前処理は異なりうる。
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import structlog
from scipy.stats import binomtest

from vanguard.analysis.backtest import ODDS_ZONES, cap_odds
from vanguard.analysis.odds_slippage_alpha import effective_alpha_series
from vanguard.config import settings_analysis

logger = structlog.get_logger()

# 事前フィルタなし (全行を母集団とする) を表す EV 閾値。``-1.0`` ではなく ``-inf`` を正とする。
EV_THRESHOLD_NO_FILTER: float = float("-inf")

# 分析用オッズキャップ (券種別)。本番 ``portfolio_simulator`` の max_odds_* とは別枠。
_ANALYSIS_ODDS_CAP_BY_BET_TYPE: dict[str, float] = {
    "win": 50.0,
    "show": 50.0,
    "wide": 50.0,
    "quinella": 50.0,
    "exacta": 50.0,
    "frame_quinella": 50.0,
    "trio": 500.0,
    "trifecta": 2000.0,
}


def _cap_odds_for_analysis(df: pd.DataFrame) -> pd.Series:
    """券種列があれば券種別キャップ、無ければ従来の単一キャップを使う."""
    if "bet_type" not in df.columns:
        return cap_odds(df["odds"])
    caps = df["bet_type"].map(lambda bt: _ANALYSIS_ODDS_CAP_BY_BET_TYPE.get(str(bt), settings_analysis.odds_cap))
    return df["odds"].combine(caps, lambda odds, cap: min(float(odds), float(cap)))


@dataclass
class EVStrategyResult:
    """EV 戦略の評価結果."""

    name: str
    bet_type: str
    odds_zone: str
    n_bets: int
    n_hits: int
    hit_rate: float
    roi_raw: float
    roi_alpha085: float
    roi_alpha090: float
    avg_odds: float
    avg_ev: float
    avg_pred_proba: float
    max_drawdown: float
    sharpe_ratio: float
    p_value: float
    edge_assessment: str


def compute_ev(
    predictions: pd.DataFrame,
    alpha: float = 0.85,
) -> pd.DataFrame:
    """各出走馬の期待値を算出する.

    EV = pred_proba * (capped_odds * alpha) - 1
    EV > 0 なら「モデルが市場より高い確率を推定」 = 正の期待値。

    Args:
        predictions: run_walk_forward() の predictions(pred_proba 付き)。
        alpha: オッズ係数。

    Returns:
        EV カラムが追加された DataFrame。
    """
    out = predictions.copy()
    capped = _cap_odds_for_analysis(out)
    out["capped_odds"] = capped
    alpha_row = effective_alpha_series(out, fallback_alpha=settings_analysis.alpha_strict)
    out["analysis_alpha"] = alpha_row
    out["ev_085"] = out["pred_proba"] * (capped * alpha_row) - 1
    out["ev_090"] = out["pred_proba"] * (capped * settings_analysis.alpha_standard) - 1
    out["ev_raw"] = out["pred_proba"] * capped - 1

    # オッズ暗示確率
    out["implied_proba"] = 1.0 / out["odds"]

    # モデル優位度 = pred_proba - implied_proba
    out["model_edge"] = out["pred_proba"] - out["implied_proba"]

    return out


def evaluate_ev_strategy(
    ev_df: pd.DataFrame,
    ev_threshold: float = 0.0,
    bet_type: str = "win",
    odds_zone: str = "ALL",
    name: str = "EV>0",
) -> EVStrategyResult:
    """EV 閾値以上の馬に賭ける戦略を評価する.

    Args:
        ev_df: compute_ev() の出力。
        ev_threshold: 賭ける最低 EV。
        bet_type: "win" or "place"。
        odds_zone: "ALL", "A_1_5", "B_5_20", "C_20_plus"。
        name: 戦略名。

    Returns:
        EVStrategyResult。
    """
    cfg = settings_analysis
    df = ev_df.copy()

    # ゾーンフィルタ
    if odds_zone != "ALL" and odds_zone in ODDS_ZONES:
        lo, hi = ODDS_ZONES[odds_zone]
        df = df[(df["odds"] >= lo) & (df["odds"] < hi)]

    # EV フィルタ
    df = df[df["ev_085"] >= ev_threshold]

    n_bets = len(df)
    if n_bets == 0:
        return EVStrategyResult(
            name=name,
            bet_type=bet_type,
            odds_zone=odds_zone,
            n_bets=0,
            n_hits=0,
            hit_rate=0,
            roi_raw=0,
            roi_alpha085=0,
            roi_alpha090=0,
            avg_odds=0,
            avg_ev=0,
            avg_pred_proba=0,
            max_drawdown=0,
            sharpe_ratio=0,
            p_value=1.0,
            edge_assessment="NO_EDGE",
        )

    capped = df["capped_odds"].values
    if "analysis_alpha" in df.columns:
        alpha_vals = df["analysis_alpha"].astype(float).values
    else:
        alpha_vals = np.full(n_bets, cfg.alpha_strict, dtype=float)
    is_hit = (df["post_final_position"] == 1).values if bet_type == "win" else (df["post_final_position"] <= 3).values
    n_hits = int(is_hit.sum())
    hit_rate = n_hits / n_bets

    # ROI 計算
    if bet_type == "win":
        roi_raw = float(np.sum(is_hit * capped)) / n_bets
        roi_085 = float(np.sum(is_hit * capped * alpha_vals)) / n_bets
        roi_090 = float(np.sum(is_hit * capped * cfg.alpha_standard)) / n_bets
    else:
        roi_raw = df["place_payout"].sum() / (n_bets * 100) if n_bets > 0 else 0
        roi_085 = roi_raw * float(np.mean(alpha_vals))
        roi_090 = roi_raw * cfg.alpha_standard

    avg_odds = float(df["odds"].mean())
    avg_ev = float(df["ev_085"].mean())
    avg_pred = float(df["pred_proba"].mean())

    # Max Drawdown
    pnl = np.where(is_hit, capped * alpha_vals - 1, -1.0)
    cumsum = np.cumsum(pnl)
    initial_capital = n_bets
    equity = initial_capital + cumsum
    peak = np.maximum.accumulate(equity)
    drawdown = (peak - equity) / np.where(peak > 0, peak, 1.0)
    max_dd = float(np.max(drawdown)) if len(drawdown) > 0 else 0

    # Sharpe Ratio
    sharpe = float(np.mean(pnl) / np.std(pnl) * np.sqrt(len(pnl))) if len(pnl) > 1 and np.std(pnl) > 0 else 0.0

    # p 値(二項検定: 的中率がランダム以上か)
    base_prob = 1.0 / avg_odds if avg_odds > 0 else 0.1
    p_val = binomtest(n_hits, n_bets, base_prob, alternative="greater").pvalue if n_bets > 0 and n_hits > 0 else 1.0

    # エッジ判定
    if roi_085 > 1.0 and p_val < cfg.p_value_threshold and n_bets >= cfg.min_bets_for_edge:
        edge = "EDGE"
    elif roi_085 > 1.0 and n_bets >= cfg.min_bets_for_edge:
        edge = "MARGINAL"
    else:
        edge = "NO_EDGE"

    return EVStrategyResult(
        name=name,
        bet_type=bet_type,
        odds_zone=odds_zone,
        n_bets=n_bets,
        n_hits=n_hits,
        hit_rate=hit_rate,
        roi_raw=roi_raw,
        roi_alpha085=roi_085,
        roi_alpha090=roi_090,
        avg_odds=avg_odds,
        avg_ev=avg_ev,
        avg_pred_proba=avg_pred,
        max_drawdown=max_dd,
        sharpe_ratio=sharpe,
        p_value=p_val,
        edge_assessment=edge,
    )


def run_ev_strategies(
    ev_df: pd.DataFrame,
    bet_type: str = "win",
) -> list[EVStrategyResult]:
    """複数の EV 閾値 x ゾーンで戦略を評価する.

    Args:
        ev_df: compute_ev() の出力。
        bet_type: "win" or "place"。

    Returns:
        全戦略の EVStrategyResult リスト。
    """
    results: list[EVStrategyResult] = []

    ev_thresholds = [
        ("EV>0(全量)", 0.0),
        ("EV>0.1(厳選)", 0.1),
        ("EV>0.2(超厳選)", 0.2),
        ("top5%確率", -999.0),  # 別処理
    ]

    zones = ["ALL", "A_1_5", "B_5_20", "C_20_plus"]

    for name, threshold in ev_thresholds:
        if threshold == -999.0:
            # レース内で予測確率 TOP5% の馬
            continue

        for zone in zones:
            r = evaluate_ev_strategy(ev_df, threshold, bet_type, zone, name)
            results.append(r)

    # TOP 予測確率: レース内で pred_proba が最高の馬に賭ける
    top_per_race = ev_df.loc[ev_df.groupby("race_id")["pred_proba"].idxmax()]
    for zone in zones:
        r = evaluate_ev_strategy(top_per_race, EV_THRESHOLD_NO_FILTER, bet_type, zone, "レース内TOP確率")
        results.append(r)

    # B ゾーン特化: レース内 TOP 確率 かつ odds 5-20 倍 かつ EV>0
    b_zone_top = top_per_race[
        (top_per_race["odds"] >= 5.0) & (top_per_race["odds"] < 20.0) & (top_per_race["ev_085"] > 0)
    ]
    if len(b_zone_top) > 0:
        r = evaluate_ev_strategy(b_zone_top, EV_THRESHOLD_NO_FILTER, bet_type, "B_5_20", "B特化TOP+EV>0")
        results.append(r)

    # B ゾーン特化: レース内 TOP 2 かつ odds 5-20 倍
    top2_idx = ev_df.groupby("race_id")["pred_proba"].nlargest(2).index.get_level_values(1)
    top2_per_race = ev_df.loc[top2_idx]
    b_zone_top2 = top2_per_race[
        (top2_per_race["odds"] >= 5.0) & (top2_per_race["odds"] < 20.0) & (top2_per_race["ev_085"] > 0)
    ]
    if len(b_zone_top2) > 0:
        r = evaluate_ev_strategy(b_zone_top2, EV_THRESHOLD_NO_FILTER, bet_type, "B_5_20", "B特化TOP2+EV>0")
        results.append(r)

    # 残差シグナル戦略: model_edge (pred_proba - 1/odds) が大きい馬に賭ける
    if "model_edge" in ev_df.columns:
        for edge_threshold, label in [
            (0.03, "残差>3%"),
            (0.05, "残差>5%"),
            (0.08, "残差>8%"),
        ]:
            edge_df = ev_df[ev_df["model_edge"] >= edge_threshold]
            for zone in zones:
                r = evaluate_ev_strategy(edge_df, EV_THRESHOLD_NO_FILTER, bet_type, zone, label)
                results.append(r)

        # 残差 TOP: レース内で model_edge が最大の馬
        edge_top = ev_df.loc[ev_df.groupby("race_id")["model_edge"].idxmax()]
        for zone in zones:
            r = evaluate_ev_strategy(edge_top, EV_THRESHOLD_NO_FILTER, bet_type, zone, "残差TOP")
            results.append(r)

        # 残差 TOP + B ゾーン + EV > 0
        edge_top_b = edge_top[(edge_top["odds"] >= 5.0) & (edge_top["odds"] < 20.0) & (edge_top["ev_085"] > 0)]
        if len(edge_top_b) > 0:
            r = evaluate_ev_strategy(edge_top_b, EV_THRESHOLD_NO_FILTER, bet_type, "B_5_20", "残差TOP+B+EV>0")
            results.append(r)

    return results
