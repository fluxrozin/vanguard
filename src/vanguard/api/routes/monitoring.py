"""週次運用状況の API エンドポイント."""

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, status

from vanguard.models.monitoring_job import (
    WeeklyPipelineJobAccepted,
    WeeklyPipelineJobRequest,
    WeeklyPipelineJobStatusResponse,
)
from vanguard.services.monitoring_job_service import (
    MonitoringJobsDisabledError,
    WeeklyPipelinePathError,
    get_weekly_pipeline_job_status,
    start_weekly_pipeline_job,
)

router = APIRouter(prefix="/monitoring", tags=["monitoring"])

_MVP_WEEKLY_BASE = Path("artifacts/monitoring/mvp_weekly")


def _load_json(path: Path) -> dict[str, Any]:
    """JSON ファイルを読み込む。ファイルが存在しない場合は 404 を返す."""
    if not path.exists():
        raise HTTPException(status_code=404, detail="週次運用データが見つからない")
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        raise HTTPException(status_code=500, detail=f"週次運用データの読み込みに失敗した: {e!s}") from e


@router.get("/weekly/progress")
def get_weekly_progress() -> dict[str, Any]:
    """週次運用の進捗(progress.json)の要約を返す.

    CG1 累積件数、直近推奨アクション、ガードレール状態を返す。
    entries は省略し、直近の週次サマリは /weekly/latest で取得すること。
    """
    progress_path = _MVP_WEEKLY_BASE / "progress.json"
    data = _load_json(progress_path)

    # 要約のみ返す(entries は大きいため省略)
    summary: dict[str, Any] = {
        "generated_at": data.get("generated_at"),
        "cg1_target_n_bets": data.get("cg1_target_n_bets"),
        "cg1_cumulative_n_bets": data.get("cg1_cumulative_n_bets"),
        "cg1_progress_rate": data.get("cg1_progress_rate"),
        "latest_no_bet_rate": data.get("latest_no_bet_rate"),
        "latest_no_bet_reason_top": data.get("latest_no_bet_reason_top"),
        "latest_consecutive_no_bet_races": data.get("latest_consecutive_no_bet_races"),
        "latest_guardrail_triggered": data.get("latest_guardrail_triggered"),
        "latest_guardrail_reasons": data.get("latest_guardrail_reasons"),
        "latest_rollback_status": data.get("latest_rollback_status"),
        "latest_rollback_reason": data.get("latest_rollback_reason"),
    }
    return summary


@router.get("/weekly/latest")
def get_weekly_latest() -> dict[str, Any]:
    """最新週の週次サマリ({week_label}.json)を返す.

    progress.json の entries から最新の week_label を特定し、
    対応する {week_label}.json を読み込む. 該当ファイルが無い場合は progress の
    最新エントリ情報のみ返す.
    """
    progress_path = _MVP_WEEKLY_BASE / "progress.json"
    progress = _load_json(progress_path)

    entries = progress.get("entries", [])
    if not entries:
        return {
            "week_label": None,
            "message": "週次データがまだ記録されていない",
            "progress_summary": {
                "generated_at": progress.get("generated_at"),
                "cg1_cumulative_n_bets": progress.get("cg1_cumulative_n_bets"),
            },
        }

    latest_entry = entries[-1]
    week_label = latest_entry.get("week_label")
    if not week_label:
        return {
            "week_label": None,
            "progress_latest_entry": latest_entry,
        }

    week_path = _MVP_WEEKLY_BASE / f"{week_label}.json"
    if week_path.exists():
        return _load_json(week_path)

    # ファイルが無い場合は progress の最新エントリを返す
    return {
        "week_label": week_label,
        "source": "progress_entries",
        "entry": latest_entry,
        "message": f"{week_label}.json が存在しないため progress のエントリを返す",
    }


@router.post(
    "/jobs/weekly-pipeline",
    response_model=WeeklyPipelineJobAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def post_weekly_pipeline_job(body: WeeklyPipelineJobRequest) -> WeeklyPipelineJobAccepted:
    """週次パイプラインをホスト上で非同期起動する.

    既定では無効である。`.env` に ``VANGUARD_MONITORING_JOBS_ENABLED=true`` を設定し、
    API をリポジトリルートで起動した環境でのみ利用する。
    """
    try:
        return start_weekly_pipeline_job(body)
    except MonitoringJobsDisabledError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "MONITORING_JOBS_DISABLED",
                "message": str(exc),
            },
        ) from exc
    except WeeklyPipelinePathError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "code": "WEEKLY_PIPELINE_PATH_INVALID",
                "message": str(exc),
            },
        ) from exc


@router.get("/jobs/{job_id}", response_model=WeeklyPipelineJobStatusResponse)
def get_monitoring_job(job_id: str) -> WeeklyPipelineJobStatusResponse:
    """週次パイプラインジョブの状態を返す."""
    st = get_weekly_pipeline_job_status(job_id)
    if st is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ジョブが見つからない")
    return st
