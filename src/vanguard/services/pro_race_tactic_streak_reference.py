"""PRO 戦術別最大連敗指標 — performance_dashboard.json から読み取る."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import structlog

from vanguard.models.portfolio_mutation import (
    ProRaceTacticStreakReference,
    ProRaceTacticStreakRow,
)

logger = structlog.get_logger()

DEFAULT_PERFORMANCE_DASHBOARD_JSON = Path("artifacts/monitoring/performance_dashboard.json")

_DASHBOARD_KEY_TO_PRO_TACTIC: dict[str, str] = {
    "standard": "standard",
    "conservative": "conservative",
    "diversified": "diversify",
    "aggressive": "aggressive",
    "gamble": "gamble",
}


def _coerce_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def load_pro_race_tactic_streak_reference(
    *,
    dashboard_path: Path = DEFAULT_PERFORMANCE_DASHBOARD_JSON,
) -> ProRaceTacticStreakReference:
    """戦術別連敗指標を performance_dashboard から読み込む."""
    if not dashboard_path.is_file():
        return ProRaceTacticStreakReference(
            available=False,
            reason="performance_dashboard_missing",
            note="性能ダッシュボード生成後に表示できる",
            rows=[],
        )

    try:
        payload = json.loads(dashboard_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        logger.warning("pro_race_tactic_streak_reference_load_failed", path=str(dashboard_path), exc_info=True)
        return ProRaceTacticStreakReference(
            available=False,
            reason="performance_dashboard_invalid",
            rows=[],
        )

    block = payload.get("preset_streak_reference")
    if not isinstance(block, dict):
        return ProRaceTacticStreakReference(
            available=False,
            reason="preset_streak_reference_missing",
            rows=[],
        )

    raw_rows = block.get("rows")
    if not isinstance(raw_rows, list):
        return ProRaceTacticStreakReference(
            available=bool(block.get("available")),
            reason=str(block.get("reason")) if block.get("reason") is not None else None,
            note=str(block.get("note")) if block.get("note") is not None else None,
            rows=[],
        )

    rows: list[ProRaceTacticStreakRow] = []
    for item in raw_rows:
        if not isinstance(item, dict):
            continue
        dashboard_key = str(item.get("key", ""))
        pro_key = _DASHBOARD_KEY_TO_PRO_TACTIC.get(dashboard_key, dashboard_key)
        rows.append(
            ProRaceTacticStreakRow(
                key=pro_key,
                label=str(item.get("label", pro_key)),
                max_losing_streak_bets=_coerce_int(item.get("max_losing_streak_bets")),
                max_losing_streak_races=_coerce_int(item.get("max_losing_streak_races")),
                longest_slump_days=_coerce_int(item.get("longest_slump_days")),
            )
        )

    return ProRaceTacticStreakReference(
        available=bool(block.get("available")) and len(rows) > 0,
        reason=str(block.get("reason")) if block.get("reason") is not None else None,
        note=str(block.get("note")) if block.get("note") is not None else None,
        rows=rows,
    )
