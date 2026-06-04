"""予測実行関連の API エンドポイント."""

from typing import Annotated, NoReturn

import structlog
from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response, status

from vanguard.api.deprecation import attach_single_race_deprecation, raise_single_race_gone
from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.models.prediction import (
    ClearProAdoptedPredictionResponse,
    EvaluatePredictionRequest,
    JobStatusResponse,
    LatestPredictionResponse,
    PredictionEvaluationResponse,
    PredictionSnapshotDeleteResponse,
    PredictionSnapshotListItem,
    PredictRaceAccepted,
    PredictRaceRequest,
    ProAdoptedPredictionResponse,
    PutProAdoptedPredictionRequest,
    RefreshRaceResponse,
    SingleRaceOptionPresetsResponse,
    SingleRaceUiOverridesEnvelope,
)
from vanguard.services.dev_debug_service import attach_prediction_dev_debug, dev_debug_requested
from vanguard.services.evaluation_snapshot_store import (
    read_evaluation_snapshot,
    write_evaluation_snapshot,
)
from vanguard.services.prediction_evaluation_service import (
    enrich_pro_prediction_snapshot_list,
    ensure_pro_prediction_evaluations,
    evaluate_stored_prediction,
)
from vanguard.services.prediction_service import (
    clear_pro_adopted_prediction_for_race,
    get_job_status,
    get_latest_prediction,
    get_prediction_by_version,
    get_pro_adopted_prediction,
    list_user_prediction_snapshots,
    refresh_race_data,
    remove_all_prediction_snapshots,
    remove_prediction_snapshot,
    set_pro_adopted_prediction,
    start_prediction_job,
)

router = APIRouter(tags=["predictions"])
logger = structlog.get_logger(__name__)


@router.get(
    "/predictions/single-race-options",
    response_model=SingleRaceOptionPresetsResponse,
    deprecated=True,
)
def fetch_single_race_option_presets(response: Response) -> NoReturn:
    """単体レース最適化モードのプリセット一覧を取得する (Stage 4: 410 Gone)."""
    del response
    raise_single_race_gone()


@router.get(
    "/predictions/single-race-ui-overrides",
    response_model=SingleRaceUiOverridesEnvelope,
    deprecated=True,
)
def fetch_single_race_ui_overrides(response: Response) -> NoReturn:
    """単体レース UI 用の保存済みプリセット (JSON) を取得する (Stage 4: 410 Gone)."""
    del response
    raise_single_race_gone()


@router.put(
    "/predictions/single-race-ui-overrides",
    response_model=SingleRaceUiOverridesEnvelope,
    deprecated=True,
)
def put_single_race_ui_overrides(
    body: SingleRaceOptionPresetsResponse,
    response: Response,
) -> NoReturn:
    """単体レース UI 用プリセットを JSON に保存する (Stage 4: 410 Gone)."""
    del body, response
    raise_single_race_gone()


@router.post("/races/{race_id}/refresh", response_model=RefreshRaceResponse)
def refresh_race(
    race_id: str,
    _user: Annotated[UserContext, Depends(get_current_user)],
) -> RefreshRaceResponse:
    """対象レースの最新データを再同期する."""
    try:
        return refresh_race_data(race_id=race_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "RACE_NOT_FOUND",
                "message": str(exc),
                "details": {"race_id": race_id},
            },
        ) from exc


@router.post("/races/{race_id}/predict", response_model=PredictRaceAccepted, status_code=status.HTTP_202_ACCEPTED)
def predict_race(
    race_id: str,
    req: PredictRaceRequest,
    response: Response,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictRaceAccepted:
    """対象レースの予測ジョブを起動する."""
    if req.strategy_mode == "single_race_opt":
        attach_single_race_deprecation(response)
    try:
        return start_prediction_job(
            user_id=user.user_id,
            race_id=race_id,
            allow_fallback=bool(req.allow_fallback),
            strategy_mode=req.strategy_mode,
            single_race_overrides=req.single_race_overrides,
            single_race_preset=req.single_race_preset,
            pro_race_tactic=req.pro_race_tactic,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "RACE_NOT_FOUND",
                "message": str(exc),
                "details": {"race_id": race_id},
            },
        ) from exc


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
def fetch_job_status(
    job_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> JobStatusResponse:
    """ジョブ状態を取得する."""
    job = get_job_status(job_id=job_id, user_id=user.user_id)
    if job is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "JOB_NOT_FOUND",
                "message": "ジョブが見つからない",
                "details": {"job_id": job_id},
            },
        )
    return job


