"""M-10 案 B / OOF Meta selection_weight のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from vanguard.analysis.meta_selection_weights import (
    fit_meta_softmax_temperature,
    meta_selection_weights_from_pred_return,
    meta_softmax_probabilities,
    persist_meta_softmax_temperature,
    resolve_oof_meta_weights_by_horse,
)


def test_meta_softmax_probabilities_sum_to_one() -> None:
    logits = np.array([0.2, 0.5, -0.1])
    probs = meta_softmax_probabilities(logits, temperature=1.0)
    assert np.isclose(probs.sum(), 1.0)
    assert (probs >= 0).all()


def test_meta_selection_weights_softmax_mode() -> None:
    raw = np.array([0.1, 0.2, 0.3])
    weights = meta_selection_weights_from_pred_return(raw, mode="softmax", temperature=1.0)
    assert np.isclose(weights.sum(), 1.0)


def test_fit_meta_softmax_temperature_prefers_reasonable_temp() -> None:
    race_ids = np.array(["r1", "r1", "r1", "r2", "r2", "r2"])
    logits = np.array([2.0, 1.0, 0.0, 0.5, 0.5, 0.5])
    y_true = np.array([1, 0, 0, 1, 0, 0])
    fit = fit_meta_softmax_temperature(race_ids, logits, y_true, n_grid=20)
    assert 0.05 <= fit.temperature <= 5.0
    assert fit.logloss < 1.0


def test_resolve_oof_meta_weights_by_horse_from_pred_return() -> None:
    race_df = pd.DataFrame(
        {
            "horse_number": [1, 2, 3],
            "pred_proba": [0.5, 0.3, 0.2],
            "pred_return": [0.2, 0.1, -0.1],
        }
    )
    weights = resolve_oof_meta_weights_by_horse(
        race_df,
        mode="min_shift",
        temperature=None,
        meta_ev_separation_enabled=True,
    )
    assert weights is not None
    assert set(weights) == {1, 2, 3}
    assert weights[1] >= weights[3]


def test_resolve_oof_meta_weights_returns_none_without_column() -> None:
    race_df = pd.DataFrame({"horse_number": [1], "pred_proba": [0.5]})
    assert (
        resolve_oof_meta_weights_by_horse(
            race_df,
            mode="min_shift",
            temperature=None,
            meta_ev_separation_enabled=True,
        )
        is None
    )


def test_persist_and_load_meta_softmax_temperature(tmp_path: Path) -> None:
    from vanguard.analysis.meta_selection_weights import load_meta_softmax_temperature

    fit = fit_meta_softmax_temperature(
        np.array(["r1", "r1"]),
        np.array([1.0, 0.0]),
        np.array([1, 0]),
        n_grid=5,
    )
    path = persist_meta_softmax_temperature(fit=fit, models_dir=tmp_path)
    assert path.is_file()
    loaded = load_meta_softmax_temperature(tmp_path)
    assert loaded == fit.temperature
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["temperature"] == fit.temperature
