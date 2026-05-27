"""race-meta 学習済みモデルのロードと推論 (Plan §5.9 Phase 2)."""

from __future__ import annotations

import pickle
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any, TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.race_meta_constants import PACE_SCENARIO_LABELS, RACE_META_FEATURE_COLUMNS


class PaceScenarioProb(TypedDict):
    """5 値ペースシナリオ確率 (合計 1.0)."""

    SUPER_HIGH: float
    HIGH: float
    MIDDLE: float
    SLOW: float
    SUPER_SLOW: float


class TrackBiasPred(TypedDict):
    """トラックバイアス予測 (連続値)."""

    inner_outer: float
    front_back: float


class RaceMetaPrediction(TypedDict):
    """``predict_race_meta`` の戻り値契約."""

    pace_scenario_prob: PaceScenarioProb
    pace_controller_horse_idx: int
    pace_controller_strength: float
    track_bias_pred: TrackBiasPred


def _uniform_pace_scenario() -> PaceScenarioProb:
    p = 1.0 / len(PACE_SCENARIO_LABELS)
    return PaceScenarioProb(
        SUPER_HIGH=p,
        HIGH=p,
        MIDDLE=p,
        SLOW=p,
        SUPER_SLOW=p,
    )


logger = structlog.get_logger()

DEFAULT_RACE_META_MODEL_DIR = Path("artifacts/race_meta/phase1/models")

_MODEL_NAMES: tuple[str, ...] = (
    "pace_scenario",
    "track_bias_inner_outer",
    "track_bias_front_back",
)

_bundle_lock = Lock()
_UNSET: object = object()
_cached_bundle: RaceMetaModelBundle | None | object = _UNSET


@dataclass(frozen=True, slots=True)
class RaceMetaModelBundle:
    """Phase 1 学習済み pickle 3 本の束."""

    model_dir: Path
    pace_scenario: Any
    track_bias_inner_outer: Any
    track_bias_front_back: Any


def resolve_race_meta_model_dir(model_dir: Path | None = None) -> Path:
    """モデルディレクトリを解決する (未指定時は Phase 1 既定)."""
    return model_dir if model_dir is not None else DEFAULT_RACE_META_MODEL_DIR


def load_race_meta_model_bundle(model_dir: Path | None = None) -> RaceMetaModelBundle | None:
    """pickle が揃っている場合のみモデル束を返す."""
    resolved = resolve_race_meta_model_dir(model_dir)
    paths = {name: resolved / f"{name}.pkl" for name in _MODEL_NAMES}
    if not all(path.is_file() for path in paths.values()):
        logger.info(
            "race-meta モデル未配置のためスタブ推論を使用",
            model_dir=str(resolved),
            missing=[name for name, path in paths.items() if not path.is_file()],
        )
        return None

    models = {name: pickle.loads(paths[name].read_bytes()) for name in _MODEL_NAMES}
    logger.info("race-meta モデルをロード", model_dir=str(resolved))
    return RaceMetaModelBundle(
        model_dir=resolved,
        pace_scenario=models["pace_scenario"],
        track_bias_inner_outer=models["track_bias_inner_outer"],
        track_bias_front_back=models["track_bias_front_back"],
    )


def get_cached_race_meta_model_bundle(
    *,
    model_dir: Path | None = None,
    reload: bool = False,
) -> RaceMetaModelBundle | None:
    """スレッドセーフなモデルキャッシュ."""
    global _cached_bundle
    resolved = resolve_race_meta_model_dir(model_dir)
    with _bundle_lock:
        if (
            reload
            or _cached_bundle is _UNSET
            or (isinstance(_cached_bundle, RaceMetaModelBundle) and _cached_bundle.model_dir != resolved)
        ):
            _cached_bundle = load_race_meta_model_bundle(resolved)
        if isinstance(_cached_bundle, RaceMetaModelBundle):
            return _cached_bundle
        return None


def invalidate_race_meta_model_cache() -> None:
    """モデル更新後にキャッシュを破棄する."""
    global _cached_bundle
    with _bundle_lock:
        _cached_bundle = _UNSET


def _coerce_float(value: object, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except ValueError:
        return default


def _coerce_int(value: object, default: int = 0) -> int:
    return int(_coerce_float(value, float(default)))


def race_features_to_matrix(race_features: dict[str, object]) -> pd.DataFrame:
    """``RACE_META_FEATURE_COLUMNS`` 順の 1 行 DataFrame を構築する."""
    row = {col: _coerce_float(race_features.get(col), 0.0) for col in RACE_META_FEATURE_COLUMNS}
    return pd.DataFrame([row])


def compute_pace_controller(race_features: dict[str, object]) -> tuple[int, float]:
    """逃げ・先行コントロール強度 (0..1) と代表馬 index を返す."""
    starter_count = max(1, _coerce_int(race_features.get("starter_count", race_features.get("n_horses", 1)), 1))
    n_front = _coerce_float(race_features.get("n_front_runners"), 0.0)
    if n_front <= 0.0:
        n_front = _coerce_float(race_features.get("pace_pressure"), 0.0) * starter_count
    strength = float(np.clip(n_front / starter_count, 0.0, 1.0))
    controller_idx = max(0, min(starter_count - 1, 0))
    return controller_idx, strength


def _align_pace_proba(raw_proba: np.ndarray, model_classes: np.ndarray, n_classes: int) -> PaceScenarioProb:
    aligned = np.zeros(n_classes, dtype=float)
    for col_idx, cls in enumerate(model_classes):
        aligned[int(cls)] = float(raw_proba[col_idx])
    total = float(aligned.sum())
    if total <= 0.0:
        return _uniform_pace_scenario()
    aligned /= total
    return PaceScenarioProb(
        SUPER_HIGH=float(aligned[0]),
        HIGH=float(aligned[1]),
        MIDDLE=float(aligned[2]),
        SLOW=float(aligned[3]),
        SUPER_SLOW=float(aligned[4]),
    )


def predict_race_meta_with_models(
    race_features: dict[str, object],
    bundle: RaceMetaModelBundle,
) -> RaceMetaPrediction:
    """学習済み LightGBM 束で race-meta 出力を返す."""
    x = race_features_to_matrix(race_features)
    controller_idx, controller_strength = compute_pace_controller(race_features)

    pace_model = bundle.pace_scenario
    raw_proba = pace_model.predict_proba(x)[0]
    n_classes = len(PACE_SCENARIO_LABELS)
    pace_probs = _align_pace_proba(raw_proba, pace_model.classes_, n_classes)

    inner = float(bundle.track_bias_inner_outer.predict(x)[0])
    front = float(bundle.track_bias_front_back.predict(x)[0])

    return RaceMetaPrediction(
        pace_scenario_prob=pace_probs,
        pace_controller_horse_idx=controller_idx,
        pace_controller_strength=controller_strength,
        track_bias_pred=TrackBiasPred(inner_outer=inner, front_back=front),
    )
