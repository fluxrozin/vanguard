"""race-meta 層 (Vol.II §06 / Plan §5.9).

per-horse Layer1 とは独立したレース単位予測を返す。Phase 1 は
``predict_race_meta`` の契約定義と学習パイプライン骨格のみ。Decision 配線は Phase 2。
"""

from __future__ import annotations

from typing import TypedDict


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


PACE_SCENARIO_LABELS: tuple[str, ...] = (
    "SUPER_HIGH",
    "HIGH",
    "MIDDLE",
    "SLOW",
    "SUPER_SLOW",
)


def _uniform_pace_scenario() -> PaceScenarioProb:
    p = 1.0 / len(PACE_SCENARIO_LABELS)
    return PaceScenarioProb(
        SUPER_HIGH=p,
        HIGH=p,
        MIDDLE=p,
        SLOW=p,
        SUPER_SLOW=p,
    )


def predict_race_meta(race_features: dict[str, object]) -> RaceMetaPrediction:
    """Vol.II §06 の race-meta 出力契約.

    Phase 1 では学習済みモデル未接続のため、入力特徴量の有無のみ検証し
    一様ペース分布 + 中立バイアスを返す。Phase 2 で LightGBM モデルを接続する。

    Args:
        race_features: レース単位特徴量辞書 (distance, track_type, n_horses 等)。

    Returns:
        pace_scenario_prob / pace_controller / track_bias_pred を含む辞書。
    """
    if not race_features:
        msg = "race_features が空である"
        raise ValueError(msg)

    n_horses_raw = race_features.get("n_horses", 0)
    if isinstance(n_horses_raw, bool):
        n_horses = 0
    elif isinstance(n_horses_raw, int):
        n_horses = n_horses_raw
    elif isinstance(n_horses_raw, float):
        n_horses = int(n_horses_raw)
    else:
        try:
            n_horses = int(str(n_horses_raw).strip())
        except ValueError:
            n_horses = 0

    controller_idx = max(0, min(n_horses - 1, 0)) if n_horses > 0 else 0

    return RaceMetaPrediction(
        pace_scenario_prob=_uniform_pace_scenario(),
        pace_controller_horse_idx=controller_idx,
        pace_controller_strength=0.0,
        track_bias_pred=TrackBiasPred(inner_outer=0.0, front_back=0.0),
    )
