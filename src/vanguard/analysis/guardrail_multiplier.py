"""P7 shrink — guardrail_multiplier 解決 (Doctrine Vol.VI 乗数原理)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from vanguard.analysis.portfolio_simulator import PortfolioParams
    from vanguard.models.prediction import RealtimeMlDiagnostics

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


def is_staking_execution_halted(params: PortfolioParams) -> bool:
    """ライブ推論で購入額が 0 円固定となる停止状態か."""
    return params.staking_mode == "halt"


def realtime_ml_effective_success(
    *,
    diagnostics: RealtimeMlDiagnostics,
    params: PortfolioParams | None,
) -> bool:
    """ML 推論 (勝率算出) が成功したか. params は後方互換のため受け取るのみ."""
    _ = params
    from vanguard.models.prediction import is_realtime_ml_inference_success

    return is_realtime_ml_inference_success(diagnostics)


def build_live_guardrail_snapshot(*, params: PortfolioParams) -> dict[str, object]:
    """レポート/UI 向けのガードレール状態スナップショット."""
    operation = load_latest_operation_recommendation(monitoring_dir=MVP_WEEKLY_DIR)
    auto_halt_status = load_latest_auto_halt_status(monitoring_dir=MVP_WEEKLY_DIR)
    return {
        "guardrail_multiplier": params.guardrail_multiplier,
        "staking_mode": params.staking_mode,
        "staking_execution_halted": is_staking_execution_halted(params),
        "operation_recommendation_action": (
            str(operation.get("action")) if operation and operation.get("action") is not None else None
        ),
        "recommended_bet_size_scale": operation.get("recommended_bet_size_scale") if operation else None,
        "auto_halt_status": auto_halt_status,
    }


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
    # 購入停止の正本信号は guardrail_multiplier=0。staking_mode=halt は下流互換の派生表現。
    if multiplier <= 0.0:
        updates["staking_mode"] = "halt"
    logger.info(
        "guardrail_multiplier_applied",
        multiplier=multiplier,
        operation_action=(str(operation_recommendation.get("action")) if operation_recommendation else None),
        auto_halt_status=auto_halt_status,
    )
    return params.model_copy(update=updates)


def apply_runtime_bet_size_override(
    params: PortfolioParams,
    *,
    runtime_effective: Mapping[str, object] | None = None,
) -> PortfolioParams:
    """設定 UI の temporary_bet_size_scale のみを本番予測へ反映する (AUD-30).

    週次 operation_recommendation / auto-halt は本番賭け金へ適用しない。
    監視は ``build_weekly_guardrail_monitoring_snapshot`` で別途行う。
    """
    if runtime_effective is None:
        return params
    return apply_combined_guardrail_multiplier(
        params,
        operation_recommendation=None,
        auto_halt_status=None,
        runtime_effective=runtime_effective,
    )


def build_weekly_portfolio_health_audit_context(
    params: PortfolioParams,
    *,
    operation_recommendation: Mapping[str, object] | None = None,
    auto_halt_status: str | None = None,
    runtime_effective: Mapping[str, object] | None = None,
    shrink_on_auto_halt_warn: bool = True,
) -> tuple[PortfolioParams, dict[str, object]]:
    """見送り率・race_decision 用の週次監査 params と監視メタを返す.

    前週 ``operation_recommendation`` / auto-halt の乗数は **監視記録のみ**とし、
    監査シミュレーションの賭け金には載せない (停止→配分ゼロ→再停止の自己ラッチ防止).

    手動 ``temporary_bet_size_scale`` も監査には載せない (戦略 TOML の健康度を測るため).

    Args:
        params: TOML から読んだ PortfolioParams.
        operation_recommendation: 前週の運用推奨 (監視用).
        auto_halt_status: auto-halt 状態 (監視用).
        runtime_effective: runtime override (監視用の would-apply 計算にのみ使用).
        shrink_on_auto_halt_warn: warn 時に 0.5 とするか.

    Returns:
        (監査用 params, 監視メタ dict). 監査用 params は乗数 1.0・元の staking_mode を維持する.
    """
    op_mult = resolve_guardrail_multiplier_from_operation_recommendation(operation_recommendation)
    parts: list[float] = [op_mult]
    if auto_halt_status is not None:
        parts.append(
            resolve_guardrail_multiplier_from_auto_halt_status(
                status=auto_halt_status,
                shrink_on_warn=shrink_on_auto_halt_warn,
            )
        )
    parts.append(resolve_guardrail_multiplier_from_runtime_override(runtime_effective))
    monitoring_would_apply = combine_guardrail_multipliers(*parts)
    prior_action = (
        str(operation_recommendation.get("action"))
        if operation_recommendation and operation_recommendation.get("action") is not None
        else None
    )
    meta: dict[str, object] = {
        "health_audit_applies_weekly_guardrail": False,
        "health_audit_guardrail_multiplier": 1.0,
        "monitoring_would_apply_multiplier": monitoring_would_apply,
        "would_halt_if_applied_to_audit": monitoring_would_apply <= 0.0,
        "prior_operation_recommendation_action": prior_action,
        "auto_halt_status": auto_halt_status,
        "latch_prevention": True,
        "latch_prevention_note": (
            "見送り率算出の portfolio 監査は前週 stop/shrink 乗数を賭け金に載せない。監視用 would-apply のみ記録する。"
        ),
    }
    logger.info(
        "weekly_portfolio_health_audit_params",
        health_audit_guardrail_multiplier=1.0,
        monitoring_would_apply_multiplier=monitoring_would_apply,
        prior_operation_action=prior_action,
        auto_halt_status=auto_halt_status,
    )
    return params, meta


def build_weekly_guardrail_monitoring_snapshot(
    *,
    monitoring_dir: Path = MVP_WEEKLY_DIR,
) -> dict[str, object]:
    """週次 JSON の監視信号のみ (本番予測への適用とは独立)."""
    operation = load_latest_operation_recommendation(monitoring_dir=monitoring_dir)
    auto_halt_status = load_latest_auto_halt_status(monitoring_dir=monitoring_dir)
    op_mult = resolve_guardrail_multiplier_from_operation_recommendation(operation)
    ah_mult = (
        resolve_guardrail_multiplier_from_auto_halt_status(status=auto_halt_status)
        if auto_halt_status is not None
        else 1.0
    )
    monitoring_multiplier = combine_guardrail_multipliers(op_mult, ah_mult)
    return {
        "live_weekly_guardrail_enabled": False,
        "monitoring_guardrail_multiplier": monitoring_multiplier,
        "would_halt_if_applied_to_live": monitoring_multiplier <= 0.0,
        "operation_recommendation_action": (
            str(operation.get("action")) if operation and operation.get("action") is not None else None
        ),
        "recommended_bet_size_scale": operation.get("recommended_bet_size_scale") if operation else None,
        "auto_halt_status": auto_halt_status,
    }
