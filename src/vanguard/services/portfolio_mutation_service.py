"""ポートフォリオ mutation preview / commit サービス (P17 Stage 1)."""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

import structlog
import tomli_w

from vanguard.analysis.doctrine_gate1_forward import adoption_gate_drawdown_min, adoption_gate_pass
from vanguard.analysis.doctrine_layer_a_config import (
    ADOPTION_GATE_MAX_DRAWDOWN_MIN,
    ADOPTION_GATE_N_BETS_MIN,
    ADOPTION_GATE_ROI_MIN,
)
from vanguard.analysis.portfolio_toml import (
    budget_profile_toml_path,
    load_effective_budget_dict,
    load_runtime_override_dict,
    resolve_runtime_path,
    runtime_override_delta_from_effective,
)
from vanguard.app_db.users import get_admin_user_by_id, update_user_budget
from vanguard.config import settings_api
from vanguard.exceptions import DbConnectionError
from vanguard.models.portfolio_mutation import (
    AdoptionGateRelation,
    MutationKind,
    PortfolioBudgetSnapshot,
    PortfolioMutationCommitRequest,
    PortfolioMutationCommitResponse,
    PortfolioMutationPreviewRequest,
    PortfolioMutationPreviewResponse,
    WeeklyKellySyncInfo,
)
from vanguard.services.prediction_snapshot_store import validate_preview_hash

logger = structlog.get_logger(__name__)

MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
PREVIEW_TTL = timedelta(hours=1)

_WEEK_LABEL_PATTERN = re.compile(r"^\d{4}w\d{2}$", re.IGNORECASE)


def _runtime_override_path() -> Path:
    return resolve_runtime_path(settings_api.portfolio_runtime_override_path)


def _preview_store_dir() -> Path:
    return settings_api.portfolio_mutation_preview_dir


def _now_iso() -> str:
    return datetime.now(tz=UTC).isoformat()


def _default_budget_profile() -> dict[str, Any]:
    return {"max_bet_per_race": 5000, "max_bet_per_day": 180000, "kelly_bankroll": 100_000}


def _load_budget_profile() -> dict[str, Any]:
    path = budget_profile_toml_path()
    if not path.is_file():
        return _default_budget_profile()
    with path.open("rb") as handle:
        return dict(tomllib.load(handle))


def _write_runtime_override_delta(delta: dict[str, Any], override_path: Path) -> None:
    """runtime override を差分のみ書込 (空ならファイル削除)."""
    if not delta:
        if override_path.is_file():
            override_path.unlink()
        return
    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text(tomli_w.dumps(delta), encoding="utf-8")


def _load_runtime_override_dict() -> dict[str, Any]:
    """commit が書き込む active_overrides.toml を読む."""
    return load_runtime_override_dict(_runtime_override_path())


def _load_effective_budget_profile() -> dict[str, Any]:
    """budget_profile を正本とし、runtime override があれば上書きする."""
    return load_effective_budget_dict(
        budget_path=budget_profile_toml_path(),
        override_path=_runtime_override_path(),
    )


@dataclass(frozen=True, slots=True)
class _WeeklyKellyRecommendation:
    """直近 mvp_weekly JSON から読み取った Kelly 推奨."""

    available: bool
    reason: str
    week_label: str | None = None
    recommended_kelly_bankroll_jpy: int | None = None
    realized_profit_week_jpy: int | None = None
    current_kelly_bankroll_jpy: int | None = None


