"""PRO 自動予測 — 1 user x 1 race の執行."""

from __future__ import annotations

import uuid
from contextlib import suppress
from dataclasses import dataclass
from datetime import date
from typing import Literal

import structlog

from vanguard.app_db.auto_predict_runs import (
    finish_auto_predict_run,
    get_auto_predict_run,
    insert_skipped_auto_predict_run,
    try_claim_auto_predict_run,
)
from vanguard.app_db.user_race_manual_lock import has_manual_prediction_lock
from vanguard.config import settings_auto_predict
from vanguard.exceptions import DbConnectionError
from vanguard.models.prediction import LatestPredictionResponse
from vanguard.models.race import RaceDetail
from vanguard.models.race_inference_cache import RaceInferenceCache
from vanguard.services.prediction_race_inference import ensure_race_inference_cache
from vanguard.services.prediction_service import (
    _build_data_version,
    _now_iso,
    execute_pro_prediction_for_user,
)

logger = structlog.get_logger()

AutoPredictOutcomeStatus = Literal["success", "skipped", "failed", "already_done", "busy"]


@dataclass(frozen=True, slots=True)
class AutoPredictOutcome:
    """自動予測 1 件の結果."""

    status: AutoPredictOutcomeStatus
    skip_reason: str | None = None
    error_message: str | None = None
    latest: LatestPredictionResponse | None = None


def run_auto_predict_for_user(
    *,
    user_id: str,
    detail: RaceDetail,
    inference_cache: RaceInferenceCache | None = None,
) -> AutoPredictOutcome:
    """active user 1 名分の自動 PRO 予測を実行する."""
    race_id = detail.race_id
    race_date = detail.race_date
    if race_date is None:
        return AutoPredictOutcome(status="failed", error_message="race_date が未設定")

    job_id = f"auto_{uuid.uuid4().hex[:12]}"

    try:
        if has_manual_prediction_lock(user_id=user_id, race_id=race_id, race_date=race_date):
            insert_skipped_auto_predict_run(
                user_id=user_id,
                race_id=race_id,
                race_date=race_date,
                skip_reason="manual_prediction_exists",
                job_id=job_id,
            )
            logger.info(
                "自動予測をスキップ (手動 lock)",
                user_id=user_id,
                race_id=race_id,
            )
            return AutoPredictOutcome(status="skipped", skip_reason="manual_prediction_exists")

        existing = get_auto_predict_run(user_id=user_id, race_id=race_id, race_date=race_date)
        if existing is not None and existing.status in ("success", "skipped"):
            return AutoPredictOutcome(status="already_done", skip_reason=existing.skip_reason)

        claim = try_claim_auto_predict_run(
            user_id=user_id,
            race_id=race_id,
            race_date=race_date,
            job_id=job_id,
        )
        if claim == "already_done":
            return AutoPredictOutcome(status="already_done")
        if claim != "claimed":
            return AutoPredictOutcome(status="busy")

        snapshot_at = _now_iso()
        data_version = _build_data_version(race_id=race_id, snapshot_at=snapshot_at)
        cache = inference_cache or ensure_race_inference_cache(
            detail=detail,
            data_version=data_version,
            snapshot_at=snapshot_at,
            allow_fallback=True,
        )
        latest = execute_pro_prediction_for_user(
            user_id=user_id,
            detail=detail,
            allow_fallback=True,
            strategy_mode="long_horizon",
            pro_race_tactic=None,
            prediction_source="auto",
            inference_cache=cache,
            snapshot_at=snapshot_at,
            record_manual_lock=False,
            persist_snapshot=True,
            update_memory_cache=True,
        )
        finish_auto_predict_run(
            user_id=user_id,
            race_id=race_id,
            race_date=race_date,
            status="success",
        )
        logger.info(
            "自動予測が成功",
            user_id=user_id,
            race_id=race_id,
            prediction_version=latest.prediction_version,
            decision=latest.decision,
        )
        return AutoPredictOutcome(status="success", latest=latest)
    except DbConnectionError as exc:
        logger.warning(
            "自動予測失敗 (app-db)",
            user_id=user_id,
            race_id=race_id,
            error=str(exc),
        )
        return AutoPredictOutcome(status="failed", error_message=str(exc))
    except Exception as exc:
        logger.exception(
            "自動予測失敗",
            user_id=user_id,
            race_id=race_id,
        )
        with suppress(DbConnectionError):
            finish_auto_predict_run(
                user_id=user_id,
                race_id=race_id,
                race_date=race_date,
                status="failed",
                error_message=str(exc),
            )
        return AutoPredictOutcome(status="failed", error_message=str(exc))


def run_auto_predict_poll_cycle(*, reference_date: date | None = None) -> None:
    """1 回分のポーリング — 当日レースを走査しウィンドウ内なら自動予測."""
    from datetime import datetime

    from vanguard.app_db.users import list_active_users
    from vanguard.config import settings_app_db
    from vanguard.services.prediction_service import _JST
    from vanguard.services.race_service import (
        compute_minutes_before_start,
        get_race_detail,
        get_races_by_date,
        is_t6_odds_ready,
    )

    if not settings_auto_predict.enabled:
        return
    if not settings_app_db.is_configured:
        logger.debug("app-db 未設定のため自動予測ポールをスキップ")
        return

    today = reference_date or datetime.now(_JST).date()
    settings = settings_auto_predict
    users = list_active_users()
    if not users:
        return

    races = get_races_by_date(today)
    for race in races:
        minutes = compute_minutes_before_start(race_date=today, start_time=race.start_time)
        if minutes is None:
            continue
        if not (settings.minutes_retry_until < minutes <= settings.minutes_before):
            continue

        ready, ratio = is_t6_odds_ready(
            race_id=race.race_id,
            starter_count=race.starter_count,
            coverage_ratio=settings.t6_coverage_ratio,
        )
        if not ready:
            logger.info(
                "t6 オッズ未到着 — 次 poll でリトライ",
                race_id=race.race_id,
                starter_count=race.starter_count,
                t6_ratio=round(ratio, 3),
                threshold=settings.t6_coverage_ratio,
            )
            continue

        detail = get_race_detail(race.race_id)
        if detail is None:
            continue

        snapshot_at = _now_iso()
        data_version = _build_data_version(race_id=race.race_id, snapshot_at=snapshot_at)
        try:
            cache = ensure_race_inference_cache(
                detail=detail,
                data_version=data_version,
                snapshot_at=snapshot_at,
                allow_fallback=True,
            )
        except Exception:
            logger.exception("推論キャッシュ構築失敗", race_id=race.race_id)
            continue

        logger.info(
            "自動予測バッチ開始",
            race_id=race.race_id,
            minutes_before=minutes,
            active_users=len(users),
        )
        for user in users:
            run_auto_predict_for_user(
                user_id=user.user_id,
                detail=detail,
                inference_cache=cache,
            )
