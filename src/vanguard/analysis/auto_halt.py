"""auto-halt トリガ — 監視専用 (Doctrine Vol.IV §01 / Plan §5.7).

週次 ``*_auto_halt_precheck.json`` と ``doctrine_alignment.auto_halt_*`` の算出に使う。
``staking_mode`` 上書きは行わない (運用正本は ``operation_recommendation`` · rollback)。
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import structlog

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.ruin_probability import (
    RUIN_PROBABILITY_HALT_THRESHOLD,
    RUIN_PROBABILITY_WARN_THRESHOLD,
)
from vanguard.services.pro_mode_stats_filter import exclude_play_from_mvp_weekly_bet_rows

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
    # 以下 2 件は監視 JSON 用ラベル。週次本番は build_auto_halt_precheck_audit (monitoring_only) のみ。
    AutoHaltTriggerSpec(
        name="ruin_probability_mc_high",
        condition=f"ruin_probability_mc >= {RUIN_PROBABILITY_HALT_THRESHOLD}",
        action="halt_until_manual_review",
    ),
    AutoHaltTriggerSpec(
        name="ruin_probability_mc_elevated",
        condition=f"ruin_probability_mc >= {RUIN_PROBABILITY_WARN_THRESHOLD}",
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
    ruin_probability_mc: float | None = None


@dataclass(frozen=True)
class AutoHaltCheckResult:
    """auto-halt 判定結果."""

    status: AutoHaltStatus
    triggered: tuple[str, ...]
    should_halt: bool


@dataclass(frozen=True)
class AutoHaltReleaseRecord:
    """manual_review 完了後の halt 解除記録 (運用・合議の証跡)."""

    released_at: str
    released_by: str
    triggered_names: tuple[str, ...]
    review_note: str


def validate_halt_release(record: AutoHaltReleaseRecord) -> bool:
    """halt 解除記録が最低限の監査項目を満たすか.

    I7 (Shadow + 採用ゲート + 合議) の完了確認は運用手順で行い、
    本関数は記録の形式検証のみを担う。
    """
    return bool(record.released_by.strip()) and bool(record.review_note.strip())


def count_consecutive_losses(bet_wins: list[bool]) -> int:
    """末尾から連続不的中数を数える."""
    streak = 0
    for won in reversed(bet_wins):
        if won:
            break
        streak += 1
    return streak


def rolling_roi(bet_rois: list[float], *, window: int) -> float | None:
    """直近 window 件の per-bet ROI 平均を返す.

    入力 ``bet_rois`` は ``max(0.0, (bet_amount + profit) / bet_amount)`` で構築する想定である。
    不的中でも賭け金以上は失わないため ROI を 0 未満に切り上げており、
    連敗ストリークは ``consecutive_losses`` で別途監視する。
    """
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

    if history.ruin_probability_mc is not None:
        if history.ruin_probability_mc >= RUIN_PROBABILITY_HALT_THRESHOLD:
            triggered.append("ruin_probability_mc_high")
        elif history.ruin_probability_mc >= RUIN_PROBABILITY_WARN_THRESHOLD:
            triggered.append("ruin_probability_mc_elevated")

    halt_names = tuple(name for name in triggered if name in _HALT_TRIGGER_NAMES)
    warn_names = tuple(name for name in triggered if name in _WARN_TRIGGER_NAMES)

    if halt_names:
        return AutoHaltCheckResult(status="halt", triggered=tuple(triggered), should_halt=True)
    if warn_names:
        return AutoHaltCheckResult(status="warn", triggered=tuple(triggered), should_halt=False)
    return AutoHaltCheckResult(status="active", triggered=tuple(triggered), should_halt=False)


def build_auto_halt_history_from_bet_rows(
    rows: list[dict[str, str]],
    *,
    weekly_roi: float | None = None,
    base: AutoHaltHistory | None = None,
    reference_bankroll_jpy: float | None = None,
    ruin_probability_mc: float | None = None,
) -> AutoHaltHistory:
    """portfolio_bets 行から AutoHaltHistory を構築する (base があれば末尾に連結).

    ``equity_curve`` は ``reference_bankroll_jpy`` を起点に絶対損益 (円) を累積する。
    100 円ベットと 5,000 円ベットのバンクロール影響を同等に扱わない。
    """
    ref_bankroll = float(
        reference_bankroll_jpy if reference_bankroll_jpy is not None else PortfolioParams().kelly_bankroll
    )
    bet_wins = list(base.bet_wins) if base else []
    bet_rois = list(base.bet_rois) if base else []
    equity_curve = list(base.equity_curve) if base else [ref_bankroll]
    cumulative = equity_curve[-1] if equity_curve else ref_bankroll

    for row in rows:
        bet_amount = float(row.get("bet_amount", 0.0) or 0.0)
        profit = float(row.get("profit", 0.0) or 0.0)
        if bet_amount <= 0.0:
            continue
        bet_wins.append(profit > 0.0)
        # 不的中でも賭け金以上は失わないため ROI は 0 未満にしない (rolling_roi 用)
        bet_rois.append(max(0.0, (bet_amount + profit) / bet_amount))
        cumulative += profit
        equity_curve.append(cumulative)

    resolved_weekly_roi = weekly_roi if weekly_roi is not None else (base.weekly_roi if base else None)
    resolved_ruin = (
        ruin_probability_mc if ruin_probability_mc is not None else (base.ruin_probability_mc if base else None)
    )
    return AutoHaltHistory(
        bet_wins=bet_wins,
        bet_rois=bet_rois,
        weekly_roi=resolved_weekly_roi,
        equity_curve=equity_curve,
        ruin_probability_mc=resolved_ruin,
    )


def load_auto_halt_history_from_mvp_weekly(
    *,
    monitoring_dir: Path,
    progress_path: Path,
    before_week_label: str | None = None,
) -> AutoHaltHistory:
    """progress.json と過週 portfolio_bets.csv から累積 auto-halt 履歴を読み込む."""
    entries: list[dict[str, object]] = []
    if progress_path.is_file():
        try:
            progress = json.loads(progress_path.read_text(encoding="utf-8"))
            raw_entries = progress.get("entries", [])
            if isinstance(raw_entries, list):
                entries = sorted(
                    [{str(k): v for k, v in entry.items()} for entry in raw_entries if isinstance(entry, dict)],
                    key=lambda entry: str(entry.get("week_label", "")),
                )
        except (OSError, json.JSONDecodeError, ValueError):
            entries = []

    history = AutoHaltHistory()
    last_weekly_roi: float | None = None
    for entry in entries:
        week_label = str(entry.get("week_label", ""))
        if not week_label:
            continue
        if before_week_label is not None and week_label >= before_week_label:
            break

        bets_path = monitoring_dir / f"{week_label}_portfolio_bets.csv"
        if not bets_path.is_file():
            continue

        rows: list[dict[str, str]] = []
        with bets_path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if isinstance(row, dict):
                    rows.append({k: str(v) if v is not None else "" for k, v in row.items()})
        rows = [
            {k: str(v) if v is not None else "" for k, v in row.items()}
            for row in exclude_play_from_mvp_weekly_bet_rows(rows)
        ]

        roi_raw = entry.get("roi_proxy_corrected")
        week_roi = float(roi_raw) if isinstance(roi_raw, (int, float)) else None
        if week_roi is not None:
            last_weekly_roi = week_roi
        history = build_auto_halt_history_from_bet_rows(rows, weekly_roi=week_roi, base=history)

    return AutoHaltHistory(
        bet_wins=history.bet_wins,
        bet_rois=history.bet_rois,
        weekly_roi=last_weekly_roi,
        equity_curve=history.equity_curve,
    )


def build_auto_halt_precheck_audit(
    *,
    week_label: str,
    variant_label: str,
    history: AutoHaltHistory,
    staking_mode_for_simulation: str,
) -> dict[str, object]:
    """週次監視用 auto-halt 監査 JSON を構築する (シミュレーション設定は変更しない)."""
    result = auto_halt_check(history)
    return {
        "week_label": week_label,
        "variant_label": variant_label,
        "monitoring_only": True,
        "status": result.status,
        "triggered": list(result.triggered),
        "should_halt": result.should_halt,
        "staking_mode_for_simulation": staking_mode_for_simulation,
        "prior_bet_count": len(history.bet_wins),
        "prior_weekly_roi": history.weekly_roi,
        "ruin_probability_mc": history.ruin_probability_mc,
    }


def append_auto_halt_release_record(*, record: AutoHaltReleaseRecord, log_path: Path) -> None:
    """halt 解除記録を JSONL に追記する (運用正本)."""
    if not validate_halt_release(record):
        msg = "halt 解除記録が不完全である (released_by / review_note が必須)"
        raise ValueError(msg)
    log_path = log_path.resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "released_at": record.released_at,
        "released_by": record.released_by,
        "triggered_names": list(record.triggered_names),
        "review_note": record.review_note,
    }
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def load_auto_halt_release_records(*, log_path: Path, limit: int = 50) -> list[AutoHaltReleaseRecord]:
    """JSONL から解除記録を読み込む (新しい順)."""
    resolved = log_path.resolve()
    if not resolved.is_file():
        return []
    records: list[AutoHaltReleaseRecord] = []
    for line in resolved.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(raw, dict):
            continue
        released_at = raw.get("released_at")
        released_by = raw.get("released_by")
        review_note = raw.get("review_note")
        triggered = raw.get("triggered_names")
        if not isinstance(released_at, str) or not isinstance(released_by, str) or not isinstance(review_note, str):
            continue
        names: tuple[str, ...] = ()
        if isinstance(triggered, list):
            names = tuple(str(x) for x in triggered)
        records.append(
            AutoHaltReleaseRecord(
                released_at=released_at,
                released_by=released_by,
                triggered_names=names,
                review_note=review_note,
            )
        )
    return list(reversed(records[-limit:]))


def load_latest_auto_halt_precheck_audit(*, monitoring_dir: Path) -> dict[str, object] | None:
    """直近の ``*_auto_halt_precheck.json`` を返す."""
    if not monitoring_dir.is_dir():
        return None
    candidates = sorted(
        monitoring_dir.glob("*_auto_halt_precheck.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for path in candidates:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            return data
    return None


def resolve_staking_mode_with_auto_halt(
    params: PortfolioParams,
    history: AutoHaltHistory,
) -> tuple[PortfolioParams, AutoHaltCheckResult]:
    """auto-halt 判定に応じて staking_mode を上書きする (レガシー・研究用).

    本番週次経路は 2026-06-02 以降 ``build_auto_halt_precheck_audit`` による監視専用。
    """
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
