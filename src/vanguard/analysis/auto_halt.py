"""連敗停止 auto-halt トリガ (Doctrine Vol.IV §01 / Plan §5.7)."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from typing import Literal

import structlog

from vanguard.analysis.portfolio_simulator import PortfolioParams

logger = structlog.get_logger()

AutoHaltStatus = Literal["active", "warn", "halt"]
AutoHaltAction = Literal["halt_until_manual_review", "warn"]


@dataclass(frozen=True)
class AutoHaltTriggerSpec:
    """auto-halt トリガ定義."""

    name: str
    condition: str
    action: AutoHaltAction


AUTO_HALT_TRIGGERS: tuple[AutoHaltTriggerSpec, ...] = (
    AutoHaltTriggerSpec(
        name="consecutive_losses_20",
        condition="consecutive_losses >= 20",
        action="halt_until_manual_review",
    ),
    AutoHaltTriggerSpec(
        name="rolling_50_roi_below_0_85",
        condition="rolling_roi(window=50) < 0.85",
        action="halt_until_manual_review",
    ),
    AutoHaltTriggerSpec(
        name="rolling_100_drawdown_25pct",
        condition="rolling_drawdown(window=100) < -0.25",
        action="halt_until_manual_review",
    ),
    AutoHaltTriggerSpec(
        name="weekly_roi_below_0_7",
        condition="weekly_roi < 0.7",
        action="warn",
    ),
)

_HALT_TRIGGER_NAMES: frozenset[str] = frozenset(
    t.name for t in AUTO_HALT_TRIGGERS if t.action == "halt_until_manual_review"
)
_WARN_TRIGGER_NAMES: frozenset[str] = frozenset(t.name for t in AUTO_HALT_TRIGGERS if t.action == "warn")


@dataclass
class AutoHaltHistory:
    """auto_halt_check 用のベット履歴."""

    bet_wins: list[bool] = field(default_factory=list)
    bet_rois: list[float] = field(default_factory=list)
    weekly_roi: float | None = None
    equity_curve: list[float] = field(default_factory=list)


@dataclass(frozen=True)
class AutoHaltCheckResult:
    """auto-halt 判定結果."""

    status: AutoHaltStatus
    triggered: tuple[str, ...]
    should_halt: bool


def count_consecutive_losses(bet_wins: list[bool]) -> int:
    """末尾から連続不的中数を数える."""
    streak = 0
    for won in reversed(bet_wins):
        if won:
            break
        streak += 1
    return streak


def rolling_roi(bet_rois: list[float], *, window: int) -> float | None:
    """直近 window 件の per-bet ROI 平均を返す."""
    if len(bet_rois) < window:
        return None
    recent = bet_rois[-window:]
    return sum(recent) / len(recent)


def rolling_drawdown(equity_curve: list[float], *, window: int) -> float | None:
    """直近 window 点の最大ドローダウン (負値) を返す."""
    if len(equity_curve) < 2:
        return None
    recent = equity_curve[-window:] if len(equity_curve) >= window else equity_curve
    peak = recent[0]
    max_dd = 0.0
    for equity in recent:
        peak = max(peak, equity)
        dd = (equity - peak) / peak if peak > 0 else 0.0
        max_dd = min(max_dd, dd)
    return max_dd


def auto_halt_check(history: AutoHaltHistory) -> AutoHaltCheckResult:
    """4 トリガを評価し、active / warn / halt を返す."""
    triggered: list[str] = []

    if count_consecutive_losses(history.bet_wins) >= 20:
        triggered.append("consecutive_losses_20")

    roi_50 = rolling_roi(history.bet_rois, window=50)
    if roi_50 is not None and roi_50 < 0.85:
        triggered.append("rolling_50_roi_below_0_85")

    dd_100 = rolling_drawdown(history.equity_curve, window=100)
    if dd_100 is not None and dd_100 < -0.25:
        triggered.append("rolling_100_drawdown_25pct")

    if history.weekly_roi is not None and history.weekly_roi < 0.7:
        triggered.append("weekly_roi_below_0_7")

    halt_names = tuple(name for name in triggered if name in _HALT_TRIGGER_NAMES)
    warn_names = tuple(name for name in triggered if name in _WARN_TRIGGER_NAMES)

    if halt_names:
        return AutoHaltCheckResult(status="halt", triggered=tuple(triggered), should_halt=True)
    if warn_names:
        return AutoHaltCheckResult(status="warn", triggered=tuple(triggered), should_halt=False)
    return AutoHaltCheckResult(status="active", triggered=tuple(triggered), should_halt=False)


def resolve_staking_mode_with_auto_halt(
    params: PortfolioParams,
    history: AutoHaltHistory,
) -> tuple[PortfolioParams, AutoHaltCheckResult]:
    """auto-halt 判定に応じて staking_mode を上書きする."""
    result = auto_halt_check(history)
    if result.should_halt:
        logger.warning("auto_halt_triggered", triggers=list(result.triggered))
        return params.model_copy(update={"staking_mode": "halt"}), result
    if result.status == "warn":
        logger.warning("auto_halt_warn", triggers=list(result.triggered))
    return params, result


def _simulate_synthetic(*, window_weeks: int) -> AutoHaltCheckResult:
    """単体検証用の合成履歴で境界値を確認する."""
    wins = [False] * 20
    history_losses = AutoHaltHistory(bet_wins=wins, bet_rois=[0.0] * 20, equity_curve=[100.0, 80.0])
    loss_result = auto_halt_check(history_losses)
    if not loss_result.should_halt:
        msg = "合成履歴: consecutive_losses_20 が発火しなかった"
        raise RuntimeError(msg)

    roi_history = AutoHaltHistory(bet_rois=[0.84] * 50, equity_curve=[100.0] * 50)
    roi_result = auto_halt_check(roi_history)
    if not roi_result.should_halt:
        msg = "合成履歴: rolling_50_roi_below_0_85 が発火しなかった"
        raise RuntimeError(msg)

    ok_roi_history = AutoHaltHistory(bet_rois=[0.86] * 50, equity_curve=[100.0] * 50)
    ok_roi_result = auto_halt_check(ok_roi_history)
    if ok_roi_result.should_halt:
        msg = "合成履歴: rolling_50_roi=0.86 で誤発火した"
        raise RuntimeError(msg)

    warn_history = AutoHaltHistory(weekly_roi=0.69)
    warn_result = auto_halt_check(warn_history)
    if warn_result.status != "warn":
        msg = "合成履歴: weekly_roi=0.69 で warn にならなかった"
        raise RuntimeError(msg)

    ok_week_history = AutoHaltHistory(weekly_roi=0.71)
    ok_week_result = auto_halt_check(ok_week_history)
    if ok_week_result.status != "active":
        msg = "合成履歴: weekly_roi=0.71 で誤 warn した"
        raise RuntimeError(msg)

    _ = window_weeks
    return loss_result


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="auto-halt トリガの合成シミュレーション")
    parser.add_argument("--simulate", action="store_true", help="合成履歴で境界値を確認する")
    parser.add_argument("--window-weeks", type=int, default=52, help="未使用 (将来拡張用)")
    return parser.parse_args()


def main() -> None:
    """CLI エントリポイント."""
    args = _parse_args()
    if not args.simulate:
        raise SystemExit("--simulate を指定すること")
    result = _simulate_synthetic(window_weeks=args.window_weeks)
    payload = {
        "status": result.status,
        "triggered": list(result.triggered),
        "should_halt": result.should_halt,
    }
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
