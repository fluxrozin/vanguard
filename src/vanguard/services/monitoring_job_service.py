"""週次パイプライン等のホストジョブ起動 (明示的に有効化したときのみ)."""

from __future__ import annotations

import subprocess
import uuid
from pathlib import Path
from threading import Lock, Thread
from typing import Final

import structlog

from vanguard.config import settings_api
from vanguard.models.monitoring_job import (
    WeeklyPipelineJobAccepted,
    WeeklyPipelineJobRequest,
    WeeklyPipelineJobStatusResponse,
)

logger = structlog.get_logger()

_LOG_TAIL_MAX: Final[int] = 8000
_jobs: dict[str, WeeklyPipelineJobStatusResponse] = {}
_jobs_lock = Lock()


class MonitoringJobsDisabledError(Exception):
    """ホストジョブが無効のときに送出する."""


class WeeklyPipelinePathError(ValueError):
    """パス検証失敗."""


def monitoring_jobs_enabled() -> bool:
    """UI/API からホストコマンドを起動してよいか."""
    return bool(settings_api.monitoring_jobs_enabled)


def _validate_repo_relative(path_str: str, *, allowed_prefix_posix: str) -> str:
    """リポジトリルート相対パスを検証し、POSIX 形式の相対パス文字列を返す."""
    raw = Path(path_str)
    if raw.is_absolute():
        msg = "絶対パスは指定できない"
        raise WeeklyPipelinePathError(msg)
    if ".." in raw.parts:
        msg = "パスに .. を含めないこと"
        raise WeeklyPipelinePathError(msg)
    cwd = Path.cwd().resolve()
    resolved = (cwd / raw).resolve()
    if not resolved.is_relative_to(cwd):
        msg = "リポジトリ外のパスは指定できない"
        raise WeeklyPipelinePathError(msg)
    rel = resolved.relative_to(cwd).as_posix()
    if not rel.startswith(allowed_prefix_posix):
        msg = f"パスは {allowed_prefix_posix!s} で始まる必要がある"
        raise WeeklyPipelinePathError(msg)
    return rel


def _build_weekly_pipeline_command(req: WeeklyPipelineJobRequest) -> list[str]:
    run_rel = _validate_repo_relative(req.run_config_path, allowed_prefix_posix="configs/backtest/")
    odds_rel = _validate_repo_relative(req.confirmed_odds_source, allowed_prefix_posix="artifacts/confirmed_odds/")
    if not run_rel.endswith(".toml"):
        msg = "run_config_path は .toml であること"
        raise WeeklyPipelinePathError(msg)
    if not odds_rel.endswith(".csv"):
        msg = "confirmed_odds_source は .csv であること"
        raise WeeklyPipelinePathError(msg)

    cmd: list[str] = [
        "uv",
        "run",
        "task",
        "analysis:run-weekly-pipeline",
        "--",
        "--week-label",
        req.week_label,
        "--run-config-path",
        run_rel,
        "--confirmed-odds-source",
        odds_rel,
    ]
    if req.count_for_cg1:
        cmd.append("--count-for-cg1")
    return cmd


def _tail_text(text: str, *, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[-max_chars:]


def _run_weekly_pipeline_subprocess(
    job_id: str,
    cmd: list[str],
    *,
    week_label: str,
    started_at: str,
) -> None:
    """バックグラウンドスレッドから subprocess を実行し、ジョブ状態を更新する."""
    cwd = Path.cwd()
    try:
        completed = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        out = (completed.stdout or "") + ("\n--- stderr ---\n" if completed.stderr else "") + (completed.stderr or "")
        log_tail = _tail_text(out, max_chars=_LOG_TAIL_MAX) if out else None
        status: WeeklyPipelineJobStatusResponse = WeeklyPipelineJobStatusResponse(
            job_id=job_id,
            job_kind="weekly_pipeline",
            status="succeeded" if completed.returncode == 0 else "failed",
            week_label=week_label,
            started_at=started_at,
            finished_at=_utc_now_iso(),
            exit_code=int(completed.returncode),
            command=list(cmd),
            log_tail=log_tail,
        )
        logger.info(
            "週次パイプラインジョブが完了",
            job_id=job_id,
            exit_code=completed.returncode,
        )
    except Exception:
        logger.exception("週次パイプラインジョブが例外終了", job_id=job_id)
        status = WeeklyPipelineJobStatusResponse(
            job_id=job_id,
            job_kind="weekly_pipeline",
            status="failed",
            week_label=week_label,
            started_at=started_at,
            finished_at=_utc_now_iso(),
            exit_code=None,
            command=list(cmd),
            log_tail=None,
        )
    with _jobs_lock:
        _jobs[job_id] = status


def _utc_now_iso() -> str:
    from datetime import UTC, datetime

    return datetime.now(UTC).isoformat()


def start_weekly_pipeline_job(req: WeeklyPipelineJobRequest) -> WeeklyPipelineJobAccepted:
    """週次パイプラインを非同期で起動する."""
    if not monitoring_jobs_enabled():
        msg = "VANGUARD_MONITORING_JOBS_ENABLED が true でないためホストジョブを起動できない"
        raise MonitoringJobsDisabledError(msg)

    cmd = _build_weekly_pipeline_command(req)
    job_id = f"wp_job_{uuid.uuid4().hex[:12]}"
    started_at = _utc_now_iso()

    with _jobs_lock:
        _jobs[job_id] = WeeklyPipelineJobStatusResponse(
            job_id=job_id,
            job_kind="weekly_pipeline",
            status="running",
            week_label=req.week_label,
            started_at=started_at,
            command=list(cmd),
        )

    thread = Thread(
        target=_run_weekly_pipeline_subprocess,
        args=(job_id, cmd),
        kwargs={"week_label": req.week_label, "started_at": started_at},
        daemon=True,
        name=f"weekly-pipeline-{job_id}",
    )
    thread.start()
    logger.info("週次パイプラインジョブを起動", job_id=job_id, week_label=req.week_label)
    return WeeklyPipelineJobAccepted(job_id=job_id)


def get_weekly_pipeline_job_status(job_id: str) -> WeeklyPipelineJobStatusResponse | None:
    """ジョブ状態を返す。存在しなければ None."""
    with _jobs_lock:
        return _jobs.get(job_id)
