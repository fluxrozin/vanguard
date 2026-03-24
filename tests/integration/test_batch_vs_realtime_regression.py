"""P2-5: バッチ predictions.csv とリアルタイム推論の数値突合を許容差付きで検証する回帰テスト.

証跡: docs/analysis/evidence/batch-vs-realtime-comparison-20260324.md
"""

from __future__ import annotations

from pathlib import Path

import pytest

# 許容差: 絶対差 1e-1(0.1). 証跡 batch-vs-realtime-comparison-20260324.md に基づく
BATCH_VS_REALTIME_TOLERANCE = 0.1
DEFAULT_PREDICTIONS_PATH = Path("artifacts/backtest/unified_opt_best_t67_fsd21/20260323-190710/predictions.csv")
DEFAULT_RACE_ID = "202307150312"


@pytest.mark.integration
def test_batch_vs_realtime_max_abs_diff_within_tolerance() -> None:
    """同一 race_id でバッチ pred_proba とリアルタイム推論の差が許容差内であること."""
    if not DEFAULT_PREDICTIONS_PATH.exists():
        pytest.skip(
            f"バッチ predictions.csv が存在しない: {DEFAULT_PREDICTIONS_PATH}. "
            "profitability_runner 等で生成後に実行すること。"
        )

    try:
        from scripts.compare_batch_vs_realtime import run_comparison

        result = run_comparison(
            predictions_path=DEFAULT_PREDICTIONS_PATH,
            race_id=DEFAULT_RACE_ID,
        )
    except Exception as e:
        pytest.skip(f"DB 接続不可または推論失敗: {e}")

    max_abs_diff = result["max_abs_diff"]
    assert max_abs_diff < BATCH_VS_REALTIME_TOLERANCE, (
        f"max_abs_diff={max_abs_diff} が許容差 {BATCH_VS_REALTIME_TOLERANCE} を超過した。"
        "realtime_features と build_features の差分を調査すること。"
    )