def _load_latest_weekly_kelly_recommendation() -> _WeeklyKellyRecommendation:
    """最新週次 JSON の ``kelly_bankroll_recommendation`` を返す."""
    files = _list_recent_mvp_weekly_files(limit=1)
    if not files:
        return _WeeklyKellyRecommendation(available=False, reason="mvp_weekly_json_not_found")
    path = files[0]
    week_label = path.stem
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("weekly_kelly_load_failed", path=str(path), error=str(exc))
        return _WeeklyKellyRecommendation(
            available=False,
            reason="mvp_weekly_json_parse_failed",
            week_label=week_label,
        )
    block = data.get("kelly_bankroll_recommendation")
    if not isinstance(block, dict):
        return _WeeklyKellyRecommendation(
            available=False,
            reason="kelly_bankroll_recommendation_missing",
            week_label=week_label,
        )
    if not bool(block.get("available")):
        return _WeeklyKellyRecommendation(
            available=False,
            reason=str(block.get("reason", "unavailable")),
            week_label=week_label,
        )
    recommended = block.get("recommended_kelly_bankroll_jpy")
    if not isinstance(recommended, int | float):
        return _WeeklyKellyRecommendation(
            available=False,
            reason="recommended_kelly_bankroll_jpy_missing",
            week_label=week_label,
        )
    profit_raw = block.get("realized_profit_week_jpy")
    profit_jpy = int(profit_raw) if isinstance(profit_raw, int | float) else None
    current_raw = block.get("current_kelly_bankroll_jpy")
    current_jpy = int(current_raw) if isinstance(current_raw, int | float) else None
    return _WeeklyKellyRecommendation(
        available=True,
        reason="ok",
        week_label=week_label,
        recommended_kelly_bankroll_jpy=int(recommended),
        realized_profit_week_jpy=profit_jpy,
        current_kelly_bankroll_jpy=current_jpy,
    )


def _weekly_kelly_sync_info(rec: _WeeklyKellyRecommendation) -> WeeklyKellySyncInfo:
    return WeeklyKellySyncInfo(
        available=rec.available,
        reason=rec.reason,
        week_label=rec.week_label,
        recommended_kelly_bankroll_jpy=rec.recommended_kelly_bankroll_jpy,
        realized_profit_week_jpy=rec.realized_profit_week_jpy,
        current_kelly_bankroll_jpy=rec.current_kelly_bankroll_jpy,
    )


@dataclass(frozen=True, slots=True)
class _CurrentBudget:
    """予算の現在値と、その出所 (per-user / グローバル)."""

    max_bet_per_race: int
    max_bet_per_day: int
    kelly_bankroll: int
    source: Literal["user", "global"]


def _resolve_current_budget(user_id: str | None) -> _CurrentBudget:
    """予算の現在値を解決する。

    per-user 予算 (``users`` テーブル) を正本とし (D10)、app-db 未接続や
    user_id 未指定のときのみグローバル予算プロファイルへフォールバックする。
    """
    if user_id is not None:
        try:
            row = get_admin_user_by_id(user_id)
        except DbConnectionError:
            row = None
        if row is not None:
            return _CurrentBudget(
                max_bet_per_race=row.max_bet_per_race_jpy,
                max_bet_per_day=row.max_bet_per_day_jpy,
                kelly_bankroll=row.kelly_bankroll_jpy,
                source="user",
            )
    profile = _load_effective_budget_profile()
    return _CurrentBudget(
        max_bet_per_race=int(profile.get("max_bet_per_race", 5000)),
        max_bet_per_day=int(profile.get("max_bet_per_day", 180_000)),
        kelly_bankroll=int(profile.get("kelly_bankroll", 100_000)),
        source="global",
    )


def get_latest_weekly_kelly_sync() -> WeeklyKellySyncInfo:
    """直近 mvp_weekly JSON の Kelly 推奨を UI 開示用に返す."""
    return _weekly_kelly_sync_info(_load_latest_weekly_kelly_recommendation())


