"""フェーズ1: 予測固定ポートフォリオシミュレータ."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

BetType = Literal["win", "show", "wide"]
ALL_BET_TYPES: tuple[BetType, BetType, BetType] = ("win", "show", "wide")


class NoBetConfig(BaseModel):
    """No-Bet判定の閾値."""

    skip_if_odds_drop_gt: float = 0.15
    skip_if_volatility_gt: float = 0.25
    skip_if_feature_missing_rate_gt: float = 0.30
    min_race_ev: float = 0.0
    min_confidence_gap: float = 0.03


StakingMode = Literal["fixed", "fractional_kelly"]


class PortfolioParams(BaseModel):
    """ポートフォリオ探索パラメータ."""

    w_win: float = 0.5
    w_show: float = 0.3
    w_wide: float = 0.2
    ev_threshold_win: float = 0.0
    ev_threshold_show: float = 0.0
    ev_threshold_wide: float = 0.0
    min_odds_win: float = 1.1
    max_odds_win: float = 80.0
    min_odds_show: float = 1.1
    max_odds_show: float = 20.0
    min_odds_wide: float = 1.1
    max_odds_wide: float = 40.0
    fixed_bet_amount: int = 100
    max_bet_per_race: int = 2000
    max_bet_per_day: int = 30000
    max_tickets_per_race_per_type: int = 2
    odds_slippage_rate: float = 0.03
    high_odds_threshold: float = 20.0
    high_odds_decay: float = 0.6
    wide_pair_topk: int = 6
    wide_odds_multiplier: float = 0.6
    enable_domain_decay_odds5to10_pop4to6: bool = False
    domain_decay_odds5to10_pop4to6: float = 1.0
    no_bet: NoBetConfig = Field(default_factory=NoBetConfig)

    # --- Phase B: パラメトリック校正 ---
    show_prob_multiplier: float = 2.1
    show_prob_cap: float = 0.98
    show_odds_slope: float = 0.42
    show_odds_intercept: float = 0.70
    cooccurrence_top3: float = 1.10
    cooccurrence_mid: float = 0.95
    cooccurrence_low: float = 0.80

    # --- Phase B: 分数ケリー配分 ---
    staking_mode: StakingMode = "fixed"
    kelly_fraction: float = 0.25
    kelly_bankroll: int = 100_000
    kelly_max_bet_per_ticket: int = 1000


@dataclass(frozen=True)
class SimulationMetrics:
    """シミュレーション評価指標."""

    roi_slippage_3pct: float
    max_drawdown: float
    sharpe_ratio: float
    n_bets: int
    total_bet: int
    total_return: int
    total_profit: int
    skip_rate: float
    skipped_race_count: int
    n_races: int
    turnover: float


@dataclass(frozen=True)
class WindowSimulationResult:
    """単一窓シミュレーション結果."""

    window: str
    metrics: SimulationMetrics
    race_decision: pd.DataFrame
    tickets: pd.DataFrame
    daily_summary: pd.DataFrame


def _normalize_weights(params: PortfolioParams) -> dict[str, float]:
    raw = {"win": max(params.w_win, 0.0), "show": max(params.w_show, 0.0), "wide": max(params.w_wide, 0.0)}
    total = sum(raw.values())
    if total <= 0:
        return {"win": 1.0, "show": 0.0, "wide": 0.0}
    return {k: v / total for k, v in raw.items()}


def _cooccurrence_factor(pop_i: float, pop_j: float, params: PortfolioParams) -> float:
    p1 = int(max(1, min(pop_i, 18)))
    p2 = int(max(1, min(pop_j, 18)))
    bucket = max(p1, p2)
    if bucket <= 3:
        return params.cooccurrence_top3
    if bucket <= 8:
        return params.cooccurrence_mid
    return params.cooccurrence_low


def _compute_drawdown(daily_profit: pd.Series, *, initial_capital: float) -> float:
    if daily_profit.empty:
        return 0.0
    equity = initial_capital + daily_profit.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown_ratio = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown_ratio.min())


def _compute_sharpe_ratio(daily_profit: pd.Series, *, initial_capital: float) -> float:
    if daily_profit.empty:
        return 0.0
    denom = float(max(initial_capital, 1.0))
    daily_return = daily_profit.astype(float) / denom
    mean_ret = float(daily_return.mean())
    std_ret = float(daily_return.std(ddof=0))
    if std_ret <= 1e-12:
        return 0.0
    return mean_ret / std_ret * float(np.sqrt(365.0))


def _prepare_predictions(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    if "target_show" not in out.columns:
        out["target_show"] = (pd.to_numeric(out["post_final_position"], errors="coerce").fillna(999) <= 3).astype(int)
    required = [
        "race_id",
        "horse_number",
        "race_date",
        "pred_proba",
        "odds",
        "post_final_position",
        "target_win",
        "target_show",
    ]
    missing = [c for c in required if c not in out.columns]
    if missing:
        msg = f"予測CSVの必須列不足: {missing}"
        raise ValueError(msg)
    out["popularity"] = pd.to_numeric(out.get("popularity", 9.0), errors="coerce").fillna(9.0)
    out["odds"] = pd.to_numeric(out["odds"], errors="coerce").fillna(1.1).clip(lower=1.1)
    out["pred_proba"] = pd.to_numeric(out["pred_proba"], errors="coerce").fillna(0.0).clip(lower=0.0, upper=1.0)
    return out


def _build_single_candidates(race_df: pd.DataFrame, params: PortfolioParams, *, bet_type: BetType) -> pd.DataFrame:
    if bet_type not in {"win", "show"}:
        return pd.DataFrame()
    out = race_df[
        ["race_id", "race_date", "horse_number", "pred_proba", "odds", "popularity", "post_final_position"]
    ].copy()
    out["bet_type"] = bet_type
    out["ticket_key"] = out["horse_number"].astype(str)
    if bet_type == "win":
        out["p_hit"] = out["pred_proba"]
        out["odds_raw"] = out["odds"]
        out["ev_threshold"] = params.ev_threshold_win
        out = out[(out["odds_raw"] >= params.min_odds_win) & (out["odds_raw"] <= params.max_odds_win)]
        out["is_hit"] = (out["post_final_position"] == 1).astype(int)
    else:
        out["p_hit"] = (out["pred_proba"] * params.show_prob_multiplier).clip(upper=params.show_prob_cap)
        out["odds_raw"] = (out["odds"] * params.show_odds_slope + params.show_odds_intercept).clip(lower=1.1)
        out["ev_threshold"] = params.ev_threshold_show
        out = out[(out["odds_raw"] >= params.min_odds_show) & (out["odds_raw"] <= params.max_odds_show)]
        out["is_hit"] = (out["post_final_position"] <= 3).astype(int)

    out["odds_adj"] = out["odds_raw"] * (1.0 - params.odds_slippage_rate)
    out["ev_adj"] = out["p_hit"] * out["odds_adj"] - 1.0
    out = out[out["ev_adj"] >= out["ev_threshold"]].copy()
    return out


def _build_wide_candidates(race_df: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    base = race_df.sort_values("pred_proba", ascending=False).head(params.wide_pair_topk).copy()
    if len(base) < 2:
        return pd.DataFrame()
    rows: list[dict[str, object]] = []
    for i in range(len(base)):
        for j in range(i + 1, len(base)):
            r_i = base.iloc[i]
            r_j = base.iloc[j]
            pair = f"{int(r_i['horse_number'])}-{int(r_j['horse_number'])}"
            p_show_i = float(min(params.show_prob_cap, float(r_i["pred_proba"]) * params.show_prob_multiplier))
            p_show_j = float(min(params.show_prob_cap, float(r_j["pred_proba"]) * params.show_prob_multiplier))
            corr = _cooccurrence_factor(float(r_i["popularity"]), float(r_j["popularity"]), params)
            p_joint = min(0.999, p_show_i * p_show_j * corr)
            odds_lb = max(
                params.min_odds_wide,
                min(float(r_i["odds"]), float(r_j["odds"])) * params.wide_odds_multiplier,
            )
            odds_adj = odds_lb * (1.0 - params.odds_slippage_rate)
            ev_adj = p_joint * odds_adj - 1.0
            if odds_lb > params.max_odds_wide or ev_adj < params.ev_threshold_wide:
                continue
            rows.append(
                {
                    "race_id": r_i["race_id"],
                    "race_date": r_i["race_date"],
                    "bet_type": "wide",
                    "ticket_key": pair,
                    "horse_number": int(r_i["horse_number"]),
                    "horse_number_2": int(r_j["horse_number"]),
                    "p_hit": p_joint,
                    "odds_raw": odds_lb,
                    "odds_adj": odds_adj,
                    "ev_threshold": params.ev_threshold_wide,
                    "ev_adj": ev_adj,
                    "is_hit": int((int(r_i["post_final_position"]) <= 3) and (int(r_j["post_final_position"]) <= 3)),
                    "popularity": max(float(r_i["popularity"]), float(r_j["popularity"])),
                }
            )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def _race_no_bet_reasons(race_df: pd.DataFrame, race_candidates: pd.DataFrame, params: PortfolioParams) -> list[str]:
    reasons: list[str] = []
    max_ev = float(race_candidates["ev_adj"].max()) if not race_candidates.empty else -999.0
    if max_ev < params.no_bet.min_race_ev:
        reasons.append("min_race_ev")
    top = race_df.sort_values("pred_proba", ascending=False).head(2)
    if len(top) >= 2:
        gap = float(top.iloc[0]["pred_proba"] - top.iloc[1]["pred_proba"])
        if gap < params.no_bet.min_confidence_gap:
            reasons.append("min_confidence_gap")
    else:
        reasons.append("insufficient_runners")

    def _col_max(col_name: str) -> float:
        if col_name not in race_df.columns:
            return 0.0
        return float(pd.to_numeric(race_df[col_name], errors="coerce").fillna(0.0).max())

    # 以下3軸は列がある場合のみ評価する
    odds_drop_max = _col_max("odds_drop_rate")
    if "odds_drop_rate" in race_df.columns and odds_drop_max > params.no_bet.skip_if_odds_drop_gt:
        reasons.append("skip_if_odds_drop_gt")
    vol_max = _col_max("odds_volatility")
    if "odds_volatility" in race_df.columns and vol_max > params.no_bet.skip_if_volatility_gt:
        reasons.append("skip_if_volatility_gt")
    missing_rate_max = _col_max("feature_missing_rate")
    if "feature_missing_rate" in race_df.columns and missing_rate_max > params.no_bet.skip_if_feature_missing_rate_gt:
        reasons.append("skip_if_feature_missing_rate_gt")
    return reasons


def _format_no_bet_reason(
    *,
    reason_codes: list[str],
    bet_types: list[BetType] | None = None,
) -> str:
    normalized_reasons = sorted(set(reason_codes or ["no_candidate"]))
    target_types: list[BetType] = bet_types or list(ALL_BET_TYPES)
    tokens: list[str] = []
    for bet_type in target_types:
        for reason in normalized_reasons:
            tokens.append(f"{bet_type}:{reason}")
    return "|".join(tokens)


def _compute_kelly_bet_amount(p_hit: float, odds_adj: float, *, params: PortfolioParams) -> int:
    """分数 Kelly でベット額を算出する (100円単位丸め)."""
    b = odds_adj - 1.0
    if b <= 0:
        return 0
    f_star = (p_hit * b - (1.0 - p_hit)) / b
    f_exec = max(0.0, f_star) * params.kelly_fraction
    raw = params.kelly_bankroll * f_exec
    amount = int(raw // 100) * 100
    return min(max(amount, 0), params.kelly_max_bet_per_ticket)


def _select_tickets(race_candidates: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    if race_candidates.empty:
        return race_candidates
    weights = _normalize_weights(params)
    selected_chunks: list[pd.DataFrame] = []
    for bet_type, type_df in race_candidates.groupby("bet_type", sort=False):
        w = weights.get(str(bet_type), 0.0)
        type_cap = int(params.max_bet_per_race * w)
        if type_cap <= 0:
            continue
        type_df = type_df.sort_values("ev_adj", ascending=False).head(params.max_tickets_per_race_per_type).copy()

        if params.staking_mode == "fractional_kelly":
            type_df["bet_amount"] = type_df.apply(
                lambda row: _compute_kelly_bet_amount(float(row["p_hit"]), float(row["odds_adj"]), params=params),
                axis=1,
            )
        else:
            base_amount = min(params.fixed_bet_amount, type_cap)
            type_df["bet_amount"] = base_amount
            if str(bet_type) in {"win", "show", "wide"}:
                high_mask = type_df["odds_adj"] >= params.high_odds_threshold
                type_df.loc[high_mask, "bet_amount"] = (
                    type_df.loc[high_mask, "bet_amount"] * params.high_odds_decay
                ).astype(int)
                type_df["bet_amount"] = type_df["bet_amount"].clip(lower=0).astype(int)

                if (
                    params.enable_domain_decay_odds5to10_pop4to6
                    and 0.0 < params.domain_decay_odds5to10_pop4to6 < 1.0
                    and "odds" in type_df.columns
                    and "popularity" in type_df.columns
                ):
                    dom_mask = type_df["odds"].between(5.0, 10.0, inclusive="left") & type_df["popularity"].between(
                        4.0, 6.0, inclusive="both"
                    )
                    type_df.loc[dom_mask, "bet_amount"] = (
                        type_df.loc[dom_mask, "bet_amount"] * params.domain_decay_odds5to10_pop4to6
                    ).astype(int)
                    type_df["bet_amount"] = type_df["bet_amount"].clip(lower=0).astype(int)
        type_df = type_df[type_df["bet_amount"] > 0]
        if type_df.empty:
            continue
        total = int(type_df["bet_amount"].sum())
        if total > type_cap:
            scale = type_cap / max(total, 1)
            type_df["bet_amount"] = np.floor(type_df["bet_amount"] * scale).astype(int).clip(lower=0)
            type_df = type_df[type_df["bet_amount"] > 0]
        selected_chunks.append(type_df)

    if not selected_chunks:
        return race_candidates.iloc[0:0].copy()
    return pd.concat(selected_chunks, ignore_index=True)


def _settle_tickets(tickets: pd.DataFrame) -> pd.DataFrame:
    if tickets.empty:
        return tickets
    out = tickets.copy()
    out["payout"] = np.where(out["is_hit"] == 1, out["odds_adj"] * out["bet_amount"], 0.0)
    out["profit"] = out["payout"] - out["bet_amount"]
    return out


def simulate_window(window: str, predictions: pd.DataFrame, params: PortfolioParams) -> WindowSimulationResult:
    df = _prepare_predictions(predictions)
    day_used: dict[pd.Timestamp, int] = {}
    all_tickets: list[pd.DataFrame] = []
    decision_rows: list[dict[str, object]] = []
    n_races = 0

    for race_id, race_df in df.groupby("race_id", sort=False):
        n_races += 1
        race_date = pd.Timestamp(race_df["race_date"].iloc[0]).normalize()
        candidates = [
            _build_single_candidates(race_df, params, bet_type="win"),
            _build_single_candidates(race_df, params, bet_type="show"),
            _build_wide_candidates(race_df, params),
        ]
        race_candidates = (
            pd.concat([c for c in candidates if not c.empty], ignore_index=True)
            if any(not c.empty for c in candidates)
            else pd.DataFrame()
        )

        reasons = _race_no_bet_reasons(race_df, race_candidates, params)
        candidate_types = (
            sorted(set(str(x) for x in race_candidates["bet_type"].dropna().tolist()))
            if not race_candidates.empty and "bet_type" in race_candidates.columns
            else []
        )
        bet_types_for_reason: list[BetType] = [x for x in ALL_BET_TYPES if x in candidate_types] or list(ALL_BET_TYPES)
        if reasons or race_candidates.empty:
            decision_rows.append(
                {
                    "window": window,
                    "race_id": race_id,
                    "race_date": race_date.date().isoformat(),
                    "decision": "NO_BET",
                    "no_bet_reason": _format_no_bet_reason(
                        reason_codes=reasons,
                        bet_types=bet_types_for_reason,
                    ),
                }
            )
            continue

        selected = _select_tickets(race_candidates, params)
        if selected.empty:
            decision_rows.append(
                {
                    "window": window,
                    "race_id": race_id,
                    "race_date": race_date.date().isoformat(),
                    "decision": "NO_BET",
                    "no_bet_reason": _format_no_bet_reason(
                        reason_codes=["allocation_zero"],
                        bet_types=bet_types_for_reason,
                    ),
                }
            )
            continue

        day_total = int(day_used.get(race_date, 0))
        race_total = int(selected["bet_amount"].sum())
        if day_total + race_total > params.max_bet_per_day:
            decision_rows.append(
                {
                    "window": window,
                    "race_id": race_id,
                    "race_date": race_date.date().isoformat(),
                    "decision": "NO_BET",
                    "no_bet_reason": _format_no_bet_reason(
                        reason_codes=["max_bet_per_day"],
                        bet_types=bet_types_for_reason,
                    ),
                }
            )
            continue

        day_used[race_date] = day_total + race_total
        decision_rows.append(
            {
                "window": window,
                "race_id": race_id,
                "race_date": race_date.date().isoformat(),
                "decision": "BET",
                "no_bet_reason": "",
            }
        )
        all_tickets.append(selected)

    race_decision = pd.DataFrame(decision_rows)
    tickets = pd.concat(all_tickets, ignore_index=True) if all_tickets else pd.DataFrame()
    tickets = _settle_tickets(tickets)
    if not tickets.empty:
        tickets["window"] = window

    daily_summary = (
        tickets.groupby("race_date", as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            bet_amount_sum=("bet_amount", "sum"),
            payout_sum=("payout", "sum"),
            profit_sum=("profit", "sum"),
        )
        .sort_values("race_date")
        if not tickets.empty
        else pd.DataFrame(columns=["race_date", "n_bets", "bet_amount_sum", "payout_sum", "profit_sum"])
    )

    total_bet = int(tickets["bet_amount"].sum()) if not tickets.empty else 0
    total_return = int(tickets["payout"].sum()) if not tickets.empty else 0
    total_profit = total_return - total_bet
    roi = total_return / total_bet if total_bet > 0 else 0.0
    max_dd = (
        _compute_drawdown(daily_summary["profit_sum"], initial_capital=100_000.0) if not daily_summary.empty else 0.0
    )
    sharpe = (
        _compute_sharpe_ratio(daily_summary["profit_sum"], initial_capital=100_000.0)
        if not daily_summary.empty
        else 0.0
    )
    skipped = int((race_decision["decision"] == "NO_BET").sum()) if not race_decision.empty else 0
    skip_rate = skipped / n_races if n_races > 0 else 0.0
    turnover = total_bet / 100_000.0

    metrics = SimulationMetrics(
        roi_slippage_3pct=float(roi),
        max_drawdown=float(max_dd),
        sharpe_ratio=float(sharpe),
        n_bets=len(tickets),
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        skip_rate=float(skip_rate),
        skipped_race_count=skipped,
        n_races=n_races,
        turnover=float(turnover),
    )
    return WindowSimulationResult(
        window=window,
        metrics=metrics,
        race_decision=race_decision,
        tickets=tickets,
        daily_summary=daily_summary,
    )


def simulate_windows(window_to_path: dict[str, Path], params: PortfolioParams) -> list[WindowSimulationResult]:
    results: list[WindowSimulationResult] = []
    for window, path in window_to_path.items():
        pred_df = pd.read_csv(path)
        results.append(simulate_window(window, pred_df, params))
    return results


def save_results(results: list[WindowSimulationResult], params: PortfolioParams, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    all_metrics = []
    all_decisions = []
    all_tickets = []
    for r in results:
        all_metrics.append({"window": r.window, **asdict(r.metrics)})
        if not r.race_decision.empty:
            all_decisions.append(r.race_decision)
        if not r.tickets.empty:
            all_tickets.append(r.tickets)
        if not r.daily_summary.empty:
            r.daily_summary.to_csv(output_dir / f"daily_summary_{r.window}.csv", index=False)

    pd.DataFrame(all_metrics).to_csv(output_dir / "portfolio_metrics.csv", index=False)
    if all_decisions:
        pd.concat(all_decisions, ignore_index=True).to_csv(output_dir / "race_decision.csv", index=False)
    if all_tickets:
        pd.concat(all_tickets, ignore_index=True).to_csv(output_dir / "portfolio_bets.csv", index=False)

    reason_summary = (
        pd.concat(all_decisions, ignore_index=True)["no_bet_reason"]
        .replace("", np.nan)
        .dropna()
        .value_counts()
        .to_dict()
        if all_decisions
        else {}
    )
    meta = {
        "params": params.model_dump(),
        "skip_rate": float(np.mean([m["skip_rate"] for m in all_metrics])) if all_metrics else 0.0,
        "skip_by_reason": reason_summary,
        "skipped_race_count": int(sum(m["skipped_race_count"] for m in all_metrics)),
    }
    (output_dir / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def compute_metrics_by_bet_type(tickets: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    """券種別メトリクスを計算する."""
    if tickets.empty or "bet_type" not in tickets.columns:
        return {}
    result: dict[str, dict[str, float | int]] = {}
    for bet_type, group in tickets.groupby("bet_type"):
        n_bets = len(group)
        n_hits = int(group["is_hit"].sum()) if "is_hit" in group.columns else 0
        total_bet = int(group["bet_amount"].sum())
        total_return = int(group["payout"].sum())
        total_profit = total_return - total_bet
        result[str(bet_type)] = {
            "n_bets": n_bets,
            "n_hits": n_hits,
            "hit_rate": float(n_hits / n_bets) if n_bets > 0 else 0.0,
            "total_bet": total_bet,
            "total_return": total_return,
            "total_profit": total_profit,
            "roi": float(total_return / total_bet) if total_bet > 0 else 0.0,
        }
    return result


def load_params_from_toml(path: Path) -> PortfolioParams:
    """TOML 設定ファイルから PortfolioParams をロードする."""
    import tomllib

    with path.open("rb") as f:
        data = tomllib.load(f)
    return PortfolioParams(**data)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="予測固定ポートフォリオシミュレータ")
    parser.add_argument(
        "--input-2024",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
        help="2024-2025 OOF予測CSV",
    )
    parser.add_argument(
        "--input-2023",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
        help="2023-2024 OOF予測CSV",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/portfolio_opt/manual"), help="出力先")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    params = PortfolioParams()
    results = simulate_windows(
        {"2024_2025": args.input_2024, "2023_2024": args.input_2023},
        params=params,
    )
    save_results(results, params=params, output_dir=args.output_dir)
    logger.info("ポートフォリオシミュレーション完了", output=str(args.output_dir))


if __name__ == "__main__":
    main()
