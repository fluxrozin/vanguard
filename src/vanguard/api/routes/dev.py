"""Dev UI 専用 API (read-only + dry-run)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.config import settings_api
from vanguard.models.dev_api_contract import DevPredictDryRunResponse
from vanguard.models.dev_inspection import (
    DayDevInvestigationReportResponse,
    DevPredictDryRunRequest,
    DevRaceSummaryResponse,
    RaceDevInspectionResponse,
    WeeklyNoBetDrilldownResponse,
)
from vanguard.models.prediction import LatestPredictionResponse
from vanguard.services.dev_debug_service import DEV_DEBUG_HEADER, dev_debug_requested
from vanguard.services.dev_inspection_service import (
    build_day_investigation_report,
    build_dev_race_summaries,
    build_race_inspection,
    load_weekly_no_bet_drilldown,
    run_dev_dry_run_prediction,
)
from vanguard.services.prediction_service import get_latest_prediction, get_prediction_by_version
from vanguard.services.preset_trial_runtime import TrialPresetNotEnabledError
from vanguard.services.tactic_profile import SealedProRaceTacticError

router = APIRouter(prefix="/dev", tags=["dev"])


def require_dev_ui(request: Request) -> None:
    """Dev UI が有効かつ Dev debug ヘッダーがあることを要求する (m-A6)."""
    if not settings_api.dev_ui_enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dev UI は無効")
    if not dev_debug_requested(request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Dev API には {DEV_DEBUG_HEADER}: 1 ヘッダーが必要",
        )


@router.get("/races/{race_id}/inspection", response_model=RaceDevInspectionResponse)
def get_race_dev_inspection(
    race_id: str,
    _dev: Annotated[None, Depends(require_dev_ui)],
    user: Annotated[UserContext, Depends(get_current_user)],
    prediction_version: Annotated[
        str | None,
        Query(description="調査対象の予測バージョン (未指定時は最新)"),
    ] = None,
) -> RaceDevInspectionResponse:
    """レース単位の Dev 監査 (データ品質・ゲート・ソース乖離)."""
    latest: LatestPredictionResponse | None
    if prediction_version:
        latest = get_prediction_by_version(
            user_id=user.user_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
        if latest is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "PREDICTION_NOT_FOUND",
                    "message": f"予測 {prediction_version} が見つからない",
                },
            )
    else:
        latest = get_latest_prediction(user_id=user.user_id, race_id=race_id)
    return build_race_inspection(race_id=race_id, latest=latest, include_source_divergence=True)


@router.post("/races/{race_id}/predict-dry-run", response_model=DevPredictDryRunResponse)
def post_race_predict_dry_run(
    race_id: str,
    body: DevPredictDryRunRequest,
    _dev: Annotated[None, Depends(require_dev_ui)],
    _user: Annotated[UserContext, Depends(get_current_user)],
) -> DevPredictDryRunResponse:
    """スナップショット保存なしの dry-run 予測."""
    try:
        return run_dev_dry_run_prediction(
            race_id=race_id,
            ui_prediction_mode=body.ui_prediction_mode,
            pro_race_tactic=body.pro_race_tactic,
            allow_fallback=body.allow_fallback,
        )
    except SealedProRaceTacticError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "code": "PRO_RACE_TACTIC_SEALED",
                "message": str(exc),
                "details": {"pro_race_tactic": body.pro_race_tactic},
            },
        ) from exc
    except TrialPresetNotEnabledError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "code": "TRIAL_PRESET_NOT_ENABLED",
                "message": str(exc),
                "details": {"pro_race_tactic": body.pro_race_tactic},
            },
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RACE_NOT_FOUND", "message": str(exc)},
        ) from exc


@router.get("/races/investigation-report", response_model=DayDevInvestigationReportResponse)
def get_day_dev_investigation_report(
    _dev: Annotated[None, Depends(require_dev_ui)],
    user: Annotated[UserContext, Depends(get_current_user)],
    date: Annotated[str, Query(description="レース開催日 YYYY-MM-DD")],
) -> DayDevInvestigationReportResponse:
    """指定日の全レースをコンパクト形式でまとめたデバッグレポート."""
    return build_day_investigation_report(user_id=user.user_id, race_date=date)


@router.get("/races/summary", response_model=DevRaceSummaryResponse)
def get_dev_race_summaries(
    _dev: Annotated[None, Depends(require_dev_ui)],
    user: Annotated[UserContext, Depends(get_current_user)],
    date: Annotated[str, Query(description="レース開催日 YYYY-MM-DD")],
) -> DevRaceSummaryResponse:
    """Dev レース一覧フィルタ用の予測サマリー."""
    return build_dev_race_summaries(user_id=user.user_id, race_date=date)


@router.get("/monitoring/weekly-no-bet-races", response_model=WeeklyNoBetDrilldownResponse)
def get_weekly_no_bet_drilldown(
    _dev: Annotated[None, Depends(require_dev_ui)],
    _user: Annotated[UserContext, Depends(get_current_user)],
    week_label: Annotated[str, Query(description="週ラベル (例: 2026w21)")],
) -> WeeklyNoBetDrilldownResponse:
    """週次 NO_BET レースのドリルダウン."""
    return load_weekly_no_bet_drilldown(week_label=week_label)
