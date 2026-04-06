"""T-60/T-30 二段運用の統合シミュレータ."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.pandas_datetime import as_normalized_timestamp

logger = structlog.get_logger()

DedupeMode = Literal["skip", "prefer_t30", "allow_both"]
StopScope = Literal["global", "t60_only", "t30_only"]


@dataclass(frozen=True)
class CombinedMetrics:
    n_bets: int
    n_hits: int
    hit_rate: float
    total_bet: int
    total_return: int
    total_profit: int
    roi: float
    max_drawdown: float
    sharpe_ratio: float
    deduped_count: int
    blocked_by_global_stop: int


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="T-60/T-30 二段運用の統合シミュレーション")
    parser.add_argument("--t60-bets-path", required=True, help="T-60 の bets_detail.csv")
    parser.add_argument("--t30-bets-path", required=True, help="T-30 の bets_detail.csv")
    parser.add_argument("--t60-run-meta-path", required=True, help="T-60 の run_meta.json")
    parser.add_argument("--t30-run-meta-path", required=True, help="T-30 の run_meta.json")
    parser.add_argument("--output-dir", required=True, help="出力ディレクトリ")
    parser.add_argument(
        "--dedupe-mode",
        default="skip",
        choices=["skip", "prefer_t30", "allow_both"],
        help="同一馬券キー重複時の扱い",
    )
    parser.add_argument(
        "--global-daily-stop-loss-rate",
        type=float,
        default=-0.03,
        help="日次損失率のグローバル停止閾値",
    )
    parser.add_argument(
        "--global-daily-stop-consecutive-losses",
        type=int,
        default=6,
        help="連敗数のグローバル停止閾値",
    )
    parser.add_argument(
        "--stop-scope",
        default="global",
        choices=["global", "t60_only", "t30_only"],
        help="停止ルールを適用するレーン範囲",
    )
    return parser.parse_args()


def _to_stop_scope(value: str) -> StopScope:
    normalized = value.strip().lower()
    if normalized in {"global", "t60_only", "t30_only"}:
        return cast(StopScope, normalized)
    msg = f"不正な stop_scope: {value}"
    raise ValueError(msg)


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


def _load_bets(path: Path, *, lane: str) -> pd.DataFrame:
    df = pd.read_csv(path).copy()
    required = {"race_id", "horse_number", "race_date", "bet_amount", "payout", "profit", "is_hit"}
    missing = sorted(required - set(df.columns))
    if missing:
        msg = f"{lane} bets に必須列が不足: {missing}"
        raise ValueError(msg)
    out = df.copy()
    out["lane"] = lane
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["horse_number"]).copy()
    out["horse_number"] = out["horse_number"].astype(int)
    out["race_date"] = pd.to_datetime(out["race_date"], errors="coerce").dt.normalize()
    out = out.dropna(subset=["race_date"]).copy()
    out["bet_amount"] = pd.to_numeric(out["bet_amount"], errors="coerce").fillna(0).astype(int)
    out["payout"] = pd.to_numeric(out["payout"], errors="coerce").fillna(0.0)
    out["profit"] = pd.to_numeric(out["profit"], errors="coerce").fillna(0.0)
    out["is_hit"] = pd.to_numeric(out["is_hit"], errors="coerce").fillna(0).astype(int)
    out["ticket_key"] = out["race_id"] + ":" + out["horse_number"].astype(str)
    return out


def _apply_dedupe(df: pd.DataFrame, *, mode: DedupeMode) -> tuple[pd.DataFrame, int]:
    if mode == "allow_both":
        return df.copy(), 0
    if mode == "skip":
        before = len(df)
        kept = df.drop_duplicates(subset=["ticket_key"], keep="first").copy()
        return kept, before - len(kept)
    # prefer_t30
    # T-30 を優先するため、lane順を先に並べ替えてから重複排除する。
    pref = df.copy()
    pref["lane_pref"] = np.where(pref["lane"] == "t30", 0, 1)
    pref = pref.sort_values(["race_date", "lane_pref", "race_id"]).drop(columns=["lane_pref"])
    before = len(pref)
    kept = pref.drop_duplicates(subset=["ticket_key"], keep="first").copy()
    return kept, before - len(kept)


def _apply_global_stop(
    bets: pd.DataFrame,
    *,
    daily_stop_loss_rate: float,
    daily_stop_consecutive_losses: int,
    stop_scope: StopScope,
) -> tuple[pd.DataFrame, int]:
    if bets.empty:
        return bets, 0
    ordered = bets.sort_values(["race_date", "lane_order", "race_id", "horse_number"]).copy()
    kept_rows: list[pd.Series] = []
    blocked = 0
    current_date: pd.Timestamp | None = None
    day_bet = 0.0
    day_profit = 0.0
    loss_streak = 0
    global_halted = False
    t60_halted = False
    t30_halted = False

    for _, bet in ordered.iterrows():
        race_day = as_normalized_timestamp(bet["race_date"])
        if current_date is None or race_day != current_date:
            current_date = race_day
            day_bet = 0.0
            day_profit = 0.0
            loss_streak = 0
            global_halted = False
            t60_halted = False
            t30_halted = False

        lane = str(bet["lane"])
        if stop_scope == "global" and global_halted:
            blocked += 1
            continue
        if stop_scope == "t60_only" and lane == "t60" and t60_halted:
            blocked += 1
            continue
        if stop_scope == "t30_only" and lane == "t30" and t30_halted:
            blocked += 1
            continue

        kept_rows.append(bet)

        should_track = stop_scope == "global"
        if stop_scope == "t60_only":
            should_track = lane == "t60"
        if stop_scope == "t30_only":
            should_track = lane == "t30"
        if not should_track:
            continue

        day_bet += float(bet["bet_amount"])
        day_profit += float(bet["profit"])
        if float(bet["profit"]) < 0.0:
            loss_streak += 1
        else:
            loss_streak = 0
        triggered = day_bet > 0.0 and (day_profit / day_bet) <= daily_stop_loss_rate
        triggered = triggered or (loss_streak >= daily_stop_consecutive_losses)
        if triggered:
            if stop_scope == "global":
                global_halted = True
            elif stop_scope == "t60_only":
                t60_halted = True
            else:
                t30_halted = True

    out = pd.DataFrame(kept_rows).reset_index(drop=True) if kept_rows else ordered.iloc[0:0].copy()
    return out, blocked


def _to_metrics(df: pd.DataFrame, *, deduped_count: int, blocked_by_global_stop: int) -> CombinedMetrics:
    total_bet = int(df["bet_amount"].sum()) if not df.empty else 0
    total_return = int(df["payout"].sum()) if not df.empty else 0
    total_profit = total_return - total_bet
    n_bets = len(df)
    n_hits = int(df["is_hit"].sum()) if not df.empty else 0
    hit_rate = n_hits / n_bets if n_bets > 0 else 0.0
    roi = total_return / total_bet if total_bet > 0 else 0.0
    daily = (
        df.groupby("race_date", as_index=False).agg(profit_sum=("profit", "sum")).sort_values("race_date")
        if not df.empty
        else pd.DataFrame(columns=["race_date", "profit_sum"])
    )
    max_dd = _compute_drawdown(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    sharpe = _compute_sharpe_ratio(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    return CombinedMetrics(
        n_bets=n_bets,
        n_hits=n_hits,
        hit_rate=float(hit_rate),
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        roi=float(roi),
        max_drawdown=float(max_dd),
        sharpe_ratio=float(sharpe),
        deduped_count=deduped_count,
        blocked_by_global_stop=blocked_by_global_stop,
    )


def run(args: argparse.Namespace) -> Path:
    t60_bets = _load_bets(Path(args.t60_bets_path), lane="t60")
    t30_bets = _load_bets(Path(args.t30_bets_path), lane="t30")
    t60_meta = json.loads(Path(args.t60_run_meta_path).read_text(encoding="utf-8"))
    t30_meta = json.loads(Path(args.t30_run_meta_path).read_text(encoding="utf-8"))

    combined = pd.concat([t60_bets, t30_bets], ignore_index=True)
    combined["lane_order"] = np.where(combined["lane"] == "t60", 0, 1)
    combined = combined.sort_values(["race_date", "lane_order", "race_id"]).reset_index(drop=True)

    deduped, deduped_count = _apply_dedupe(combined, mode=args.dedupe_mode)
    executed, blocked_count = _apply_global_stop(
        deduped,
        daily_stop_loss_rate=float(args.global_daily_stop_loss_rate),
        daily_stop_consecutive_losses=int(args.global_daily_stop_consecutive_losses),
        stop_scope=_to_stop_scope(str(args.stop_scope)),
    )
    metrics = _to_metrics(executed, deduped_count=deduped_count, blocked_by_global_stop=blocked_count)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    executed.to_csv(output_dir / "combined_bets_executed.csv", index=False)
    deduped.to_csv(output_dir / "combined_bets_deduped.csv", index=False)

    run_meta = {
        "generated_at": datetime.now().isoformat(),
        "inputs": {
            "t60_bets_path": args.t60_bets_path,
            "t30_bets_path": args.t30_bets_path,
            "t60_run_meta_path": args.t60_run_meta_path,
            "t30_run_meta_path": args.t30_run_meta_path,
        },
        "settings": {
            "dedupe_mode": args.dedupe_mode,
            "global_daily_stop_loss_rate": args.global_daily_stop_loss_rate,
            "global_daily_stop_consecutive_losses": args.global_daily_stop_consecutive_losses,
            "stop_scope": args.stop_scope,
        },
        "lane_single": {
            "t60_best_scenario": t60_meta.get("best_scenario", {}),
            "t30_best_scenario": t30_meta.get("best_scenario", {}),
        },
        "combined_metrics": asdict(metrics),
    }
    (output_dir / "run_meta.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    report_lines = [
        "# T-60/T-30 統合シミュレーション",
        "",
        "## Inputs",
        "",
        f"- t60: `{args.t60_bets_path}`",
        f"- t30: `{args.t30_bets_path}`",
        f"- dedupe_mode: `{args.dedupe_mode}`",
        "",
        "## Combined Metrics",
        "",
        f"- n_bets: `{metrics.n_bets}`",
        f"- roi: `{metrics.roi:.6f}`",
        f"- max_drawdown: `{metrics.max_drawdown:.6f}`",
        f"- sharpe_ratio: `{metrics.sharpe_ratio:.6f}`",
        f"- deduped_count: `{metrics.deduped_count}`",
        f"- blocked_by_global_stop: `{metrics.blocked_by_global_stop}`",
    ]
    (output_dir / "report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    logger.info("二段運用統合シミュレーション完了", output_dir=str(output_dir), n_bets=metrics.n_bets, roi=metrics.roi)
    return output_dir


def main() -> None:
    args = _parse_args()
    run(args)


if __name__ == "__main__":
    main()