def get_portfolio_budget_snapshot(*, user_id: str | None = None) -> PortfolioBudgetSnapshot:
    """UI 向けに有効予算を返す。per-user 予算を正本とする (D10)."""
    from vanguard.services.prediction_service import _load_portfolio_params, get_pro_race_tactic_budget_caps
    from vanguard.services.pro_race_tactic_streak_reference import load_pro_race_tactic_streak_reference
    from vanguard.services.tactic_profile import get_q4_sealed_pro_race_tactics_for_ui
    from vanguard.services.user_budget_service import UserBudgetProfile, overlay_user_budget_on_params

    profile_path = budget_profile_toml_path()
    effective = _load_effective_budget_profile()
    overrides = _load_runtime_override_dict()
    kelly_fraction = effective.get("kelly_fraction")
    bet_scale = effective.get("temporary_bet_size_scale")
    until_raw = effective.get("temporary_guardrail_until")
    until_str = str(until_raw) if until_raw is not None else None
    staking = effective.get("staking_mode")

    current = _resolve_current_budget(user_id)
    # 戦術別予算上限は per-user 予算をオーバーレイした params から算出する
    user_params = overlay_user_budget_on_params(
        params=_load_portfolio_params(),
        budget=UserBudgetProfile(
            kelly_bankroll_jpy=current.kelly_bankroll,
            max_bet_per_race_jpy=current.max_bet_per_race,
            max_bet_per_day_jpy=current.max_bet_per_day,
        ),
    )
    is_global = current.source == "global"
    return PortfolioBudgetSnapshot(
        kelly_bankroll_jpy=current.kelly_bankroll,
        max_bet_per_race_jpy=current.max_bet_per_race,
        max_bet_per_day_jpy=current.max_bet_per_day,
        kelly_fraction=float(kelly_fraction) if isinstance(kelly_fraction, int | float) else None,
        staking_mode=str(staking) if staking is not None else None,
        effective_staking_mode=user_params.staking_mode,
        guardrail_multiplier=user_params.guardrail_multiplier,
        has_runtime_override=is_global and bool(overrides),
        temporary_guardrail_until=until_str,
        temporary_bet_size_scale=float(bet_scale) if isinstance(bet_scale, int | float) else None,
        budget_profile_path=str(profile_path),
        runtime_override_path=str(_runtime_override_path()) if (is_global and overrides) else None,
        pro_race_tactic_budget_caps=get_pro_race_tactic_budget_caps(params=user_params),
        pro_race_tactic_streak_reference=load_pro_race_tactic_streak_reference(),
        q4_sealed_pro_race_tactics=list(get_q4_sealed_pro_race_tactics_for_ui()),
    )


def _apply_mutation_to_profile(
    profile: dict[str, Any],
    request: PortfolioMutationPreviewRequest,
) -> dict[str, Any]:
    updated = dict(profile)
    if request.mutation_kind == "parameter_change":
        if request.max_bet_per_race is not None:
            updated["max_bet_per_race"] = request.max_bet_per_race
        if request.max_bet_per_day is not None:
            updated["max_bet_per_day"] = request.max_bet_per_day
    elif request.mutation_kind == "bankroll_adjustment":
        if request.apply_latest_weekly_kelly:
            rec = _load_latest_weekly_kelly_recommendation()
            if not rec.available or rec.recommended_kelly_bankroll_jpy is None:
                msg = f"週次 kelly 推奨が利用できない: {rec.reason}"
                raise ValueError(msg)
            updated["kelly_bankroll"] = rec.recommended_kelly_bankroll_jpy
        elif request.kelly_bankroll is not None:
            updated["kelly_bankroll"] = request.kelly_bankroll
        elif request.bankroll_delta_jpy is not None:
            current = int(updated.get("kelly_bankroll", 100_000))
            updated["kelly_bankroll"] = max(1, current + request.bankroll_delta_jpy)
    elif request.mutation_kind == "temporary_guardrail":
        scale = request.bet_size_scale if request.bet_size_scale is not None else 1.0
        current_max = int(updated.get("max_bet_per_race", 5000))
        updated["max_bet_per_race"] = max(100, int(current_max * scale))
        updated["temporary_guardrail_until"] = request.temporary_until.isoformat() if request.temporary_until else None
        updated["temporary_bet_size_scale"] = scale
    return updated


