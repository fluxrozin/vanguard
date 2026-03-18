"""Phase 2: 期待値(EV)ベースの賭け戦略モジュール.

モデルの予測確率とオッズから期待値を算出し、
EV > 0 の馬にのみ賭ける戦略を構築・評価する。
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import structlog
from scipy.stats import binomtest

from vanguard.analysis.backtest import ODDS_ZONES, cap_odds
from vanguard.config import settings_analysis

logger = structlog.get_logger()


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
    capped = cap_odds(out["odds"])
    out["capped_odds"] = capped
    out["ev_085"] = out["pred_proba"] * (capped * settings_analysis.alpha_strict) - 1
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
    is_hit = (df["post_final_position"] == 1).values if bet_type == "win" else (df["post_final_position"] <= 3).values
    n_hits = int(is_hit.sum())
    hit_rate = n_hits / n_bets

    # ROI 計算
    if bet_type == "win":
        roi_raw = float(np.sum(is_hit * capped)) / n_bets
        roi_085 = float(np.sum(is_hit * capped * cfg.alpha_strict)) / n_bets
        roi_090 = float(np.sum(is_hit * capped * cfg.alpha_standard)) / n_bets
    else:
        roi_raw = df["place_payout"].sum() / (n_bets * 100) if n_bets > 0 else 0
        roi_085 = roi_raw * cfg.alpha_strict
        roi_090 = roi_raw * cfg.alpha_standard

    avg_odds = float(df["odds"].mean())
    avg_ev = float(df["ev_085"].mean())
    avg_pred = float(df["pred_proba"].mean())

    # Max Drawdown
    pnl = np.where(is_hit, capped * cfg.alpha_strict - 1, -1.0)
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
        r = evaluate_ev_strategy(top_per_race, -1.0, bet_type, zone, "レース内TOP確率")
        results.append(r)

    # B ゾーン特化: レース内 TOP 確率 かつ odds 5-20 倍 かつ EV>0
    b_zone_top = top_per_race[
        (top_per_race["odds"] >= 5.0) & (top_per_race["odds"] < 20.0) & (top_per_race["ev_085"] > 0)
    ]
    if len(b_zone_top) > 0:
        r = evaluate_ev_strategy(b_zone_top, -1.0, bet_type, "B_5_20", "B特化TOP+EV>0")
        results.append(r)

    # B ゾーン特化: レース内 TOP 2 かつ odds 5-20 倍
    top2_idx = ev_df.groupby("race_id")["pred_proba"].nlargest(2).index.get_level_values(1)
    top2_per_race = ev_df.loc[top2_idx]
    b_zone_top2 = top2_per_race[
        (top2_per_race["odds"] >= 5.0) & (top2_per_race["odds"] < 20.0) & (top2_per_race["ev_085"] > 0)
    ]
    if len(b_zone_top2) > 0:
        r = evaluate_ev_strategy(b_zone_top2, -1.0, bet_type, "B_5_20", "B特化TOP2+EV>0")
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
                r = evaluate_ev_strategy(edge_df, -1.0, bet_type, zone, label)
                results.append(r)

        # 残差 TOP: レース内で model_edge が最大の馬
        edge_top = ev_df.loc[ev_df.groupby("race_id")["model_edge"].idxmax()]
        for zone in zones:
            r = evaluate_ev_strategy(edge_top, -1.0, bet_type, zone, "残差TOP")
            results.append(r)

        # 残差 TOP + B ゾーン + EV > 0
        edge_top_b = edge_top[(edge_top["odds"] >= 5.0) & (edge_top["odds"] < 20.0) & (edge_top["ev_085"] > 0)]
        if len(edge_top_b) > 0:
            r = evaluate_ev_strategy(edge_top_b, -1.0, bet_type, "B_5_20", "残差TOP+B+EV>0")
            results.append(r)

    return results
