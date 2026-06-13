"""指南書拡張指標: リスク・ローリング ROI・資金曲線・OOF ランキング指標."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, ndcg_score

from vanguard.analysis.auto_halt import rolling_drawdown, rolling_roi
from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.performance_dashboard_preset_backtest import _summarize_simulation_tickets
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions

INITIAL_CAPITAL_JPY = 100_000.0
ROLLING_ROI_WINDOWS: tuple[int, ...] = (20, 50, 100)
NDCG_K_VALUES: tuple[int, ...] = (3, 5)


def _race_level_returns(tickets: pd.DataFrame) -> pd.Series:
    """指南書 §5.4: レース単位リターン = レース収支 / レース購入額."""
    if tickets.empty or "race_id" not in tickets.columns:
        return pd.Series(dtype=float)
    stake_col = "bet_amount" if "bet_amount" in tickets.columns else None
    profit_col = "profit" if "profit" in tickets.columns else None
    if stake_col is None or profit_col is None:
        return pd.Series(dtype=float)
    per_race = tickets.groupby("race_id", observed=True)
    stakes = per_race[stake_col].sum()
    profits = per_race[profit_col].sum()
    valid = stakes > 0
    if not valid.any():
        return pd.Series(dtype=float)
    returns = (profits[valid] / stakes[valid]).astype(float)
    if "race_date" in tickets.columns:
        dates = tickets.groupby("race_id", observed=True)["race_date"].first()
        returns.index = pd.to_datetime(dates[valid].values)
        return returns.sort_index()
    return returns


def _bet_level_rois(tickets: pd.DataFrame) -> list[float]:
    if tickets.empty or "bet_amount" not in tickets.columns or "profit" not in tickets.columns:
        return []
    amounts = pd.to_numeric(tickets["bet_amount"], errors="coerce").fillna(0.0)
    profits = pd.to_numeric(tickets["profit"], errors="coerce").fillna(0.0)
    rois: list[float] = []
    for bet_amount, profit in zip(amounts, profits, strict=True):
        if float(bet_amount) <= 0.0:
            continue
        rois.append(max(0.0, (float(bet_amount) + float(profit)) / float(bet_amount)))
    return rois


def compute_sortino_ratio(returns: pd.Series, *, target: float = 0.0) -> float:
    """指南書 §5.4.6: Sortino Ratio."""
    if returns.empty:
        return 0.0
    arr = returns.astype(float).to_numpy()
    mean_ret = float(arr.mean())
    downside = arr[arr < target] - target
    if downside.size == 0:
        return 0.0
    downside_std = float(np.sqrt((downside**2).mean()))
    if downside_std <= 1e-12:
        return 0.0
    return mean_ret / downside_std


def compute_var_cvar(returns: pd.Series, *, alpha: float = 0.05) -> dict[str, float | None]:
    """指南書 §5.4.8: VaR / CVaR (レースリターンの下側)."""
    if returns.empty:
        return {"var_95_pct": None, "cvar_95_pct": None}
    arr = returns.astype(float).to_numpy()
    var_level = float(np.percentile(arr, alpha * 100.0))
    tail = arr[arr <= var_level]
    cvar = float(tail.mean()) if tail.size > 0 else var_level
    return {"var_95_pct": var_level * 100.0, "cvar_95_pct": cvar * 100.0}


def compute_calmar_ratio(*, total_profit: float, max_drawdown_ratio: float, initial_capital: float) -> float:
    """指南書 §5.4.7: 期間リターン / |最大DD|."""
    if initial_capital <= 0 or max_drawdown_ratio >= 0:
        return 0.0
    period_return = float(total_profit) / float(initial_capital)
    return period_return / abs(max_drawdown_ratio)


def compute_advanced_risk_metrics(
    tickets: pd.DataFrame,
    *,
    total_profit: int,
    max_drawdown_ratio: float,
    initial_capital: float = INITIAL_CAPITAL_JPY,
) -> dict[str, object]:
    """Sortino / Calmar / VaR / CVaR をまとめる."""
    race_returns = _race_level_returns(tickets)
    sortino = compute_sortino_ratio(race_returns)
    var_cvar = compute_var_cvar(race_returns)
    calmar = compute_calmar_ratio(
        total_profit=float(total_profit),
        max_drawdown_ratio=max_drawdown_ratio,
        initial_capital=initial_capital,
    )
    return {
        "available": not race_returns.empty,
        "n_races": len(race_returns),
        "sortino_ratio": sortino,
        "calmar_ratio": calmar,
        **var_cvar,
        "mean_race_return": float(race_returns.mean()) if not race_returns.empty else 0.0,
    }


def compute_rolling_roi_metrics(tickets: pd.DataFrame) -> dict[str, object]:
    """指南書: ローリング ROI (買い目・レース両方)."""
    bet_rois = _bet_level_rois(tickets)
    race_returns = _race_level_returns(tickets)
    race_roi_list = race_returns.tolist() if not race_returns.empty else []
    latest: dict[str, object] = {"available": bool(bet_rois or race_roi_list)}
    for window in ROLLING_ROI_WINDOWS:
        latest[f"bet_rolling_roi_{window}"] = rolling_roi(bet_rois, window=window)
        latest[f"race_rolling_roi_{window}"] = rolling_roi(race_roi_list, window=window)
        latest[f"bet_rolling_dd_{window}"] = None
        if len(bet_rois) >= 2:
            equity = [1.0]
            for roi in bet_rois:
                equity.append(equity[-1] * roi)
            latest[f"bet_rolling_dd_{window}"] = rolling_drawdown(equity, window=window)
    series: list[dict[str, object]] = []
    if len(race_roi_list) >= ROLLING_ROI_WINDOWS[0]:
        for end_idx in range(ROLLING_ROI_WINDOWS[0] - 1, len(race_roi_list)):
            window = 50 if len(race_roi_list) >= 50 else ROLLING_ROI_WINDOWS[0]
            start = max(0, end_idx - window + 1)
            chunk = race_roi_list[start : end_idx + 1]
            series.append(
                {
                    "end_index": end_idx,
                    "window": len(chunk),
                    "rolling_roi": float(sum(chunk) / len(chunk)),
                }
            )
    latest["race_rolling_series"] = series[-120:]
    return latest


def build_equity_curve_jpy(
    tickets: pd.DataFrame,
    *,
    initial_capital: float = INITIAL_CAPITAL_JPY,
) -> dict[str, object]:
    """日次損益から JPY 資金曲線を構築する."""
    if tickets.empty or "race_date" not in tickets.columns or "profit" not in tickets.columns:
        return {"available": False, "points": [], "final_equity_jpy": int(initial_capital)}
    dated = tickets.dropna(subset=["race_date"]).copy()
    if dated.empty:
        return {"available": False, "points": [], "final_equity_jpy": int(initial_capital)}
    daily = dated.groupby("race_date", observed=True)["profit"].sum().sort_index()
    points: list[dict[str, object]] = []
    running = float(initial_capital)
    for date_idx, profit in daily.items():
        running += float(profit)
        points.append(
            {
                "date": date_idx.date().isoformat() if hasattr(date_idx, "date") else str(date_idx)[:10],
                "equity_jpy": round(running),
                "daily_profit_jpy": int(profit),
            }
        )
    return {
        "available": True,
        "initial_capital_jpy": int(initial_capital),
        "final_equity_jpy": round(running),
        "points": points,
    }


def render_equity_curve_svg(
    points: list[dict[str, object]],
    *,
    width: int = 800,
    height: int = 220,
    padding: int = 24,
) -> str:
    """matplotlib なしで資金曲線 SVG を生成する."""
    if len(points) < 2:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
            f'<text x="12" y="24">データ不足</text></svg>'
        )
    values = [
        as_float(p.get("equity_jpy"))
        for p in points
        if isinstance(p, dict) and isinstance(p.get("equity_jpy"), (int, float))
    ]
    if len(values) < 2:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
            f'<text x="12" y="24">データ不足</text></svg>'
        )
    min_v = min(values)
    max_v = max(values)
    span = max(max_v - min_v, 1.0)
    inner_w = width - 2 * padding
    inner_h = height - 2 * padding
    coords: list[str] = []
    for idx, value in enumerate(values):
        x = padding + inner_w * idx / (len(values) - 1)
        y = padding + inner_h * (1.0 - (value - min_v) / span)
        coords.append(f"{x:.1f},{y:.1f}")
    polyline = " ".join(coords)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<rect width="100%" height="100%" fill="#fafafa"/>'
        f'<polyline fill="none" stroke="#2563eb" stroke-width="2" points="{polyline}"/>'
        f'<text x="{padding}" y="{height - 6}" font-size="11" fill="#444">'
        f"{int(min_v):,} — {int(max_v):,} 円</text></svg>"
    )


def render_equity_curve_png(
    points: list[dict[str, object]],
    *,
    output_path: Path,
    width: int = 800,
    height: int = 220,
) -> bool:
    """matplotlib で資金曲線 PNG を出力する (指南書 W5)."""
    if len(points) < 2:
        return False
    values = [
        as_float(p.get("equity_jpy"))
        for p in points
        if isinstance(p, dict) and isinstance(p.get("equity_jpy"), (int, float))
    ]
    if len(values) < 2:
        return False
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(width / 100.0, height / 100.0), dpi=100)
    ax.plot(values, color="#2563eb", linewidth=2.0)
    ax.set_ylabel("equity (JPY)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_path, format="png")
    plt.close(fig)
    return True


def summarize_skip_reason_roi(skipped_df: pd.DataFrame) -> list[dict[str, object]]:
    """指南書 §5.6.8: 見送り理由別仮想回収率."""
    if skipped_df.empty or "skip_reason" not in skipped_df.columns:
        return []
    rows: list[dict[str, object]] = []
    for reason, grp in skipped_df.groupby("skip_reason", observed=True):
        summary = _summarize_simulation_tickets(grp)
        rows.append(
            {
                "skip_reason": str(reason),
                "n_bets": int(summary["n_bets"]),
                "recovery_rate_pct": float(summary["roi"] * 100.0),
                "roi": float(summary["roi"]),
                "total_profit": int(summary["total_profit"]),
                "hit_rate": float(summary["hit_rate"]),
            }
        )
    rows.sort(key=lambda r: int(r.get("n_bets", 0)), reverse=True)
    return rows


def _safe_average_precision(y_true: pd.Series, y_score: pd.Series) -> float | None:
    if y_true.sum() == 0:
        return None
    try:
        return float(average_precision_score(y_true, y_score))
    except ValueError:
        return None


def _race_topk_rates(race_df: pd.DataFrame) -> dict[str, bool]:
    """レース内 Top1/2/3 勝率用の bool."""
    ranked = race_df.sort_values("pred_proba", ascending=False)
    wins = pd.to_numeric(ranked["target_win"], errors="coerce").fillna(0).astype(int)
    top1 = bool(wins.iloc[0] == 1) if len(wins) > 0 else False
    top2 = bool((wins.iloc[:2] == 1).any()) if len(wins) >= 2 else top1
    top3 = bool((wins.iloc[:3] == 1).any()) if len(wins) >= 3 else top2
    return {"top1": top1, "top2": top2, "top3": top3}


def _race_ndcg(race_df: pd.DataFrame, *, k: int) -> float | None:
    y_true = pd.to_numeric(race_df["target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
    y_score = pd.to_numeric(race_df["pred_proba"], errors="coerce").fillna(0.0).to_numpy()
    if y_true.sum() == 0 or len(y_true) < 2:
        return None
    try:
        return float(
            ndcg_score(
                np.asarray([y_true]),
                np.asarray([y_score]),
                k=min(k, len(y_true)),
            )
        )
    except ValueError:
        return None


def compute_oof_ranking_metrics(*, oof_paths: tuple[Path, ...]) -> dict[str, object]:
    """指南書 §5.5.3 / §5.5.8 / §5.5.9: PR-AUC, TopK, NDCG@K."""
    frames: list[pd.DataFrame] = []
    for path in oof_paths:
        if not path.is_file():
            continue
        df = _load_oof_predictions(path)
        if df.empty:
            continue
        tagged = df.copy()
        tagged["window"] = path.stem.replace("oof_predictions_", "")
        frames.append(tagged)
    if not frames:
        return {"available": False, "reason": "oof_empty"}

    oof = pd.concat(frames, ignore_index=True)
    y_all = pd.to_numeric(oof["target_win"], errors="coerce").fillna(0).astype(int)
    p_all = pd.to_numeric(oof["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    pr_auc = _safe_average_precision(y_all, p_all)

    top1_hits = 0
    top2_hits = 0
    top3_hits = 0
    ndcg3: list[float] = []
    ndcg5: list[float] = []
    n_races = 0
    for _race_id, race_df in oof.groupby("race_id", observed=True):
        if len(race_df) < 2:
            continue
        n_races += 1
        rates = _race_topk_rates(race_df)
        top1_hits += int(rates["top1"])
        top2_hits += int(rates["top2"])
        top3_hits += int(rates["top3"])
        n3 = _race_ndcg(race_df, k=3)
        n5 = _race_ndcg(race_df, k=5)
        if n3 is not None:
            ndcg3.append(n3)
        if n5 is not None:
            ndcg5.append(n5)

    return {
        "available": True,
        "n_rows": len(oof),
        "n_races_scored": n_races,
        "pr_auc_win": pr_auc,
        "top1_win_rate": float(top1_hits / n_races) if n_races > 0 else None,
        "top2_in_win_rate": float(top2_hits / n_races) if n_races > 0 else None,
        "top3_in_win_rate": float(top3_hits / n_races) if n_races > 0 else None,
        "ndcg_at_3_mean": float(sum(ndcg3) / len(ndcg3)) if ndcg3 else None,
        "ndcg_at_5_mean": float(sum(ndcg5) / len(ndcg5)) if ndcg5 else None,
        "note": "OOF 単勝モデル。購入戦略差は反映しない。",
    }
