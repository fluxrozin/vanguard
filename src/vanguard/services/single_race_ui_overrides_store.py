"""単体レース最適化 UI プリセットの JSON 永続化."""

from __future__ import annotations

import json

import structlog
from pydantic import ValidationError

from vanguard.config import settings_api
from vanguard.models.prediction import (
    SingleRaceOptionPresetsResponse,
    SingleRaceUiOverridesEnvelope,
)

logger = structlog.get_logger(__name__)


def read_single_race_ui_overrides_envelope() -> SingleRaceUiOverridesEnvelope:
    """設定パスに応じて保存済みプリセットを読む."""
    path = settings_api.single_race_ui_overrides_path
    if path is None:
        return SingleRaceUiOverridesEnvelope(persistence_enabled=False, presets=None)
    if not path.is_file():
        return SingleRaceUiOverridesEnvelope(persistence_enabled=True, presets=None)
    raw = path.read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
        presets = SingleRaceOptionPresetsResponse.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        logger.warning(
            "単体レース UI プリセット JSON の解析に失敗したため無視する",
            path=str(path),
            error=str(exc),
        )
        return SingleRaceUiOverridesEnvelope(persistence_enabled=True, presets=None)
    return SingleRaceUiOverridesEnvelope(persistence_enabled=True, presets=presets)


def write_single_race_ui_overrides(presets: SingleRaceOptionPresetsResponse) -> None:
    """プリセットを JSON に原子書き込みする."""
    path = settings_api.single_race_ui_overrides_path
    if path is None:
        raise ValueError("VANGUARD_SINGLE_RACE_UI_OVERRIDES_PATH が未設定である")
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = presets.model_dump_json(indent=2)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload + "\n", encoding="utf-8")
    tmp.replace(path)