def _list_recent_mvp_weekly_files(*, limit: int = 4) -> list[Path]:
    if not MVP_WEEKLY_DIR.is_dir():
        return []
    candidates = [
        path
        for path in MVP_WEEKLY_DIR.glob("*.json")
        if path.name != "progress.json" and _WEEK_LABEL_PATTERN.match(path.stem)
    ]
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[:limit]


def _avg_stake_from_weekly(path: Path) -> float | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("weekly_file_parse_failed", path=str(path), error=str(exc))
        return None
    n_bets = int(data.get("n_bets", 0) or 0)
    if n_bets <= 0:
        return None
    total_bet = data.get("realized_pnl_decomposition", {}).get("total_bet")
    if total_bet is None:
        total_bet = data.get("total_bet")
    if total_bet is None:
        return None
    return float(total_bet) / float(n_bets)


def _compute_past_4_week_avg_stake(max_bet_per_race: int, *, current_max: int) -> tuple[float | None, float | None]:
    """過去 4 週の平均 stake と新 max_bet 下の再計算概算."""
    files = _list_recent_mvp_weekly_files(limit=4)
    stakes = [value for path in files if (value := _avg_stake_from_weekly(path)) is not None]
    if not stakes:
        return None, None
    before = sum(stakes) / len(stakes)
    if current_max <= 0:
        return before, before
    ratio = max_bet_per_race / current_max
    after = before * ratio
    return before, after


def _build_adoption_gate_relation(*, max_bet_delta_jpy: int) -> AdoptionGateRelation:
    files = _list_recent_mvp_weekly_files(limit=1)
    current_dd: float | None = None
    within_gate: bool | None = None
    dd_min = adoption_gate_drawdown_min(composite_portfolio=True)
    if files:
        try:
            latest = json.loads(files[0].read_text(encoding="utf-8"))
            current_dd = float(latest.get("max_drawdown", 0))
            within_gate = adoption_gate_pass(latest, composite_portfolio=True)
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
            logger.warning("adoption_gate_load_failed", error=str(exc))
    dd_headroom = None
    if current_dd is not None:
        dd_headroom = (current_dd - dd_min) * 100_000 - max_bet_delta_jpy
    return AdoptionGateRelation(
        current_max_drawdown=current_dd,
        dd_headroom_jpy=dd_headroom,
        within_adoption_gate=within_gate,
        roi_proxy_corrected_min=ADOPTION_GATE_ROI_MIN,
        max_drawdown_min=ADOPTION_GATE_MAX_DRAWDOWN_MIN,
        max_drawdown_composite_min=dd_min,
        n_bets_min=ADOPTION_GATE_N_BETS_MIN,
    )


def _canonical_preview_payload(
    *,
    request: PortfolioMutationPreviewRequest,
    before_max: int,
    after_max: int,
) -> dict[str, Any]:
    return {
        "mutation_kind": request.mutation_kind,
        "max_bet_per_race_before_jpy": before_max,
        "max_bet_per_race_after_jpy": after_max,
        "request": request.model_dump(mode="json"),
    }


def _preview_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _store_preview(*, preview_hash: str, payload: dict[str, Any], response: PortfolioMutationPreviewResponse) -> None:
    safe_hash = validate_preview_hash(preview_hash)
    preview_dir = _preview_store_dir()
    preview_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "preview_hash": safe_hash,
        "payload": payload,
        "response": response.model_dump(mode="json"),
        "stored_at": _now_iso(),
    }
    path = preview_dir / f"{safe_hash}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _preview_record_expired(record: dict[str, Any], *, now: datetime | None = None) -> bool:
    stored_at = record.get("stored_at")
    if not isinstance(stored_at, str):
        return True
    try:
        stored_dt = datetime.fromisoformat(stored_at)
    except ValueError:
        return True
    ts = now or datetime.now(tz=UTC)
    return ts - stored_dt > PREVIEW_TTL


