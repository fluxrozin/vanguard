"""sklearn 参照選択子 (補助) のユニットテスト."""

from __future__ import annotations

import numpy as np

from vanguard.analysis.sklearn_reference_selection import compute_reference_selection_table


def test_compute_reference_selection_table_detects_signal_column() -> None:
    rng = np.random.default_rng(0)
    n = 400
    signal = rng.standard_normal(n)
    noise = rng.standard_normal((n, 7))
    x_matrix = np.column_stack([signal, noise])
    names = [f"f{i}" for i in range(8)]
    logits = 3.0 * signal
    p = 1.0 / (1.0 + np.exp(-logits))
    y = (rng.uniform(size=n) < p).astype(np.int32)

    df = compute_reference_selection_table(
        x_matrix,
        y,
        names,
        seed=42,
        l1_c=0.5,
        rfe_n_features=4,
        rf_n_estimators=80,
        boruta_max_iter=40,
    )

    row0 = df.loc[df["feature_name"] == "f0"].iloc[0]
    assert int(row0["vote_count"]) >= 2
    assert bool(row0["boruta_confirmed"]) is True
