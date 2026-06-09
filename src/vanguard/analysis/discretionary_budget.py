"""裁量予算 (discretionary budget) — 週次資金 1% 以内の隔離 vessel."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.config import settings_api

logger = structlog.get_logger()

DISCRETIONARY_BUDGET_FRACTION = 0.01
LOSS_CLASS_OVERRIDE = "OVERRIDE_LOSS"
LOSS_CLASS_DISCRETIONARY = "DISCRETIONARY_OVERRIDE"


class DiscretionaryBudgetError(ValueError):
    """裁量予算違反."""


class DiscretionaryBetRecord(TypedDict, total=False):
    recorded_at: str
    week_label: str
    race_id: str
    bet_type: str
    bet_amount_jpy: int
    profit_jpy: int | None
    loss_class: str
    note: str


class DiscretionaryWeekSummary(TypedDict, total=False):
    week_label: str
    cap_jpy: int
    used_jpy: int
    remaining_jpy: int
    n_bets: int
    fraction: float


def discretionary_budget_root(*, root: Path | None = None) -> Path:
    """裁量予算 vessel のルートパス."""
    if root is not None:
        return root
    return settings_api.discretionary_budget_dir


def week_ledger_path(*, week_label: str, root: Path | None = None) -> Path:
    """週次 ledger JSONL パス."""
    return discretionary_budget_root(root=root) / week_label / "ledger.jsonl"


def compute_weekly_cap_jpy(*, reference_bankroll_jpy: int, fraction: float = DISCRETIONARY_BUDGET_FRACTION) -> int:
    """週次裁量上限 (円)."""
    if reference_bankroll_jpy <= 0:
        return 0
    return max(0, int(reference_bankroll_jpy * fraction))


def _load_ledger_records(*, week_label: str, root: Path | None = None) -> list[DiscretionaryBetRecord]:
    path = week_ledger_path(week_label=week_label, root=root)
    if not path.is_file():
        return []
    records: list[DiscretionaryBetRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(raw, dict):
            records.append(raw)  # type: ignore[arg-type]
    return records


def summarize_discretionary_week(
    *,
    week_label: str,
    reference_bankroll_jpy: int,
    fraction: float = DISCRETIONARY_BUDGET_FRACTION,
    root: Path | None = None,
) -> DiscretionaryWeekSummary:
    """週次裁量使用状況."""
    cap = compute_weekly_cap_jpy(reference_bankroll_jpy=reference_bankroll_jpy, fraction=fraction)
    records = _load_ledger_records(week_label=week_label, root=root)
    used = sum(int(r.get("bet_amount_jpy", 0) or 0) for r in records)
    return DiscretionaryWeekSummary(
        week_label=week_label,
        cap_jpy=cap,
        used_jpy=used,
        remaining_jpy=max(0, cap - used),
        n_bets=len(records),
        fraction=fraction,
    )


def validate_discretionary_bet_amount(
    *,
    week_label: str,
    bet_amount_jpy: int,
    reference_bankroll_jpy: int,
    fraction: float = DISCRETIONARY_BUDGET_FRACTION,
    root: Path | None = None,
) -> None:
    """裁量購入が週次上限内か検証する."""
    if bet_amount_jpy <= 0:
        msg = "bet_amount_jpy must be positive"
        raise DiscretionaryBudgetError(msg)
    summary = summarize_discretionary_week(
        week_label=week_label,
        reference_bankroll_jpy=reference_bankroll_jpy,
        fraction=fraction,
        root=root,
    )
    remaining = int(summary.get("remaining_jpy", 0))
    if bet_amount_jpy > remaining:
        msg = (
            f"discretionary budget exceeded: week={week_label} "
            f"bet={bet_amount_jpy} remaining={remaining} cap={summary.get('cap_jpy')}"
        )
        raise DiscretionaryBudgetError(msg)


@dataclass(frozen=True)
class DiscretionaryBetInput:
    """裁量購入記録入力."""

    week_label: str
    race_id: str
    bet_type: str
    bet_amount_jpy: int
    profit_jpy: int | None = None
    note: str = ""


def record_discretionary_bet(
    bet: DiscretionaryBetInput,
    *,
    reference_bankroll_jpy: int,
    fraction: float = DISCRETIONARY_BUDGET_FRACTION,
    root: Path | None = None,
) -> DiscretionaryBetRecord:
    """裁量購入を ledger に記録する (本格モード統計から隔離)."""
    validate_discretionary_bet_amount(
        week_label=bet.week_label,
        bet_amount_jpy=bet.bet_amount_jpy,
        reference_bankroll_jpy=reference_bankroll_jpy,
        fraction=fraction,
        root=root,
    )
    record: DiscretionaryBetRecord = {
        "recorded_at": datetime.now(tz=UTC).isoformat(),
        "week_label": bet.week_label,
        "race_id": bet.race_id,
        "bet_type": bet.bet_type,
        "bet_amount_jpy": bet.bet_amount_jpy,
        "profit_jpy": bet.profit_jpy,
        "loss_class": LOSS_CLASS_DISCRETIONARY,
        "note": bet.note,
    }
    path = week_ledger_path(week_label=bet.week_label, root=root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    logger.info(
        "discretionary_bet_recorded",
        week_label=bet.week_label,
        bet_amount_jpy=bet.bet_amount_jpy,
        path=str(path),
    )
    return record
