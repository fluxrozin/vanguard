"""M-10 Meta 順位重み — min-shift (案 A) と温度 softmax (案 B)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
from sklearn.metrics import log_loss

from vanguard.analysis.meta_feature_derivation import meta_scores_from_pred_return
from vanguard.analysis.model import _softmax_by_race

MetaSelectionWeightMode = Literal["min_shift", "softmax"]

_MODELS_DIR_ENV_KEY = "VANGUARD_MODELS_DIR"
_META_SOFTMAX_TEMPERATURE_FILE = "meta_softmax_temperature.json"


@dataclass(frozen=True, slots=True)
class MetaSoftmaxFitResult:
    """OOF 検証で学習した温度 softmax の結果."""

    temperature: float
    logloss: float


def meta_softmax_probabilities(logits: np.ndarray, temperature: float) -> np.ndarray:
    """単一レース内 logits に温度付き softmax を適用する."""
    if logits.size == 0:
        return np.array([], dtype=np.float64)
    temp = max(float(temperature), 1e-6)
    shifted = np.asarray(logits, dtype=np.float64) / temp
    shifted = shifted - float(np.max(shifted))
    exp_s = np.exp(shifted)
    total = float(np.sum(exp_s))
    if total <= 0.0:
        uniform = np.full(logits.shape[0], 1.0 / logits.shape[0], dtype=np.float64)
        return uniform
    return exp_s / total


def meta_softmax_probabilities_by_race(
    race_ids: np.ndarray,
    logits: np.ndarray,
    temperature: float,
) -> np.ndarray:
    """レース単位で温度付き softmax を適用する."""
    if logits.size == 0:
        return np.array([], dtype=np.float64)
    temp = max(float(temperature), 1e-6)
    scaled = np.asarray(logits, dtype=np.float64) / temp
    return _softmax_by_race(np.asarray(race_ids), scaled)


def fit_meta_softmax_temperature(
    race_ids: np.ndarray,
    logits: np.ndarray,
    y_true: np.ndarray,
    *,
    t_min: float = 0.05,
    t_max: float = 5.0,
    n_grid: int = 40,
) -> MetaSoftmaxFitResult:
    """OOF で温度 T を格子探索し、レース内 logloss 最小の T を返す."""
    if logits.size == 0 or y_true.size == 0:
        return MetaSoftmaxFitResult(temperature=1.0, logloss=float("inf"))
    grid = np.linspace(float(t_min), float(t_max), max(int(n_grid), 2))
    best_t = 1.0
    best_ll = float("inf")
    y = np.asarray(y_true, dtype=np.int64)
    for temp in grid:
        probs = meta_softmax_probabilities_by_race(race_ids, logits, float(temp))
        clipped = np.clip(probs, 1e-7, 1.0 - 1e-7)
        ll = float(log_loss(y, clipped, labels=[0, 1]))
        if ll < best_ll:
            best_ll = ll
            best_t = float(temp)
    return MetaSoftmaxFitResult(temperature=best_t, logloss=best_ll)


def meta_selection_weights_from_pred_return(
    pred_return: np.ndarray,
    *,
    mode: MetaSelectionWeightMode = "min_shift",
    temperature: float = 1.0,
) -> np.ndarray:
    """Meta 回帰出力を Portfolio selection_weight 用スコアに写像する."""
    arr = np.asarray(pred_return, dtype=np.float64)
    if mode == "softmax":
        return meta_softmax_probabilities(arr, temperature)
    return meta_scores_from_pred_return(arr)


def resolve_models_dir() -> Path:
    return Path(os.getenv(_MODELS_DIR_ENV_KEY, "artifacts/models"))


def load_meta_softmax_temperature(models_dir: Path | None = None) -> float | None:
    """デプロイ成果物から softmax 温度を読み込む."""
    base = models_dir if models_dir is not None else resolve_models_dir()
    path = base / _META_SOFTMAX_TEMPERATURE_FILE
    if not path.exists():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return None
    temp = raw.get("temperature")
    if isinstance(temp, (int, float)) and float(temp) > 0.0:
        return float(temp)
    return None


def persist_meta_softmax_temperature(
    *,
    fit: MetaSoftmaxFitResult,
    models_dir: Path | None = None,
) -> Path:
    """softmax 温度を models ディレクトリに保存する."""
    base = models_dir if models_dir is not None else resolve_models_dir()
    base.mkdir(parents=True, exist_ok=True)
    path = base / _META_SOFTMAX_TEMPERATURE_FILE
    payload = {
        "schema_version": 1,
        "temperature": fit.temperature,
        "oof_logloss": fit.logloss,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def resolve_oof_meta_weights_by_horse(
    race_df: pd.DataFrame,
    *,
    mode: MetaSelectionWeightMode,
    temperature: float | None,
    meta_ev_separation_enabled: bool,
) -> dict[int, float] | None:
    """OOF race_df から Meta selection_weight を馬番 dict で返す."""
    if not meta_ev_separation_enabled:
        return None
    if mode == "softmax" and temperature is None:
        return None
    pred_col: str | None = None
    for candidate in ("meta_pred_return", "pred_return"):
        if candidate in race_df.columns and race_df[candidate].notna().any():
            pred_col = candidate
            break
    if pred_col is None:
        return None
    horse_numbers = pd.to_numeric(race_df["horse_number"], errors="coerce")
    pred_return = pd.to_numeric(race_df[pred_col], errors="coerce")
    mask = horse_numbers.notna() & pred_return.notna()
    if not bool(mask.any()):
        return None
    hn = horse_numbers.loc[mask].astype(int).tolist()
    pr = pred_return.loc[mask].astype(float).to_numpy()
    temp = temperature if temperature is not None else 1.0
    weights = meta_selection_weights_from_pred_return(pr, mode=mode, temperature=temp)
    return {int(h): float(w) for h, w in zip(hn, weights.tolist(), strict=True)}
