"""P7 shrink — guardrail_multiplier 解決 (Doctrine Vol.VI 乗数原理)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from vanguard.analysis.portfolio_simulator import PortfolioParams

logger = structlog.get_logger()

DEFAULT_SHRINK_MULTIPLIER = 0.5
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")


def resolve_guardrail_multiplier_from_operation_recommendation(
    operation_recommendation: Mapping[str, object] | None,
) -> float:
    """週次 operation_recommendation から賭け金乗数を返す."""
    if operation_recommendation is None:
        return 1.0
    action = str(operation_recommendation.get("action", "continue"))
    if action == "stop":
        return 0.0
    if action == "shrink":
        raw = operation_recommendation.get("recommended_bet_size_scale", DEFAULT_SHRINK_MULTIPLIER)
        if isinstance(raw, (int, float)):
            return max(0.0, min(1.0, float(raw)))
        return DEFAULT_SHRINK_MULTIPLIER
    return 1.0


def resolve_guardrail_multiplier_from_auto_halt_status(
    *,
    status: str,
    shrink_on_warn: bool = True,
) -> float:
    """auto-halt 状態から P7 shrink 乗数を返す (halt=0 · warn=0.5 · active=1.0)."""
    if status == "halt":
        return 0.0
    if status == "warn" and shrink_on_warn:
        return DEFAULT_SHRINK_MULTIPLIER
    return 1.0


def resolve_guardrail_multiplier_from_runtime_override(
    effective: Mapping[str, object] | None,
) -> float:
    """runtime override の temporary_bet_size_scale から乗数を返す."""
    if effective is None:
        return 1.0
    raw = effective.get("temporary_bet_size_scale")
    if isinstance(raw, (int, float)):
        return max(0.0, min(1.0, float(raw)))
    return 1.0


def combine_guardrail_multipliers(*multipliers: float) -> float:
    """複数ソースの乗数を合成する (最小値 · 0〜1 にクランプ)."""
    if not multipliers:
        return 1.0
    clamped = [max(0.0, min(1.0, float(m))) for m in multipliers]
    return min(clamped)


def load_prior_operation_recommendation(
    *,
    monitoring_dir: Path,
    before_week_label: str,
) -> dict[str, object] | None:
    """対象週より前の最新 mvp_weekly から operation_recommendation を読む."""
    progress_path = monitoring_dir / "progress.json"
    if not progress_path.is_file():
        return None
    try:
        progress = json.loads(progress_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    entries = progress.get("entries", [])
    if not isinstance(entries, list):
        return None
    prior_week: str | None = None
    for entry in sorted(
        [e for e in entries if isinstance(e, dict)],
        key=lambda e: str(e.get("week_label", "")),
    ):
        week = str(entry.get("week_label", ""))
        if not week or week >= before_week_label:
            break
        prior_week = week
    if prior_week is None:
        return None
    weekly_path = monitoring_dir / f"{prior_week}.json"
    if not weekly_path.is_file():
        return None
    try:
        payload = json.loads(weekly_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    op_rec = payload.get("operation_recommendation")
    return op_rec if isinstance(op_rec, dict) else None


def load_latest_operation_recommendation(*, monitoring_dir: Path = MVP_WEEKLY_DIR) -> dict[str, object] | None:
    """最新週次 JSON から operation_recommendation を読む (live shrink 配線 · M-14)."""
    progress_path = monitoring_dir / "progress.json"
    if not progress_path.is_file():
        return None
    try:
        progress = json.loads(progress_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    entries = progress.get("entries", [])
    if not isinstance(entries, list):
        return None
    latest_week: str | None = None
    for entry in sorted(
        [e for e in entries if isinstance(e, dict)],
        key=lambda e: str(e.get("week_label", "")),
    ):
        week = str(entry.get("week_label", "")).strip()
        if week:
            latest_week = week
    if latest_week is None:
        return None
    weekly_path = monitoring_dir / f"{latest_week}.json"
    if not weekly_path.is_file():
        return None
    try:
        payload = json.loads(weekly_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    op_rec = payload.get("operation_recommendation")
    return op_rec if isinstance(op_rec, dict) else None


def load_latest_auto_halt_status(*, monitoring_dir: Path = MVP_WEEKLY_DIR) -> str | None:
    """直近 auto_halt precheck の status を返す (live shrink 配線 · M-14)."""
    from vanguard.analysis.auto_halt import load_latest_auto_halt_precheck_audit

    audit = load_latest_auto_halt_precheck_audit(monitoring_dir=monitoring_dir)
    if audit is None:
        return None
    status = audit.get("status")
    return str(status) if status is not None else None


def apply_combined_guardrail_multiplier(
    params: PortfolioParams,
    *,
    operation_recommendation: Mapping[str, object] | None = None,
    auto_halt_status: str | None = None,
    runtime_effective: Mapping[str, object] | None = None,
    shrink_on_auto_halt_warn: bool = True,
) -> PortfolioParams:
    """PortfolioParams に合成 guardrail_multiplier を適用する."""
    parts = [
        resolve_guardrail_multiplier_from_operation_recommendation(operation_recommendation),
        resolve_guardrail_multiplier_from_runtime_override(runtime_effective),
    ]
    if auto_halt_status is not None:
        parts.append(
            resolve_guardrail_multiplier_from_auto_halt_status(
                status=auto_halt_status,
                shrink_on_warn=shrink_on_auto_halt_warn,
            )
        )
    multiplier = combine_guardrail_multipliers(*parts)
    updates: dict[str, object] = {"guardrail_multiplier": multiplier}
    if multiplier <= 0.0:
        updates["staking_mode"] = "halt"
    logger.info(
        "guardrail_multiplier_applied",
        multiplier=multiplier,
        operation_action=(str(operation_recommendation.get("action")) if operation_recommendation else None),
        auto_halt_status=auto_halt_status,
    )
    return params.model_copy(update=updates)
