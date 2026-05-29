"""予測評価結果のディスク永続化 (予測スナップショットと同一ディレクトリのサイドカー JSON)."""

from __future__ import annotations

import json
from pathlib import Path

import structlog
from pydantic import ValidationError

from vanguard.models.prediction import PredictionEvaluationResponse
from vanguard.services.play_session_service import play_race_predictions_dir
from vanguard.services.prediction_snapshot_store import race_snapshot_dir_for_race

logger = structlog.get_logger(__name__)

_EVALUATION_SUFFIX = ".evaluation.json"


def _evaluation_path(*, user_id: str, race_id: str, prediction_version: str) -> Path:
    base = race_snapshot_dir_for_race(user_id=user_id, race_id=race_id)
    return base / f"{prediction_version}{_EVALUATION_SUFFIX}"


def play_evaluation_snapshot_path(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> Path:
    """PLAY 予測スナップショットと同じディレクトリの評価 JSON パス."""
    base = play_race_predictions_dir(session_id=session_id, race_id=race_id)
    return base / f"{prediction_version}{_EVALUATION_SUFFIX}"


def _write_evaluation_at_path(*, path: Path, evaluation: PredictionEvaluationResponse) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = evaluation.model_dump_json(indent=2)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload + "\n", encoding="utf-8")
    tmp.replace(path)


def _read_evaluation_at_path(
    *,
    path: Path,
    race_id: str,
    prediction_version: str,
) -> PredictionEvaluationResponse | None:
    if not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        ev = PredictionEvaluationResponse.model_validate(data)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        logger.warning(
            "評価スナップショット JSON の読込に失敗したため無視する",
            path=str(path),
            error=str(exc),
        )
        return None
    if ev.race_id != race_id or ev.prediction_version != prediction_version:
        logger.warning(
            "評価スナップショットの race_id / prediction_version がパスと一致しないため無視する",
            path=str(path),
            expected_race_id=race_id,
            file_race_id=ev.race_id,
            expected_prediction_version=prediction_version,
            file_prediction_version=ev.prediction_version,
        )
        return None
    return ev


def write_evaluation_snapshot(*, user_id: str, evaluation: PredictionEvaluationResponse) -> None:
    """評価結果を予測と同じレースディレクトリへ原子書き込みする."""
    path = _evaluation_path(
        user_id=user_id,
        race_id=evaluation.race_id,
        prediction_version=evaluation.prediction_version,
    )
    _write_evaluation_at_path(path=path, evaluation=evaluation)
    logger.info(
        "評価スナップショットを保存",
        path=str(path),
        user_id=user_id,
        race_id=evaluation.race_id,
        prediction_version=evaluation.prediction_version,
    )


def write_play_evaluation_snapshot(
    *,
    session_id: str,
    evaluation: PredictionEvaluationResponse,
) -> None:
    """PLAY 予測と同じディレクトリへ評価結果を原子書き込みする."""
    path = play_evaluation_snapshot_path(
        session_id=session_id,
        race_id=evaluation.race_id,
        prediction_version=evaluation.prediction_version,
    )
    _write_evaluation_at_path(path=path, evaluation=evaluation)
    logger.info(
        "PLAY 評価スナップショットを保存",
        path=str(path),
        session_id=session_id,
        race_id=evaluation.race_id,
        prediction_version=evaluation.prediction_version,
    )


def read_evaluation_snapshot(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str,
) -> PredictionEvaluationResponse | None:
    """ディスクから単一の保存済み評価を読む."""
    path = _evaluation_path(user_id=user_id, race_id=race_id, prediction_version=prediction_version)
    return _read_evaluation_at_path(path=path, race_id=race_id, prediction_version=prediction_version)


def read_play_evaluation_snapshot(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> PredictionEvaluationResponse | None:
    """PLAY セッション内の保存済み評価を読む."""
    path = play_evaluation_snapshot_path(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    return _read_evaluation_at_path(path=path, race_id=race_id, prediction_version=prediction_version)
