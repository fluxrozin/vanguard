"""予測実行関連の API エンドポイント."""

from fastapi import APIRouter, HTTPException, status

from vanguard.models.prediction import (
    JobStatusResponse,
    LatestPredictionResponse,
    PredictRaceAccepted,
    PredictRaceRequest,
    RefreshRaceResponse,
    SingleRaceOptionPresetsResponse,
    SingleRaceUiOverridesEnvelope,
)
from vanguard.services.prediction_service import (
    get_job_status,
    get_latest_prediction,
    get_prediction_by_version,
    get_single_race_option_presets,
    refresh_race_data,
    start_prediction_job,
)
from vanguard.services.single_race_ui_overrides_store import (
    read_single_race_ui_overrides_envelope,
    write_single_race_ui_overrides,
)

router = APIRouter(tags=["predictions"])


@router.get("/predictions/single-race-options", response_model=SingleRaceOptionPresetsResponse)
def fetch_single_race_option_presets() -> SingleRaceOptionPresetsResponse:
    """単体レース最適化モードのプリセット一覧を取得する."""
    return get_single_race_option_presets()


@router.get(
    "/predictions/single-race-ui-overrides",
    response_model=SingleRaceUiOverridesEnvelope,
)
def fetch_single_race_ui_overrides() -> SingleRaceUiOverridesEnvelope:
    """単体レース UI 用の保存済みプリセット (JSON) を取得する."""
    return read_single_race_ui_overrides_envelope()


@router.put(
    "/predictions/single-race-ui-overrides",
    response_model=SingleRaceUiOverridesEnvelope,
)
def put_single_race_ui_overrides(
    body: SingleRaceOptionPresetsResponse,
) -> SingleRaceUiOverridesEnvelope:
    """単体レース UI 用プリセットを JSON に保存する."""
    try:
        write_single_race_ui_overrides(body)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "SINGLE_RACE_UI_OVERRIDES_DISABLED",
                "message": str(exc),
                "details": {},
            },
        ) from exc
    return read_single_race_ui_overrides_envelope()


@router.post("/races/{race_id}/refresh", response_model=RefreshRaceResponse)
def refresh_race(race_id: str) -> RefreshRaceResponse:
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
def predict_race(race_id: str, req: PredictRaceRequest) -> PredictRaceAccepted:
    """対象レースの予測ジョブを起動する."""
    try:
        return start_prediction_job(
            race_id=race_id,
            allow_fallback=bool(req.allow_fallback),
            strategy_mode=req.strategy_mode,
            single_race_overrides=req.single_race_overrides,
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
def fetch_job_status(job_id: str) -> JobStatusResponse:
    """ジョブ状態を取得する."""
    job = get_job_status(job_id=job_id)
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
def fetch_latest_prediction(race_id: str) -> LatestPredictionResponse:
    """対象レースの直近予測結果を取得する."""
    latest = get_latest_prediction(race_id=race_id)
    if latest is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "直近予測が存在しない",
                "details": {"race_id": race_id},
            },
        )
    return latest


@router.get("/races/{race_id}/prediction/{prediction_version}", response_model=LatestPredictionResponse)
def fetch_prediction_by_version(race_id: str, prediction_version: str) -> LatestPredictionResponse:
    """対象レースの指定バージョン予測結果を取得する."""
    prediction = get_prediction_by_version(race_id=race_id, prediction_version=prediction_version)
    if prediction is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "指定予測が存在しない",
                "details": {"race_id": race_id, "prediction_version": prediction_version},
            },
        )
    return prediction