@router.get("/races/{race_id}/prediction/latest", response_model=LatestPredictionResponse)
def fetch_latest_prediction(
    race_id: str,
    request: Request,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> LatestPredictionResponse:
    """対象レースの直近予測結果を取得する."""
    latest = get_latest_prediction(user_id=user.user_id, race_id=race_id)
    if latest is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "直近予測が存在しない",
                "details": {"race_id": race_id},
            },
        )
    if dev_debug_requested(request):
        return attach_prediction_dev_debug(latest)
    return latest


@router.get(
    "/races/{race_id}/prediction/snapshots",
    response_model=list[PredictionSnapshotListItem],
)
def fetch_prediction_snapshots(
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> list[PredictionSnapshotListItem]:
    """ディスク保存済みとメモリキャッシュを統合した予測スナップショット一覧を返す (新しい順)."""
    rows = list_user_prediction_snapshots(user_id=user.user_id, race_id=race_id)
    return enrich_pro_prediction_snapshot_list(
        user_id=user.user_id,
        race_id=race_id,
        rows=rows,
    )


@router.get(
    "/races/{race_id}/prediction/adopted",
    response_model=ProAdoptedPredictionResponse,
)
def fetch_pro_adopted_prediction(
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> ProAdoptedPredictionResponse:
    """PRO レースの採用予測メタデータを返す."""
    adopted = get_pro_adopted_prediction(user_id=user.user_id, race_id=race_id)
    if adopted is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "ADOPTED_PREDICTION_NOT_FOUND",
                "message": "採用予測が設定されていない",
                "details": {"race_id": race_id},
            },
        )
    return adopted


@router.put(
    "/races/{race_id}/prediction/adopted",
    response_model=ProAdoptedPredictionResponse,
)
def put_pro_adopted_prediction(
    race_id: str,
    body: PutProAdoptedPredictionRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> ProAdoptedPredictionResponse:
    """PRO レースの採用予測を手動指定する."""
    try:
        return set_pro_adopted_prediction(
            user_id=user.user_id,
            race_id=race_id,
            prediction_version=body.prediction_version,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_ADOPTED_PREDICTION",
                "message": str(exc),
                "details": {"race_id": race_id, "prediction_version": body.prediction_version},
            },
        ) from exc


@router.delete(
    "/races/{race_id}/prediction/adopted",
    response_model=ClearProAdoptedPredictionResponse,
)
def delete_pro_adopted_prediction(
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> ClearProAdoptedPredictionResponse:
    """PRO レースの採用予測を手動解除する."""
    cleared = clear_pro_adopted_prediction_for_race(user_id=user.user_id, race_id=race_id)
    if not cleared:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "ADOPTED_PREDICTION_NOT_FOUND",
                "message": "採用予測が設定されていない",
                "details": {"race_id": race_id},
            },
        )
    return ClearProAdoptedPredictionResponse()


