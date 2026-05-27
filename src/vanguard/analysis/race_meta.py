"""race-meta 層 (Vol.II §06 / Plan §5.9).

per-horse Layer1 とは独立したレース単位予測を返す。Phase 1 は契約定義と学習パイプライン、
Phase 2 で学習済み pickle を接続する。Decision 配線は ``decision_race_meta_wiring``。
"""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from vanguard.analysis.race_meta_constants import PACE_SCENARIO_LABELS
from vanguard.analysis.race_meta_inference import (
    DEFAULT_RACE_META_MODEL_DIR,
    RaceMetaModelBundle,
    compute_pace_controller,
    get_cached_race_meta_model_bundle,
    predict_race_meta_with_models,
)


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


def _predict_race_meta_stub(race_features: dict[str, object]) -> RaceMetaPrediction:
    """学習済みモデル未配置時の中立スタブ."""
    controller_idx, controller_strength = compute_pace_controller(race_features)
    return RaceMetaPrediction(
        pace_scenario_prob=_uniform_pace_scenario(),
        pace_controller_horse_idx=controller_idx,
        pace_controller_strength=controller_strength,
        track_bias_pred=TrackBiasPred(inner_outer=0.0, front_back=0.0),
    )


def predict_race_meta(
    race_features: dict[str, object],
    *,
    model_dir: Path | None = None,
    model_bundle: RaceMetaModelBundle | None = None,
    use_cached_models: bool = True,
) -> RaceMetaPrediction:
    """Vol.II §06 の race-meta 出力契約.

    Phase 2 では ``artifacts/race_meta/phase1/models/*.pkl`` が存在すれば LightGBM 推論を行う。
    未配置時は一様ペース分布 + 中立バイアスのスタブを返す。

    Args:
        race_features: レース単位特徴量辞書 (``RACE_META_FEATURE_COLUMNS`` キー)。
        model_dir: モデル pickle ディレクトリ (未指定時 Phase 1 既定)。
        model_bundle: 明示的モデル束 (テスト・バッチ推論向け)。
        use_cached_models: モジュールキャッシュを使うか。

    Returns:
        pace_scenario_prob / pace_controller / track_bias_pred を含む辞書。
    """
    if not race_features:
        msg = "race_features が空である"
        raise ValueError(msg)

    bundle = model_bundle
    if bundle is None and use_cached_models:
        bundle = get_cached_race_meta_model_bundle(model_dir=model_dir)
    elif bundle is None and model_dir is not None:
        from vanguard.analysis.race_meta_inference import load_race_meta_model_bundle

        bundle = load_race_meta_model_bundle(model_dir)

    if bundle is None:
        return _predict_race_meta_stub(race_features)

    return predict_race_meta_with_models(race_features, bundle)


__all__ = [
    "DEFAULT_RACE_META_MODEL_DIR",
    "PACE_SCENARIO_LABELS",
    "PaceScenarioProb",
    "RaceMetaModelBundle",
    "RaceMetaPrediction",
    "TrackBiasPred",
    "predict_race_meta",
]
