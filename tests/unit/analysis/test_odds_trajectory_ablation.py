"""OTP-E プロキシ ablation の単体テスト."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.odds_trajectory_ablation import (
    DRIFT_60_30_COLUMN,
    evaluate_proxy_ablation_holdout,
    proxy_ablation_summary,
)


def _synthetic_joined(n: int = 1500) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    weeks = ["2026w19"] * (n // 3) + ["2026w20"] * (n // 3) + ["2026w21"] * (n - 2 * (n // 3))
    pred = rng.random(n)
    drift = rng.normal(0, 1.0, n)
    # ホールドアウトでも drift が拾えるよう、ラベルは drift 主導とする
    target = (0.65 * drift + 0.05 * pred + rng.normal(0, 0.02, n) > 0.0).astype(int)
    return pd.DataFrame(
        {
            "otp_e_week_label": weeks,
            "pred_proba": pred,
            "target_win": target,
            "raw_return": np.where(target == 1, 1.0, -1.0),
            "odds_t30": rng.uniform(2, 20, n),
            "applied_minutes_before": 29.0,
            DRIFT_60_30_COLUMN: drift,
            "late_drift": drift * 0.5,
            "odds_at_tau_now": rng.uniform(2, 20, n),
            "popularity_shift": np.nan,
        },
    )


def test_proxy_ablation_improves_auc_on_synthetic_signal() -> None:
    """合成信号では drift の増分 AUC が 0 より大きくなりうること."""
    joined = _synthetic_joined()
    rows = evaluate_proxy_ablation_holdout(joined)
    drift_row = next(r for r in rows if r["feature"] == DRIFT_60_30_COLUMN)
    assert drift_row["delta_auc"] > 0.0


def test_proxy_ablation_summary() -> None:
    """要約 dict が生成されること."""
    joined = _synthetic_joined()
    rows = evaluate_proxy_ablation_holdout(joined)
    summary = proxy_ablation_summary(rows)
    assert summary["n_features_evaluated"] == len(rows)