def purge_expired_preview_files(*, now: datetime | None = None) -> int:
    """期限切れ preview JSON を削除し、削除件数を返す."""
    preview_dir = _preview_store_dir()
    if not preview_dir.is_dir():
        return 0
    ts = now or datetime.now(tz=UTC)
    removed = 0
    for path in preview_dir.glob("*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            path.unlink(missing_ok=True)
            removed += 1
            continue
        if not isinstance(record, dict) or _preview_record_expired(record, now=ts):
            path.unlink(missing_ok=True)
            removed += 1
    return removed


def _load_stored_preview(preview_hash: str) -> dict[str, Any] | None:
    safe_hash = validate_preview_hash(preview_hash)
    path = _preview_store_dir() / f"{safe_hash}.json"
    if not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(record, dict):
        path.unlink(missing_ok=True)
        return None
    if _preview_record_expired(record):
        path.unlink(missing_ok=True)
        return None
    return record


def _consume_stored_preview(preview_hash: str) -> None:
    """commit 成功後に preview を削除し、同一 hash の二重 commit を防ぐ."""
    safe_hash = validate_preview_hash(preview_hash)
    path = _preview_store_dir() / f"{safe_hash}.json"
    path.unlink(missing_ok=True)


def _current_budget_as_profile(current: _CurrentBudget) -> dict[str, Any]:
    """``_CurrentBudget`` を mutation 適用用の最小プロファイル dict へ変換する."""
    return {
        "max_bet_per_race": current.max_bet_per_race,
        "max_bet_per_day": current.max_bet_per_day,
        "kelly_bankroll": current.kelly_bankroll,
    }


def preview_portfolio_mutation(
    request: PortfolioMutationPreviewRequest,
    *,
    user_id: str | None = None,
) -> PortfolioMutationPreviewResponse:
    """mutation の影響プレビューを計算し preview_hash を返す."""
    purge_expired_preview_files()
    current = _resolve_current_budget(user_id)
    before_max = current.max_bet_per_race
    before_kelly = current.kelly_bankroll
    updated = _apply_mutation_to_profile(_current_budget_as_profile(current), request)
    after_max = int(updated.get("max_bet_per_race", before_max))
    after_kelly = int(updated.get("kelly_bankroll", before_kelly))
    delta_jpy = after_max - before_max
    delta_pct = (delta_jpy / before_max * 100.0) if before_max > 0 else 0.0
    stake_before, stake_after = _compute_past_4_week_avg_stake(after_max, current_max=before_max)
    adoption_gate = _build_adoption_gate_relation(max_bet_delta_jpy=delta_jpy)
    weekly_kelly_sync = (
        _weekly_kelly_sync_info(_load_latest_weekly_kelly_recommendation())
        if request.mutation_kind == "bankroll_adjustment"
        else None
    )
    expires_at = (datetime.now(tz=UTC) + PREVIEW_TTL).isoformat()
    payload = _canonical_preview_payload(request=request, before_max=before_max, after_max=after_max)
    preview_hash = _preview_hash(payload)
    response = PortfolioMutationPreviewResponse(
        preview_hash=preview_hash,
        mutation_kind=request.mutation_kind,
        max_bet_per_race_before_jpy=before_max,
        max_bet_per_race_after_jpy=after_max,
        max_bet_per_race_delta_jpy=delta_jpy,
        max_bet_per_race_delta_pct=round(delta_pct, 4),
        kelly_bankroll_before_jpy=before_kelly,
        kelly_bankroll_after_jpy=after_kelly,
        past_4_week_avg_stake_before_jpy=stake_before,
        past_4_week_avg_stake_after_jpy=stake_after,
        adoption_gate=adoption_gate,
        weekly_kelly_sync=weekly_kelly_sync,
        expires_at=expires_at,
    )
    _store_preview(preview_hash=preview_hash, payload=payload, response=response)
    logger.info("mutation preview を生成", preview_hash=preview_hash, mutation_kind=request.mutation_kind)
    return response


def _commit_to_user_budget(
    *,
    user_id: str,
    current: _CurrentBudget,
    preview_request: PortfolioMutationPreviewRequest,
    safe_hash: str,
    mutation_kind: MutationKind,
) -> PortfolioMutationCommitResponse:
    """per-user 予算 (``users`` テーブル) を正本として mutation を確定する."""
    updated = _apply_mutation_to_profile(_current_budget_as_profile(current), preview_request)
    new_race = int(updated.get("max_bet_per_race", current.max_bet_per_race))
    new_day = int(updated.get("max_bet_per_day", current.max_bet_per_day))
    new_kelly = int(updated.get("kelly_bankroll", current.kelly_bankroll))
    update_user_budget(
        user_id=user_id,
        kelly_bankroll_jpy=new_kelly,
        max_bet_per_race_jpy=new_race,
        max_bet_per_day_jpy=new_day,
    )
    logger.info(
        "per-user 予算 mutation を適用",
        user_id=user_id,
        mutation_kind=mutation_kind,
        max_bet_per_race=new_race,
        max_bet_per_day=new_day,
        kelly_bankroll=new_kelly,
    )
    return PortfolioMutationCommitResponse(
        preview_hash=safe_hash,
        mutation_kind=mutation_kind,
        applied_at=_now_iso(),
        runtime_override_path=f"users:{user_id}",
    )


def _commit_to_global_override(
    *,
    preview_request: PortfolioMutationPreviewRequest,
    safe_hash: str,
    mutation_kind: MutationKind,
) -> PortfolioMutationCommitResponse:
    """app-db 未接続時のフォールバック: グローバル runtime override へ書き込む."""
    budget_base = _load_budget_profile()
    updated = _apply_mutation_to_profile(_load_effective_budget_profile(), preview_request)
    override_path = _runtime_override_path()
    delta = runtime_override_delta_from_effective(updated, budget_base=budget_base)
    _write_runtime_override_delta(delta, override_path)
    from vanguard.services.prediction_service import invalidate_portfolio_params_cache

    invalidate_portfolio_params_cache()
    logger.info("mutation commit を適用 (global override)", preview_hash=safe_hash, path=str(override_path))
    return PortfolioMutationCommitResponse(
        preview_hash=safe_hash,
        mutation_kind=mutation_kind,
        applied_at=_now_iso(),
        runtime_override_path=str(override_path),
    )


def commit_portfolio_mutation(
    request: PortfolioMutationCommitRequest,
    *,
    user_id: str | None = None,
) -> PortfolioMutationCommitResponse:
    """preview_hash 検証後に mutation を確定する。per-user 予算を正本とする (D10)."""
    if not request.preview_hash.strip():
        msg = "preview_hash が必須である"
        raise ValueError(msg)
    try:
        safe_hash = validate_preview_hash(request.preview_hash)
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    stored = _load_stored_preview(safe_hash)
    if stored is None:
        msg = "preview_hash が無効または期限切れである"
        raise ValueError(msg)
    stored_payload = stored.get("payload", {})
    if stored_payload.get("mutation_kind") != request.mutation_kind:
        msg = "preview_hash と mutation_kind が一致しない"
        raise ValueError(msg)
    preview_request = PortfolioMutationPreviewRequest.model_validate(stored_payload.get("request", {}))

    current = _resolve_current_budget(user_id)
    if current.source == "user" and user_id is not None:
        response = _commit_to_user_budget(
            user_id=user_id,
            current=current,
            preview_request=preview_request,
            safe_hash=safe_hash,
            mutation_kind=request.mutation_kind,
        )
    else:
        response = _commit_to_global_override(
            preview_request=preview_request,
            safe_hash=safe_hash,
            mutation_kind=request.mutation_kind,
        )
    _consume_stored_preview(safe_hash)
    return response