@router.delete(
    "/races/{race_id}/prediction/snapshots",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_all_prediction_snapshots_endpoint(
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """対象レースの予測履歴をすべて削除する."""
    return _delete_all_prediction_snapshots(user_id=user.user_id, race_id=race_id)


@router.post(
    "/races/{race_id}/prediction/snapshots/delete",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_all_prediction_snapshots_post_endpoint(
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """対象レースの予測履歴をすべて削除する (DELETE 非対応プロキシ向け)."""
    return _delete_all_prediction_snapshots(user_id=user.user_id, race_id=race_id)


def _delete_all_prediction_snapshots(*, user_id: str, race_id: str) -> PredictionSnapshotDeleteResponse:
    deleted_versions = remove_all_prediction_snapshots(user_id=user_id, race_id=race_id)
    return PredictionSnapshotDeleteResponse(
        race_id=race_id,
        deleted_count=len(deleted_versions),
        deleted_versions=deleted_versions,
    )


@router.delete(
    "/races/{race_id}/prediction/{prediction_version}",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_prediction_snapshot_endpoint(
    race_id: str,
    prediction_version: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """対象レースの指定版予測履歴を削除する."""
    return _delete_prediction_snapshot(
        user_id=user.user_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )


@router.post(
    "/races/{race_id}/prediction/{prediction_version}/delete",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_prediction_snapshot_post_endpoint(
    race_id: str,
    prediction_version: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """対象レースの指定版予測履歴を削除する (DELETE 非対応プロキシ向け)."""
    return _delete_prediction_snapshot(
        user_id=user.user_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )


def _delete_prediction_snapshot(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str,
) -> PredictionSnapshotDeleteResponse:
    try:
        deleted = remove_prediction_snapshot(
            user_id=user_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_PREDICTION_VERSION",
                "message": str(exc),
                "details": {"race_id": race_id, "prediction_version": prediction_version},
            },
        ) from exc
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "指定予測が存在しない",
                "details": {"race_id": race_id, "prediction_version": prediction_version},
            },
        )
    return PredictionSnapshotDeleteResponse(
        race_id=race_id,
        deleted_count=1,
        deleted_versions=[prediction_version],
    )


@router.get("/races/{race_id}/prediction/{prediction_version}", response_model=LatestPredictionResponse)
def fetch_prediction_by_version(
    race_id: str,
    prediction_version: str,
    request: Request,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> LatestPredictionResponse:
    """対象レースの指定バージョン予測結果を取得する."""
    prediction = get_prediction_by_version(
        user_id=user.user_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if prediction is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "指定予測が存在しない",
                "details": {"race_id": race_id, "prediction_version": prediction_version},
            },
        )
    if dev_debug_requested(request):
        return attach_prediction_dev_debug(prediction)
    return prediction


@router.get(
    "/races/{race_id}/prediction/{prediction_version}/evaluation",
    response_model=PredictionEvaluationResponse,
)
def fetch_stored_prediction_evaluation(
    race_id: str,
    prediction_version: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionEvaluationResponse:
    """ディスク保存済みの評価結果を返す (未保存時は 404)."""
    ensure_pro_prediction_evaluations(user_id=user.user_id, race_id=race_id)
    stored = read_evaluation_snapshot(
        user_id=user.user_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if stored is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "EVALUATION_NOT_FOUND",
                "message": "保存済み評価が存在しない",
                "details": {"race_id": race_id, "prediction_version": prediction_version},
            },
        )
    return stored


@router.post(
    "/races/{race_id}/prediction/evaluate",
    response_model=PredictionEvaluationResponse,
)
def evaluate_prediction_endpoint(
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
    body: Annotated[EvaluatePredictionRequest | None, Body()] = None,
) -> PredictionEvaluationResponse:
    """保存済み BET 予測の購入候補を確定払戻と突合せし回収率等を返す."""
    req = body or EvaluatePredictionRequest()
    try:
        ensure_pro_prediction_evaluations(user_id=user.user_id, race_id=race_id)
        result = evaluate_stored_prediction(
            user_id=user.user_id,
            race_id=race_id,
            prediction_version=req.prediction_version,
        )
        try:
            write_evaluation_snapshot(user_id=user.user_id, evaluation=result)
        except OSError as exc:
            logger.warning(
                "評価スナップショットの保存に失敗した",
                race_id=race_id,
                prediction_version=result.prediction_version,
                error=str(exc),
            )
        return result
    except ValueError as exc:
        code = str(exc)
        if code == "PREDICTION_NOT_FOUND":
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "PREDICTION_NOT_FOUND",
                    "message": "評価対象の予測が存在しない",
                    "details": {"race_id": race_id},
                },
            ) from exc
        if code == "PAYOUTS_NOT_FOUND":
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "PAYOUTS_NOT_FOUND",
                    "message": "当該レースの確定払戻がデータベースにない",
                    "details": {"race_id": race_id},
                },
            ) from exc
        if code in {"EVALUATION_NOT_APPLICABLE", "RACE_MISMATCH"}:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": code,
                    "message": "評価の対象外である(見送り・チケットなし・レース不一致など)",
                    "details": {"race_id": race_id},
                },
            ) from exc
        raise HTTPException(
            status_code=500,
            detail={
                "code": "EVALUATION_ERROR",
                "message": "評価処理でエラーが発生した",
                "details": {"race_id": race_id},
            },
        ) from exc
